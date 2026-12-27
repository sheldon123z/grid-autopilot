"""Deprecated: Use shared.observability instead.

This module is a backward-compatibility re-export layer.
All telemetry functionality has been consolidated into shared.observability.
"""

import warnings

warnings.warn(
    "shared.telemetry is deprecated. Use shared.observability instead.",
    DeprecationWarning,
    stacklevel=2,
)

# Re-export from observability's local copy for backward compatibility
from shared.observability.distributed_tracing import (  # noqa: F401, E402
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
