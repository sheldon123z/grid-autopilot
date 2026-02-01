"""
Telemetry Module.

Provides distributed tracing and observability for all services.
"""

from .tracing import (add_span_attribute, add_span_event, create_span,
                      get_trace_id, setup_fastapi_tracing, setup_tracing,
                      trace_async_function, trace_function, tracer)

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
]
