"""
ISDP LLM Engine Service - Main Entry Point.

This service provides LLM inference capabilities for the Intelligent Scheduling
Decision Platform, including:
- Text completion (POST /v1/completions)
- Chat completion (POST /v1/chat/completions)
- Prompt template management
- Response parsing and structured data extraction

Performance targets:
- P50 latency: <500ms
- P99 latency: <2000ms
- Throughput: >10 tokens/second per request
"""

import asyncio
import logging
import os
import signal
import sys
from contextlib import asynccontextmanager
from datetime import datetime
from pathlib import Path
from typing import Any, AsyncGenerator, Optional

import uvicorn
from fastapi import Depends, FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

# ==============================================================================
# Path Configuration (Backward Compatibility Shim)
# ==============================================================================
# In production (Docker), PYTHONPATH is set via environment variable.
# This shim provides backward compatibility for local development without Docker.
# Once all services are migrated, consider removing this shim.
if not os.environ.get("PYTHONPATH"):
    _service_dir = Path(__file__).parent.resolve()
    _shared_dir = _service_dir.parents[2] / "shared"
    if str(_shared_dir) not in sys.path:
        sys.path.append(str(_shared_dir))
    if str(_service_dir) not in sys.path:
        sys.path.insert(0, str(_service_dir))
# ==============================================================================

from config import ServiceConfig, get_config
from inference_service import (
    InferenceService,
    InferenceError,
    ModelNotReadyError,
)
from prompt_manager import PromptManager, TemplateNotFoundError
from response_parser import ResponseParser

# Shared infrastructure modules
from errors import (
    GridAutopilotError,
    ServiceUnavailableError,
    setup_fastapi_error_handlers,
)
from health import (
    HealthChecker,
)
from telemetry import (
    setup_tracing,
    setup_fastapi_tracing,
    trace_async_function,
    add_span_attribute,
)
from auth import (
    get_current_user_with_org,
    TokenData,
)
from auth.integration_template import setup_service_auth


logger = logging.getLogger(__name__)


# Request/Response Models
class CompletionRequest(BaseModel):
    """Text completion request."""

    model: str = Field(default="default", description="Model to use")
    prompt: str = Field(..., min_length=1, description="Input prompt")
    max_tokens: Optional[int] = Field(
        default=None, ge=1, le=32768, description="Maximum tokens to generate"
    )
    temperature: Optional[float] = Field(
        default=None, ge=0.0, le=2.0, description="Sampling temperature"
    )
    top_p: Optional[float] = Field(default=None, ge=0.0, le=1.0, description="Top-p sampling")
    stop: Optional[list[str]] = Field(default=None, description="Stop sequences")
    stream: bool = Field(default=False, description="Stream the response")


class ChatMessage(BaseModel):
    """Chat message."""

    role: str = Field(..., description="Message role (system, user, assistant)")
    content: str = Field(..., description="Message content")
    name: Optional[str] = Field(default=None, description="Optional name")


class ChatCompletionRequest(BaseModel):
    """Chat completion request."""

    model: str = Field(default="default", description="Model to use")
    messages: list[ChatMessage] = Field(..., min_length=1, description="Chat messages")
    max_tokens: Optional[int] = Field(
        default=None, ge=1, le=32768, description="Maximum tokens to generate"
    )
    temperature: Optional[float] = Field(
        default=None, ge=0.0, le=2.0, description="Sampling temperature"
    )
    top_p: Optional[float] = Field(default=None, ge=0.0, le=1.0, description="Top-p sampling")
    stop: Optional[list[str]] = Field(default=None, description="Stop sequences")
    stream: bool = Field(default=False, description="Stream the response")


class TemplateRenderRequest(BaseModel):
    """Template render request."""

    template_name: str = Field(..., description="Name of the template")
    variables: dict[str, Any] = Field(default_factory=dict, description="Template variables")
    include_system: bool = Field(default=True, description="Include system prompt for chat format")
    output_format: str = Field(default="text", description="Output format: text or chat")


