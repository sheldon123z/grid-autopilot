"""
Telemetry Module.

Provides distributed tracing and observability for all services.
"""

from .tracing import (
    add_span_attribute,
    add_span_event,
    create_span,
    get_trace_id,
    get_span_id,
    setup_fastapi_tracing,
    setup_tracing,
    trace_async_function,
    trace_function,
    tracer,
    # Cross-service propagation (Task #26)
    inject_trace_context,
    extract_trace_context,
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
