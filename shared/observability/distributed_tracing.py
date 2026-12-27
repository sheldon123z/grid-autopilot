"""
Distributed Tracing Module using OpenTelemetry.

Provides standardized tracing for all services to track requests
across the distributed system.

Features:
- Automatic FastAPI instrumentation
- Custom span creation
- Context propagation
- Export to Jaeger/Tempo/Zipkin
- Trace sampling configuration

Usage:
    from shared.observability import setup_tracing, trace_function

    # In service startup:
    setup_tracing(
        service_name="isdp-llm-engine",
        jaeger_endpoint="http://jaeger:14268/api/traces",
    )

    # In code:
    @trace_function(span_name="process_request")
    def process_request(data):
        # ... processing ...
        pass

    # Or manually:
    from shared.observability.distributed_tracing import tracer
    with tracer.start_as_current_span("operation_name") as span:
        span.set_attribute("key", "value")
        # ... operation ...
"""

import functools
import logging
from collections.abc import Callable
from typing import Any, Dict, Optional

logger = logging.getLogger(__name__)

# OpenTelemetry imports (with graceful fallback)
try:
    from opentelemetry import trace
    from opentelemetry.exporter.jaeger.thrift import JaegerExporter
    from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
    from opentelemetry.instrumentation.requests import RequestsInstrumentor
    from opentelemetry.sdk.resources import SERVICE_NAME, Resource
    from opentelemetry.sdk.trace import TracerProvider
    from opentelemetry.sdk.trace.export import (BatchSpanProcessor,
                                                ConsoleSpanExporter)
    from opentelemetry.sdk.trace.sampling import (ParentBasedTraceIdRatioBased,
                                                  TraceIdRatioBased)

    OTEL_AVAILABLE = True
except ImportError:
    OTEL_AVAILABLE = False
    logger.warning("OpenTelemetry not available, tracing disabled")


# =============================================================================
# Global Tracer Instance
# =============================================================================

tracer: Any | None = None


# =============================================================================
# Setup Functions
# =============================================================================


def setup_tracing(
    service_name: str,
    jaeger_endpoint: str | None = None,
    otlp_endpoint: str | None = None,
    sampling_rate: float = 1.0,
    console_export: bool = False,
) -> None:
    """
    Initialize OpenTelemetry tracing for a service.

    Supports Jaeger (Thrift), OTLP (gRPC/HTTP), and console exporters.
    Configures W3C TraceContext propagation for cross-service trace correlation.

    Args:
        service_name: Name of the service
        jaeger_endpoint: Jaeger collector endpoint (e.g., "http://jaeger:14268/api/traces")
        otlp_endpoint: OTLP endpoint (e.g., "http://jaeger:4317" for gRPC)
        sampling_rate: Sampling rate (0.0 to 1.0, 1.0 = trace everything)
        console_export: If True, also export traces to console (for debugging)
    """
    global tracer

    if not OTEL_AVAILABLE:
        logger.warning(f"[{service_name}] OpenTelemetry not available, skipping tracing setup")
        return

    try:
        # Create resource with service name
        resource = Resource(
            attributes={
                SERVICE_NAME: service_name,
            }
        )

        # Configure sampling
        sampler = ParentBasedTraceIdRatioBased(root=TraceIdRatioBased(sampling_rate))

        # Create tracer provider
        provider = TracerProvider(
            resource=resource,
            sampler=sampler,
        )

        # Add span processors (exporters)
        if jaeger_endpoint:
            jaeger_exporter = JaegerExporter(
                collector_endpoint=jaeger_endpoint,
            )
            provider.add_span_processor(BatchSpanProcessor(jaeger_exporter))
            logger.info(f"[{service_name}] Jaeger exporter configured: {jaeger_endpoint}")

        # OTLP exporter (modern alternative, supported by Jaeger, Tempo, etc.)
        if otlp_endpoint:
            try:
                from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import \
                    OTLPSpanExporter

                otlp_exporter = OTLPSpanExporter(endpoint=otlp_endpoint)
                provider.add_span_processor(BatchSpanProcessor(otlp_exporter))
                logger.info(f"[{service_name}] OTLP exporter configured: {otlp_endpoint}")
            except ImportError:
                logger.warning(
                    f"[{service_name}] OTLP exporter not available, "
                    "install opentelemetry-exporter-otlp-proto-grpc"
                )

        if console_export:
            console_exporter = ConsoleSpanExporter()
            provider.add_span_processor(BatchSpanProcessor(console_exporter))
            logger.info(f"[{service_name}] Console exporter enabled (debug mode)")

        # Set global tracer provider
        trace.set_tracer_provider(provider)

        # Configure W3C TraceContext propagation for cross-service correlation
        try:
            from opentelemetry.baggage.propagation import W3CBaggagePropagator
            from opentelemetry.propagate import set_global_textmap
            from opentelemetry.propagators.composite import \
                CompositeTextMapPropagator
            from opentelemetry.trace.propagation import \
                TraceContextTextMapPropagator

            propagator = CompositeTextMapPropagator(
                [
                    TraceContextTextMapPropagator(),
                    W3CBaggagePropagator(),
                ]
            )
            set_global_textmap(propagator)
            logger.info(f"[{service_name}] W3C TraceContext propagation configured")
        except ImportError:
            logger.debug(f"[{service_name}] Propagators not available, using defaults")

        # Get tracer for this service
        tracer = trace.get_tracer(service_name)

        # Auto-instrument common libraries
        RequestsInstrumentor().instrument()

        logger.info(f"[{service_name}] Tracing initialized " f"(sampling_rate={sampling_rate:.2f})")

    except Exception as e:
        logger.error(f"[{service_name}] Failed to setup tracing: {e}")


