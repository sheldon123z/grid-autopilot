"""
Async read-write split for asyncpg-based services.

Mirrors the synchronous ``read_write_split.py`` but built on top of
``asyncpg.Pool`` so that async FastAPI services can transparently route
reads to replicas and writes to the primary.
"""

import asyncio
import logging
import random
from dataclasses import dataclass, field
from typing import Optional

import asyncpg

from .async_pool import _default_init_connection

logger = logging.getLogger(__name__)


@dataclass
class AsyncRWSplitConfig:
    """Configuration for async read-write split pools."""

    # Primary (write) endpoint
    primary_host: str = "localhost"
    primary_port: int = 5432
    user: str = "grid_user"
    password: Optional[str] = None
    database: str = "grid_autopilot"

    # Replica (read) endpoints – list of ``"host:port"`` strings.
    # If empty, reads fall back to the primary.
    replica_endpoints: list[str] = field(default_factory=list)

    # Pool sizing (applied to each pool individually)
    min_size: int = 1
    max_size: int = 20
    timeout: float = 30.0
    command_timeout: float = 60.0

    # Load-balancing strategy: "random" or "round_robin"
    load_balance_strategy: str = "random"


class AsyncReadWriteSplitPool:
    """Async connection pools with read-write routing.

    Usage::

        pool = await AsyncReadWriteSplitPool.create(config)
        async with pool.acquire_write() as conn:
            await conn.execute("INSERT INTO ...")
        async with pool.acquire_read() as conn:
            rows = await conn.fetch("SELECT ...")
        await pool.close()
    """

    def __init__(self) -> None:
        self._primary_pool: Optional[asyncpg.Pool] = None
        self._replica_pools: list[asyncpg.Pool] = []
        self._config: Optional[AsyncRWSplitConfig] = None
        self._rr_index = 0
        self._rr_lock = asyncio.Lock()

        # Simple counters
        self.stats = {
            "read_queries": 0,
            "write_queries": 0,
            "primary_reads": 0,
            "replica_reads": 0,
        }

    @classmethod
    async def create(cls, config: AsyncRWSplitConfig) -> "AsyncReadWriteSplitPool":
        """Factory that creates and initialises all pools."""
        self = cls()
        self._config = config

        # Primary pool
        self._primary_pool = await asyncpg.create_pool(
            host=config.primary_host,
            port=config.primary_port,
            user=config.user,
            password=config.password or None,
            database=config.database,
            min_size=config.min_size,
            max_size=config.max_size,
            timeout=config.timeout,
            command_timeout=config.command_timeout,
            init=_default_init_connection,
        )
        logger.info(
            "Primary pool created: %s:%d/%s",
            config.primary_host,
            config.primary_port,
            config.database,
        )

        # Replica pools
        for endpoint in config.replica_endpoints:
            host, _, port_str = endpoint.partition(":")
            port = int(port_str) if port_str else config.primary_port
            pool = await asyncpg.create_pool(
                host=host,
                port=port,
                user=config.user,
                password=config.password or None,
                database=config.database,
                min_size=config.min_size,
                max_size=config.max_size,
                timeout=config.timeout,
                command_timeout=config.command_timeout,
                init=_default_init_connection,
            )
            self._replica_pools.append(pool)
            logger.info("Replica pool created: %s:%d/%s", host, port, config.database)

        if not self._replica_pools:
            logger.warning("No replicas configured; reads will use primary pool")

        return self

    # ------------------------------------------------------------------
    # Connection acquisition
    # ------------------------------------------------------------------

    def acquire_write(self):
        """Acquire a connection from the primary (write) pool."""
        self.stats["write_queries"] += 1
        return self._primary_pool.acquire()

    async def _select_replica_pool(self) -> asyncpg.Pool:
        """Pick a replica pool using the configured strategy."""
        if not self._replica_pools:
            self.stats["primary_reads"] += 1
            return self._primary_pool

        self.stats["replica_reads"] += 1

        if self._config.load_balance_strategy == "round_robin":
            async with self._rr_lock:
                idx = self._rr_index % len(self._replica_pools)
                self._rr_index += 1
            return self._replica_pools[idx]

        # Default: random
        return random.choice(self._replica_pools)

    async def acquire_read(self):
        """Acquire a connection from a replica (read) pool.

        Returns a context-manager identical to ``pool.acquire()``.
        """
        self.stats["read_queries"] += 1
        pool = await self._select_replica_pool()
        return pool.acquire()

    # ------------------------------------------------------------------
    # Health / stats
    # ------------------------------------------------------------------

    def get_pool_stats(self) -> dict:
        """Return combined pool statistics."""
        def _pool_info(pool: asyncpg.Pool) -> dict:
            return {
                "size": pool.get_size(),
                "idle": pool.get_idle_size(),
                "min": pool.get_min_size(),
                "max": pool.get_max_size(),
            }

        return {
            "primary": _pool_info(self._primary_pool) if self._primary_pool else {},
            "replicas": [_pool_info(p) for p in self._replica_pools],
            "query_stats": dict(self.stats),
        }

    async def health_check(self) -> dict:
        """Ping all pools and return health status."""
        results: dict = {"primary": False, "replicas": [], "overall": False}

        # Primary
        try:
            async with self._primary_pool.acquire() as conn:
                await conn.fetchval("SELECT 1")
            results["primary"] = True
        except Exception as exc:
            logger.warning("Primary health check failed: %s", exc)

        # Replicas
        for i, pool in enumerate(self._replica_pools):
            try:
                async with pool.acquire() as conn:
                    await conn.fetchval("SELECT 1")
                results["replicas"].append({"index": i, "healthy": True})
            except Exception as exc:
                results["replicas"].append(
                    {"index": i, "healthy": False, "error": str(exc)}
                )

        results["overall"] = results["primary"]
        return results

    # ------------------------------------------------------------------
    # Lifecycle
    # ------------------------------------------------------------------

    async def close(self) -> None:
        """Gracefully close all pools."""
        if self._primary_pool:
            await self._primary_pool.close()
            logger.info("Primary pool closed")
        for i, pool in enumerate(self._replica_pools):
            await pool.close()
            logger.info("Replica pool %d closed", i)


# ---------------------------------------------------------------------------
# Module-level singleton helpers (mirror sync API in read_write_split.py)
# ---------------------------------------------------------------------------

_global_async_rw_pool: Optional[AsyncReadWriteSplitPool] = None


async def init_async_rw_pool(config: AsyncRWSplitConfig) -> AsyncReadWriteSplitPool:
    """Create and store a global async read-write split pool."""
    global _global_async_rw_pool
    if _global_async_rw_pool is not None:
        logger.warning("Global async RW pool already exists; closing old pool")
        await _global_async_rw_pool.close()
    _global_async_rw_pool = await AsyncReadWriteSplitPool.create(config)
    return _global_async_rw_pool


def get_async_rw_pool() -> AsyncReadWriteSplitPool:
    """Return the global async RW pool or raise ``RuntimeError``."""
    if _global_async_rw_pool is None:
        raise RuntimeError(
            "Async RW pool not initialised. Call init_async_rw_pool() first."
        )
    return _global_async_rw_pool


async def close_async_rw_pool() -> None:
    """Close the global async RW pool."""
    global _global_async_rw_pool
    if _global_async_rw_pool is not None:
        await _global_async_rw_pool.close()
        _global_async_rw_pool = None
