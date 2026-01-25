"""
OpenTelemetry tracing for agent operations.

Provides distributed tracing with custom spans for agent phases, LLM calls,
and tool invocations.
"""

import functools
import logging
from contextlib import contextmanager
from datetime import datetime
from typing import Any, Callable, Optional, TypeVar

from pydantic import BaseModel, Field

logger = logging.getLogger(__name__)

# Type variable for decorated functions
F = TypeVar("F", bound=Callable[..., Any])

# Global tracer instance
_tracer: Optional["Tracer"] = None


class SpanContext(BaseModel):
    """Context for a trace span."""

    trace_id: str
    span_id: str
    parent_span_id: Optional[str] = None


class SpanAttributes(BaseModel):
    """Common attributes for spans."""

    service_name: str = "grid-autopilot"
    agent_id: Optional[str] = None
    session_id: Optional[str] = None
    user_id: Optional[str] = None
    phase: Optional[str] = None
    tool_name: Optional[str] = None
    model_name: Optional[str] = None


class AgentSpan(BaseModel):
    """Represents a trace span for agent operations."""

    name: str
    context: SpanContext
    attributes: dict[str, Any] = Field(default_factory=dict)
    start_time: datetime = Field(default_factory=datetime.utcnow)
    end_time: Optional[datetime] = None
    status: str = "OK"
    events: list[dict[str, Any]] = Field(default_factory=list)
    children: list["AgentSpan"] = Field(default_factory=list)

    def add_event(self, name: str, attributes: Optional[dict[str, Any]] = None) -> None:
        """Add an event to this span."""
        self.events.append(
            {
                "name": name,
                "timestamp": datetime.utcnow().isoformat(),
                "attributes": attributes or {},
            }
        )

    def set_attribute(self, key: str, value: Any) -> None:
        """Set a span attribute."""
        self.attributes[key] = value

    def set_status(self, status: str, description: str = "") -> None:
        """Set span status."""
        self.status = status
        if description:
            self.attributes["status_description"] = description

    def end(self) -> None:
        """End the span."""
        self.end_time = datetime.utcnow()


class Tracer:
    """OpenTelemetry-compatible tracer for agent operations."""

    def __init__(
        self,
        service_name: str = "grid-autopilot",
        exporter: Optional[Any] = None,
    ):
        """Initialize tracer.

        Args:
            service_name: Name of the service for tracing
            exporter: Optional span exporter (e.g., Jaeger, OTLP)
        """
        self.service_name = service_name
        self._exporter = exporter
        self._active_spans: list[AgentSpan] = []
        self._span_counter = 0

        # Try to initialize OpenTelemetry if available
        try:
            from opentelemetry import trace
            from opentelemetry.sdk.trace import TracerProvider
            from opentelemetry.sdk.resources import Resource

            resource = Resource.create({"service.name": service_name})
            provider = TracerProvider(resource=resource)
            trace.set_tracer_provider(provider)
            self._otel_tracer = trace.get_tracer(__name__)
            self._use_otel = True
            logger.info("OpenTelemetry tracing initialized")
        except ImportError:
            self._otel_tracer = None
            self._use_otel = False
            logger.warning("OpenTelemetry not available, using mock tracer")

    def _generate_id(self) -> str:
        """Generate a unique span ID."""
        self._span_counter += 1
        return f"span_{self._span_counter:08d}"

    @contextmanager
    def start_span(
        self,
        name: str,
        attributes: Optional[dict[str, Any]] = None,
    ):
        """Start a new span.

        Args:
            name: Span name
            attributes: Optional span attributes

        Yields:
            The active span
        """
        parent_span = self._active_spans[-1] if self._active_spans else None

        span = AgentSpan(
            name=name,
            context=SpanContext(
                trace_id=parent_span.context.trace_id if parent_span else self._generate_id(),
                span_id=self._generate_id(),
                parent_span_id=parent_span.context.span_id if parent_span else None,
            ),
            attributes=attributes or {},
        )

        self._active_spans.append(span)

        try:
            yield span
        except Exception as e:
            span.set_status("ERROR", str(e))
            raise
        finally:
            span.end()
            self._active_spans.pop()

            if parent_span:
                parent_span.children.append(span)

            # Export span if exporter is configured
            if self._exporter:
                try:
                    self._exporter.export([span])
                except Exception as e:
                    logger.error(f"Failed to export span: {e}")

    def get_current_span(self) -> Optional[AgentSpan]:
        """Get the currently active span."""
        return self._active_spans[-1] if self._active_spans else None


def init_tracing(
    service_name: str = "grid-autopilot",
    exporter: Optional[Any] = None,
) -> Tracer:
    """Initialize the global tracer.

    Args:
        service_name: Name of the service
        exporter: Optional span exporter

    Returns:
        The initialized tracer
    """
    global _tracer
    _tracer = Tracer(service_name=service_name, exporter=exporter)
    return _tracer