class HealthResponse(BaseModel):
    """Health check response."""

    status: str = Field(..., description="Service health status")
    timestamp: str = Field(..., description="Current timestamp")
    version: str = Field(default="1.0.0", description="Service version")
    uptime_seconds: float = Field(default=0.0, description="Service uptime")
    model_ready: bool = Field(default=False, description="Model ready status")
    backend: str = Field(default="unknown", description="Active backend type")


class MetricsResponse(BaseModel):
    """Metrics response."""

    total_requests: int = 0
    total_completions: int = 0
    total_chat_completions: int = 0
    total_errors: int = 0
    avg_latency_ms: float = 0.0


class TemplateInfo(BaseModel):
    """Template information."""

    name: str
    category: str
    description: str
    version: str
    is_custom: bool


class TemplateListResponse(BaseModel):
    """Template list response."""

    templates: list[TemplateInfo]
    total: int


# Global state
_start_time: datetime | None = None
_config: ServiceConfig | None = None
_inference_service: InferenceService | None = None
_prompt_manager: PromptManager | None = None
_parser: ResponseParser | None = None
_health_checker: HealthChecker | None = None
_shutdown_event: asyncio.Event | None = None
_metrics: dict[str, Any] = {
    "total_requests": 0,
    "total_completions": 0,
    "total_chat_completions": 0,
    "total_errors": 0,
    "total_latency_ms": 0.0,
}


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """Application lifespan manager."""
    global _start_time, _config, _inference_service, _prompt_manager, _parser, _health_checker, _shutdown_event

    _start_time = datetime.now()
    _config = get_config()
    _shutdown_event = asyncio.Event()

    # Initialize authentication
    setup_service_auth(
        app,
        jwt_secret_key=(
            _config.jwt_secret_key
            if hasattr(_config, "jwt_secret_key")
            else "dev-secret-key-change-in-production"
        ),
        service_name="isdp-llm-engine",
    )

    # Initialize distributed tracing
    jaeger_endpoint = None  # Set from environment if needed
    if _config.environment == "production" and jaeger_endpoint:
        setup_tracing(
            service_name=_config.service_name,
            jaeger_endpoint=jaeger_endpoint,
            sampling_rate=0.1,  # 10% sampling in production
        )
        logger.info(f"Distributed tracing enabled with Jaeger endpoint: {jaeger_endpoint}")
    else:
        # Console export in development
        setup_tracing(
            service_name=_config.service_name,
            console_export=_config.debug,
            sampling_rate=1.0,  # 100% sampling in development
        )
        if _config.debug:
            logger.info("Distributed tracing enabled with console export (debug mode)")

    # Initialize components
    _prompt_manager = PromptManager(
        template_dir=_config.prompt.template_dir,
        enable_caching=_config.prompt.enable_prompt_caching,
        default_system_prompt=_config.prompt.default_system_prompt,
    )

    _parser = ResponseParser()

    # Initialize inference service
    _inference_service = InferenceService(_config)
    await _inference_service.initialize()

    # Initialize health checker
    _health_checker = HealthChecker(
        service_name=_config.service_name,
        version=_config.service_version,
    )

    # Register health checks
    async def check_inference_service() -> tuple[bool, str]:
        """Check if inference service is ready."""
        if _inference_service is None:
            return False, "Inference service not initialized"
        ready = await _inference_service.is_ready()
        return ready, "Model loaded and ready" if ready else "Model not ready"

    async def check_prompt_manager() -> tuple[bool, str]:
        """Check if prompt manager is working."""
        if _prompt_manager is None:
            return False, "Prompt manager not initialized"
        templates = _prompt_manager.list_templates()
        return True, f"Prompt manager ready ({len(templates)} templates loaded)"

    async def check_cache_connection() -> tuple[bool, str]:
        """Check Redis cache connection (if enabled)."""
        if not _config.cache.enabled:
            return True, "Cache disabled"
        try:
            # Try to connect to Redis
            import redis.asyncio as redis

            client = redis.Redis(
                host=_config.cache.redis_host,
                port=_config.cache.redis_port,
                password=_config.cache.redis_password,
                db=_config.cache.redis_db,
                socket_connect_timeout=2.0,
            )
            await client.ping()
            await client.close()
            return True, "Redis cache available"
        except Exception as e:
            return False, f"Redis cache unavailable: {str(e)}"

    _health_checker.add_check(
        "inference_service",
        check_inference_service,
        timeout=5.0,
        required_for_readiness=True,
    )
    _health_checker.add_check(
        "prompt_manager",
        check_prompt_manager,
        timeout=2.0,
        required_for_readiness=True,
    )
    _health_checker.add_check(
        "cache",
        check_cache_connection,
        timeout=3.0,
        required_for_readiness=False,  # Cache is optional
    )

    logger.info(f"ISDP LLM Engine Service started on {_config.host}:{_config.port}")
    logger.info(f"Backend: {_config.backend.value}")
    logger.info(f"Model: {_config.llm.model_name}")

    yield

    # Cleanup
    logger.info("Shutting down ISDP LLM Engine Service...")
    if _inference_service:
        await _inference_service.shutdown()
    _shutdown_event.set()


