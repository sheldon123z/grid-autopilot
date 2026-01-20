"""
Database Connection Pool Configuration

Implements Phase 2.8.3 connection pooling optimization for multi-tenant system.

Features:
- Configurable pool size based on environment
- Connection recycling to prevent stale connections
- Health checks and automatic recovery
- Monitoring hooks for pool statistics
"""
import logging
from typing import Optional
from sqlalchemy import create_engine, pool, event
from sqlalchemy.engine import Engine
from sqlalchemy.orm import sessionmaker, Session
from contextlib import contextmanager

logger = logging.getLogger(__name__)


class DatabasePoolConfig:
    """Database connection pool configuration."""

    def __init__(
        self,
        min_connections: int = 5,
        max_connections: int = 20,
        max_overflow: int = 10,
        pool_recycle: int = 3600,  # 1 hour
        pool_pre_ping: bool = True,
        pool_timeout: int = 30,
        echo: bool = False,
    ):
        """
        Initialize pool configuration.

        Args:
            min_connections: Minimum connections to maintain
            max_connections: Maximum connections in pool
            max_overflow: Additional connections beyond max_connections
            pool_recycle: Recycle connections after N seconds
            pool_pre_ping: Test connection before using
            pool_timeout: Max seconds to wait for connection
            echo: Log all SQL statements
        """
        self.min_connections = min_connections
        self.max_connections = max_connections
        self.max_overflow = max_overflow
        self.pool_recycle = pool_recycle
        self.pool_pre_ping = pool_pre_ping
        self.pool_timeout = pool_timeout
        self.echo = echo


# Environment-specific configurations
POOL_CONFIGS = {
    "development": DatabasePoolConfig(
        min_connections=2,
        max_connections=5,
        max_overflow=3,
        echo=True,  # Enable SQL logging in dev
    ),
    "testing": DatabasePoolConfig(
        min_connections=1,
        max_connections=3,
        max_overflow=2,
        pool_recycle=300,  # Faster recycling for tests
    ),
    "staging": DatabasePoolConfig(
        min_connections=5,
        max_connections=15,
        max_overflow=5,
    ),
    "production": DatabasePoolConfig(
        min_connections=10,
        max_connections=30,
        max_overflow=10,
        pool_recycle=3600,
    ),
}


