"""
Telemetry Module.

Provides distributed tracing and observability for all services.
"""

from .tracing import (  # Cross-service propagation (Task #26)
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
    tracer,
)

__all__ = [
    "tracer",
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
