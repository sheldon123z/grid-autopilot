"""
Database connection configuration with read-write split support.

Implements Phase 2.8.5 read-write splitting for horizontal scaling.
"""

import logging
import random
from collections.abc import AsyncGenerator
from typing import List, Optional

from sqlalchemy.ext.asyncio import (AsyncEngine, AsyncSession,
                                    async_sessionmaker, create_async_engine)
from sqlalchemy.orm import declarative_base

try:
    from config import settings
except ImportError:
    from config import settings

logger = logging.getLogger(__name__)

# Create declarative base
Base = declarative_base()


class AsyncReadWriteSplit:
    """
    Async database connection manager with read-write split support.

    Features:
    - Primary engine for write operations
    - Multiple replica engines for read operations
    - Load balancing across replicas
    - Graceful fallback to primary if no replicas configured
    """

    def __init__(
        self,
        primary_url: str,
        replica_urls: list[str] | None = None,
        load_balance_strategy: str = "random",
        pool_size: int = 20,
        max_overflow: int = 10,
        pool_recycle: int = 3600,
        echo: bool = False,
    ):
        """
        Initialize async read-write split manager.

        Args:
            primary_url: Primary database URL (for writes)
            replica_urls: List of replica database URLs (for reads)
            load_balance_strategy: Load balancing strategy ("random" or "round_robin")
            pool_size: Connection pool size
            max_overflow: Maximum overflow connections
            pool_recycle: Connection recycle time in seconds
            echo: Enable SQL query logging
        """
        self.primary_url = primary_url
        self.replica_urls = replica_urls or []
        self.load_balance_strategy = load_balance_strategy
        self._round_robin_index = 0

        # Create primary engine
        self.primary_engine = create_async_engine(
            primary_url,
            echo=echo,
            pool_size=pool_size,
            max_overflow=max_overflow,
            pool_recycle=pool_recycle,
            pool_pre_ping=True,
        )

        # Create primary session maker
        self.primary_session_maker = async_sessionmaker(
            self.primary_engine,
            class_=AsyncSession,
            expire_on_commit=False,
            autocommit=False,
            autoflush=False,
        )

        # Create replica engines
        self.replica_engines: list[AsyncEngine] = []
        self.replica_session_makers: list[async_sessionmaker] = []

        for replica_url in self.replica_urls:
            engine = create_async_engine(
                replica_url,
                echo=echo,
                pool_size=pool_size,
                max_overflow=max_overflow,
                pool_recycle=pool_recycle,
                pool_pre_ping=True,
            )
            session_maker = async_sessionmaker(
                engine,
                class_=AsyncSession,
                expire_on_commit=False,
                autocommit=False,
                autoflush=False,
            )
            self.replica_engines.append(engine)
            self.replica_session_makers.append(session_maker)

        # Statistics
        self.stats = {
            "read_queries": 0,
            "write_queries": 0,
            "primary_reads": 0,
            "replica_reads": 0,
        }

        logger.info(
            f"Async read-write split initialized: "
            f"1 primary, {len(self.replica_engines)} replicas"
        )
        if not self.replica_engines:
            logger.warning("No read replicas configured, all operations will use primary")

    def _select_replica_session_maker(self) -> async_sessionmaker:
        """
        Select a replica session maker using load balancing.

        Returns:
            Selected replica session maker, or primary if no replicas available
        """
        if not self.replica_session_makers:
            # No replicas, fallback to primary
            self.stats["primary_reads"] += 1
            return self.primary_session_maker

        # Load balancing
        if self.load_balance_strategy == "random":
            session_maker = random.choice(self.replica_session_makers)
        elif self.load_balance_strategy == "round_robin":
            index = self._round_robin_index % len(self.replica_session_makers)
            session_maker = self.replica_session_makers[index]
            self._round_robin_index += 1
        else:
            session_maker = random.choice(self.replica_session_makers)

        self.stats["replica_reads"] += 1
        return session_maker

    async def get_write_session(self) -> AsyncGenerator[AsyncSession, None]:
        """
        Get database session for write operations (always uses primary).

        Yields:
            AsyncSession connected to primary database

        Usage:
            async with manager.get_write_session() as session:
                user = User(name="Alice")
                session.add(user)
                await session.commit()
        """
        self.stats["write_queries"] += 1
        async with self.primary_session_maker() as session:
            try:
                yield session
                await session.commit()
            except Exception:
                await session.rollback()
                raise

    async def get_read_session(self) -> AsyncGenerator[AsyncSession, None]:
        """
        Get database session for read operations (load balanced across replicas).

        Yields:
            AsyncSession connected to replica (or primary if no replicas)

        Usage:
            async with manager.get_read_session() as session:
                users = await session.execute(select(User))
                return users.scalars().all()
        """
        self.stats["read_queries"] += 1
        session_maker = self._select_replica_session_maker()
        async with session_maker() as session:
            try:
                yield session
                # No commit for read-only operations
            except Exception:
                await session.rollback()
                raise

    def get_stats(self) -> dict:
        """Get connection statistics."""
        return {
            "query_stats": self.stats.copy(),
            "read_distribution": {
                "primary": round(
                    self.stats["primary_reads"] / max(self.stats["read_queries"], 1) * 100, 2
                ),
                "replicas": round(
                    self.stats["replica_reads"] / max(self.stats["read_queries"], 1) * 100, 2
                ),
            },
        }

    async def dispose(self):
        """Dispose all engines."""
        await self.primary_engine.dispose()
        for engine in self.replica_engines:
            await engine.dispose()


