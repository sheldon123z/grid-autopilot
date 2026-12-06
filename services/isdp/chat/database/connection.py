"""Database connection utilities.

Thin wrapper around db.async_pool (from shared/db/), adapting to chat
service's ServiceSettings configuration object.  All existing callers
that import ``get_pool``, ``init_pool``, ``close_pool``, ``apply_schema``
continue to work without changes.
"""

from pathlib import Path

import asyncpg

# shared/db is on sys.path as "db"
from db.async_pool import (
    AsyncPoolConfig,
)
from db.async_pool import apply_sql_schema as _apply_schema
from db.async_pool import close_async_pool as _close
from db.async_pool import get_async_pool as _get
from db.async_pool import get_pool_stats as _stats
from db.async_pool import init_async_pool as _init

from ..config import ServiceSettings


def get_pool() -> asyncpg.Pool:
    """Return the shared asyncpg pool (raises RuntimeError if not init'd)."""
    return _get()


async def init_pool(settings: ServiceSettings) -> asyncpg.Pool:
    """Initialise the asyncpg pool from chat ServiceSettings."""
    db = settings.database
    config = AsyncPoolConfig(
        host=db.host,
        port=db.port,
        user=db.user,
        password=db.password or None,
        database=db.database,
        min_size=1,
        max_size=db.max_connections,
    )
    return await _init(config)


async def close_pool() -> None:
    """Close the asyncpg pool."""
    await _close()


def pool_stats() -> dict:
    """Return connection pool metrics (size, idle, used)."""
    return _stats()


async def apply_schema(settings: ServiceSettings) -> None:
    """Apply database schema if needed."""
    schema_path = Path(__file__).parent / "schema.sql"
    if not schema_path.exists():
        return
    pool = get_pool()
    await _apply_schema(pool, str(schema_path))