def setup_fastapi_tracing(app, service_name: str) -> None:
    """
    Auto-instrument FastAPI application with OpenTelemetry.

    Args:
        app: FastAPI application instance
        service_name: Name of the service
    """
    if not OTEL_AVAILABLE:
        logger.warning(
            f"[{service_name}] OpenTelemetry not available, skipping FastAPI instrumentation"
        )
        return

    try:
        FastAPIInstrumentor.instrument_app(app)
        logger.info(f"[{service_name}] FastAPI instrumented for tracing")
    except Exception as e:
        logger.error(f"[{service_name}] Failed to instrument FastAPI: {e}")


# =============================================================================
# Decorators for Tracing
# =============================================================================


def trace_function(
    span_name: str | None = None,
    attributes: dict[str, Any] | None = None,
):
    """
    Decorator to automatically trace a function.

    Args:
        span_name: Custom span name (defaults to function name)
        attributes: Additional attributes to add to the span

    Example:
        @trace_function(span_name="process_data")
        def process_data(input_data):
            return transform(input_data)
    """

    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            if not OTEL_AVAILABLE or tracer is None:
                # Tracing not available, just call function
                return func(*args, **kwargs)

            name = span_name or func.__name__

            with tracer.start_as_current_span(name) as span:
                # Add custom attributes
                if attributes:
                    for key, value in attributes.items():
                        span.set_attribute(key, value)

                # Add function info
                span.set_attribute("function.name", func.__name__)
                span.set_attribute("function.module", func.__module__)

                try:
                    result = func(*args, **kwargs)
                    span.set_attribute("status", "success")
                    return result
                except Exception as e:
                    # Record exception in span
                    span.record_exception(e)
                    span.set_attribute("status", "error")
                    span.set_attribute("error.message", str(e))
                    raise

        return wrapper

    return decorator


def trace_async_function(
    span_name: str | None = None,
    attributes: dict[str, Any] | None = None,
):
    """
    Decorator to automatically trace an async function.

    Args:
        span_name: Custom span name (defaults to function name)
        attributes: Additional attributes to add to the span

    Example:
        @trace_async_function(span_name="async_process")
        async def process_data(input_data):
            return await transform(input_data)
    """

    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        async def wrapper(*args, **kwargs):
            if not OTEL_AVAILABLE or tracer is None:
                return await func(*args, **kwargs)

            name = span_name or func.__name__

            with tracer.start_as_current_span(name) as span:
                # Add custom attributes
                if attributes:
                    for key, value in attributes.items():
                        span.set_attribute(key, value)

                span.set_attribute("function.name", func.__name__)
                span.set_attribute("function.module", func.__module__)

                try:
                    result = await func(*args, **kwargs)
                    span.set_attribute("status", "success")
                    return result
                except Exception as e:
                    span.record_exception(e)
                    span.set_attribute("status", "error")
                    span.set_attribute("error.message", str(e))
                    raise

        return wrapper

    return decorator