# Initialize connection managers
if settings.RW_ENABLE and settings.READ_REPLICA_URLS:
    # Read-write split enabled
    logger.info("Initializing with read-write split enabled")
    rw_manager = AsyncReadWriteSplit(
        primary_url=settings.DATABASE_URL,
        replica_urls=settings.READ_REPLICA_URLS,
        load_balance_strategy=settings.RW_LOAD_BALANCE_STRATEGY,
        pool_size=settings.DB_POOL_SIZE,
        max_overflow=settings.DB_MAX_OVERFLOW,
        pool_recycle=settings.DB_POOL_RECYCLE,
        echo=settings.DB_ECHO,
    )

    # Use read-write split sessions
    async def get_db() -> AsyncGenerator[AsyncSession, None]:
        """
        Get database session (write-enabled, uses primary).

        For compatibility with existing code that doesn't distinguish read/write.
        Uses primary database to ensure consistency.

        Yields:
            AsyncSession: Database session
        """
        async for session in rw_manager.get_write_session():
            yield session

    async def get_write_db() -> AsyncGenerator[AsyncSession, None]:
        """
        Get database session for write operations (uses primary).

        Yields:
            AsyncSession: Database session for writes
        """
        async for session in rw_manager.get_write_session():
            yield session

    async def get_read_db() -> AsyncGenerator[AsyncSession, None]:
        """
        Get database session for read operations (load balanced across replicas).

        Yields:
            AsyncSession: Database session for reads

        Usage:
            @app.get("/users")
            async def get_users(db: AsyncSession = Depends(get_read_db)):
                result = await db.execute(select(User))
                return result.scalars().all()
        """
        async for session in rw_manager.get_read_session():
            yield session

    # For backward compatibility - primary engine reference
    engine = rw_manager.primary_engine
    async_session_maker = rw_manager.primary_session_maker

else:
    # Standard single database setup
    logger.info("Initializing with standard single database setup")
    engine = create_async_engine(
        settings.DATABASE_URL,
        echo=settings.DB_ECHO,
        pool_size=settings.DB_POOL_SIZE,
        max_overflow=settings.DB_MAX_OVERFLOW,
        pool_recycle=settings.DB_POOL_RECYCLE,
        pool_pre_ping=True,
    )

    async_session_maker = async_sessionmaker(
        engine,
        class_=AsyncSession,
        expire_on_commit=False,
        autocommit=False,
        autoflush=False,
    )

    rw_manager = None

    async def get_db() -> AsyncGenerator[AsyncSession, None]:
        """
        Get database session (standard single database).

        Yields:
            AsyncSession: Database session
        """
        async with async_session_maker() as session:
            try:
                yield session
                await session.commit()
            except Exception:
                await session.rollback()
                raise

    # Alias for consistency
    get_write_db = get_db
    get_read_db = get_db


def get_connection_stats() -> dict:
    """
    Get database connection statistics.

    Returns:
        Connection statistics if read-write split enabled, else empty dict
    """
    if rw_manager:
        return rw_manager.get_stats()
    return {"mode": "single_database", "rw_split_enabled": False}
