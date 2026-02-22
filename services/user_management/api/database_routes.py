"""
Database administration API routes.

Provides endpoints for monitoring database connection status, pool statistics,
slow queries, and migration status. Intended for admin dashboards.

Permission requirement: admin:database (not enforced yet)
"""

import logging
import time
from datetime import UTC
from typing import Optional

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1/admin/database", tags=["Database Admin"])


# ---------------------------------------------------------------------------
# Response models
# ---------------------------------------------------------------------------


class DatabaseConnectionStatus(BaseModel):
    name: str
    status: str = Field(description="healthy | degraded | unreachable")
    latency_ms: float | None = None
    version: str | None = None
    error: str | None = None


class DatabaseStatusResponse(BaseModel):
    overall: str = Field(description="healthy | degraded | unhealthy")
    connections: list[DatabaseConnectionStatus]
    timestamp: str


class PoolStatsResponse(BaseModel):
    pool_min_size: int = 0
    pool_max_size: int = 0
    pool_size: int = 0
    pool_free_size: int = 0
    pool_used_size: int = 0
    rw_split: dict = Field(default_factory=dict)


class SlowQueryItem(BaseModel):
    pid: int
    duration_ms: float
    state: str | None = None
    query: str | None = None
    username: str | None = None
    database: str | None = None
    client_addr: str | None = None
    wait_event_type: str | None = None
    wait_event: str | None = None


class SlowQueriesResponse(BaseModel):
    threshold_ms: float
    count: int
    queries: list[SlowQueryItem]


class MigrationInfo(BaseModel):
    service: str
    version_num: str | None = None
    error: str | None = None


class MigrationStatusResponse(BaseModel):
    migrations: list[MigrationInfo]


# ---------------------------------------------------------------------------
# Helper: get a raw asyncpg or SQLAlchemy connection
# ---------------------------------------------------------------------------


async def _get_raw_connection():
    """Get a raw asyncpg connection from the SQLAlchemy engine."""
    from database.connection import engine

    return await engine.raw_connection()


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------


@router.get("/status", response_model=DatabaseStatusResponse)
async def get_database_status():
    """
    Check connectivity and latency for all configured databases.

    Currently checks: PostgreSQL (primary).
    Redis / Neo4j / Milvus checks return status based on simple connectivity test.
    """
    from datetime import datetime, timezone

    connections: list[DatabaseConnectionStatus] = []

    # --- PostgreSQL ---
    pg_status = await _check_postgres()
    connections.append(pg_status)

    # --- Redis ---
    redis_status = await _check_redis()
    connections.append(redis_status)

    # --- Neo4j ---
    neo4j_status = await _check_neo4j()
    connections.append(neo4j_status)

    # --- Milvus ---
    milvus_status = await _check_milvus()
    connections.append(milvus_status)

    # Determine overall status
    statuses = [c.status for c in connections]
    if all(s == "healthy" for s in statuses):
        overall = "healthy"
    elif any(s == "unreachable" for s in statuses):
        overall = "unhealthy"
    else:
        overall = "degraded"

    return DatabaseStatusResponse(
        overall=overall,
        connections=connections,
        timestamp=datetime.now(UTC).isoformat(),
    )


@router.get("/pool-stats", response_model=PoolStatsResponse)
async def get_pool_stats():
    """
    Return detailed connection pool statistics for the primary database.

    Uses shared.db.async_pool.get_pool_stats() if available, otherwise
    falls back to SQLAlchemy pool info.
    """
    from database.connection import get_connection_stats

    # Try shared async pool first
    try:
        from shared.db.async_pool import \
            get_pool_stats as get_shared_pool_stats

        stats = get_shared_pool_stats()
        if stats:
            return PoolStatsResponse(**stats, rw_split=get_connection_stats())
    except (ImportError, RuntimeError):
        pass

    # Fall back to SQLAlchemy pool stats
    from database.connection import engine

    pool = engine.pool
    pool_status = pool.status()

    return PoolStatsResponse(
        pool_min_size=pool.size(),
        pool_max_size=pool.size() + pool.overflow(),
        pool_size=pool.checkedin() + pool.checkedout(),
        pool_free_size=pool.checkedin(),
        pool_used_size=pool.checkedout(),
        rw_split=get_connection_stats(),
    )


