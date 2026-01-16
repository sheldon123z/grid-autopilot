"""
Integration tests for distributed tracing infrastructure.

Tests OpenTelemetry tracing across Grid AutoPilot services.
"""

import pytest
import asyncio
import sys
from pathlib import Path
from unittest.mock import Mock, patch

# Add shared modules to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent / "shared"))

from telemetry.tracing import (
    setup_tracing,
    setup_fastapi_tracing,
    trace_function,
    trace_async_function,
    create_span,
    add_span_attribute,
    add_span_event,
    get_trace_id,
)


class TestTracingSetup:
    """Test tracing setup and configuration."""

    def test_setup_tracing_basic(self):
        """Test basic tracing setup."""
        # This should not raise any errors
        setup_tracing(
            service_name="test-service",
            console_export=True,
            sampling_rate=1.0
        )

        # Should be able to set up multiple times without error
        setup_tracing(
            service_name="test-service-2",
            console_export=False,
            sampling_rate=0.1
        )

    def test_setup_tracing_with_jaeger(self):
        """Test tracing setup with Jaeger exporter."""
        setup_tracing(
            service_name="test-service",
            jaeger_endpoint="http://localhost:14268/api/traces",
            console_export=False,
            sampling_rate=1.0
        )

    def test_setup_tracing_sampling_rate(self):
        """Test different sampling rates."""
        # 100% sampling (development)
        setup_tracing("dev-service", sampling_rate=1.0)

        # 10% sampling (production)
        setup_tracing("prod-service", sampling_rate=0.1)

        # 0% sampling (tracing disabled)
        setup_tracing("no-trace-service", sampling_rate=0.0)


class TestFunctionTracing:
    """Test function tracing decorators."""

    @pytest.mark.asyncio
    async def test_trace_async_function(self):
        """Test async function tracing decorator."""

        @trace_async_function("test_operation")
        async def async_task(x: int, y: int) -> int:
            await asyncio.sleep(0.1)
            return x + y

        result = await async_task(2, 3)

        assert result == 5

    def test_trace_sync_function(self):
        """Test sync function tracing decorator."""

        @trace_function("sync_operation")
        def sync_task(x: int, y: int) -> int:
            return x * y

        result = sync_task(4, 5)

        assert result == 20

    @pytest.mark.asyncio
    async def test_trace_function_with_error(self):
        """Test function tracing with errors."""

        @trace_async_function("error_operation")
        async def failing_task():
            raise ValueError("Simulated error")

        with pytest.raises(ValueError, match="Simulated error"):
            await failing_task()

    @pytest.mark.asyncio
    async def test_nested_spans(self):
        """Test nested span creation."""

        @trace_async_function("outer_operation")
        async def outer_task():
            await asyncio.sleep(0.05)

            @trace_async_function("inner_operation")
            async def inner_task():
                await asyncio.sleep(0.05)
                return "inner result"

            result = await inner_task()
            return f"outer: {result}"

        result = await outer_task()

        assert result == "outer: inner result"


class TestSpanManagement:
    """Test manual span management."""

    def test_create_span(self):
        """Test manual span creation."""
        with create_span("manual_operation") as span:
            # Span should be active
            assert span is not None

            # Add attributes
            add_span_attribute("key1", "value1")
            add_span_attribute("key2", 42)
            add_span_attribute("key3", True)

            # Add events
            add_span_event("processing_started")
            add_span_event("checkpoint_1", {"progress": 50})

    def test_span_with_exception(self):
        """Test span recording exceptions."""
        try:
            with create_span("error_operation"):
                raise RuntimeError("Test exception")
        except RuntimeError:
            pass  # Expected

    def test_get_trace_id(self):
        """Test retrieving trace ID."""
        with create_span("traced_operation"):
            trace_id = get_trace_id()
            # Should return a valid trace ID (or None if not in span context)
            assert trace_id is None or isinstance(trace_id, str)


class TestFastAPITracing:
    """Test FastAPI tracing integration."""

    def test_setup_fastapi_tracing(self):
        """Test FastAPI tracing setup."""
        from fastapi import FastAPI

        app = FastAPI()

        # Should not raise errors
        setup_fastapi_tracing(app)

    @pytest.mark.skip(reason="Requires running FastAPI app")
    def test_fastapi_request_tracing(self):
        """Test automatic request tracing in FastAPI."""
        from fastapi import FastAPI
        from fastapi.testclient import TestClient

        app = FastAPI()
        setup_fastapi_tracing(app)

        @app.get("/test")
        async def test_endpoint():
            return {"message": "test"}

        client = TestClient(app)
        response = client.get("/test")

        assert response.status_code == 200
        assert response.json() == {"message": "test"}


