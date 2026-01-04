"""Tests for shared utilities."""

import asyncio
import logging
from datetime import datetime
from unittest.mock import MagicMock, patch

import pytest

from shared.utils.logging import (
    JsonFormatter,
    RequestContext,
    get_logger,
    log_execution,
    get_request_id,
    set_request_id,
)
from shared.utils.metrics import (
    MetricsRegistry,
    ServiceMetrics,
    StubMetric,
    StubHistogram,
    DefaultBuckets,
    counted,
    timed,
    init_metrics,
    get_registry,
)
from shared.utils.config import (
    ConfigLoader,
    ConfigError,
    ConfigValidationError,
    deep_merge,
)


class TestJsonFormatter:
    """Test JSON log formatter."""

    def test_format_log_record(self):
        """Test formatting a log record."""
        formatter = JsonFormatter(service_name="test-service")
        record = logging.LogRecord(
            name="test",
            level=logging.INFO,
            pathname="test.py",
            lineno=10,
            msg="Test message",
            args=(),
            exc_info=None,
        )
        output = formatter.format(record)
        assert "Test message" in output
        assert "INFO" in output

    def test_format_with_exception(self):
        """Test formatting with exception info."""
        formatter = JsonFormatter(service_name="test-service")
        try:
            raise ValueError("Test error")
        except ValueError:
            import sys
            record = logging.LogRecord(
                name="test",
                level=logging.ERROR,
                pathname="test.py",
                lineno=10,
                msg="Error occurred",
                args=(),
                exc_info=sys.exc_info(),
            )
            output = formatter.format(record)
            assert "Error occurred" in output


class TestRequestContext:
    """Test request context manager."""

    def test_context_manager(self):
        """Test context as context manager."""
        ctx = RequestContext(request_id="req-123", user_id="user-001")
        with ctx:
            # Check request_id is set
            assert get_request_id() == "req-123"

    def test_nested_context(self):
        """Test nested contexts."""
        outer = RequestContext(request_id="outer")
        inner = RequestContext(request_id="inner")

        with outer:
            assert get_request_id() == "outer"
            with inner:
                assert get_request_id() == "inner"
            # Should restore outer context
            assert get_request_id() == "outer"


class TestLogExecution:
    """Test log_execution decorator."""

    def test_sync_function_logging(self):
        """Test logging of sync function execution."""
        @log_execution(level=logging.INFO)
        def test_func(x, y):
            return x + y

        result = test_func(1, 2)
        assert result == 3

    @pytest.mark.asyncio
    async def test_async_function_logging(self):
        """Test logging of async function execution."""
        @log_execution(level=logging.INFO)
        async def test_func(x, y):
            await asyncio.sleep(0.01)
            return x + y

        result = await test_func(1, 2)
        assert result == 3


class TestStubMetric:
    """Test StubMetric for when prometheus not available."""

    def test_stub_metric_creation(self):
        """Test creating a stub metric."""
        metric = StubMetric("test_metric", ["label1", "label2"])
        assert metric.name == "test_metric"

    def test_stub_metric_labels(self):
        """Test stub metric labels chaining."""
        metric = StubMetric("test_metric", ["label1"])
        labeled = metric.labels(label1="value1")
        assert labeled is metric  # Should return self

    def test_stub_metric_inc(self):
        """Test stub metric inc (no-op)."""
        metric = StubMetric("test_metric", [])
        metric.inc()  # Should not raise
        metric.inc(5)  # Should not raise

    def test_stub_metric_set(self):
        """Test stub metric set (no-op)."""
        metric = StubMetric("test_metric", [])
        metric.set(42.0)  # Should not raise


class TestStubHistogram:
    """Test StubHistogram."""

    def test_stub_histogram_time_context(self):
        """Test stub histogram time context manager."""
        hist = StubHistogram("test_hist", [])
        with hist.time():
            pass  # Should not raise

    def test_stub_histogram_observe(self):
        """Test stub histogram observe (no-op)."""
        hist = StubHistogram("test_hist", [])
        hist.observe(0.5)  # Should not raise


