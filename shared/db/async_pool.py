"""
Shared asyncpg connection pool for async services.

Provides a reusable asyncpg connection pool with JSON codec support,
connection initialization, and pool lifecycle management. This is the
preferred database layer for async FastAPI services (e.g., chat).
"""

import asyncio
import json
import logging
from dataclasses import dataclass, field
from typing import Optional

import asyncpg

logger = logging.getLogger(__name__)


@dataclass
class AsyncPoolConfig:
    """Configuration for asyncpg connection pool."""

    host: str = "localhost"
    port: int = 5432
    user: str = "grid_user"
    password: str | None = None
    database: str = "grid_autopilot"
    min_size: int = 1
    max_size: int = 20
    timeout: float = 30.0
    command_timeout: float = 60.0

    @property
    def dsn(self) -> str:
        """Build a PostgreSQL DSN from individual parameters."""
        if self.password:
            return (
                f"postgresql://{self.user}:{self.password}@{self.host}:{self.port}/{self.database}"
            )
        return f"postgresql://{self.user}@{self.host}:{self.port}/{self.database}"


async def _default_init_connection(conn: asyncpg.Connection) -> None:
    """Register JSON/JSONB codecs on a new connection."""
    await conn.set_type_codec(
        "jsonb",
        encoder=json.dumps,
        decoder=json.loads,
        schema="pg_catalog",
    )
    await conn.set_type_codec(
        "json",
        encoder=json.dumps,
        decoder=json.loads,
        schema="pg_catalog",
    )


# ---------------------------------------------------------------------------
# Global pool singleton
# ---------------------------------------------------------------------------
_pool: asyncpg.Pool | None = None
_pool_lock: asyncio.Lock = asyncio.Lock()


def get_async_pool() -> asyncpg.Pool:
    """Return the current asyncpg pool or raise if not initialised."""
    if _pool is None:
        raise RuntimeError("Async pool not initialised. Call init_async_pool() first.")
    return _pool


async def init_async_pool(config: AsyncPoolConfig) -> asyncpg.Pool:
    """Create (or return existing) asyncpg connection pool.

    Uses double-checked locking so concurrent callers do not create
    duplicate pools.
    """
    global _pool
    if _pool is not None:
        return _pool

    async with _pool_lock:
        if _pool is None:
            logger.info(
                "Creating asyncpg pool host=%s port=%s db=%s (min=%d max=%d)",
                config.host,
                config.port,
                config.database,
                config.min_size,
                config.max_size,
            )
            _pool = await asyncpg.create_pool(
                host=config.host,
                port=config.port,
                user=config.user,
                password=config.password or None,
                database=config.database,
                min_size=config.min_size,
                max_size=config.max_size,
                timeout=config.timeout,
                command_timeout=config.command_timeout,
                init=_default_init_connection,
            )
            logger.info("asyncpg pool created successfully")
    return _pool


async def close_async_pool() -> None:
    """Gracefully close the asyncpg pool."""
    global _pool
    if _pool is not None:
        logger.info("Closing asyncpg pool")
        await _pool.close()
        _pool = None


def get_pool_stats() -> dict:
    """Return connection pool statistics.

    Useful for health-check endpoints and monitoring dashboards.
    Returns an empty dict if the pool is not initialised.
    """
    if _pool is None:
        return {}
    return {
        "pool_min_size": _pool.get_min_size(),
        "pool_max_size": _pool.get_max_size(),
        "pool_size": _pool.get_size(),
        "pool_free_size": _pool.get_idle_size(),
        "pool_used_size": _pool.get_size() - _pool.get_idle_size(),
    }


async def apply_sql_schema(pool: asyncpg.Pool, schema_path: str) -> None:
    """Execute a SQL schema file against the given pool."""
    from pathlib import Path

    path = Path(schema_path)
    if not path.exists():
        logger.warning("Schema file not found: %s", schema_path)
        return

    async with pool.acquire() as conn:
        await conn.execute(path.read_text())
    logger.info("Applied schema: %s", schema_path)