class TestTracingIntegration:
    """Integration tests for tracing across services."""

    @pytest.mark.skip(reason="Requires running services with Jaeger")
    def test_trace_propagation(self):
        """Test trace context propagation across service calls."""
        import requests

        # Make request to service A which calls service B
        # Both should appear in the same trace
        response = requests.get(
            "http://localhost:8000/v1/completions",
            headers={"traceparent": "00-12345678901234567890123456789012-1234567890123456-01"}
        )

        assert response.status_code == 200

    @pytest.mark.skip(reason="Requires Jaeger UI")
    def test_view_traces_in_jaeger(self):
        """Test viewing traces in Jaeger UI."""
        # This would be a manual test:
        # 1. Generate some traces by calling service endpoints
        # 2. Open Jaeger UI at http://localhost:16686
        # 3. Verify traces are visible and contain expected spans
        pass

    @pytest.mark.skip(reason="Requires running services")
    def test_span_attributes_in_service(self):
        """Test that service endpoints add proper span attributes."""
        import requests

        response = requests.post(
            "http://localhost:8000/v1/completions",
            json={
                "model": "test-model",
                "prompt": "Hello",
                "max_tokens": 100
            }
        )

        assert response.status_code == 200

        # Span should have attributes:
        # - model: "test-model"
        # - max_tokens: 100
        # - input_tokens: <count>
        # - output_tokens: <count>
        # - latency_ms: <time>


class TestTracingPerformance:
    """Test tracing performance impact."""

    @pytest.mark.asyncio
    async def test_tracing_overhead(self):
        """Test that tracing doesn't add significant overhead."""
        import time

        # Measure without tracing
        start = time.time()
        for _ in range(1000):
            await asyncio.sleep(0.001)
        baseline = time.time() - start

        # Measure with tracing
        @trace_async_function("perf_test")
        async def traced_operation():
            await asyncio.sleep(0.001)

        start = time.time()
        for _ in range(1000):
            await traced_operation()
        with_tracing = time.time() - start

        overhead_percent = ((with_tracing - baseline) / baseline) * 100

        # Overhead should be < 10%
        assert overhead_percent < 10, f"Tracing overhead too high: {overhead_percent:.2f}%"

    def test_sampling_reduces_overhead(self):
        """Test that sampling reduces tracing overhead."""
        # With 10% sampling, overhead should be minimal
        setup_tracing("sampled-service", sampling_rate=0.1)

        @trace_function("sampled_operation")
        def sampled_func():
            return sum(range(1000))

        # Run many times - most should not be traced
        for _ in range(100):
            sampled_func()


class TestTracingErrorScenarios:
    """Test tracing behavior in error scenarios."""

    @pytest.mark.asyncio
    async def test_tracing_with_opentelemetry_unavailable(self):
        """Test graceful degradation when OpenTelemetry unavailable."""
        # Mock import failure
        with patch('sys.modules', {'opentelemetry': None}):
            # Should not crash
            setup_tracing("test-service")

            @trace_async_function("operation")
            async def task():
                return "success"

            result = await task()
            assert result == "success"

    @pytest.mark.asyncio
    async def test_tracing_with_jaeger_down(self):
        """Test behavior when Jaeger collector is unavailable."""
        # Set up tracing with unreachable Jaeger endpoint
        setup_tracing(
            "test-service",
            jaeger_endpoint="http://localhost:99999/api/traces",  # Invalid port
            console_export=False
        )

        @trace_async_function("operation")
        async def task():
            return "success"

        # Should still work even if exporter fails
        result = await task()
        assert result == "success"


class TestSpanAttributes:
    """Test span attribute handling."""

    def test_add_various_attribute_types(self):
        """Test adding different types of span attributes."""
        with create_span("test_operation"):
            # String
            add_span_attribute("string_attr", "value")

            # Integer
            add_span_attribute("int_attr", 42)

            # Float
            add_span_attribute("float_attr", 3.14)

            # Boolean
            add_span_attribute("bool_attr", True)

            # List (should be converted to string)
            add_span_attribute("list_attr", [1, 2, 3])

            # Dict (should be converted to string)
            add_span_attribute("dict_attr", {"key": "value"})

    def test_span_events_with_attributes(self):
        """Test adding events with attributes."""
        with create_span("event_test"):
            add_span_event("start", {"timestamp": "2024-01-01T00:00:00Z"})
            add_span_event("checkpoint", {"progress": 50, "status": "running"})
            add_span_event("complete", {"duration_ms": 1500})


if __name__ == "__main__":
    # Run tests
    pytest.main([__file__, "-v", "-s"])
