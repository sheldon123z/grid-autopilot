"""
Observability module for Grid AutoPilot.

Provides distributed tracing, metrics, and audit logging for agent operations.
"""

from .tracing import (
    init_tracing,
    get_tracer,
    trace_agent_execution,
    trace_llm_call,
    trace_tool_call,
    AgentSpan,
)
from .metrics import (
    init_metrics,
    agent_request_counter,
    agent_latency_histogram,
    llm_token_counter,
    tool_call_counter,
)
from .audit import AuditLogger, AuditEvent

__all__ = [
    # Tracing
    "init_tracing",
    "get_tracer",
    "trace_agent_execution",
    "trace_llm_call",
    "trace_tool_call",
    "AgentSpan",
    # Metrics
    "init_metrics",
    "agent_request_counter",
    "agent_latency_histogram",
    "llm_token_counter",
    "tool_call_counter",
    # Audit
    "AuditLogger",
    "AuditEvent",
]
