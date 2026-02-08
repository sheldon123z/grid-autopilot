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
# =============================================================================
# Native: Audit logging
# =============================================================================
from .audit import AuditEvent, AuditLogger
# =============================================================================
# Native: Agent & service-level metrics
# =============================================================================
from .metrics import (  # Service-level metrics (Task #22); Helper functions
    active_connections_gauge, active_db_connections_gauge,
    active_ws_connections_gauge, agent_latency_histogram,
    agent_request_counter, http_error_counter, http_request_duration_histogram,
    init_metrics, llm_request_counter, llm_request_duration_histogram,
    llm_token_counter, record_http_request, record_llm_request,
    tool_call_counter, track_active_connections, track_db_connections,
    track_request_duration, track_ws_connections)
from .tracing import (AgentSpan, get_tracer, init_tracing,
                      trace_agent_execution, trace_llm_call, trace_tool_call)

# =============================================================================
# Re-export: shared.monitoring (service-level monitoring)
# Lazy imports to avoid hard dependency if monitoring module changes.
# =============================================================================
try:
    from shared.monitoring import (CacheMetricsCollector,  # Cache metrics
                                   MetricsMiddleware, cache_metrics,
                                   get_cache_hit_rate, get_cache_report,
                                   get_metrics, setup_system_info,
                                   track_account_lockout, track_cache_error,
                                   track_cache_hit, track_cache_miss,
                                   track_cache_operation, track_cache_set,
                                   track_db_query, track_login_attempt,
                                   track_token_refresh, update_cache_hit_rate,
                                   update_connection_pool_metrics)

    _MONITORING_AVAILABLE = True
except ImportError:
    _MONITORING_AVAILABLE = False

# =============================================================================
# Re-export: shared.telemetry (distributed tracing)
# =============================================================================
try:
    from shared.telemetry import (add_span_attribute, add_span_event,
                                  create_span, extract_trace_context,
                                  get_span_id, get_trace_id,
                                  inject_trace_context, setup_fastapi_tracing,
                                  setup_tracing, trace_async_function,
                                  trace_function)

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