# Create FastAPI application
app = FastAPI(
    title="ISDP LLM Engine Service",
    description="LLM inference service for the Intelligent Scheduling Decision Platform",
    version="1.0.0",
    lifespan=lifespan,
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Setup global error handlers
setup_fastapi_error_handlers(app)

# Setup FastAPI instrumentation for tracing
setup_fastapi_tracing(app, service_name="isdp-llm-engine")


@app.get("/health")
async def health_check() -> dict:
    """
    Detailed health check endpoint (Kubernetes-compatible).

    Returns comprehensive health status with all registered checks.
    """
    if _health_checker is None:
        raise ServiceUnavailableError("isdp-llm-engine", "Health checker not initialized")

    return _health_checker.health()


@app.get("/health/live")
async def liveness_check() -> dict:
    """
    Liveness probe endpoint (Kubernetes-compatible).

    Simple check to verify the service is running.
    """
    if _health_checker is None:
        raise ServiceUnavailableError("isdp-llm-engine", "Health checker not initialized")

    return _health_checker.liveness()


@app.get("/health/ready")
async def readiness_check() -> dict:
    """
    Readiness probe endpoint (Kubernetes-compatible).

    Checks if the service is ready to accept traffic (model loaded, dependencies available).
    """
    if _health_checker is None:
        raise ServiceUnavailableError("isdp-llm-engine", "Health checker not initialized")

    return _health_checker.readiness()


@app.get("/metrics", response_model=MetricsResponse)
async def get_metrics() -> MetricsResponse:
    """Get service metrics."""
    avg_latency = 0.0
    total_requests = _metrics["total_completions"] + _metrics["total_chat_completions"]
    if total_requests > 0:
        avg_latency = _metrics["total_latency_ms"] / total_requests

    return MetricsResponse(
        total_requests=_metrics["total_requests"],
        total_completions=_metrics["total_completions"],
        total_chat_completions=_metrics["total_chat_completions"],
        total_errors=_metrics["total_errors"],
        avg_latency_ms=avg_latency,
    )


@app.post("/v1/completions")
@trace_async_function(span_name="create_completion")
async def create_completion(request: CompletionRequest) -> dict:
    """
    Create a text completion.

    OpenAI-compatible endpoint for text completion.
    """
    if _inference_service is None:
        raise ServiceUnavailableError("isdp-llm-engine", "Inference service not initialized")

    _metrics["total_requests"] += 1

    # Add trace attributes
    add_span_attribute("request.model", request.model)
    add_span_attribute("request.max_tokens", request.max_tokens or 0)
    add_span_attribute("request.stream", request.stream)
    add_span_attribute("request.prompt_length", len(request.prompt))

    try:
        if request.stream:
            # Handle streaming response
            async def generate_stream():
                try:
                    stream = await _inference_service.complete(
                        prompt=request.prompt,
                        max_tokens=request.max_tokens,
                        temperature=request.temperature,
                        top_p=request.top_p,
                        stop=request.stop,
                        stream=True,
                    )
                    async for chunk in stream:
                        yield f"data: {chunk.to_dict()}\n\n"
                    yield "data: [DONE]\n\n"
                except Exception as e:
                    yield f"data: {{'error': '{str(e)}'}}\n\n"

            return StreamingResponse(
                generate_stream(),
                media_type="text/event-stream",
            )
        else:
            response = await _inference_service.complete(
                prompt=request.prompt,
                max_tokens=request.max_tokens,
                temperature=request.temperature,
                top_p=request.top_p,
                stop=request.stop,
                stream=False,
            )
            _metrics["total_completions"] += 1
            _metrics["total_latency_ms"] += response.latency_ms

            # Add response metrics to trace
            add_span_attribute("response.tokens", response.usage.get("total_tokens", 0))
            add_span_attribute("response.latency_ms", response.latency_ms)

            return response.to_dict()

    except ModelNotReadyError as e:
        _metrics["total_errors"] += 1
        raise ServiceUnavailableError("isdp-llm-engine", str(e))
    except InferenceError as e:
        _metrics["total_errors"] += 1
        raise GridAutopilotError(str(e), status_code=500)
    except Exception as e:
        _metrics["total_errors"] += 1
        raise GridAutopilotError(f"Completion failed: {str(e)}", status_code=500)


@app.post("/v1/chat/completions")
@trace_async_function(span_name="create_chat_completion")
async def create_chat_completion(request: ChatCompletionRequest) -> dict:
    """
    Create a chat completion.

    OpenAI-compatible endpoint for chat completion.
    """
    if _inference_service is None:
        raise ServiceUnavailableError("isdp-llm-engine", "Inference service not initialized")

    _metrics["total_requests"] += 1

    # Add trace attributes
    add_span_attribute("request.model", request.model)
    add_span_attribute("request.max_tokens", request.max_tokens or 0)
    add_span_attribute("request.stream", request.stream)
    add_span_attribute("request.message_count", len(request.messages))

    try:
        messages = [
            {"role": msg.role, "content": msg.content, "name": msg.name} for msg in request.messages
        ]

        if request.stream:
            # Handle streaming response
            async def generate_stream():
                try:
                    stream = await _inference_service.chat(
                        messages=messages,
                        max_tokens=request.max_tokens,
                        temperature=request.temperature,
                        top_p=request.top_p,
                        stop=request.stop,
                        stream=True,
                    )
                    async for chunk in stream:
                        yield f"data: {chunk.to_dict()}\n\n"
                    yield "data: [DONE]\n\n"
                except Exception as e:
                    yield f"data: {{'error': '{str(e)}'}}\n\n"

            return StreamingResponse(
                generate_stream(),
                media_type="text/event-stream",
            )
        else:
            response = await _inference_service.chat(
                messages=messages,
                max_tokens=request.max_tokens,
                temperature=request.temperature,
                top_p=request.top_p,
                stop=request.stop,
                stream=False,
            )
            _metrics["total_chat_completions"] += 1
            _metrics["total_latency_ms"] += response.latency_ms

            # Add response metrics to trace
            add_span_attribute("response.tokens", response.usage.get("total_tokens", 0))
            add_span_attribute("response.latency_ms", response.latency_ms)

            return response.to_dict()

    except ModelNotReadyError as e:
        _metrics["total_errors"] += 1
        raise ServiceUnavailableError("isdp-llm-engine", str(e))
    except InferenceError as e:
        _metrics["total_errors"] += 1
        raise GridAutopilotError(str(e), status_code=500)
    except Exception as e:
        _metrics["total_errors"] += 1
        raise GridAutopilotError(f"Chat completion failed: {str(e)}", status_code=500)


@app.get("/v1/models")
async def list_models() -> dict:
    """List available models."""
    if _config is None:
        raise HTTPException(status_code=503, detail="Service not initialized")

    return {
        "object": "list",
        "data": [
            {
                "id": _config.llm.model_name,
                "object": "model",
                "created": int(_start_time.timestamp()) if _start_time else 0,
                "owned_by": "isdp",
            }
        ],
    }


# Template Management Endpoints
@app.get("/api/v1/templates", response_model=TemplateListResponse)
async def list_templates(
    category: Optional[str] = Query(None, description="Filter by category"),
) -> TemplateListResponse:
    """List available prompt templates."""
    if _prompt_manager is None:
        raise HTTPException(status_code=503, detail="Service not initialized")

    from prompt_templates.base import PromptCategory

    category_filter = None
    if category:
        try:
            category_filter = PromptCategory(category)
        except ValueError:
            raise HTTPException(status_code=400, detail=f"Invalid category: {category}")

    templates = _prompt_manager.list_templates(category=category_filter)

    return TemplateListResponse(
        templates=[
            TemplateInfo(
                name=t["name"],
                category=t["category"],
                description=t["description"],
                version=t["version"],
                is_custom=t["is_custom"],
            )
            for t in templates
        ],
        total=len(templates),
    )


@app.get("/api/v1/templates/{template_name}")
async def get_template(
    template_name: str, current_user: TokenData = Depends(get_current_user_with_org)
) -> dict:
    """Get detailed information about a template."""
    if _prompt_manager is None:
        raise HTTPException(status_code=503, detail="Service not initialized")

    try:
        info = _prompt_manager.get_template_info(template_name)
        return info
    except TemplateNotFoundError:
        raise HTTPException(status_code=404, detail=f"Template not found: {template_name}")


@app.post("/api/v1/templates/render")
async def render_template(
    request: TemplateRenderRequest, current_user: TokenData = Depends(get_current_user_with_org)
) -> dict:
    """Render a prompt template with provided variables."""
    if _prompt_manager is None:
        raise HTTPException(status_code=503, detail="Service not initialized")

    try:
        if request.output_format == "chat":
            messages = _prompt_manager.render_chat(
                request.template_name,
                include_system=request.include_system,
                **request.variables,
            )
            return {"format": "chat", "messages": messages}
        else:
            rendered = _prompt_manager.render(
                request.template_name,
                **request.variables,
            )
            return {"format": "text", "content": rendered}

    except TemplateNotFoundError:
        raise HTTPException(status_code=404, detail=f"Template not found: {request.template_name}")
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.post("/api/v1/templates/{template_name}/generate")
@trace_async_function(span_name="generate_from_template")
async def generate_from_template(
    template_name: str,
    variables: dict[str, Any],
    max_tokens: Optional[int] = Query(None, ge=1, le=32768),
    temperature: Optional[float] = Query(None, ge=0.0, le=2.0),
) -> dict:
    """Render template and generate completion."""
    if _prompt_manager is None or _inference_service is None:
        raise ServiceUnavailableError("isdp-llm-engine", "Service not initialized")

    _metrics["total_requests"] += 1

    # Add trace attributes
    add_span_attribute("template.name", template_name)
    add_span_attribute("template.variable_count", len(variables))

    try:
        # Render template to chat format
        messages = _prompt_manager.render_chat(
            template_name,
            include_system=True,
            **variables,
        )

        # Generate completion
        response = await _inference_service.chat(
            messages=messages,
            max_tokens=max_tokens,
            temperature=temperature,
            stream=False,
        )

        _metrics["total_chat_completions"] += 1
        _metrics["total_latency_ms"] += response.latency_ms

        # Add response metrics to trace
        add_span_attribute("response.tokens", response.usage.get("total_tokens", 0))
        add_span_attribute("response.latency_ms", response.latency_ms)

        return {
            "template": template_name,
            "response": response.to_dict(),
            "rendered_messages": messages,
        }

    except TemplateNotFoundError:
        from errors import NotFoundError

        raise NotFoundError("template", template_name)
    except ModelNotReadyError as e:
        _metrics["total_errors"] += 1
        raise ServiceUnavailableError("isdp-llm-engine", str(e))
    except Exception as e:
        _metrics["total_errors"] += 1
        raise GridAutopilotError(str(e), status_code=500)


# Response Parsing Endpoints
@app.post("/api/v1/parse/json")
async def parse_json_response(
    text: str = "", current_user: TokenData = Depends(get_current_user_with_org)
) -> dict:
    """Parse JSON from LLM response text."""
    if _parser is None:
        raise HTTPException(status_code=503, detail="Service not initialized")

    result = _parser.extract_json(text)
    return result.to_dict()


@app.post("/api/v1/parse/actions")
async def parse_actions(
    text: str = "", current_user: TokenData = Depends(get_current_user_with_org)
) -> dict:
    """Extract actions from LLM response text."""
    if _parser is None:
        raise HTTPException(status_code=503, detail="Service not initialized")

    result = _parser.extract_actions(text)
    return {
        "success": result.success,
        "actions": [a.to_dict() for a in (result.data or [])],
        "errors": result.errors,
        "warnings": result.warnings,
    }


@app.post("/api/v1/parse/schedule")
async def parse_schedule(
    text: str = "", current_user: TokenData = Depends(get_current_user_with_org)
) -> dict:
    """Parse schedule data from LLM response."""
    if _parser is None:
        raise HTTPException(status_code=503, detail="Service not initialized")

    result = _parser.extract_schedule(text)
    return result.to_dict()


@app.post("/api/v1/parse/ticket")
async def parse_ticket(
    text: str = "", current_user: TokenData = Depends(get_current_user_with_org)
) -> dict:
    """Parse ticket data from LLM response."""
    if _parser is None:
        raise HTTPException(status_code=503, detail="Service not initialized")

    result = _parser.extract_ticket(text)
    return result.to_dict()


@app.post("/api/v1/parse/diagnosis")
async def parse_diagnosis(
    text: str = "", current_user: TokenData = Depends(get_current_user_with_org)
) -> dict:
    """Parse diagnosis data from LLM response."""
    if _parser is None:
        raise HTTPException(status_code=503, detail="Service not initialized")

    result = _parser.extract_diagnosis(text)
    return result.to_dict()


# Configuration Endpoint
@app.get("/api/v1/config")
async def get_service_config(current_user: TokenData = Depends(get_current_user_with_org)) -> dict:
    """Get current service configuration (non-sensitive)."""
    if _config is None:
        raise HTTPException(status_code=503, detail="Service not initialized")

    return {
        "service_name": _config.service_name,
        "version": _config.service_version,
        "backend": _config.backend.value,
        "model": {
            "name": _config.llm.model_name,
            "max_tokens": _config.llm.max_tokens,
            "temperature": _config.llm.temperature,
            "top_p": _config.llm.top_p,
        },
        "performance_targets": {
            "p50_latency_ms": _config.target_p50_latency_ms,
            "p99_latency_ms": _config.target_p99_latency_ms,
            "throughput_tps": _config.target_throughput_tps,
        },
    }


def handle_shutdown(signum: int, frame) -> None:
    """Handle shutdown signals."""
    print(f"Received signal {signum}, initiating shutdown...")
    if _shutdown_event:
        _shutdown_event.set()


def main() -> None:
    """Main entry point."""
    # Register signal handlers
    signal.signal(signal.SIGTERM, handle_shutdown)
    signal.signal(signal.SIGINT, handle_shutdown)

    config = get_config()

    uvicorn.run(
        "main:app",
        host=config.host,
        port=config.port,
        reload=config.debug,
        log_level=config.log_level.lower(),
        workers=1 if config.debug else config.workers,
    )


if __name__ == "__main__":
    main()
