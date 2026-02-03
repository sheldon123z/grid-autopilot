"""
Read-Write Database Split Configuration

Implements Phase 2.8.5 read-write splitting for horizontal scaling.

Features:
- Automatic routing of read queries to replicas
- Write queries always go to primary
- Load balancing across multiple read replicas
- Graceful fallback to primary if no replicas configured
- Connection pooling for both primary and replicas
"""

import logging
import random
import threading
from typing import Optional, List
from contextlib import contextmanager
from dataclasses import dataclass

from sqlalchemy import create_engine, event, text
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker

logger = logging.getLogger(__name__)


@dataclass
class DatabaseEndpoint:
    """Database endpoint configuration."""

    host: str
    port: int
    database: str
    username: str
    password: str

    def to_url(self, driver: str = "postgresql") -> str:
        """Convert to SQLAlchemy database URL."""
        return f"{driver}://{self.username}:{self.password}@{self.host}:{self.port}/{self.database}"


class ReadWriteSplitConfig:
    """
    Configuration for read-write split database setup.

    Supports:
    - Single primary for writes
    - Multiple read replicas with load balancing
    - Graceful degradation to primary if no replicas available
    """

    def __init__(
        self,
        primary_url: str,
        replica_urls: Optional[List[str]] = None,
        load_balance_strategy: str = "random",
        pool_size: int = 20,
        max_overflow: int = 10,
        pool_recycle: int = 3600,
        pool_pre_ping: bool = True,
        echo: bool = False,
    ):
        """
        Initialize read-write split configuration.

        Args:
            primary_url: Primary database URL (for writes)
            replica_urls: List of replica database URLs (for reads)
            load_balance_strategy: Strategy for load balancing ("random" or "round_robin")
            pool_size: Connection pool size for each database
            max_overflow: Maximum overflow connections
            pool_recycle: Recycle connections after N seconds
            pool_pre_ping: Test connection before using
            echo: Log all SQL statements
        """
        self.primary_url = primary_url
        self.replica_urls = replica_urls or []
        self.load_balance_strategy = load_balance_strategy
        self.pool_size = pool_size
        self.max_overflow = max_overflow
        self.pool_recycle = pool_recycle
        self.pool_pre_ping = pool_pre_ping
        self.echo = echo

        # Round-robin counter (thread-safe)
        self._round_robin_index = 0
        self._round_robin_lock = threading.Lock()

        logger.info(f"Read-write split configured: 1 primary, {len(self.replica_urls)} replicas")
        if not self.replica_urls:
            logger.warning("No read replicas configured, all reads will use primary database")


