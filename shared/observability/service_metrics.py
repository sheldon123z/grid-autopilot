"""
Prometheus Metrics for User Management System

Provides instrumentation for:
- API request metrics
- Database query metrics
- Cache performance metrics
- Authentication metrics
- Multi-tenant query performance
"""

from functools import wraps
import time
from typing import Callable, Optional

from prometheus_client import (
    Counter,
    Histogram,
    Gauge,
    Info,
    generate_latest,
    REGISTRY,
)
from fastapi import Request
from starlette.middleware.base import BaseHTTPMiddleware


# API Metrics
http_requests_total = Counter(
    "http_requests_total",
    "Total HTTP requests",
    ["method", "endpoint", "status", "organization_id"],
)

http_request_duration_seconds = Histogram(
    "http_request_duration_seconds",
    "HTTP request duration in seconds",
    ["method", "endpoint", "organization_id"],
    buckets=(0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0, 10.0),
)

# Database Metrics
db_connection_pool_size = Gauge("db_connection_pool_size", "Database connection pool size")

db_connection_pool_checked_out = Gauge(
    "db_connection_pool_checked_out", "Number of connections checked out from pool"
)

db_connection_pool_overflow = Gauge("db_connection_pool_overflow", "Number of overflow connections")

db_query_duration_seconds = Histogram(
    "db_query_duration_seconds",
    "Database query duration in seconds",
    ["query_type", "organization_id"],
    buckets=(0.001, 0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5),
)

db_connection_errors_total = Counter(
    "db_connection_errors_total", "Total database connection errors", ["error_type"]
)

# Cache Metrics
cache_operations_total = Counter(
    "cache_operations_total",
    "Total cache operations",
    ["operation", "result"],  # result: hit, miss, error
)

cache_hit_rate = Gauge("cache_hit_rate", "Cache hit rate percentage")

redis_connection_errors_total = Counter(
    "redis_connection_errors_total", "Total Redis connection errors", ["error_type"]
)

# Authentication Metrics
auth_login_attempts_total = Counter(
    "auth_login_attempts_total",
    "Total login attempts",
    ["status", "organization_id"],  # status: success, failed
)

auth_account_lockouts_total = Counter(
    "auth_account_lockouts_total", "Total account lockouts", ["organization_id"]
)

auth_token_refreshes_total = Counter(
    "auth_token_refreshes_total", "Total token refreshes", ["status"]  # status: success, failed
)

# System Info
system_info = Info("user_management_system", "User management system information")


class MetricsMiddleware(BaseHTTPMiddleware):
    """
    Middleware to collect HTTP request metrics.

    Tracks:
    - Request count by endpoint and status
    - Request duration by endpoint
    - Organization-specific metrics
    """

    async def dispatch(self, request: Request, call_next):
        """Process request and collect metrics."""
        # Skip metrics endpoint itself
        if request.url.path == "/metrics":
            return await call_next(request)

        # Extract organization_id from request
        org_id = "unknown"
        if hasattr(request.state, "current_user"):
            org_id = str(getattr(request.state.current_user, "organization_id", "unknown"))

        # Track request
        start_time = time.time()

        try:
            response = await call_next(request)
            status = response.status_code
        except Exception:
            status = 500
            raise
        finally:
            # Record metrics
            duration = time.time() - start_time

            http_requests_total.labels(
                method=request.method,
                endpoint=request.url.path,
                status=status,
                organization_id=org_id,
            ).inc()

            http_request_duration_seconds.labels(
                method=request.method, endpoint=request.url.path, organization_id=org_id
            ).observe(duration)

        return response


def track_db_query(query_type: str, organization_id: Optional[int] = None):
    """
    Decorator to track database query performance.

    Usage:
        @track_db_query("user_list", organization_id=1)
        def get_users_by_org(org_id):
            return session.query(User).filter_by(organization_id=org_id).all()
    """

    def decorator(func: Callable):
        @wraps(func)
        def wrapper(*args, **kwargs):
            org_id = organization_id or kwargs.get("organization_id", "unknown")

            start_time = time.time()
            try:
                result = func(*args, **kwargs)
                return result
            except Exception as e:
                db_connection_errors_total.labels(error_type=type(e).__name__).inc()
                raise
            finally:
                duration = time.time() - start_time
                db_query_duration_seconds.labels(
                    query_type=query_type, organization_id=str(org_id)
                ).observe(duration)

        return wrapper

    return decorator