class TestMetricsRegistry:
    """Test MetricsRegistry."""

    def test_registry_initialization(self):
        """Test registry initialization."""
        registry = MetricsRegistry(service_name="test-service")
        assert registry.service_name == "test-service"
        assert registry.namespace == "gmcp"

    def test_registry_create_counter(self):
        """Test creating a counter via registry."""
        registry = MetricsRegistry(service_name="test-service")
        counter = registry.counter("requests_total", "Total requests")
        assert counter is not None

    def test_registry_create_gauge(self):
        """Test creating a gauge via registry."""
        registry = MetricsRegistry(service_name="test-service")
        gauge = registry.gauge("active_connections", "Active connections")
        assert gauge is not None

    def test_registry_create_histogram(self):
        """Test creating a histogram via registry."""
        registry = MetricsRegistry(service_name="test-service")
        hist = registry.histogram(
            "request_duration_seconds",
            "Request duration",
            buckets=DefaultBuckets.HTTP_LATENCY,
        )
        assert hist is not None

    def test_registry_deduplication(self):
        """Test that same metric name returns same instance."""
        registry = MetricsRegistry(service_name="test-service")
        counter1 = registry.counter("test_counter", "Test")
        counter2 = registry.counter("test_counter", "Test")
        assert counter1 is counter2

    def test_registry_full_name(self):
        """Test full metric name generation."""
        registry = MetricsRegistry(service_name="data-ingestion", namespace="gmcp")
        name = registry._get_full_name("requests_total")
        assert name == "gmcp_data_ingestion_requests_total"


class TestServiceMetrics:
    """Test ServiceMetrics."""

    # Use a single instance to avoid duplicate registration errors
    _metrics_instance = None

    @pytest.fixture(scope="class", autouse=True)
    def setup_metrics(self):
        """Create metrics instance once per class."""
        if TestServiceMetrics._metrics_instance is None:
            import uuid
            unique_name = f"test-service-{uuid.uuid4().hex[:8]}"
            TestServiceMetrics._metrics_instance = ServiceMetrics(unique_name)

    def test_initialization(self):
        """Test service metrics initialization."""
        metrics = TestServiceMetrics._metrics_instance
        assert metrics.registry is not None

    def test_http_metrics_exist(self):
        """Test HTTP metrics are created."""
        metrics = TestServiceMetrics._metrics_instance
        assert metrics.http_request_duration is not None
        assert metrics.http_request_total is not None
        assert metrics.http_requests_in_progress is not None

    def test_kafka_metrics_exist(self):
        """Test Kafka metrics are created."""
        metrics = TestServiceMetrics._metrics_instance
        assert metrics.kafka_messages_produced is not None
        assert metrics.kafka_messages_consumed is not None
        assert metrics.kafka_consumer_lag is not None

    def test_db_metrics_exist(self):
        """Test DB metrics are created."""
        metrics = TestServiceMetrics._metrics_instance
        assert metrics.db_query_duration is not None
        assert metrics.db_connections_active is not None

    def test_model_metrics_exist(self):
        """Test model inference metrics are created."""
        metrics = TestServiceMetrics._metrics_instance
        assert metrics.model_inference_duration is not None
        assert metrics.model_inference_total is not None


class TestDefaultBuckets:
    """Test default bucket configurations."""

    def test_http_latency_buckets(self):
        """Test HTTP latency buckets."""
        assert len(DefaultBuckets.HTTP_LATENCY) > 0
        assert DefaultBuckets.HTTP_LATENCY[0] > 0
        # Should be sorted ascending
        assert DefaultBuckets.HTTP_LATENCY == sorted(DefaultBuckets.HTTP_LATENCY)

    def test_db_latency_buckets(self):
        """Test DB latency buckets."""
        assert len(DefaultBuckets.DB_LATENCY) > 0
        assert DefaultBuckets.DB_LATENCY == sorted(DefaultBuckets.DB_LATENCY)

    def test_model_inference_buckets(self):
        """Test model inference buckets."""
        assert len(DefaultBuckets.MODEL_INFERENCE) > 0