class ReadWriteSplitPool:
    """
    Database connection pool with read-write splitting.

    Features:
    - Separate connection pools for primary and replicas
    - Automatic query routing based on operation type
    - Load balancing across read replicas
    - Monitoring and health checks

    Usage:
        # Initialize pool
        pool = ReadWriteSplitPool(
            config=ReadWriteSplitConfig(
                primary_url="postgresql://user:pass@primary:5432/db",
                replica_urls=[
                    "postgresql://user:pass@replica1:5432/db",
                    "postgresql://user:pass@replica2:5432/db",
                ]
            )
        )

        # Write operations
        with pool.get_write_session() as session:
            user = User(name="Alice")
            session.add(user)

        # Read operations (load balanced across replicas)
        with pool.get_read_session() as session:
            users = session.query(User).all()
    """

    def __init__(self, config: ReadWriteSplitConfig):
        """
        Initialize read-write split pool.

        Args:
            config: Read-write split configuration
        """
        self.config = config

        # Create primary engine (for writes)
        self.primary_engine = self._create_engine(config.primary_url)
        self.primary_session_maker = sessionmaker(
            autocommit=False, autoflush=False, bind=self.primary_engine
        )

        # Create replica engines (for reads)
        self.replica_engines: List[Engine] = []
        self.replica_session_makers: List[sessionmaker] = []

        for replica_url in config.replica_urls:
            engine = self._create_engine(replica_url)
            session_maker = sessionmaker(autocommit=False, autoflush=False, bind=engine)
            self.replica_engines.append(engine)
            self.replica_session_makers.append(session_maker)

        # Statistics
        self.stats = {
            "read_queries": 0,
            "write_queries": 0,
            "primary_reads": 0,  # Reads that fell back to primary
            "replica_reads": 0,
        }

        logger.info(
            f"Read-write split pool initialized: "
            f"{len(self.replica_engines)} read replicas available"
        )

    def _create_engine(self, database_url: str) -> Engine:
        """Create SQLAlchemy engine with connection pooling."""
        # Determine isolation level based on database type
        isolation_level = None
        if "postgresql" in database_url:
            isolation_level = "READ COMMITTED"
        elif "mysql" in database_url:
            isolation_level = "READ COMMITTED"
        # SQLite uses default isolation level

        engine = create_engine(
            database_url,
            pool_size=self.config.pool_size,
            max_overflow=self.config.max_overflow,
            pool_recycle=self.config.pool_recycle,
            pool_pre_ping=self.config.pool_pre_ping,
            echo=self.config.echo,
            isolation_level=isolation_level,
        )

        # Register monitoring events
        @event.listens_for(engine, "connect")
        def on_connect(dbapi_conn, connection_record):
            logger.debug(f"Connection established to {database_url}")

        return engine

    def _select_replica_engine(self) -> Engine:
        """
        Select a replica engine for read operations using load balancing.

        Returns:
            Selected replica engine, or primary engine if no replicas available
        """
        if not self.replica_engines:
            # No replicas available, fall back to primary
            self.stats["primary_reads"] += 1
            logger.debug("No replicas available, using primary for read")
            return self.primary_engine

        # Load balancing strategies
        if self.config.load_balance_strategy == "random":
            engine = random.choice(self.replica_engines)
        elif self.config.load_balance_strategy == "round_robin":
            with self.config._round_robin_lock:
                index = self.config._round_robin_index % len(self.replica_engines)
                self.config._round_robin_index += 1
            engine = self.replica_engines[index]
        else:
            # Default to random
            engine = random.choice(self.replica_engines)

        self.stats["replica_reads"] += 1
        return engine

    def _select_replica_session_maker(self) -> sessionmaker:
        """
        Select a replica session maker for read operations.

        Returns:
            Selected replica session maker, or primary if no replicas available
        """
        if not self.replica_session_makers:
            # No replicas available, fall back to primary
            self.stats["primary_reads"] += 1
            return self.primary_session_maker

        # Use same strategy as engine selection
        if self.config.load_balance_strategy == "random":
            session_maker = random.choice(self.replica_session_makers)
        elif self.config.load_balance_strategy == "round_robin":
            with self.config._round_robin_lock:
                index = self.config._round_robin_index % len(self.replica_session_makers)
                self.config._round_robin_index += 1
            session_maker = self.replica_session_makers[index]
        else:
            session_maker = random.choice(self.replica_session_makers)

        self.stats["replica_reads"] += 1
        return session_maker

    @contextmanager
    def get_write_session(self) -> Session:
        """
        Get database session for write operations (always uses primary).

        Yields:
            Database session connected to primary

        Usage:
            with pool.get_write_session() as session:
                user = User(name="Alice")
                session.add(user)
        """
        self.stats["write_queries"] += 1
        session = self.primary_session_maker()
        try:
            yield session
            session.commit()
        except Exception:
            session.rollback()
            raise
        finally:
            session.close()

    @contextmanager
    def get_read_session(self) -> Session:
        """
        Get database session for read operations (load balanced across replicas).

        Yields:
            Database session connected to replica (or primary if no replicas)

        Usage:
            with pool.get_read_session() as session:
                users = session.query(User).all()
        """
        self.stats["read_queries"] += 1
        session_maker = self._select_replica_session_maker()
        session = session_maker()
        try:
            yield session
            # No commit for read-only operations
        except Exception:
            session.rollback()
            raise
        finally:
            session.close()

    def get_write_db(self) -> Engine:
        """
        Get write database engine (primary).

        Returns:
            Primary database engine
        """
        return self.primary_engine

    def get_read_db(self) -> Engine:
        """
        Get read database engine (replica with load balancing).

        Returns:
            Selected replica engine, or primary if no replicas available
        """
        return self._select_replica_engine()

    def get_pool_stats(self) -> dict:
        """
        Get connection pool statistics.

        Returns:
            Dictionary with pool statistics
        """
        primary_pool = self.primary_engine.pool

        replica_stats = []
        for i, engine in enumerate(self.replica_engines):
            pool = engine.pool
            replica_stats.append(
                {
                    "replica_index": i,
                    "pool_size": pool.size(),
                    "checked_out": pool.checkedout(),
                    "overflow": pool.overflow(),
                }
            )

        return {
            "primary": {
                "pool_size": primary_pool.size(),
                "checked_out": primary_pool.checkedout(),
                "overflow": primary_pool.overflow(),
            },
            "replicas": replica_stats,
            "query_stats": {
                "read_queries": self.stats["read_queries"],
                "write_queries": self.stats["write_queries"],
                "primary_reads": self.stats["primary_reads"],
                "replica_reads": self.stats["replica_reads"],
            },
            "read_distribution": {
                "primary": round(
                    self.stats["primary_reads"] / max(self.stats["read_queries"], 1) * 100, 2
                ),
                "replicas": round(
                    self.stats["replica_reads"] / max(self.stats["read_queries"], 1) * 100, 2
                ),
            },
        }

    def health_check(self) -> dict:
        """
        Perform health check on all databases.

        Returns:
            Dictionary with health check results
        """
        results = {
            "primary": False,
            "replicas": [],
            "overall": False,
        }

        # Check primary
        try:
            with self.get_write_session() as session:
                session.execute(text("SELECT 1"))
            results["primary"] = True
            logger.info("Primary database health check passed")
        except Exception as e:
            logger.error(f"Primary database health check failed: {e}")

        # Check replicas
        for i, engine in enumerate(self.replica_engines):
            try:
                with engine.connect() as conn:
                    conn.execute(text("SELECT 1"))
                results["replicas"].append({"index": i, "healthy": True})
                logger.info(f"Replica {i} health check passed")
            except Exception as e:
                results["replicas"].append({"index": i, "healthy": False, "error": str(e)})
                logger.error(f"Replica {i} health check failed: {e}")

        # Overall health: primary must be healthy
        results["overall"] = results["primary"]

        return results

    def dispose(self):
        """Dispose of all connection pools."""
        logger.info("Disposing read-write split pools...")
        self.primary_engine.dispose()
        for engine in self.replica_engines:
            engine.dispose()
        logger.info("All pools disposed")

    def __del__(self):
        """Cleanup on deletion."""
        try:
            self.dispose()
        except Exception:
            pass


