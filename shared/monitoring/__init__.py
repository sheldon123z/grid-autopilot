"""Deprecated: Use shared.observability instead.

This module is a backward-compatibility re-export layer.
All monitoring functionality has been consolidated into shared.observability.
"""

import warnings

warnings.warn(
    "shared.monitoring is deprecated. Use shared.observability instead.",
    DeprecationWarning,
    stacklevel=2,
)

# Re-export from observability's local copies for backward compatibility
from shared.observability.cache_metrics import (  # noqa: F401, E402
    CacheMetricsCollector,
    CacheStats,
    cache_deletes_total,
    cache_errors_total,
    cache_evictions_total,
    cache_hit_rate_gauge,
    cache_hits_total,
    cache_keys_count,
    cache_metrics,
    cache_misses_total,
    cache_operation_duration_seconds,
    cache_sets_total,
    cache_size_bytes,
    get_cache_hit_rate,
    get_cache_report,
    memory_cache_max_size,
    memory_cache_utilization,
    track_cache_error,
    track_cache_hit,
    track_cache_miss,
    track_cache_set,
)
from shared.observability.service_metrics import (  # noqa: F401, E402
    MetricsMiddleware,
    auth_account_lockouts_total,
    auth_login_attempts_total,
    auth_token_refreshes_total,
    cache_hit_rate,
    cache_operations_total,
    db_connection_errors_total,
    db_connection_pool_checked_out,
    db_connection_pool_overflow,
    db_connection_pool_size,
    db_query_duration_seconds,
    get_metrics,
    http_request_duration_seconds,
    http_requests_total,
    redis_connection_errors_total,
    setup_system_info,
    system_info,
    track_account_lockout,
    track_cache_operation,
    track_db_query,
    track_login_attempt,
    track_token_refresh,
    update_cache_hit_rate,
    update_connection_pool_metrics,
)

__all__ = [
    # Core metrics
    "http_requests_total",
    "http_request_duration_seconds",
    "db_connection_pool_size",
    "db_connection_pool_checked_out",
    "db_connection_pool_overflow",
    "db_query_duration_seconds",
    "db_connection_errors_total",
    "cache_operations_total",
    "cache_hit_rate",
    "redis_connection_errors_total",
    "auth_login_attempts_total",
    "auth_account_lockouts_total",
    "auth_token_refreshes_total",
    "system_info",
    # Middleware
    "MetricsMiddleware",
    # Core functions
    "track_db_query",
    "track_cache_operation",
    "update_connection_pool_metrics",
    "update_cache_hit_rate",
    "track_login_attempt",
    "track_account_lockout",
    "track_token_refresh",
    "get_metrics",
    "setup_system_info",
    # Cache metrics
    "cache_hits_total",
    "cache_misses_total",
    "cache_sets_total",
    "cache_deletes_total",
    "cache_errors_total",
    "cache_hit_rate_gauge",
    "cache_operation_duration_seconds",
    "cache_size_bytes",
    "cache_keys_count",
    "cache_evictions_total",
    "memory_cache_max_size",
    "memory_cache_utilization",
    # Cache classes
    "CacheStats",
    "CacheMetricsCollector",
    "cache_metrics",
    # Cache convenience functions
    "track_cache_hit",
    "track_cache_miss",
    "track_cache_set",
    "track_cache_error",
    "get_cache_hit_rate",
    "get_cache_report",
]
