"""
Prometheus metrics for agent operations.

Defines and exposes metrics for monitoring agent health and performance.

Metrics provided:
- Agent request counters and latency histograms
- HTTP request duration histogram (service-level)
- Error rate counters (service-level and agent-level)
- Active connection gauges (HTTP, WebSocket, database)
- LLM token usage counters (with model and direction labels)
- Tool call counters
- Benchmark score gauges
"""

import logging
import time
from contextlib import contextmanager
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

# New metrics for Task #22
http_request_duration_histogram: Any = None
http_error_counter: Any = None
active_connections_gauge: Any = None
active_ws_connections_gauge: Any = None
active_db_connections_gauge: Any = None
llm_request_duration_histogram: Any = None
llm_request_counter: Any = None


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

    def inc(self, value: float = 1) -> None:
        """Increment gauge."""
        pass

    def dec(self, value: float = 1) -> None:
        """Decrement gauge."""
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
    global http_request_duration_histogram, http_error_counter
    global active_connections_gauge, active_ws_connections_gauge
    global active_db_connections_gauge
    global llm_request_duration_histogram, llm_request_counter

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

        # --- New metrics (Task #22) ---

        # Service-level HTTP request duration histogram
        # Note: named "service_http_request_duration_seconds" to avoid collision
        # with shared/monitoring/metrics.py "http_request_duration_seconds"
        http_request_duration_histogram = Histogram(
            "service_http_request_duration_seconds",
            "HTTP request duration in seconds (cross-service)",
            ["method", "endpoint", "service", "status_code"],
            buckets=[0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0, 10.0],
        )

        # Service-level HTTP error counter
        http_error_counter = Counter(
            "service_http_errors_total",
            "Total HTTP errors by service and status code",
            ["service", "method", "endpoint", "status_code", "error_type"],
        )

        # Active connections gauges
        active_connections_gauge = Gauge(
            "active_http_connections",
            "Number of active HTTP connections",
            ["service"],
        )

        active_ws_connections_gauge = Gauge(
            "active_websocket_connections",
            "Number of active WebSocket connections",
            ["service"],
        )

        active_db_connections_gauge = Gauge(
            "active_db_connections",
            "Number of active database connections",
            ["service", "pool_name"],
        )

        # LLM request-level metrics (complementing token counter)
        llm_request_duration_histogram = Histogram(
            "llm_request_duration_seconds",
            "LLM request duration in seconds",
            ["model", "request_type"],
            buckets=[0.5, 1.0, 2.5, 5.0, 10.0, 30.0, 60.0, 120.0],
        )

        llm_request_counter = Counter(
            "llm_requests_total",
            "Total LLM requests",
            ["model", "request_type", "status"],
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

        # Mock new metrics
        http_request_duration_histogram = MockHistogram(
            "service_http_request_duration_seconds",
            "HTTP request duration in seconds (cross-service)",
            ["method", "endpoint", "service", "status_code"],
        )

        http_error_counter = MockCounter(
            "service_http_errors_total",
            "Total HTTP errors by service and status code",
            ["service", "method", "endpoint", "status_code", "error_type"],
        )

        active_connections_gauge = MockGauge(
            "active_http_connections",
            "Number of active HTTP connections",
            ["service"],
        )

        active_ws_connections_gauge = MockGauge(
            "active_websocket_connections",
            "Number of active WebSocket connections",
            ["service"],
        )

        active_db_connections_gauge = MockGauge(
            "active_db_connections",
            "Number of active database connections",
            ["service", "pool_name"],
        )

        llm_request_duration_histogram = MockHistogram(
            "llm_request_duration_seconds",
            "LLM request duration in seconds",
            ["model", "request_type"],
        )

        llm_request_counter = MockCounter(
            "llm_requests_total",
            "Total LLM requests",
            ["model", "request_type", "status"],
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


# =============================================================================
# New helper functions (Task #22)
# =============================================================================


def record_http_request(
    method: str,
    endpoint: str,
    service: str,
    status_code: int,
    duration_seconds: float,
) -> None:
    """Record an HTTP request with duration and status.

    Args:
        method: HTTP method (GET, POST, etc.)
        endpoint: Request path
        service: Service name
        status_code: HTTP response status code
        duration_seconds: Request duration in seconds
    """
    if not _metrics_initialized:
        init_metrics()

    http_request_duration_histogram.labels(
        method=method,
        endpoint=endpoint,
        service=service,
        status_code=str(status_code),
    ).observe(duration_seconds)

    if status_code >= 400:
        error_type = "client_error" if status_code < 500 else "server_error"
        http_error_counter.labels(
            service=service,
            method=method,
            endpoint=endpoint,
            status_code=str(status_code),
            error_type=error_type,
        ).inc()


def track_active_connections(service: str, delta: int = 1) -> None:
    """Track active HTTP connection count.

    Args:
        service: Service name
        delta: +1 for new connection, -1 for closed connection
    """
    if not _metrics_initialized:
        init_metrics()

    if delta > 0:
        active_connections_gauge.labels(service=service).inc(delta)
    else:
        active_connections_gauge.labels(service=service).dec(abs(delta))


def track_ws_connections(service: str, delta: int = 1) -> None:
    """Track active WebSocket connection count.

    Args:
        service: Service name
        delta: +1 for new connection, -1 for closed connection
    """
    if not _metrics_initialized:
        init_metrics()

    if delta > 0:
        active_ws_connections_gauge.labels(service=service).inc(delta)
    else:
        active_ws_connections_gauge.labels(service=service).dec(abs(delta))


def track_db_connections(service: str, pool_name: str, count: int) -> None:
    """Set the active database connection count.

    Args:
        service: Service name
        pool_name: Connection pool name
        count: Current active connection count
    """
    if not _metrics_initialized:
        init_metrics()

    active_db_connections_gauge.labels(service=service, pool_name=pool_name).set(count)


def record_llm_request(
    model: str,
    request_type: str,
    status: str,
    duration_seconds: float,
    input_tokens: int = 0,
    output_tokens: int = 0,
) -> None:
    """Record an LLM request with duration and token usage.

    Args:
        model: Model identifier
        request_type: Type of request (chat, completion, embedding)
        status: Request status (success, error, timeout)
        duration_seconds: Request duration in seconds
        input_tokens: Number of input tokens
        output_tokens: Number of output tokens
    """
    if not _metrics_initialized:
        init_metrics()

    llm_request_counter.labels(
        model=model,
        request_type=request_type,
        status=status,
    ).inc()

    llm_request_duration_histogram.labels(
        model=model,
        request_type=request_type,
    ).observe(duration_seconds)

    if input_tokens > 0 or output_tokens > 0:
        record_llm_tokens(model, input_tokens, output_tokens)


@contextmanager
def track_request_duration(
    method: str,
    endpoint: str,
    service: str,
):
    """Context manager to track HTTP request duration.

    Usage:
        with track_request_duration("GET", "/api/v1/health", "chat") as tracker:
            response = await process_request()
            tracker["status_code"] = response.status_code

    Args:
        method: HTTP method
        endpoint: Request path
        service: Service name
    """
    tracker = {"status_code": 200}
    start = time.monotonic()
    try:
        yield tracker
    except Exception:
        tracker["status_code"] = 500
        raise
    finally:
        duration = time.monotonic() - start
        record_http_request(
            method=method,
            endpoint=endpoint,
            service=service,
            status_code=tracker["status_code"],
            duration_seconds=duration,
        )
