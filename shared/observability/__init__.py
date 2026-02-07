"""
Observability module for Grid AutoPilot.

Unified entry point for all observability concerns:
- Agent tracing (shared.observability.tracing)
- Prometheus metrics (shared.observability.metrics)
- Audit logging (shared.observability.audit)
- Service-level monitoring re-exports (shared.monitoring)
- Distributed tracing re-exports (shared.telemetry)

Usage:
    # Agent-level observability (native)
    from shared.observability import init_tracing, trace_agent_execution, AuditLogger

    # Service-level monitoring (re-exported from shared.monitoring)
    from shared.observability import MetricsMiddleware, track_db_query

    # Distributed tracing (re-exported from shared.telemetry)
    from shared.observability import setup_tracing, inject_trace_context

    # Original import paths continue to work for backward compatibility:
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
# Re-export: shared.monitoring (service-level monitoring)
# Lazy imports to avoid hard dependency if monitoring module changes.
# =============================================================================
try:
    from shared.monitoring import (
        MetricsMiddleware,
        track_db_query,
        track_cache_operation,
        update_connection_pool_metrics,
        update_cache_hit_rate,
        track_login_attempt,
        track_account_lockout,
        track_token_refresh,
        get_metrics,
        setup_system_info,
        # Cache metrics
        CacheMetricsCollector,
        cache_metrics,
        track_cache_hit,
        track_cache_miss,
        track_cache_set,
        track_cache_error,
        get_cache_hit_rate,
        get_cache_report,
    )
    _MONITORING_AVAILABLE = True
except ImportError:
    _MONITORING_AVAILABLE = False

# =============================================================================
# Re-export: shared.telemetry (distributed tracing)
# =============================================================================
try:
    from shared.telemetry import (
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
    _TELEMETRY_AVAILABLE = True
except ImportError:
    _TELEMETRY_AVAILABLE = False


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
    # --- Re-export: shared.monitoring ---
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
    "CacheMetricsCollector",
    "cache_metrics",
    "track_cache_hit",
    "track_cache_miss",
    "track_cache_set",
    "track_cache_error",
    "get_cache_hit_rate",
    "get_cache_report",
    # --- Re-export: shared.telemetry ---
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
