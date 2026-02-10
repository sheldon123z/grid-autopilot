"""
Standardised service-level database configuration.

Provides a unified ``ServiceDatabaseConfig`` that each microservice can
instantiate (from environment variables) and a factory for creating
FastAPI lifespan context managers with automatic pool init, warmup,
and teardown.
"""

import logging
from contextlib import asynccontextmanager
from typing import Optional

from pydantic_settings import BaseSettings, SettingsConfigDict

from .async_pool import AsyncPoolConfig, close_async_pool, init_async_pool
from .health import warmup_pool

logger = logging.getLogger(__name__)


class ServiceDatabaseConfig(BaseSettings):
    """Standardised database configuration for any Grid AutoPilot service.

    Environment variables are resolved automatically by pydantic-settings.
    All fields have sensible defaults for local development with Docker.
    """

    # Service identification
    SERVICE_NAME: str = "unknown"

    # PostgreSQL
    DATABASE_URL: str = (
        "postgresql://grid_user:grid_password_change_me@localhost:5432/grid_autopilot"
    )
    DB_HOST: str = "localhost"
    DB_PORT: int = 5432
    DB_USER: str = "grid_user"
    DB_PASSWORD: Optional[str] = "grid_password_change_me"
    DB_NAME: str = "grid_autopilot"

    # Connection pool sizing
    POOL_MIN_SIZE: int = 2
    POOL_MAX_SIZE: int = 20
    POOL_TIMEOUT: float = 30.0
    POOL_COMMAND_TIMEOUT: float = 60.0

    # Redis
    REDIS_URL: str = "redis://localhost:16379/0"

    # Feature toggles
    ENABLE_POOL_WARMUP: bool = True
    WARMUP_CONNECTIONS: int = 5

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",
    )

    def to_pool_config(self) -> AsyncPoolConfig:
        """Convert to an ``AsyncPoolConfig`` for ``init_async_pool``."""
        return AsyncPoolConfig(
            host=self.DB_HOST,
            port=self.DB_PORT,
            user=self.DB_USER,
            password=self.DB_PASSWORD,
            database=self.DB_NAME,
            min_size=self.POOL_MIN_SIZE,
            max_size=self.POOL_MAX_SIZE,
            timeout=self.POOL_TIMEOUT,
            command_timeout=self.POOL_COMMAND_TIMEOUT,
        )


def create_db_lifespan(config: ServiceDatabaseConfig):
    """Create a standardised FastAPI lifespan context manager.

    The returned async context manager:
    1. Initialises the asyncpg connection pool.
    2. Optionally warms the pool with pre-created connections.
    3. Tears down the pool on shutdown.

    Usage::

        config = ServiceDatabaseConfig(SERVICE_NAME="data_ingestion")
        app = FastAPI(lifespan=create_db_lifespan(config))
    """

    @asynccontextmanager
    async def lifespan(app):
        logger.info(
            "[%s] Initialising database pool (host=%s db=%s min=%d max=%d)",
            config.SERVICE_NAME,
            config.DB_HOST,
            config.DB_NAME,
            config.POOL_MIN_SIZE,
            config.POOL_MAX_SIZE,
        )
        pool = await init_async_pool(config.to_pool_config())

        if config.ENABLE_POOL_WARMUP:
            await warmup_pool(pool, config.WARMUP_CONNECTIONS)

        yield

        logger.info("[%s] Shutting down database pool", config.SERVICE_NAME)
        await close_async_pool()

    return lifespan