def get_tracer() -> Tracer:
    """Get the global tracer, initializing if needed."""
    global _tracer
    if _tracer is None:
        _tracer = Tracer()
    return _tracer


def trace_agent_execution(
    phase: str,
    agent_id: Optional[str] = None,
    session_id: Optional[str] = None,
) -> Callable[[F], F]:
    """Decorator to trace agent execution phases.

    Args:
        phase: Agent phase name (route, plan, execute, observe, format)
        agent_id: Optional agent identifier
        session_id: Optional session identifier

    Returns:
        Decorated function
    """

    def decorator(func: F) -> F:
        @functools.wraps(func)
        async def wrapper(*args: Any, **kwargs: Any) -> Any:
            tracer = get_tracer()
            attributes = {
                "agent.phase": phase,
                "agent.id": agent_id,
                "session.id": session_id,
            }

            with tracer.start_span(f"agent.{phase}", attributes=attributes) as span:
                try:
                    result = await func(*args, **kwargs)
                    span.set_attribute("agent.success", True)
                    return result
                except Exception as e:
                    span.set_attribute("agent.success", False)
                    span.set_attribute("agent.error", str(e))
                    raise

        return wrapper  # type: ignore

    return decorator


def trace_llm_call(
    model_name: Optional[str] = None,
    include_prompt: bool = True,
    include_response: bool = True,
    mask_pii: bool = True,
) -> Callable[[F], F]:
    """Decorator to trace LLM calls.

    Args:
        model_name: Optional model identifier
        include_prompt: Include prompt in span attributes
        include_response: Include response in span attributes
        mask_pii: Mask personally identifiable information

    Returns:
        Decorated function
    """

    def decorator(func: F) -> F:
        @functools.wraps(func)
        async def wrapper(*args: Any, **kwargs: Any) -> Any:
            tracer = get_tracer()
            attributes = {
                "llm.model": model_name or kwargs.get("model", "unknown"),
            }

            with tracer.start_span("llm.call", attributes=attributes) as span:
                # Log prompt if enabled
                if include_prompt and "prompt" in kwargs:
                    prompt = kwargs["prompt"]
                    if mask_pii:
                        prompt = _mask_pii(prompt)
                    span.set_attribute("llm.prompt", prompt[:1000])  # Truncate long prompts

                try:
                    result = await func(*args, **kwargs)

                    # Log response if enabled
                    if include_response and isinstance(result, str):
                        response = result
                        if mask_pii:
                            response = _mask_pii(response)
                        span.set_attribute("llm.response", response[:1000])

                    # Log token counts if available
                    if hasattr(result, "usage"):
                        span.set_attribute("llm.input_tokens", result.usage.input_tokens)
                        span.set_attribute("llm.output_tokens", result.usage.output_tokens)

                    return result
                except Exception as e:
                    span.set_attribute("llm.error", str(e))
                    raise

        return wrapper  # type: ignore

    return decorator


def trace_tool_call(
    tool_name: Optional[str] = None,
    include_params: bool = True,
    include_result: bool = True,
) -> Callable[[F], F]:
    """Decorator to trace tool invocations.

    Args:
        tool_name: Optional tool name override
        include_params: Include parameters in span
        include_result: Include result in span

    Returns:
        Decorated function
    """

    def decorator(func: F) -> F:
        @functools.wraps(func)
        async def wrapper(*args: Any, **kwargs: Any) -> Any:
            tracer = get_tracer()
            name = tool_name or func.__name__
            attributes = {
                "tool.name": name,
            }

            with tracer.start_span(f"tool.{name}", attributes=attributes) as span:
                # Log parameters if enabled
                if include_params:
                    span.set_attribute("tool.params", str(kwargs)[:500])

                try:
                    result = await func(*args, **kwargs)

                    # Log result if enabled
                    if include_result:
                        span.set_attribute("tool.result", str(result)[:500])

                    span.set_attribute("tool.success", True)
                    return result
                except Exception as e:
                    span.set_attribute("tool.success", False)
                    span.set_attribute("tool.error", str(e))
                    raise

        return wrapper  # type: ignore

    return decorator


def _mask_pii(text: str) -> str:
    """Mask personally identifiable information in text."""
    import re

    # Mask email addresses
    text = re.sub(r"[\w\.-]+@[\w\.-]+\.\w+", "[EMAIL]", text)

    # Mask phone numbers (basic pattern)
    text = re.sub(r"\b\d{3}[-.]?\d{3}[-.]?\d{4}\b", "[PHONE]", text)

    # Mask IP addresses
    text = re.sub(r"\b\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}\b", "[IP]", text)

    return text
