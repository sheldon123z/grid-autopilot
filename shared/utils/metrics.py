"""
Prometheus metrics utilities for Grid AutoPilot.

Provides helpers for creating and managing Prometheus metrics including
Counter, Gauge, Histogram, with decorators for timing functions and
service-specific metric registration.
"""

import asyncio
import functools
import os
import time
from contextlib import contextmanager
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Callable, Dict, List, Optional, TypeVar, Union

T = TypeVar("T")


class MetricType(Enum):
    """Types of Prometheus metrics."""

    COUNTER = "counter"
    GAUGE = "gauge"
    HISTOGRAM = "histogram"
    SUMMARY = "summary"


@dataclass
class MetricConfig:
    """Configuration for a metric."""

    name: str
    description: str
    metric_type: MetricType
    labels: List[str] = field(default_factory=list)
    buckets: Optional[List[float]] = None  # For histograms
    quantiles: Optional[List[float]] = None  # For summaries
    namespace: str = "gmcp"
    subsystem: str = ""


# Default histogram buckets for different use cases
class DefaultBuckets:
    """Predefined histogram bucket configurations."""

    # HTTP request duration buckets (in seconds)
    HTTP_LATENCY = [0.005, 0.01, 0.025, 0.05, 0.075, 0.1, 0.25, 0.5, 0.75, 1.0, 2.5, 5.0, 7.5, 10.0]

    # Database query duration buckets (in seconds)
    DB_LATENCY = [0.001, 0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0]

    # Model inference duration buckets (in seconds)
    MODEL_INFERENCE = [0.01, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0, 10.0, 30.0, 60.0]

    # Kafka message processing duration (in seconds)
    KAFKA_PROCESSING = [0.001, 0.005, 0.01, 0.05, 0.1, 0.5, 1.0, 5.0, 10.0]

    # Message size buckets (in bytes)
    MESSAGE_SIZE = [100, 500, 1000, 5000, 10000, 50000, 100000, 500000, 1000000]


