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
import signal
import sys
from contextlib import asynccontextmanager
from datetime import datetime
from typing import Any, AsyncGenerator, Optional

import uvicorn
from fastapi import FastAPI, HTTPException, Query, Request, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from config import ServiceConfig, get_config
from inference_service import (
    InferenceService,
    CompletionResponse,
    ChatCompletionResponse,
    StreamChunk,
    InferenceError,
    ModelNotReadyError,
)
from prompt_manager import PromptManager, get_prompt_manager, TemplateNotFoundError
from response_parser import ResponseParser, get_parser


# Request/Response Models
class CompletionRequest(BaseModel):
    """Text completion request."""
    model: str = Field(default="default", description="Model to use")
    prompt: str = Field(..., min_length=1, description="Input prompt")
    max_tokens: Optional[int] = Field(default=None, ge=1, le=32768, description="Maximum tokens to generate")
    temperature: Optional[float] = Field(default=None, ge=0.0, le=2.0, description="Sampling temperature")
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
    max_tokens: Optional[int] = Field(default=None, ge=1, le=32768, description="Maximum tokens to generate")
    temperature: Optional[float] = Field(default=None, ge=0.0, le=2.0, description="Sampling temperature")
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
    global _start_time, _config, _inference_service, _prompt_manager, _parser, _shutdown_event

    _start_time = datetime.now()
    _config = get_config()
    _shutdown_event = asyncio.Event()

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

    print(f"ISDP LLM Engine Service started on {_config.host}:{_config.port}")
    print(f"Backend: {_config.backend.value}")
    print(f"Model: {_config.llm.model_name}")

    yield

    # Cleanup
    print("Shutting down ISDP LLM Engine Service...")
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


@app.get("/health", response_model=HealthResponse)
async def health_check() -> HealthResponse:
    """Health check endpoint."""
    uptime = 0.0
    if _start_time:
        uptime = (datetime.now() - _start_time).total_seconds()

    model_ready = False
    if _inference_service:
        model_ready = await _inference_service.is_ready()

    backend = "unknown"
    if _config:
        backend = _config.backend.value

    return HealthResponse(
        status="healthy",
        timestamp=datetime.now().isoformat(),
        version="1.0.0",
        uptime_seconds=uptime,
        model_ready=model_ready,
        backend=backend,
    )


@app.get("/ready")
async def readiness_check() -> dict:
    """Readiness check endpoint."""
    if _inference_service is None:
        raise HTTPException(status_code=503, detail="Service not initialized")

    ready = await _inference_service.is_ready()
    if not ready:
        raise HTTPException(status_code=503, detail="Model not ready")

    return {"ready": True}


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
async def create_completion(request: CompletionRequest) -> dict:
    """
    Create a text completion.

    OpenAI-compatible endpoint for text completion.
    """
    if _inference_service is None:
        raise HTTPException(status_code=503, detail="Service not initialized")

    _metrics["total_requests"] += 1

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
            return response.to_dict()

    except ModelNotReadyError as e:
        _metrics["total_errors"] += 1
        raise HTTPException(status_code=503, detail=str(e))
    except InferenceError as e:
        _metrics["total_errors"] += 1
        raise HTTPException(status_code=500, detail=str(e))
    except Exception as e:
        _metrics["total_errors"] += 1
        raise HTTPException(status_code=500, detail=f"Completion failed: {str(e)}")


@app.post("/v1/chat/completions")
async def create_chat_completion(request: ChatCompletionRequest) -> dict:
    """
    Create a chat completion.

    OpenAI-compatible endpoint for chat completion.
    """
    if _inference_service is None:
        raise HTTPException(status_code=503, detail="Service not initialized")

    _metrics["total_requests"] += 1

    try:
        messages = [
            {"role": msg.role, "content": msg.content, "name": msg.name}
            for msg in request.messages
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
            return response.to_dict()

    except ModelNotReadyError as e:
        _metrics["total_errors"] += 1
        raise HTTPException(status_code=503, detail=str(e))
    except InferenceError as e:
        _metrics["total_errors"] += 1
        raise HTTPException(status_code=500, detail=str(e))
    except Exception as e:
        _metrics["total_errors"] += 1
        raise HTTPException(status_code=500, detail=f"Chat completion failed: {str(e)}")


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
async def get_template(template_name: str) -> dict:
    """Get detailed information about a template."""
    if _prompt_manager is None:
        raise HTTPException(status_code=503, detail="Service not initialized")

    try:
        info = _prompt_manager.get_template_info(template_name)
        return info
    except TemplateNotFoundError:
        raise HTTPException(status_code=404, detail=f"Template not found: {template_name}")


@app.post("/api/v1/templates/render")
async def render_template(request: TemplateRenderRequest) -> dict:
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
async def generate_from_template(
    template_name: str,
    variables: dict[str, Any],
    max_tokens: Optional[int] = Query(None, ge=1, le=32768),
    temperature: Optional[float] = Query(None, ge=0.0, le=2.0),
) -> dict:
    """Render template and generate completion."""
    if _prompt_manager is None or _inference_service is None:
        raise HTTPException(status_code=503, detail="Service not initialized")

    _metrics["total_requests"] += 1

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

        return {
            "template": template_name,
            "response": response.to_dict(),
            "rendered_messages": messages,
        }

    except TemplateNotFoundError:
        raise HTTPException(status_code=404, detail=f"Template not found: {template_name}")
    except ModelNotReadyError as e:
        _metrics["total_errors"] += 1
        raise HTTPException(status_code=503, detail=str(e))
    except Exception as e:
        _metrics["total_errors"] += 1
        raise HTTPException(status_code=500, detail=str(e))


# Response Parsing Endpoints
@app.post("/api/v1/parse/json")
async def parse_json_response(text: str = "") -> dict:
    """Parse JSON from LLM response text."""
    if _parser is None:
        raise HTTPException(status_code=503, detail="Service not initialized")

    result = _parser.extract_json(text)
    return result.to_dict()


@app.post("/api/v1/parse/actions")
async def parse_actions(text: str = "") -> dict:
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
async def parse_schedule(text: str = "") -> dict:
    """Parse schedule data from LLM response."""
    if _parser is None:
        raise HTTPException(status_code=503, detail="Service not initialized")

    result = _parser.extract_schedule(text)
    return result.to_dict()


@app.post("/api/v1/parse/ticket")
async def parse_ticket(text: str = "") -> dict:
    """Parse ticket data from LLM response."""
    if _parser is None:
        raise HTTPException(status_code=503, detail="Service not initialized")

    result = _parser.extract_ticket(text)
    return result.to_dict()


@app.post("/api/v1/parse/diagnosis")
async def parse_diagnosis(text: str = "") -> dict:
    """Parse diagnosis data from LLM response."""
    if _parser is None:
        raise HTTPException(status_code=503, detail="Service not initialized")

    result = _parser.extract_diagnosis(text)
    return result.to_dict()


# Configuration Endpoint
@app.get("/api/v1/config")
async def get_service_config() -> dict:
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
