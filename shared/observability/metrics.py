"""
Prometheus metrics for agent operations.

Defines and exposes metrics for monitoring agent health and performance.
"""

import logging
from typing import Any

logger = logging.getLogger(__name__)

# Global metrics registry
_metrics_initialized = False

# Metric instances (will be prometheus_client types if available)
agent_request_counter: Any = None
agent_latency_histogram: Any = None
llm_token_counter: Any = None
tool_call_counter: Any = None
agent_error_counter: Any = None
benchmark_score_gauge: Any = None


class MockCounter:
    """Mock counter for when prometheus_client is not available."""

    def __init__(self, name: str, description: str, labelnames: list[str] | None = None):
        self.name = name
        self.description = description
        self._labelnames = labelnames or []
        self._values: dict[tuple, float] = {}

    def labels(self, **kwargs: str) -> "MockCounter":
        """Return labeled counter."""
        return self

    def inc(self, value: float = 1) -> None:
        """Increment counter."""
        pass


class MockHistogram:
    """Mock histogram for when prometheus_client is not available."""

    def __init__(
        self,
        name: str,
        description: str,
        labelnames: list[str] | None = None,
        buckets: list[float] | None = None,
    ):
        self.name = name
        self.description = description
        self._labelnames = labelnames or []
        self.buckets = buckets

    def labels(self, **kwargs: str) -> "MockHistogram":
        """Return labeled histogram."""
        return self

    def observe(self, value: float) -> None:
        """Observe a value."""
        pass

    def time(self):
        """Context manager for timing."""
        from contextlib import contextmanager

        @contextmanager
        def timer():
            yield

        return timer()


class MockGauge:
    """Mock gauge for when prometheus_client is not available."""

    def __init__(self, name: str, description: str, labelnames: list[str] | None = None):
        self.name = name
        self.description = description
        self._labelnames = labelnames or []

    def labels(self, **kwargs: str) -> "MockGauge":
        """Return labeled gauge."""
        return self

    def set(self, value: float) -> None:
        """Set gauge value."""
        pass


def init_metrics(port: int = 8000) -> None:
    """Initialize Prometheus metrics.

    Args:
        port: Port to expose metrics on (if starting HTTP server)
    """
    global _metrics_initialized
    global agent_request_counter, agent_latency_histogram
    global llm_token_counter, tool_call_counter
    global agent_error_counter, benchmark_score_gauge

    if _metrics_initialized:
        return

    try:
        from prometheus_client import (  # noqa: F401
            Counter,
            Gauge,
            Histogram,
            start_http_server,
        )

        # Agent request metrics
        agent_request_counter = Counter(
            "agent_requests_total",
            "Total number of agent requests",
            ["agent_type", "task_type", "status"],
        )

        agent_latency_histogram = Histogram(
            "agent_request_duration_seconds",
            "Agent request latency in seconds",
            ["agent_type", "phase"],
            buckets=[0.1, 0.25, 0.5, 1.0, 2.5, 5.0, 10.0, 30.0, 60.0],
        )

        # LLM metrics
        llm_token_counter = Counter(
            "llm_tokens_total",
            "Total number of LLM tokens used",
            ["model", "direction"],  # direction: input/output
        )

        # Tool call metrics
        tool_call_counter = Counter(
            "tool_calls_total",
            "Total number of tool invocations",
            ["tool_name", "status"],
        )

        # Error metrics
        agent_error_counter = Counter(
            "agent_errors_total",
            "Total number of agent errors",
            ["agent_type", "error_type"],
        )

        # Quality metrics
        benchmark_score_gauge = Gauge(
            "benchmark_score",
            "Latest benchmark score",
            ["category"],
        )

        _metrics_initialized = True
        logger.info("Prometheus metrics initialized")

    except ImportError:
        logger.warning("prometheus_client not available, using mock metrics")

        # Use mock implementations
        agent_request_counter = MockCounter(
            "agent_requests_total",
            "Total number of agent requests",
            ["agent_type", "task_type", "status"],
        )

        agent_latency_histogram = MockHistogram(
            "agent_request_duration_seconds",
            "Agent request latency in seconds",
            ["agent_type", "phase"],
        )

        llm_token_counter = MockCounter(
            "llm_tokens_total",
            "Total number of LLM tokens used",
            ["model", "direction"],
        )

        tool_call_counter = MockCounter(
            "tool_calls_total",
            "Total number of tool invocations",
            ["tool_name", "status"],
        )

        agent_error_counter = MockCounter(
            "agent_errors_total",
            "Total number of agent errors",
            ["agent_type", "error_type"],
        )

        benchmark_score_gauge = MockGauge(
            "benchmark_score",
            "Latest benchmark score",
            ["category"],
        )

        _metrics_initialized = True


def record_agent_request(
    agent_type: str,
    task_type: str,
    status: str,
    duration_seconds: float,
    phase: str = "total",
) -> None:
    """Record an agent request.

    Args:
        agent_type: Type of agent (chat, fault, scheduling)
        task_type: Type of task (query, action, diagnosis)
        status: Request status (success, error)
        duration_seconds: Request duration in seconds
        phase: Execution phase (total, route, plan, execute)
    """
    if not _metrics_initialized:
        init_metrics()

    agent_request_counter.labels(
        agent_type=agent_type,
        task_type=task_type,
        status=status,
    ).inc()

    agent_latency_histogram.labels(
        agent_type=agent_type,
        phase=phase,
    ).observe(duration_seconds)


def record_llm_tokens(
    model: str,
    input_tokens: int,
    output_tokens: int,
) -> None:
    """Record LLM token usage.

    Args:
        model: Model identifier
        input_tokens: Number of input tokens
        output_tokens: Number of output tokens
    """
    if not _metrics_initialized:
        init_metrics()

    llm_token_counter.labels(model=model, direction="input").inc(input_tokens)
    llm_token_counter.labels(model=model, direction="output").inc(output_tokens)


def record_tool_call(
    tool_name: str,
    status: str,
) -> None:
    """Record a tool invocation.

    Args:
        tool_name: Name of the tool
        status: Call status (success, error)
    """
    if not _metrics_initialized:
        init_metrics()

    tool_call_counter.labels(tool_name=tool_name, status=status).inc()


def record_agent_error(
    agent_type: str,
    error_type: str,
) -> None:
    """Record an agent error.

    Args:
        agent_type: Type of agent
        error_type: Type of error
    """
    if not _metrics_initialized:
        init_metrics()

    agent_error_counter.labels(agent_type=agent_type, error_type=error_type).inc()


def update_benchmark_score(category: str, score: float) -> None:
    """Update benchmark score gauge.

    Args:
        category: Benchmark category
        score: Score value (0-1)
    """
    if not _metrics_initialized:
        init_metrics()

    benchmark_score_gauge.labels(category=category).set(score)