class MetricsRegistry:
    """
    Registry for Prometheus metrics.

    Provides centralized metric management with support for
    multiprocess environments (e.g., Gunicorn workers).

    Usage:
        registry = MetricsRegistry(service_name="data-ingestion")

        # Register metrics
        request_counter = registry.counter(
            "requests_total",
            "Total number of requests",
            labels=["method", "endpoint", "status"]
        )

        # Use metrics
        request_counter.labels(method="GET", endpoint="/health", status="200").inc()
    """

    def __init__(
        self,
        service_name: str,
        namespace: str = "gmcp",
        multiprocess_mode: bool = False,
    ):
        self.service_name = service_name
        self.namespace = namespace
        self.subsystem = service_name.replace("-", "_")
        self.multiprocess_mode = multiprocess_mode
        self._metrics: Dict[str, Any] = {}
        self._prometheus_available = False

        self._setup_prometheus()

    def _setup_prometheus(self) -> None:
        """Setup Prometheus client library."""
        try:
            import prometheus_client

            self._prometheus_available = True

            if self.multiprocess_mode:
                # Set up multiprocess mode for Gunicorn workers
                prometheus_dir = os.environ.get(
                    "PROMETHEUS_MULTIPROC_DIR", "/tmp/prometheus"
                )
                if not os.path.exists(prometheus_dir):
                    os.makedirs(prometheus_dir, exist_ok=True)
                os.environ["PROMETHEUS_MULTIPROC_DIR"] = prometheus_dir

        except ImportError:
            self._prometheus_available = False

    def _get_full_name(self, name: str) -> str:
        """Get full metric name with namespace and subsystem."""
        parts = [p for p in [self.namespace, self.subsystem, name] if p]
        return "_".join(parts)

    def counter(
        self,
        name: str,
        description: str,
        labels: Optional[List[str]] = None,
    ) -> Any:
        """
        Create or get a Counter metric.

        Args:
            name: Metric name (without namespace/subsystem prefix)
            description: Human-readable description
            labels: Optional list of label names

        Returns:
            Prometheus Counter or stub if prometheus_client not available
        """
        full_name = self._get_full_name(name)

        if full_name in self._metrics:
            return self._metrics[full_name]

        if not self._prometheus_available:
            metric = StubMetric(full_name, labels or [])
        else:
            from prometheus_client import Counter

            metric = Counter(
                full_name,
                description,
                labelnames=labels or [],
            )

        self._metrics[full_name] = metric
        return metric

    def gauge(
        self,
        name: str,
        description: str,
        labels: Optional[List[str]] = None,
    ) -> Any:
        """
        Create or get a Gauge metric.

        Args:
            name: Metric name (without namespace/subsystem prefix)
            description: Human-readable description
            labels: Optional list of label names

        Returns:
            Prometheus Gauge or stub if prometheus_client not available
        """
        full_name = self._get_full_name(name)

        if full_name in self._metrics:
            return self._metrics[full_name]

        if not self._prometheus_available:
            metric = StubMetric(full_name, labels or [])
        else:
            from prometheus_client import Gauge

            metric = Gauge(
                full_name,
                description,
                labelnames=labels or [],
            )

        self._metrics[full_name] = metric
        return metric

    def histogram(
        self,
        name: str,
        description: str,
        labels: Optional[List[str]] = None,
        buckets: Optional[List[float]] = None,
    ) -> Any:
        """
        Create or get a Histogram metric.

        Args:
            name: Metric name (without namespace/subsystem prefix)
            description: Human-readable description
            labels: Optional list of label names
            buckets: Optional bucket boundaries

        Returns:
            Prometheus Histogram or stub if prometheus_client not available
        """
        full_name = self._get_full_name(name)

        if full_name in self._metrics:
            return self._metrics[full_name]

        if not self._prometheus_available:
            metric = StubHistogram(full_name, labels or [])
        else:
            from prometheus_client import Histogram

            metric = Histogram(
                full_name,
                description,
                labelnames=labels or [],
                buckets=buckets or DefaultBuckets.HTTP_LATENCY,
            )

        self._metrics[full_name] = metric
        return metric

    def summary(
        self,
        name: str,
        description: str,
        labels: Optional[List[str]] = None,
    ) -> Any:
        """
        Create or get a Summary metric.

        Args:
            name: Metric name (without namespace/subsystem prefix)
            description: Human-readable description
            labels: Optional list of label names

        Returns:
            Prometheus Summary or stub if prometheus_client not available
        """
        full_name = self._get_full_name(name)

        if full_name in self._metrics:
            return self._metrics[full_name]

        if not self._prometheus_available:
            metric = StubMetric(full_name, labels or [])
        else:
            from prometheus_client import Summary

            metric = Summary(
                full_name,
                description,
                labelnames=labels or [],
            )

        self._metrics[full_name] = metric
        return metric

    def get_metrics_text(self) -> str:
        """
        Generate Prometheus metrics text format.

        Returns:
            Metrics in Prometheus text exposition format
        """
        if not self._prometheus_available:
            return "# Prometheus client not available\n"

        from prometheus_client import REGISTRY, generate_latest

        if self.multiprocess_mode:
            from prometheus_client import CollectorRegistry
            from prometheus_client.multiprocess import MultiProcessCollector

            registry = CollectorRegistry()
            MultiProcessCollector(registry)
            return generate_latest(registry).decode("utf-8")
        else:
            return generate_latest(REGISTRY).decode("utf-8")


class StubMetric:
    """Stub metric for when prometheus_client is not available."""

    def __init__(self, name: str, labels: List[str]):
        self.name = name
        self._labels = labels

    def labels(self, **kwargs) -> "StubMetric":
        """Return self for chaining."""
        return self

    def inc(self, amount: float = 1) -> None:
        """Increment (no-op)."""
        pass

    def dec(self, amount: float = 1) -> None:
        """Decrement (no-op)."""
        pass

    def set(self, value: float) -> None:
        """Set value (no-op)."""
        pass

    def observe(self, value: float) -> None:
        """Observe value (no-op)."""
        pass


class StubHistogram(StubMetric):
    """Stub histogram for when prometheus_client is not available."""

    @contextmanager
    def time(self):
        """Time context manager (no-op)."""
        yield


# Global registry instance (can be initialized per service)
_default_registry: Optional[MetricsRegistry] = None


def init_metrics(
    service_name: str,
    namespace: str = "gmcp",
    multiprocess_mode: bool = False,
) -> MetricsRegistry:
    """
    Initialize the default metrics registry.

    Args:
        service_name: Name of the service
        namespace: Metric namespace
        multiprocess_mode: Enable multiprocess mode for Gunicorn

    Returns:
        Initialized MetricsRegistry
    """
    global _default_registry
    _default_registry = MetricsRegistry(
        service_name=service_name,
        namespace=namespace,
        multiprocess_mode=multiprocess_mode,
    )
    return _default_registry


def get_registry() -> MetricsRegistry:
    """Get the default metrics registry."""
    global _default_registry
    if _default_registry is None:
        raise RuntimeError("Metrics not initialized. Call init_metrics() first.")
    return _default_registry


