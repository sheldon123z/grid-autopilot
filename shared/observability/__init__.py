"""
Observability module for Grid AutoPilot.

Unified entry point for all observability concerns:
- Agent tracing (shared.observability.tracing)
- Distributed tracing (shared.observability.distributed_tracing, migrated from shared.telemetry)
- Prometheus metrics (shared.observability.metrics)
- Service-level metrics (shared.observability.service_metrics, migrated from shared.monitoring)
- Cache metrics (shared.observability.cache_metrics, migrated from shared.monitoring)
- Audit logging (shared.observability.audit)

Usage:
    # Agent-level observability
    from shared.observability import init_tracing, trace_agent_execution, AuditLogger

    # Service-level monitoring (previously from shared.monitoring)
    from shared.observability import MetricsMiddleware, track_db_query

    # Distributed tracing (previously from shared.telemetry)
    from shared.observability import setup_tracing, inject_trace_context

    # Legacy import paths continue to work via re-export compatibility layers:
    from shared.monitoring import MetricsMiddleware
    from shared.telemetry import setup_tracing
"""

# =============================================================================
# Native: Agent-level tracing
# =============================================================================
from .tracing import (
    init_tracing,
    get_tracer,
    trace_agent_execution,
    trace_llm_call,
    trace_tool_call,
    AgentSpan,
)

# =============================================================================
# Native: Agent & service-level metrics
# =============================================================================
from .metrics import (
    init_metrics,
    agent_request_counter,
    agent_latency_histogram,
    llm_token_counter,
    tool_call_counter,
    # Service-level metrics (Task #22)
    http_request_duration_histogram,
    http_error_counter,
    active_connections_gauge,
    active_ws_connections_gauge,
    active_db_connections_gauge,
    llm_request_duration_histogram,
    llm_request_counter,
    # Helper functions
    record_http_request,
    track_active_connections,
    track_ws_connections,
    track_db_connections,
    record_llm_request,
    track_request_duration,
)

# =============================================================================
# Native: Audit logging
# =============================================================================
from .audit import AuditLogger, AuditEvent

# =============================================================================
# Migrated from shared.monitoring: Service-level Prometheus metrics
# =============================================================================
from .service_metrics import (
    # Prometheus metric objects
    http_requests_total,
    http_request_duration_seconds,
    db_connection_pool_size,
    db_connection_pool_checked_out,
    db_connection_pool_overflow,
    db_query_duration_seconds,
    db_connection_errors_total,
    cache_operations_total,
    cache_hit_rate,
    redis_connection_errors_total,
    auth_login_attempts_total,
    auth_account_lockouts_total,
    auth_token_refreshes_total,
    system_info,
    # Middleware
    MetricsMiddleware,
    # Decorators and functions
    track_db_query,
    track_cache_operation,
    update_connection_pool_metrics,
    update_cache_hit_rate,
    track_login_attempt,
    track_account_lockout,
    track_token_refresh,
    get_metrics,
    setup_system_info,
)

# =============================================================================
# Migrated from shared.monitoring: Cache metrics
# =============================================================================
from .cache_metrics import (
    # Prometheus metric objects
    cache_hits_total,
    cache_misses_total,
    cache_sets_total,
    cache_deletes_total,
    cache_errors_total,
    cache_hit_rate_gauge,
    cache_operation_duration_seconds,
    cache_size_bytes,
    cache_keys_count,
    cache_evictions_total,
    memory_cache_max_size,
    memory_cache_utilization,
    # Classes
    CacheStats,
    CacheMetricsCollector,
    # Global collector
    cache_metrics,
    # Convenience functions
    track_cache_hit,
    track_cache_miss,
    track_cache_set,
    track_cache_error,
    get_cache_hit_rate,
    get_cache_report,
)

# =============================================================================
# Migrated from shared.telemetry: Distributed tracing
# =============================================================================
from .distributed_tracing import (
    setup_tracing,
    setup_fastapi_tracing,
    trace_function,
    trace_async_function,
    create_span,
    add_span_attribute,
    add_span_event,
    get_trace_id,
    get_span_id,
    inject_trace_context,
    extract_trace_context,
)


__all__ = [
    # --- Native: Agent tracing ---
    "init_tracing",
    "get_tracer",
    "trace_agent_execution",
    "trace_llm_call",
    "trace_tool_call",
    "AgentSpan",
    # --- Native: Metrics ---
    "init_metrics",
    "agent_request_counter",
    "agent_latency_histogram",
    "llm_token_counter",
    "tool_call_counter",
    "http_request_duration_histogram",
    "http_error_counter",
    "active_connections_gauge",
    "active_ws_connections_gauge",
    "active_db_connections_gauge",
    "llm_request_duration_histogram",
    "llm_request_counter",
    "record_http_request",
    "track_active_connections",
    "track_ws_connections",
    "track_db_connections",
    "record_llm_request",
    "track_request_duration",
    # --- Native: Audit ---
    "AuditLogger",
    "AuditEvent",
    # --- Migrated from shared.monitoring: Service metrics ---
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
    "MetricsMiddleware",
    "track_db_query",
    "track_cache_operation",
    "update_connection_pool_metrics",
    "update_cache_hit_rate",
    "track_login_attempt",
    "track_account_lockout",
    "track_token_refresh",
    "get_metrics",
    "setup_system_info",
    # --- Migrated from shared.monitoring: Cache metrics ---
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
    "CacheStats",
    "CacheMetricsCollector",
    "cache_metrics",
    "track_cache_hit",
    "track_cache_miss",
    "track_cache_set",
    "track_cache_error",
    "get_cache_hit_rate",
    "get_cache_report",
    # --- Migrated from shared.telemetry: Distributed tracing ---
    "setup_tracing",
    "setup_fastapi_tracing",
    "trace_function",
    "trace_async_function",
    "create_span",
    "add_span_attribute",
    "add_span_event",
    "get_trace_id",
    "get_span_id",
    "inject_trace_context",
    "extract_trace_context",
]