@router.get("/slow-queries", response_model=SlowQueriesResponse)
async def get_slow_queries(
    threshold_ms: float = Query(500, ge=0, description="Minimum duration in ms"),
    limit: int = Query(20, ge=1, le=100, description="Max number of results"),
):
    """
    List currently running queries exceeding the given duration threshold.

    Queries pg_stat_activity for active queries whose execution time
    exceeds *threshold_ms* milliseconds.
    """
    sql = """
        SELECT
            pid,
            EXTRACT(EPOCH FROM (now() - query_start)) * 1000 AS duration_ms,
            state,
            LEFT(query, 500) AS query,
            usename AS username,
            datname AS database,
            host(client_addr) AS client_addr,
            wait_event_type,
            wait_event
        FROM pg_stat_activity
        WHERE state != 'idle'
          AND query NOT ILIKE '%pg_stat_activity%'
          AND EXTRACT(EPOCH FROM (now() - query_start)) * 1000 > $1
        ORDER BY duration_ms DESC
        LIMIT $2
    """

    try:
        conn = await _get_raw_connection()
        try:
            raw = conn.connection
            rows = await raw.fetch(sql, threshold_ms, limit)
        finally:
            await conn.close()

        items = [
            SlowQueryItem(
                pid=r["pid"],
                duration_ms=round(r["duration_ms"], 2),
                state=r["state"],
                query=r["query"],
                username=r["username"],
                database=r["database"],
                client_addr=r["client_addr"],
                wait_event_type=r["wait_event_type"],
                wait_event=r["wait_event"],
            )
            for r in rows
        ]
        return SlowQueriesResponse(
            threshold_ms=threshold_ms,
            count=len(items),
            queries=items,
        )
    except Exception as exc:
        logger.error("Failed to query slow queries: %s", exc)
        raise HTTPException(status_code=500, detail=f"Failed to query slow queries: {exc}")


@router.get("/migration-status", response_model=MigrationStatusResponse)
async def get_migration_status():
    """
    Query the alembic_version table to report current migration heads.

    Returns one entry per known service schema.
    """
    sql = "SELECT version_num FROM alembic_version"

    migrations: list[MigrationInfo] = []

    try:
        conn = await _get_raw_connection()
        try:
            raw = conn.connection
            rows = await raw.fetch(sql)
        finally:
            await conn.close()

        for row in rows:
            migrations.append(
                MigrationInfo(service="user_management", version_num=row["version_num"])
            )
    except Exception as exc:
        migrations.append(MigrationInfo(service="user_management", error=str(exc)))

    return MigrationStatusResponse(migrations=migrations)


# ---------------------------------------------------------------------------
# Database-specific health checks
# ---------------------------------------------------------------------------


async def _check_postgres() -> DatabaseConnectionStatus:
    """Ping PostgreSQL and measure latency."""
    try:
        start = time.monotonic()
        conn = await _get_raw_connection()
        try:
            raw = conn.connection
            row = await raw.fetchval("SELECT version()")
            latency = (time.monotonic() - start) * 1000
            return DatabaseConnectionStatus(
                name="postgresql",
                status="healthy",
                latency_ms=round(latency, 2),
                version=row.split(",")[0] if row else None,
            )
        finally:
            await conn.close()
    except Exception as exc:
        return DatabaseConnectionStatus(
            name="postgresql",
            status="unreachable",
            error=str(exc),
        )


async def _check_redis() -> DatabaseConnectionStatus:
    """Try to ping Redis. Non-critical if not configured."""
    try:
        import redis.asyncio as aioredis

        r = aioredis.Redis(host="localhost", port=16379, socket_timeout=2)
        start = time.monotonic()
        pong = await r.ping()
        latency = (time.monotonic() - start) * 1000
        info = await r.info("server")
        await r.aclose()
        return DatabaseConnectionStatus(
            name="redis",
            status="healthy" if pong else "degraded",
            latency_ms=round(latency, 2),
            version=info.get("redis_version"),
        )
    except Exception as exc:
        return DatabaseConnectionStatus(
            name="redis",
            status="unreachable",
            error=str(exc),
        )


async def _check_neo4j() -> DatabaseConnectionStatus:
    """Try to verify Neo4j connectivity. Non-critical if not configured."""
    try:
        import httpx

        start = time.monotonic()
        async with httpx.AsyncClient(timeout=3) as client:
            resp = await client.get("http://localhost:7474")
            latency = (time.monotonic() - start) * 1000
            if resp.status_code == 200:
                data = (
                    resp.json()
                    if resp.headers.get("content-type", "").startswith("application/json")
                    else {}
                )
                return DatabaseConnectionStatus(
                    name="neo4j",
                    status="healthy",
                    latency_ms=round(latency, 2),
                    version=data.get("neo4j_version"),
                )
            return DatabaseConnectionStatus(
                name="neo4j",
                status="degraded",
                latency_ms=round(latency, 2),
                error=f"HTTP {resp.status_code}",
            )
    except Exception as exc:
        return DatabaseConnectionStatus(
            name="neo4j",
            status="unreachable",
            error=str(exc),
        )


async def _check_milvus() -> DatabaseConnectionStatus:
    """Try to check Milvus health endpoint. Non-critical if not configured."""
    try:
        import httpx

        start = time.monotonic()
        async with httpx.AsyncClient(timeout=3) as client:
            resp = await client.get("http://localhost:19530/v1/vector/collections")
            latency = (time.monotonic() - start) * 1000
            if resp.status_code in (200, 401):
                return DatabaseConnectionStatus(
                    name="milvus",
                    status="healthy",
                    latency_ms=round(latency, 2),
                )
            return DatabaseConnectionStatus(
                name="milvus",
                status="degraded",
                latency_ms=round(latency, 2),
                error=f"HTTP {resp.status_code}",
            )
    except Exception as exc:
        return DatabaseConnectionStatus(
            name="milvus",
            status="unreachable",
            error=str(exc),
        )