def timed(
    histogram: Any = None,
    metric_name: Optional[str] = None,
    labels: Optional[Dict[str, str]] = None,
    buckets: Optional[List[float]] = None,
):
    """
    Decorator to time function execution and record to histogram.

    Can be used with either an existing histogram metric or will create one.

    Args:
        histogram: Optional existing histogram metric
        metric_name: Name for auto-created histogram (required if histogram not provided)
        labels: Static labels to apply
        buckets: Histogram buckets (only used if creating new histogram)

    Usage:
        # With existing histogram
        @timed(histogram=request_duration)
        async def handle_request():
            ...

        # Auto-create histogram
        @timed(metric_name="process_duration_seconds")
        def process_data():
            ...
    """

    def decorator(func: Callable[..., T]) -> Callable[..., T]:
        nonlocal histogram

        # Auto-create histogram if not provided
        if histogram is None:
            if metric_name is None:
                name = f"{func.__name__}_duration_seconds"
            else:
                name = metric_name

            try:
                registry = get_registry()
                histogram = registry.histogram(
                    name,
                    f"Duration of {func.__name__}",
                    labels=list(labels.keys()) if labels else None,
                    buckets=buckets,
                )
            except RuntimeError:
                # Registry not initialized, use stub
                histogram = StubHistogram(name, list(labels.keys()) if labels else [])

        @functools.wraps(func)
        def sync_wrapper(*args, **kwargs) -> T:
            metric = histogram.labels(**labels) if labels else histogram
            start_time = time.perf_counter()
            try:
                return func(*args, **kwargs)
            finally:
                duration = time.perf_counter() - start_time
                metric.observe(duration)

        @functools.wraps(func)
        async def async_wrapper(*args, **kwargs) -> T:
            metric = histogram.labels(**labels) if labels else histogram
            start_time = time.perf_counter()
            try:
                return await func(*args, **kwargs)
            finally:
                duration = time.perf_counter() - start_time
                metric.observe(duration)

        if asyncio.iscoroutinefunction(func):
            return async_wrapper
        return sync_wrapper

    return decorator


def counted(
    counter: Any = None,
    metric_name: Optional[str] = None,
    labels: Optional[Dict[str, str]] = None,
    count_exceptions: bool = True,
):
    """
    Decorator to count function calls.

    Args:
        counter: Optional existing counter metric
        metric_name: Name for auto-created counter
        labels: Static labels to apply
        count_exceptions: Whether to increment counter on exceptions

    Usage:
        @counted(metric_name="requests_total")
        async def handle_request():
            ...
    """

    def decorator(func: Callable[..., T]) -> Callable[..., T]:
        nonlocal counter

        # Auto-create counter if not provided
        if counter is None:
            if metric_name is None:
                name = f"{func.__name__}_total"
            else:
                name = metric_name

            try:
                registry = get_registry()
                counter = registry.counter(
                    name,
                    f"Total calls to {func.__name__}",
                    labels=list(labels.keys()) if labels else None,
                )
            except RuntimeError:
                counter = StubMetric(name, list(labels.keys()) if labels else [])

        @functools.wraps(func)
        def sync_wrapper(*args, **kwargs) -> T:
            metric = counter.labels(**labels) if labels else counter
            try:
                result = func(*args, **kwargs)
                metric.inc()
                return result
            except Exception:
                if count_exceptions:
                    metric.inc()
                raise

        @functools.wraps(func)
        async def async_wrapper(*args, **kwargs) -> T:
            metric = counter.labels(**labels) if labels else counter
            try:
                result = await func(*args, **kwargs)
                metric.inc()
                return result
            except Exception:
                if count_exceptions:
                    metric.inc()
                raise

        if asyncio.iscoroutinefunction(func):
            return async_wrapper
        return sync_wrapper

    return decorator


@contextmanager
def measure_time(histogram: Any, labels: Optional[Dict[str, str]] = None):
    """
    Context manager to measure and record execution time.

    Args:
        histogram: Histogram metric to record to
        labels: Optional labels to apply

    Usage:
        with measure_time(request_duration, labels={"endpoint": "/api/v1"}):
            do_work()
    """
    metric = histogram.labels(**labels) if labels else histogram
    start_time = time.perf_counter()
    try:
        yield
    finally:
        duration = time.perf_counter() - start_time
        metric.observe(duration)


