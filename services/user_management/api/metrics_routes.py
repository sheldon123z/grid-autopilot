"""
System metrics aggregation API routes.

Provides endpoints for system overview (CPU/memory/disk), service health
aggregation, database metrics, and cache metrics. Intended for admin dashboards.

Permission requirement: admin:metrics (not enforced yet)
"""

import logging
import time
from typing import Optional

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1/admin/metrics", tags=["System Metrics"])


# ---------------------------------------------------------------------------
# Response models
# ---------------------------------------------------------------------------

class SystemOverview(BaseModel):
    cpu_percent: float
    cpu_count: int
    memory_total_gb: float
    memory_used_gb: float
    memory_percent: float
    disk_total_gb: float
    disk_used_gb: float
    disk_percent: float
    load_avg_1m: Optional[float] = None
    load_avg_5m: Optional[float] = None
    load_avg_15m: Optional[float] = None
    uptime_seconds: Optional[float] = None


class ServiceStatus(BaseModel):
    name: str
    port: int
    platform: str
    status: str = Field(description="healthy | unreachable | degraded")
    latency_ms: Optional[float] = None
    version: Optional[str] = None
    error: Optional[str] = None


class ServicesStatusResponse(BaseModel):
    total: int
    healthy: int
    unreachable: int
    degraded: int
    services: list[ServiceStatus]


class DatabaseMetrics(BaseModel):
    active_connections: int = 0
    idle_connections: int = 0
    max_connections: int = 0
    database_size_mb: Optional[float] = None
    transactions_committed: Optional[int] = None
    transactions_rolled_back: Optional[int] = None
    cache_hit_ratio: Optional[float] = None
    deadlocks: Optional[int] = None
    temp_files: Optional[int] = None


class CacheMetrics(BaseModel):
    status: str = Field(description="healthy | unreachable")
    used_memory_mb: Optional[float] = None
    max_memory_mb: Optional[float] = None
    memory_percent: Optional[float] = None
    connected_clients: Optional[int] = None
    hit_rate: Optional[float] = None
    total_keys: Optional[int] = None
    evicted_keys: Optional[int] = None
    ops_per_sec: Optional[int] = None
    error: Optional[str] = None


# ---------------------------------------------------------------------------
# Service registry — all 23 microservices
# ---------------------------------------------------------------------------

SERVICE_REGISTRY = [
    # Base
    {"name": "user_management", "port": 8000, "platform": "base"},
    # GMCP
    {"name": "data_ingestion", "port": 8001, "platform": "gmcp"},
    {"name": "time_series", "port": 8002, "platform": "gmcp"},
    {"name": "vision", "port": 8003, "platform": "gmcp"},
    {"name": "nlp", "port": 8004, "platform": "gmcp"},
    {"name": "topology", "port": 8005, "platform": "gmcp"},
    {"name": "consistency", "port": 8006, "platform": "gmcp"},
    {"name": "knowledge", "port": 8007, "platform": "gmcp"},
    {"name": "digital_twin", "port": 8008, "platform": "gmcp"},
    # ISDP
    {"name": "llm_engine", "port": 8101, "platform": "isdp"},
    {"name": "retrieval", "port": 8102, "platform": "isdp"},
    {"name": "scheduling", "port": 8103, "platform": "isdp"},
    {"name": "risk_check", "port": 8104, "platform": "isdp"},
    {"name": "ticket_gen", "port": 8105, "platform": "isdp"},
    {"name": "task_graph", "port": 8106, "platform": "isdp"},
    {"name": "chat", "port": 8110, "platform": "isdp"},
    {"name": "autopilot", "port": 8111, "platform": "isdp"},
    {"name": "human_ai", "port": 8112, "platform": "isdp"},
    # FCDS
    {"name": "alarm_fusion", "port": 8201, "platform": "fcds"},
    {"name": "situation", "port": 8202, "platform": "fcds"},
    {"name": "diagnosis", "port": 8203, "platform": "fcds"},
    {"name": "decision", "port": 8204, "platform": "fcds"},
    {"name": "explanation", "port": 8113, "platform": "fcds"},
    {"name": "execution", "port": 8114, "platform": "fcds"},
]


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------

@router.get("/overview", response_model=SystemOverview)
async def get_system_overview():
    """
    System resource overview: CPU, memory, disk, load average.

    Uses psutil for local system metrics.
    """
    try:
        import psutil

        cpu_percent = psutil.cpu_percent(interval=0.1)
        cpu_count = psutil.cpu_count() or 1
        mem = psutil.virtual_memory()
        disk = psutil.disk_usage("/")

        load_avg = None
        try:
            load_avg = psutil.getloadavg()
        except (AttributeError, OSError):
            pass

        boot_time = None
        try:
            boot_time = time.time() - psutil.boot_time()
        except (AttributeError, OSError):
            pass

        return SystemOverview(
            cpu_percent=cpu_percent,
            cpu_count=cpu_count,
            memory_total_gb=round(mem.total / (1024 ** 3), 2),
            memory_used_gb=round(mem.used / (1024 ** 3), 2),
            memory_percent=mem.percent,
            disk_total_gb=round(disk.total / (1024 ** 3), 2),
            disk_used_gb=round(disk.used / (1024 ** 3), 2),
            disk_percent=disk.percent,
            load_avg_1m=round(load_avg[0], 2) if load_avg else None,
            load_avg_5m=round(load_avg[1], 2) if load_avg else None,
            load_avg_15m=round(load_avg[2], 2) if load_avg else None,
            uptime_seconds=round(boot_time, 0) if boot_time else None,
        )
    except ImportError:
        raise HTTPException(
            status_code=501,
            detail="psutil not installed. Install with: pip install psutil",
        )