# =============================================================================
# Manual Span Creation
# =============================================================================


def create_span(
    name: str,
    attributes: dict[str, Any] | None = None,
):
    """
    Create a span manually (for use with context manager).

    Args:
        name: Span name
        attributes: Initial attributes

    Example:
        with create_span("database_query", {"query": sql}) as span:
            result = execute_query(sql)
            span.set_attribute("rows_returned", len(result))
    """
    if not OTEL_AVAILABLE or tracer is None:
        # Return a dummy context manager
        from contextlib import nullcontext

        return nullcontext()

    span = tracer.start_as_current_span(name)

    if attributes:
        for key, value in attributes.items():
            span.__enter__().set_attribute(key, value)

    return span


# =============================================================================
# Utility Functions
# =============================================================================


def add_span_attribute(key: str, value: Any) -> None:
    """
    Add an attribute to the current span.

    Args:
        key: Attribute key
        value: Attribute value
    """
    if not OTEL_AVAILABLE:
        return

    try:
        current_span = trace.get_current_span()
        if current_span:
            current_span.set_attribute(key, value)
    except Exception as e:
        logger.debug(f"Failed to add span attribute: {e}")


def add_span_event(name: str, attributes: dict | None = None) -> None:
    """
    Add an event to the current span.

    Args:
        name: Event name
        attributes: Event attributes
    """
    if not OTEL_AVAILABLE:
        return

    try:
        current_span = trace.get_current_span()
        if current_span:
            current_span.add_event(name, attributes or {})
    except Exception as e:
        logger.debug(f"Failed to add span event: {e}")


def get_trace_id() -> str | None:
    """
    Get the current trace ID.

    Returns:
        Trace ID as hex string, or None if not in a trace
    """
    if not OTEL_AVAILABLE:
        return None

    try:
        current_span = trace.get_current_span()
        if current_span:
            trace_id = current_span.get_span_context().trace_id
            return format(trace_id, "032x")
        return None
    except Exception:
        return None


def get_span_id() -> str | None:
    """
    Get the current span ID.

    Returns:
        Span ID as hex string, or None if not in a span
    """
    if not OTEL_AVAILABLE:
        return None

    try:
        current_span = trace.get_current_span()
        if current_span:
            span_id = current_span.get_span_context().span_id
            return format(span_id, "016x")
        return None
    except Exception:
        return None


# =============================================================================
# Cross-service trace propagation (Task #26)
# =============================================================================


def inject_trace_context(carrier: dict[str, str]) -> dict[str, str]:
    """Inject current trace context into a carrier (e.g., HTTP headers, Kafka headers).

    Use this when making outbound HTTP calls or sending Kafka messages
    to propagate the trace context to downstream services.

    Args:
        carrier: Mutable dict to inject trace context headers into.

    Returns:
        The carrier dict with trace context headers injected.

    Example:
        # For HTTP requests
        headers = {}
        inject_trace_context(headers)
        response = httpx.get(url, headers=headers)

        # For Kafka messages
        kafka_headers = {}
        inject_trace_context(kafka_headers)
        await producer.send(topic, value, headers=kafka_headers)
    """
    if not OTEL_AVAILABLE:
        return carrier

    try:
        from opentelemetry.propagate import inject

        inject(carrier)
    except (ImportError, Exception) as e:
        logger.debug(f"Failed to inject trace context: {e}")

    return carrier


def extract_trace_context(carrier: dict[str, str]) -> Any:
    """Extract trace context from a carrier (e.g., HTTP headers, Kafka headers).

    Use this in incoming request handlers to restore trace context
    from upstream services.

    Args:
        carrier: Dict containing trace context headers.

    Returns:
        OpenTelemetry context object, or None if extraction fails.

    Example:
        # In FastAPI endpoint or middleware
        ctx = extract_trace_context(dict(request.headers))
        with tracer.start_as_current_span("handle_request", context=ctx):
            process_request()

        # From Kafka message headers
        ctx = extract_trace_context(message.headers)
        with tracer.start_as_current_span("process_event", context=ctx):
            handle_event()
    """
    if not OTEL_AVAILABLE:
        return None

    try:
        from opentelemetry.propagate import extract

        return extract(carrier)
    except (ImportError, Exception) as e:
        logger.debug(f"Failed to extract trace context: {e}")
        return None
