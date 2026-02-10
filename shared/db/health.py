"""
Database health check utilities.

Provides health reporting, slow query detection, and connection pool warmup
for asyncpg-based services.
"""

import logging
import time
from typing import Optional

import asyncpg

from .async_pool import get_async_pool, get_pool_stats

logger = logging.getLogger(__name__)


async def get_db_health_report(
    pool: Optional[asyncpg.Pool] = None,
    redis_client=None,
) -> dict:
    """Return a comprehensive database health report.

    Checks PostgreSQL connectivity and latency, connection pool status,
    and optionally Redis availability.

    Args:
        pool: asyncpg pool instance. If None, uses the global pool.
        redis_client: Optional aioredis/redis.asyncio client for Redis checks.

    Returns:
        Dictionary with health status, latency, pool stats, and component details.
    """
    report: dict = {
        "status": "healthy",
        "components": {},
    }

    # --- PostgreSQL ---
    pg_health = await _check_pg_health(pool)
    report["components"]["postgresql"] = pg_health
    if pg_health["status"] != "healthy":
        report["status"] = "degraded"

    # --- Connection pool ---
    pool_stats = get_pool_stats()
    report["pool"] = pool_stats

    # --- Redis (optional) ---
    if redis_client is not None:
        redis_health = await _check_redis_health(redis_client)
        report["components"]["redis"] = redis_health
        if redis_health["status"] != "healthy":
            report["status"] = "degraded"

    return report


async def _check_pg_health(pool: Optional[asyncpg.Pool] = None) -> dict:
    """Check PostgreSQL connectivity and measure round-trip latency."""
    if pool is None:
        try:
            pool = get_async_pool()
        except RuntimeError:
            return {"status": "unavailable", "error": "pool not initialised"}

    try:
        start = time.monotonic()
        async with pool.acquire() as conn:
            row = await conn.fetchval("SELECT 1")
        latency_ms = (time.monotonic() - start) * 1000

        return {
            "status": "healthy",
            "latency_ms": round(latency_ms, 2),
            "result": row,
        }
    except Exception as exc:
        logger.warning("PostgreSQL health check failed: %s", exc)
        return {"status": "unhealthy", "error": str(exc)}


async def _check_redis_health(redis_client) -> dict:
    """Check Redis connectivity via PING."""
    try:
        start = time.monotonic()
        pong = await redis_client.ping()
        latency_ms = (time.monotonic() - start) * 1000

        return {
            "status": "healthy",
            "latency_ms": round(latency_ms, 2),
            "ping": pong,
        }
    except Exception as exc:
        logger.warning("Redis health check failed: %s", exc)
        return {"status": "unhealthy", "error": str(exc)}


async def detect_slow_queries(
    threshold_ms: float = 500,
    top_n: int = 10,
    pool: Optional[asyncpg.Pool] = None,
) -> list[dict]:
    """Detect currently running queries that exceed a duration threshold.

    Uses ``pg_stat_activity`` to find active queries whose execution time
    exceeds *threshold_ms*. Does **not** depend on the ``pg_stat_statements``
    extension.

    Args:
        threshold_ms: Minimum query duration in milliseconds.
        top_n: Maximum number of slow queries to return.
        pool: asyncpg pool instance. If None, uses the global pool.

    Returns:
        List of dicts with query text, duration, pid, state, etc.
    """
    if pool is None:
        pool = get_async_pool()

    query = """
        SELECT
            pid,
            usename,
            datname,
            state,
            query,
            EXTRACT(EPOCH FROM (NOW() - query_start)) * 1000 AS duration_ms,
            query_start,
            wait_event_type,
            wait_event
        FROM pg_stat_activity
        WHERE state = 'active'
          AND query NOT ILIKE '%pg_stat_activity%'
          AND EXTRACT(EPOCH FROM (NOW() - query_start)) * 1000 > $1
        ORDER BY duration_ms DESC
        LIMIT $2
    """

    try:
        async with pool.acquire() as conn:
            rows = await conn.fetch(query, threshold_ms, top_n)

        slow_queries = []
        for row in rows:
            entry = {
                "pid": row["pid"],
                "user": row["usename"],
                "database": row["datname"],
                "state": row["state"],
                "query": row["query"],
                "duration_ms": round(row["duration_ms"], 2),
                "query_start": row["query_start"].isoformat() if row["query_start"] else None,
                "wait_event_type": row["wait_event_type"],
                "wait_event": row["wait_event"],
            }
            slow_queries.append(entry)

        if slow_queries:
            logger.warning(
                "Detected %d slow queries (threshold=%.0fms): pids=%s",
                len(slow_queries),
                threshold_ms,
                [q["pid"] for q in slow_queries],
            )

        return slow_queries
    except Exception as exc:
        logger.error("Failed to detect slow queries: %s", exc)
        return []


async def warmup_pool(
    pool: Optional[asyncpg.Pool] = None,
    min_connections: int = 5,
) -> int:
    """Pre-create connections to warm up the pool at startup.

    Acquires and immediately releases *min_connections* connections so that
    subsequent requests do not pay the connection-establishment cost.

    Args:
        pool: asyncpg pool instance. If None, uses the global pool.
        min_connections: Number of connections to pre-create.

    Returns:
        Number of connections successfully warmed up.
    """
    if pool is None:
        pool = get_async_pool()

    connections: list[asyncpg.Connection] = []
    warmed = 0

    try:
        for _ in range(min_connections):
            conn = await pool.acquire()
            connections.append(conn)
            warmed += 1
    except Exception as exc:
        logger.warning(
            "Pool warmup stopped after %d/%d connections: %s",
            warmed,
            min_connections,
            exc,
        )
    finally:
        for conn in connections:
            await pool.release(conn)

    logger.info(
        "Pool warmup complete: %d/%d connections pre-created",
        warmed,
        min_connections,
    )
    return warmed