class ServiceMetrics:
    """
    Standard metrics for a GMCP service.

    Provides pre-configured metrics following the GMCP monitoring standards.

    Usage:
        metrics = ServiceMetrics("data-ingestion")

        # Record HTTP request
        metrics.http_request_duration.labels(
            method="GET", endpoint="/health", status="200"
        ).observe(0.015)

        # Record Kafka message processing
        metrics.kafka_messages_processed.labels(topic="scada_raw").inc()
    """

    def __init__(self, service_name: str, namespace: str = "gmcp"):
        self.registry = MetricsRegistry(service_name, namespace)

        # HTTP metrics
        self.http_request_duration = self.registry.histogram(
            "request_duration_seconds",
            "HTTP request duration in seconds",
            labels=["method", "endpoint", "status"],
            buckets=DefaultBuckets.HTTP_LATENCY,
        )

        self.http_request_total = self.registry.counter(
            "request_total",
            "Total HTTP requests",
            labels=["method", "endpoint", "status"],
        )

        self.http_requests_in_progress = self.registry.gauge(
            "requests_in_progress",
            "Number of HTTP requests currently being processed",
            labels=["method", "endpoint"],
        )

        # Kafka metrics
        self.kafka_messages_produced = self.registry.counter(
            "kafka_messages_produced_total",
            "Total Kafka messages produced",
            labels=["topic"],
        )

        self.kafka_messages_consumed = self.registry.counter(
            "kafka_messages_consumed_total",
            "Total Kafka messages consumed",
            labels=["topic", "consumer_group"],
        )

        self.kafka_message_processing_duration = self.registry.histogram(
            "kafka_message_processing_duration_seconds",
            "Kafka message processing duration",
            labels=["topic"],
            buckets=DefaultBuckets.KAFKA_PROCESSING,
        )

        self.kafka_consumer_lag = self.registry.gauge(
            "kafka_consumer_lag",
            "Kafka consumer lag",
            labels=["topic", "partition", "consumer_group"],
        )

        # Database metrics
        self.db_query_duration = self.registry.histogram(
            "db_query_duration_seconds",
            "Database query duration",
            labels=["operation", "table"],
            buckets=DefaultBuckets.DB_LATENCY,
        )

        self.db_connections_active = self.registry.gauge(
            "db_connections_active",
            "Number of active database connections",
            labels=["database"],
        )

        # Model inference metrics
        self.model_inference_duration = self.registry.histogram(
            "model_inference_duration_seconds",
            "Model inference duration",
            labels=["model_name", "model_version"],
            buckets=DefaultBuckets.MODEL_INFERENCE,
        )

        self.model_inference_total = self.registry.counter(
            "model_inference_total",
            "Total model inference requests",
            labels=["model_name", "model_version", "status"],
        )

        self.model_inference_errors = self.registry.counter(
            "model_inference_errors_total",
            "Total model inference errors",
            labels=["model_name", "error_type"],
        )

        # Data quality metrics
        self.data_quality_checks = self.registry.counter(
            "data_quality_checks_total",
            "Total data quality checks performed",
            labels=["check_type", "result"],
        )

        self.data_points_processed = self.registry.counter(
            "data_points_processed_total",
            "Total data points processed",
            labels=["source_type", "quality_level"],
        )

    def get_metrics_text(self) -> str:
        """Get metrics in Prometheus text format."""
        return self.registry.get_metrics_text()


# FastAPI integration helpers
def create_metrics_endpoint(registry: MetricsRegistry):
    """
    Create a FastAPI endpoint for Prometheus metrics.

    Usage:
        from fastapi import FastAPI
        from shared.utils.metrics import init_metrics, create_metrics_endpoint

        app = FastAPI()
        registry = init_metrics("my-service")
        app.get("/metrics")(create_metrics_endpoint(registry))
    """
    from fastapi.responses import PlainTextResponse

    async def metrics_endpoint():
        return PlainTextResponse(
            content=registry.get_metrics_text(),
            media_type="text/plain; version=0.0.4; charset=utf-8",
        )

    return metrics_endpoint


def create_metrics_middleware(service_metrics: ServiceMetrics):
    """
    Create a FastAPI middleware for automatic HTTP metrics.

    Usage:
        from fastapi import FastAPI
        from shared.utils.metrics import ServiceMetrics, create_metrics_middleware

        app = FastAPI()
        metrics = ServiceMetrics("my-service")
        app.middleware("http")(create_metrics_middleware(metrics))
    """

    async def middleware(request, call_next):
        method = request.method
        endpoint = request.url.path

        # Track in-progress requests
        service_metrics.http_requests_in_progress.labels(
            method=method, endpoint=endpoint
        ).inc()

        start_time = time.perf_counter()
        try:
            response = await call_next(request)
            status = str(response.status_code)
            return response
        except Exception as e:
            status = "500"
            raise
        finally:
            duration = time.perf_counter() - start_time

            # Record metrics
            service_metrics.http_request_duration.labels(
                method=method, endpoint=endpoint, status=status
            ).observe(duration)

            service_metrics.http_request_total.labels(
                method=method, endpoint=endpoint, status=status
            ).inc()

            service_metrics.http_requests_in_progress.labels(
                method=method, endpoint=endpoint
            ).dec()

    return middleware