def track_cache_operation(operation: str):
    """
    Decorator to track cache operations.

    Usage:
        @track_cache_operation("get")
        def get_from_cache(key):
            return redis.get(key)
    """

    def decorator(func: Callable):
        @wraps(func)
        def wrapper(*args, **kwargs):
            try:
                result = func(*args, **kwargs)

                # Determine result type
                if result is not None:
                    cache_operations_total.labels(operation=operation, result="hit").inc()
                else:
                    cache_operations_total.labels(operation=operation, result="miss").inc()

                return result
            except Exception as e:
                cache_operations_total.labels(operation=operation, result="error").inc()
                redis_connection_errors_total.labels(error_type=type(e).__name__).inc()
                raise

        return wrapper

    return decorator


def update_connection_pool_metrics(pool_status: dict):
    """
    Update connection pool metrics.

    Args:
        pool_status: Dictionary with pool statistics
    """
    db_connection_pool_size.set(pool_status.get("pool_size", 0))
    db_connection_pool_checked_out.set(pool_status.get("checked_out", 0))
    db_connection_pool_overflow.set(pool_status.get("overflow", 0))


def update_cache_hit_rate(hits: int, misses: int):
    """
    Update cache hit rate metric.

    Args:
        hits: Number of cache hits
        misses: Number of cache misses
    """
    total = hits + misses
    if total > 0:
        hit_rate = (hits / total) * 100
        cache_hit_rate.set(hit_rate)


def track_login_attempt(success: bool, organization_id: int):
    """
    Track login attempt.

    Args:
        success: Whether login was successful
        organization_id: Organization ID
    """
    status = "success" if success else "failed"
    auth_login_attempts_total.labels(status=status, organization_id=str(organization_id)).inc()


def track_account_lockout(organization_id: int):
    """
    Track account lockout.

    Args:
        organization_id: Organization ID
    """
    auth_account_lockouts_total.labels(organization_id=str(organization_id)).inc()


def track_token_refresh(success: bool):
    """
    Track token refresh attempt.

    Args:
        success: Whether refresh was successful
    """
    status = "success" if success else "failed"
    auth_token_refreshes_total.labels(status=status).inc()


def get_metrics() -> bytes:
    """
    Get Prometheus metrics in text format.

    Returns:
        Metrics in Prometheus text format
    """
    return generate_latest(REGISTRY)


def setup_system_info(version: str, environment: str):
    """
    Set up system information metric.

    Args:
        version: Application version
        environment: Deployment environment
    """
    system_info.info(
        {"version": version, "environment": environment, "component": "user-management"}
    )


# ---------------------------------------------------------------------------
# Enhanced Database Connection Pool Metrics
# ---------------------------------------------------------------------------

db_connection_wait_seconds = Histogram(
    "db_connection_wait_seconds",
    "Time spent waiting to acquire a database connection from the pool",
    buckets=(0.001, 0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0),
)

db_query_duration_by_table_seconds = Histogram(
    "db_query_duration_by_table_seconds",
    "Database query duration in seconds by table name",
    ["table_name"],
    buckets=(0.001, 0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5),
)

db_transaction_duration_seconds = Histogram(
    "db_transaction_duration_seconds",
    "Database transaction duration in seconds",
    buckets=(0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0, 10.0),
)

# ---------------------------------------------------------------------------
# Redis Metrics
# ---------------------------------------------------------------------------

redis_connection_pool_size = Gauge(
    "redis_connection_pool_size",
    "Current size of the Redis connection pool",
)

redis_operations_total = Counter(
    "redis_operations_total",
    "Total Redis operations by type",
    ["operation"],
)

# ---------------------------------------------------------------------------
# Neo4j Metrics
# ---------------------------------------------------------------------------

neo4j_connection_pool_size = Gauge(
    "neo4j_connection_pool_size",
    "Current size of the Neo4j connection pool",
)


# ---------------------------------------------------------------------------
# Helper functions for new metrics
# ---------------------------------------------------------------------------


def track_redis_operation(operation: str):
    """Increment the Redis operations counter for the given operation type.

    Args:
        operation: Operation name (e.g. "get", "set", "del", "hget").
    """
    redis_operations_total.labels(operation=operation).inc()


def update_redis_pool_metrics(pool_size: int):
    """Update the Redis connection pool size gauge.

    Args:
        pool_size: Current number of connections in the Redis pool.
    """
    redis_connection_pool_size.set(pool_size)


def update_neo4j_pool_metrics(pool_size: int):
    """Update the Neo4j connection pool size gauge.

    Args:
        pool_size: Current number of connections in the Neo4j pool.
    """
    neo4j_connection_pool_size.set(pool_size)