# Global read-write split pool instance
_global_rw_pool: Optional[ReadWriteSplitPool] = None


def initialize_rw_pool(config: ReadWriteSplitConfig) -> ReadWriteSplitPool:
    """
    Initialize global read-write split pool.

    Args:
        config: Read-write split configuration

    Returns:
        ReadWriteSplitPool instance
    """
    global _global_rw_pool

    if _global_rw_pool is not None:
        logger.warning("Global RW pool already initialized, disposing old pool")
        _global_rw_pool.dispose()

    _global_rw_pool = ReadWriteSplitPool(config)
    return _global_rw_pool


def get_rw_pool() -> ReadWriteSplitPool:
    """
    Get global read-write split pool instance.

    Returns:
        ReadWriteSplitPool instance

    Raises:
        RuntimeError: If pool not initialized
    """
    if _global_rw_pool is None:
        raise RuntimeError(
            "Read-write split pool not initialized. Call initialize_rw_pool() first."
        )

    return _global_rw_pool


def get_read_db() -> Engine:
    """
    Get read database engine (for FastAPI dependency injection).

    Returns:
        Read database engine

    Usage:
        @app.get("/users")
        def get_users(db: Session = Depends(get_read_db)):
            return db.query(User).all()
    """
    pool = get_rw_pool()
    return pool.get_read_db()


def get_write_db() -> Engine:
    """
    Get write database engine (for FastAPI dependency injection).

    Returns:
        Write database engine

    Usage:
        @app.post("/users")
        def create_user(user: UserCreate, db: Session = Depends(get_write_db)):
            db_user = User(**user.dict())
            db.add(db_user)
            db.commit()
            return db_user
    """
    pool = get_rw_pool()
    return pool.get_write_db()


# Example usage
if __name__ == "__main__":
    # Initialize pool with read replicas
    config = ReadWriteSplitConfig(
        primary_url="postgresql://user:pass@primary:5432/db",
        replica_urls=[
            "postgresql://user:pass@replica1:5432/db",
            "postgresql://user:pass@replica2:5432/db",
        ],
        load_balance_strategy="random",
    )

    pool = ReadWriteSplitPool(config)

    # Get pool stats
    stats = pool.get_pool_stats()
    print(f"Pool stats: {stats}")

    # Health check
    health = pool.health_check()
    print(f"Health check: {health}")

    # Write operation (uses primary)
    with pool.get_write_session() as session:
        result = session.execute(text("SELECT 'write' as operation, current_database()"))
        print(f"Write query result: {result.fetchone()}")

    # Read operations (load balanced across replicas)
    for i in range(5):
        with pool.get_read_session() as session:
            result = session.execute(text("SELECT 'read' as operation, current_database()"))
            print(f"Read query {i+1} result: {result.fetchone()}")

    # Final stats
    final_stats = pool.get_pool_stats()
    print(f"\nFinal pool stats: {final_stats}")