@router.get("/services", response_model=ServicesStatusResponse)
async def get_services_status():
    """
    Aggregate health status of all 23 microservices.

    Probes each service's /health endpoint with a 2-second timeout.
    """
    import asyncio

    async def _check_service(svc: dict) -> ServiceStatus:
        try:
            import httpx

            url = f"http://localhost:{svc['port']}/health"
            start = time.monotonic()
            async with httpx.AsyncClient(timeout=2) as client:
                resp = await client.get(url)
                latency = (time.monotonic() - start) * 1000
                if resp.status_code == 200:
                    data = resp.json()
                    return ServiceStatus(
                        name=svc["name"],
                        port=svc["port"],
                        platform=svc["platform"],
                        status="healthy",
                        latency_ms=round(latency, 2),
                        version=data.get("version"),
                    )
                return ServiceStatus(
                    name=svc["name"],
                    port=svc["port"],
                    platform=svc["platform"],
                    status="degraded",
                    latency_ms=round(latency, 2),
                    error=f"HTTP {resp.status_code}",
                )
        except Exception as exc:
            return ServiceStatus(
                name=svc["name"],
                port=svc["port"],
                platform=svc["platform"],
                status="unreachable",
                error=str(exc)[:200],
            )

    results = await asyncio.gather(
        *[_check_service(svc) for svc in SERVICE_REGISTRY]
    )

    healthy = sum(1 for r in results if r.status == "healthy")
    unreachable = sum(1 for r in results if r.status == "unreachable")
    degraded = sum(1 for r in results if r.status == "degraded")

    return ServicesStatusResponse(
        total=len(results),
        healthy=healthy,
        unreachable=unreachable,
        degraded=degraded,
        services=list(results),
    )


@router.get("/database", response_model=DatabaseMetrics)
async def get_database_metrics():
    """
    Database-level metrics from PostgreSQL statistics views.
    """
    from database.connection import engine

    try:
        conn = await engine.raw_connection()
        try:
            raw = conn.connection

            # Active vs idle connections
            conn_stats = await raw.fetchrow("""
                SELECT
                    count(*) FILTER (WHERE state = 'active') AS active,
                    count(*) FILTER (WHERE state = 'idle') AS idle
                FROM pg_stat_activity
                WHERE backend_type = 'client backend'
            """)

            max_conn = await raw.fetchval("SHOW max_connections")

            # Database size
            db_size = await raw.fetchval(
                "SELECT pg_database_size(current_database()) / (1024*1024.0)"
            )

            # Transaction stats
            db_stats = await raw.fetchrow("""
                SELECT
                    xact_commit,
                    xact_rollback,
                    deadlocks,
                    temp_files,
                    blks_hit,
                    blks_read
                FROM pg_stat_database
                WHERE datname = current_database()
            """)

            cache_hit_ratio = None
            if db_stats and (db_stats["blks_hit"] + db_stats["blks_read"]) > 0:
                cache_hit_ratio = round(
                    db_stats["blks_hit"] / (db_stats["blks_hit"] + db_stats["blks_read"]) * 100,
                    2,
                )

            return DatabaseMetrics(
                active_connections=conn_stats["active"] if conn_stats else 0,
                idle_connections=conn_stats["idle"] if conn_stats else 0,
                max_connections=int(max_conn) if max_conn else 0,
                database_size_mb=round(db_size, 2) if db_size else None,
                transactions_committed=db_stats["xact_commit"] if db_stats else None,
                transactions_rolled_back=db_stats["xact_rollback"] if db_stats else None,
                cache_hit_ratio=cache_hit_ratio,
                deadlocks=db_stats["deadlocks"] if db_stats else None,
                temp_files=db_stats["temp_files"] if db_stats else None,
            )
        finally:
            await conn.close()
    except Exception as exc:
        logger.error("Failed to fetch database metrics: %s", exc)
        raise HTTPException(status_code=500, detail=f"Database metrics error: {exc}")


@router.get("/cache", response_model=CacheMetrics)
async def get_cache_metrics():
    """
    Redis cache metrics: memory usage, hit rate, connected clients.
    """
    try:
        import redis.asyncio as aioredis

        r = aioredis.Redis(host="localhost", port=16379, socket_timeout=2)
        info = await r.info()
        keyspace = await r.info("keyspace")
        await r.aclose()

        # Calculate hit rate
        hits = info.get("keyspace_hits", 0)
        misses = info.get("keyspace_misses", 0)
        hit_rate = None
        if (hits + misses) > 0:
            hit_rate = round(hits / (hits + misses) * 100, 2)

        # Total keys across all databases
        total_keys = 0
        for db_info in keyspace.values():
            if isinstance(db_info, dict):
                total_keys += db_info.get("keys", 0)

        used_mem = info.get("used_memory", 0) / (1024 * 1024)
        max_mem_raw = info.get("maxmemory", 0)
        max_mem = max_mem_raw / (1024 * 1024) if max_mem_raw else None

        return CacheMetrics(
            status="healthy",
            used_memory_mb=round(used_mem, 2),
            max_memory_mb=round(max_mem, 2) if max_mem else None,
            memory_percent=round(used_mem / max_mem * 100, 2) if max_mem else None,
            connected_clients=info.get("connected_clients"),
            hit_rate=hit_rate,
            total_keys=total_keys,
            evicted_keys=info.get("evicted_keys"),
            ops_per_sec=info.get("instantaneous_ops_per_sec"),
        )
    except Exception as exc:
        return CacheMetrics(
            status="unreachable",
            error=str(exc),
        )
