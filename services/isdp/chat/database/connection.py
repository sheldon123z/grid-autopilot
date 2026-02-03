"""Database connection utilities."""

import asyncio
import json
from pathlib import Path
from typing import Optional

import asyncpg

from ..config import ServiceSettings

_pool: Optional[asyncpg.Pool] = None
_pool_lock: asyncio.Lock = asyncio.Lock()


async def _init_connection(conn: asyncpg.Connection) -> None:
    """Initialize connection with JSON codec."""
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


def get_pool() -> asyncpg.Pool:
    if _pool is None:
        raise RuntimeError("Database pool not initialized")
    return _pool


async def init_pool(settings: ServiceSettings) -> asyncpg.Pool:
    """Initialize the asyncpg connection pool.

    Uses double-checked locking to prevent race conditions where multiple
    coroutines might try to create the pool simultaneously.
    """
    global _pool
    # Fast path: pool already exists
    if _pool is not None:
        return _pool

    # Slow path: acquire lock and check again
    async with _pool_lock:
        # Double-check after acquiring lock
        if _pool is None:
            db = settings.database
            _pool = await asyncpg.create_pool(
                host=db.host,
                port=db.port,
                user=db.user,
                password=db.password or None,
                database=db.database,
                min_size=1,
                max_size=db.max_connections,
                timeout=30,
                command_timeout=60,
                init=_init_connection,
            )
    return _pool


async def close_pool() -> None:
    """Close the asyncpg connection pool."""
    global _pool
    if _pool is not None:
        await _pool.close()
        _pool = None


async def apply_schema(settings: ServiceSettings) -> None:
    """Apply database schema if needed."""
    schema_path = Path(__file__).parent / "schema.sql"
    if not schema_path.exists():
        return

    pool = get_pool()
    async with pool.acquire() as conn:
        await conn.execute(schema_path.read_text())
