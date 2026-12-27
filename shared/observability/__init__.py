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
# =============================================================================
# Native: Audit logging
# =============================================================================
from .audit import AuditEvent, AuditLogger

# =============================================================================
# Migrated from shared.monitoring: Cache metrics
# =============================================================================
from .cache_metrics import (  # Classes; Prometheus metric objects; Global collector; Convenience functions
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

# =============================================================================
# Migrated from shared.telemetry: Distributed tracing
# =============================================================================
from .distributed_tracing import (
    add_span_attribute,
    add_span_event,
    create_span,
    extract_trace_context,
    get_span_id,
    get_trace_id,
    inject_trace_context,
    setup_fastapi_tracing,
    setup_tracing,
    trace_async_function,
    trace_function,
)

# =============================================================================
# Native: Agent & service-level metrics
# =============================================================================
from .metrics import (  # Service-level metrics (Task #22); Helper functions
    active_connections_gauge,
    active_db_connections_gauge,
    active_ws_connections_gauge,
    agent_latency_histogram,
    agent_request_counter,
    http_error_counter,
    http_request_duration_histogram,
    init_metrics,
    llm_request_counter,
    llm_request_duration_histogram,
    llm_token_counter,
    record_http_request,
    record_llm_request,
    tool_call_counter,
    track_active_connections,
    track_db_connections,
    track_request_duration,
    track_ws_connections,
)

# =============================================================================
# Migrated from shared.monitoring: Service-level Prometheus metrics
# =============================================================================
from .service_metrics import (  # Middleware; Prometheus metric objects; Decorators and functions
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
from .tracing import (
    AgentSpan,
    get_tracer,
    init_tracing,
    trace_agent_execution,
    trace_llm_call,
    trace_tool_call,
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