class TestTimedDecorator:
    """Test timed decorator."""

    def test_sync_timing_with_stub(self):
        """Test timing sync function with stub histogram."""
        histogram = StubHistogram("test_time", [])

        @timed(histogram=histogram)
        def slow_func():
            import time
            time.sleep(0.01)
            return "done"

        result = slow_func()
        assert result == "done"

    @pytest.mark.asyncio
    async def test_async_timing_with_stub(self):
        """Test timing async function with stub histogram."""
        histogram = StubHistogram("test_time", [])

        @timed(histogram=histogram)
        async def slow_func():
            await asyncio.sleep(0.01)
            return "async done"

        result = await slow_func()
        assert result == "async done"


class TestCountedDecorator:
    """Test counted decorator."""

    def test_sync_counting_with_stub(self):
        """Test counting sync function calls with stub."""
        counter = StubMetric("test_count", [])

        @counted(counter=counter)
        def my_func():
            return "done"

        result = my_func()
        assert result == "done"

    @pytest.mark.asyncio
    async def test_async_counting_with_stub(self):
        """Test counting async function calls."""
        counter = StubMetric("test_count", [])

        @counted(counter=counter)
        async def my_func():
            return "async done"

        result = await my_func()
        assert result == "async done"


class TestDeepMerge:
    """Test deep_merge function."""

    def test_deep_merge_simple(self):
        """Test deep merging simple dicts."""
        base = {"a": 1, "b": 2}
        override = {"b": 3, "c": 4}

        merged = deep_merge(base, override)
        assert merged["a"] == 1
        assert merged["b"] == 3
        assert merged["c"] == 4

    def test_deep_merge_nested(self):
        """Test deep merging nested dicts."""
        base = {"a": {"b": 1, "c": 2}}
        override = {"a": {"c": 3, "d": 4}}

        merged = deep_merge(base, override)
        assert merged["a"]["b"] == 1
        assert merged["a"]["c"] == 3
        assert merged["a"]["d"] == 4

    def test_deep_merge_empty(self):
        """Test deep merging with empty dict."""
        base = {"a": 1}
        override = {}

        merged = deep_merge(base, override)
        assert merged["a"] == 1


class TestConfigLoader:
    """Test ConfigLoader."""

    def test_loader_initialization(self):
        """Test loader initialization."""
        from pydantic import BaseModel

        class TestConfig(BaseModel):
            name: str = "default"
            port: int = 8080

        loader = ConfigLoader(model=TestConfig)
        assert loader.model == TestConfig

    def test_coerce_value_boolean(self):
        """Test value coercion for booleans."""
        from pydantic import BaseModel

        class TestConfig(BaseModel):
            enabled: bool = False

        loader = ConfigLoader(model=TestConfig)
        assert loader._coerce_value("true") is True
        assert loader._coerce_value("false") is False
        assert loader._coerce_value("yes") is True
        assert loader._coerce_value("no") is False

    def test_coerce_value_numbers(self):
        """Test value coercion for numbers."""
        from pydantic import BaseModel

        class TestConfig(BaseModel):
            count: int = 0

        loader = ConfigLoader(model=TestConfig)
        assert loader._coerce_value("42") == 42
        assert loader._coerce_value("3.14") == 3.14

    def test_coerce_value_null(self):
        """Test value coercion for null."""
        from pydantic import BaseModel

        class TestConfig(BaseModel):
            value: str = ""

        loader = ConfigLoader(model=TestConfig)
        assert loader._coerce_value("null") is None
        assert loader._coerce_value("none") is None