class ConnectionPool:
    """
    Database connection pool manager.

    Provides connection pooling with monitoring and health checks.

    Usage:
        pool = ConnectionPool(db_url, environment="production")
        with pool.get_session() as session:
            users = session.query(User).all()
    """

    def __init__(
        self,
        database_url: str,
        environment: str = "production",
        custom_config: Optional[DatabasePoolConfig] = None,
    ):
        """
        Initialize connection pool.

        Args:
            database_url: Database connection URL
            environment: Environment name (dev, test, staging, prod)
            custom_config: Custom pool configuration (overrides environment)
        """
        self.database_url = database_url
        self.environment = environment

        # Get configuration
        if custom_config:
            self.config = custom_config
        else:
            self.config = POOL_CONFIGS.get(environment, POOL_CONFIGS["production"])

        # Create engine with pool
        self.engine = self._create_engine()

        # Create session factory
        self.SessionLocal = sessionmaker(
            autocommit=False,
            autoflush=False,
            bind=self.engine
        )

        # Statistics
        self.stats = {
            "connections_created": 0,
            "connections_closed": 0,
            "checkouts": 0,
            "checkins": 0,
            "pool_size": 0,
            "overflow": 0,
        }

        # Register event listeners
        self._register_event_listeners()

        logger.info(f"Connection pool initialized for {environment}")
        logger.info(f"Pool config: min={self.config.min_connections}, "
                   f"max={self.config.max_connections}, "
                   f"overflow={self.config.max_overflow}")

    def _create_engine(self) -> Engine:
        """Create SQLAlchemy engine with connection pooling."""
        return create_engine(
            self.database_url,
            poolclass=pool.QueuePool,
            pool_size=self.config.max_connections,
            max_overflow=self.config.max_overflow,
            pool_recycle=self.config.pool_recycle,
            pool_pre_ping=self.config.pool_pre_ping,
            pool_timeout=self.config.pool_timeout,
            echo=self.config.echo,
            # Prevent implicit rollback on connection return
            isolation_level="READ COMMITTED",
        )

    def _register_event_listeners(self):
        """Register SQLAlchemy event listeners for monitoring."""

        @event.listens_for(self.engine, "connect")
        def on_connect(dbapi_conn, connection_record):
            """Called when a new connection is created."""
            self.stats["connections_created"] += 1
            logger.debug(f"Connection created (total: {self.stats['connections_created']})")

        @event.listens_for(self.engine, "close")
        def on_close(dbapi_conn, connection_record):
            """Called when a connection is closed."""
            self.stats["connections_closed"] += 1
            logger.debug(f"Connection closed (total: {self.stats['connections_closed']})")

        @event.listens_for(self.engine, "checkout")
        def on_checkout(dbapi_conn, connection_record, connection_proxy):
            """Called when a connection is checked out from pool."""
            self.stats["checkouts"] += 1

        @event.listens_for(self.engine, "checkin")
        def on_checkin(dbapi_conn, connection_record):
            """Called when a connection is returned to pool."""
            self.stats["checkins"] += 1

    @contextmanager
    def get_session(self) -> Session:
        """
        Get database session from pool.

        Yields:
            Database session

        Usage:
            with pool.get_session() as session:
                users = session.query(User).all()
        """
        session = self.SessionLocal()
        try:
            yield session
            session.commit()
        except Exception:
            session.rollback()
            raise
        finally:
            session.close()

    def get_pool_status(self) -> dict:
        """
        Get current pool status.

        Returns:
            Dictionary with pool statistics
        """
        pool_obj = self.engine.pool

        return {
            "environment": self.environment,
            "pool_size": pool_obj.size(),
            "checked_out": pool_obj.checkedout(),
            "overflow": pool_obj.overflow(),
            "max_pool_size": self.config.max_connections,
            "max_overflow": self.config.max_overflow,
            "connections_created": self.stats["connections_created"],
            "connections_closed": self.stats["connections_closed"],
            "checkouts": self.stats["checkouts"],
            "checkins": self.stats["checkins"],
            "utilization": round(pool_obj.checkedout() / self.config.max_connections * 100, 2),
        }

    def health_check(self) -> bool:
        """
        Perform health check on connection pool.

        Returns:
            True if pool is healthy

        Raises:
            RuntimeError: If health check fails
        """
        try:
            with self.get_session() as session:
                # Simple query to test connection
                session.execute("SELECT 1")
            logger.info("Connection pool health check passed")
            return True
        except Exception as e:
            logger.error(f"Connection pool health check failed: {e}")
            raise RuntimeError(f"Pool health check failed: {e}")

    def dispose(self):
        """Dispose of all connections in pool."""
        logger.info("Disposing connection pool...")
        self.engine.dispose()
        logger.info("Connection pool disposed")

    def __del__(self):
        """Cleanup on deletion."""
        try:
            self.dispose()
        except Exception:
            pass


# Global connection pool instance
_global_pool: Optional[ConnectionPool] = None


def initialize_global_pool(
    database_url: str,
    environment: str = "production",
    custom_config: Optional[DatabasePoolConfig] = None,
) -> ConnectionPool:
    """
    Initialize global connection pool.

    Args:
        database_url: Database connection URL
        environment: Environment name
        custom_config: Custom pool configuration

    Returns:
        Connection pool instance
    """
    global _global_pool

    if _global_pool is not None:
        logger.warning("Global pool already initialized, disposing old pool")
        _global_pool.dispose()

    _global_pool = ConnectionPool(database_url, environment, custom_config)
    return _global_pool


def get_global_pool() -> ConnectionPool:
    """
    Get global connection pool instance.

    Returns:
        Connection pool instance

    Raises:
        RuntimeError: If pool not initialized
    """
    if _global_pool is None:
        raise RuntimeError("Connection pool not initialized. Call initialize_global_pool() first.")

    return _global_pool


def get_db_session() -> Session:
    """
    FastAPI dependency to get database session.

    Yields:
        Database session

    Usage:
        @app.get("/users")
        def get_users(db: Session = Depends(get_db_session)):
            return db.query(User).all()
    """
    pool = get_global_pool()
    with pool.get_session() as session:
        yield session


# Example usage
if __name__ == "__main__":
    # Initialize pool
    pool = ConnectionPool(
        database_url="postgresql://user:pass@localhost/grid_autopilot",
        environment="development"
    )

    # Get pool status
    status = pool.get_pool_status()
    print(f"Pool status: {status}")

    # Health check
    pool.health_check()

    # Use session
    with pool.get_session() as session:
        result = session.execute("SELECT current_database()")
        print(f"Database: {result.scalar()}")

    # Final status
    status = pool.get_pool_status()
    print(f"Final pool status: {status}")
