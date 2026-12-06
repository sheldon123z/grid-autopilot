"""LLM API routes for direct chat completions and provider management."""

import json
import sys
from pathlib import Path
from typing import Any, Optional

import httpx
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sse_starlette.sse import EventSourceResponse

# Add shared module paths
sys.path.insert(0, str((Path(__file__).parents[5] / "shared").resolve()))

from auth import TokenData, get_current_user_with_org
from telemetry import add_span_attribute

from ...config import LLMProviderType, get_settings

router = APIRouter(prefix="/api/v1/llm", tags=["llm"])


# ============================================
# Dynamic Model Discovery
# ============================================


async def _get_ollama_models(base_url: str | None = None) -> list[dict]:
    """Dynamically fetch available models from Ollama server."""
    if base_url is None:
        settings = get_settings()
        base_url = settings.llm.ollama_base_url

    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            response = await client.get(f"{base_url}/api/tags")
            if response.status_code == 200:
                data = response.json()
                models = []
                for model in data.get("models", []):
                    name = model.get("name", "")
                    # Extract context size from model details if available
                    details = model.get("details", {})
                    param_size = details.get("parameter_size", "")

                    # Create user-friendly name
                    display_name = name.split(":")[0].replace("-", " ").title()
                    if ":" in name:
                        tag = name.split(":")[1]
                        if tag != "latest":
                            display_name = f"{display_name} ({tag})"
                    if param_size:
                        display_name = f"{display_name} {param_size}"

                    models.append(
                        {
                            "id": name,
                            "name": display_name,
                            "context_length": 32768,  # Default, actual varies by model
                            "capabilities": ["chat", "streaming"],
                        }
                    )
                return models
    except Exception:
        pass  # Fall back to default models

    return []  # Return empty to use fallback


async def _get_openrouter_models(api_key: str) -> list[dict]:
    """Dynamically fetch available models from OpenRouter API."""
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.get(
                "https://openrouter.ai/api/v1/models",
                headers={"Authorization": f"Bearer {api_key}"},
            )
            if response.status_code == 200:
                data = response.json()
                models = []
                for model in data.get("data", []):
                    model_id = model.get("id", "")
                    # Parse capabilities from supported_parameters
                    supported_params = model.get("supported_parameters", [])
                    capabilities = ["chat", "streaming"]
                    if "tools" in supported_params or "tool_choice" in supported_params:
                        capabilities.append("function_calling")
                    if "response_format" in supported_params:
                        capabilities.append("json_mode")

                    # Check input modalities for vision
                    architecture = model.get("architecture", {})
                    input_modalities = architecture.get("input_modalities", [])
                    if "image" in input_modalities:
                        capabilities.append("vision")

                    # Get pricing
                    pricing = model.get("pricing", {})
                    pricing_info = None
                    if pricing:
                        try:
                            prompt_price = (
                                float(pricing.get("prompt", "0")) * 1000000
                            )  # per 1M tokens
                            completion_price = float(pricing.get("completion", "0")) * 1000000
                            pricing_info = {
                                "input": prompt_price,
                                "output": completion_price,
                                "currency": "USD",
                            }
                        except (ValueError, TypeError):
                            pass

                    model_info = {
                        "id": model_id,
                        "name": model.get("name", model_id),
                        "context_length": model.get("context_length", 8192),
                        "capabilities": capabilities,
                    }
                    if pricing_info:
                        model_info["pricing"] = pricing_info

                    models.append(model_info)
                return models
    except Exception as e:
        print(f"Error fetching OpenRouter models: {e}")

    return []


async def _get_vllm_models(base_url: str, api_key: str | None = None) -> list[dict]:
    """Dynamically fetch available models from vLLM server (OpenAI-compatible)."""
    try:
        headers = {}
        if api_key:
            headers["Authorization"] = f"Bearer {api_key}"

        async with httpx.AsyncClient(timeout=5.0) as client:
            response = await client.get(f"{base_url}/v1/models", headers=headers)
            if response.status_code == 200:
                data = response.json()
                models = []
                for model in data.get("data", []):
                    model_id = model.get("id", "")
                    models.append(
                        {
                            "id": model_id,
                            "name": model_id,
                            "context_length": 8192,  # Default, vLLM doesn't report this
                            "capabilities": ["chat", "streaming"],
                        }
                    )
                return models
    except Exception as e:
        print(f"Error fetching vLLM models: {e}")

    return []


# ============================================
# Request/Response Models
# ============================================


class ChatMessage(BaseModel):
    """Chat message."""

    role: str = Field(..., description="Message role (system, user, assistant)")
    content: str = Field(..., description="Message content")


class ChatCompletionRequest(BaseModel):
    """Chat completion request (OpenAI-compatible)."""

    messages: list[ChatMessage] = Field(..., min_length=1, description="Chat messages")
    model: str | None = Field(default=None, description="Model to use")
    provider: str | None = Field(default=None, description="LLM provider")
    temperature: float | None = Field(default=None, ge=0.0, le=2.0)
    max_tokens: int | None = Field(default=None, ge=1, le=32768)
    stream: bool = Field(default=False, description="Stream the response")


class ModelInfo(BaseModel):
    """Model information."""

    id: str
    name: str
    context_length: int | None = None


class ProviderInfo(BaseModel):
    """Provider information."""

    id: str
    name: str
    description: str
    models: list[ModelInfo]
    is_configured: bool = Field(alias="isConfigured")

    class Config:
        populate_by_name = True


class LLMConfig(BaseModel):
    """Current LLM configuration."""

    provider: str
    model: str
    temperature: float | None = None
    max_tokens: int | None = None


class ModelCapabilitiesInfo(BaseModel):
    """Model capabilities information."""

    vision: bool = False
    streaming: bool = True
    function_calling: bool = False
    json_mode: bool = False
    max_context_length: int = 4096


class CapabilitiesResponse(BaseModel):
    """Response for model capabilities endpoint."""

    provider: str
    model: str
    capabilities: ModelCapabilitiesInfo


# ============================================
# Model Capabilities Mapping
# ============================================

# Models that support vision (image input)
VISION_CAPABLE_MODELS = {
    # OpenAI
    "gpt-4o",
    "gpt-4o-mini",
    "gpt-4-turbo",
    "gpt-4-vision-preview",
    # Anthropic
    "claude-3-5-sonnet-20241022",
    "claude-3-opus-20240229",
    "claude-3-sonnet-20240229",
    "claude-3-haiku-20240307",
    # OpenRouter prefixed models
    "openai/gpt-4o",
    "openai/gpt-4-turbo",
    "anthropic/claude-3.5-sonnet",
    "anthropic/claude-3-opus",
    "anthropic/claude-3-sonnet",
    "anthropic/claude-3-haiku",
    "google/gemini-pro-1.5",
    "google/gemini-pro-vision",
    # Ollama vision models
    "llava",
    "llava:latest",
    "llava:13b",
    "llava:34b",
    "bakllava",
    "bakllava:latest",
    "moondream",
    "moondream:latest",
}

# Models that support function calling
FUNCTION_CALLING_MODELS = {
    "gpt-4o",
    "gpt-4o-mini",
    "gpt-4-turbo",
    "gpt-3.5-turbo",
    "claude-3-5-sonnet-20241022",
    "claude-3-opus-20240229",
    "claude-3-sonnet-20240229",
    "openai/gpt-4o",
    "openai/gpt-4-turbo",
    "anthropic/claude-3.5-sonnet",
}

# Models that support JSON mode
JSON_MODE_MODELS = {
    "gpt-4o",
    "gpt-4o-mini",
    "gpt-4-turbo",
    "gpt-3.5-turbo",
    "openai/gpt-4o",
    "openai/gpt-4-turbo",
}

# Default context lengths by model
MODEL_CONTEXT_LENGTHS = {
    "gpt-4o": 128000,
    "gpt-4-turbo": 128000,
    "gpt-3.5-turbo": 16385,
    "claude-3-5-sonnet-20241022": 200000,
    "claude-3-opus-20240229": 200000,
    "claude-3-haiku-20240307": 200000,
    "deepseek-chat": 128000,
    "deepseek-reasoner": 64000,
    "llama3.3": 128000,
    "qwen2.5": 32768,
}


def _get_model_capabilities(provider: str, model: str) -> ModelCapabilitiesInfo:
    """Get capabilities for a specific model."""
    # Normalize model name for lookup
    model_lower = model.lower()

    # Check vision support
    vision = (
        any(m.lower() in model_lower or model_lower in m.lower() for m in VISION_CAPABLE_MODELS)
        or model in VISION_CAPABLE_MODELS
    )

    # Check function calling
    function_calling = (
        any(m.lower() in model_lower or model_lower in m.lower() for m in FUNCTION_CALLING_MODELS)
        or model in FUNCTION_CALLING_MODELS
    )

    # Check JSON mode
    json_mode = (
        any(m.lower() in model_lower or model_lower in m.lower() for m in JSON_MODE_MODELS)
        or model in JSON_MODE_MODELS
    )

    # Get context length
    context_length = MODEL_CONTEXT_LENGTHS.get(model, 4096)
    # Try partial match for context length
    for m, length in MODEL_CONTEXT_LENGTHS.items():
        if m.lower() in model_lower or model_lower in m.lower():
            context_length = length
            break

    return ModelCapabilitiesInfo(
        vision=vision,
        streaming=True,  # Most models support streaming
        function_calling=function_calling,
        json_mode=json_mode,
        max_context_length=context_length,
    )


# ============================================
# Provider definitions
# ============================================

PROVIDER_DEFINITIONS = {
    "legacy": {
        "name": "Local vLLM",
        "description": "HTTP-based local vLLM service",
        "models": [{"id": "default", "name": "Default Model", "context_length": 4096}],
    },
    "vllm": {
        "name": "vLLM",
        "description": "Direct vLLM service",
        "models": [{"id": "default", "name": "Default Model", "context_length": 8192}],
    },
    "openai": {
        "name": "OpenAI",
        "description": "OpenAI API (GPT-4, GPT-3.5)",
        "models": [
            {"id": "gpt-4o", "name": "GPT-4o", "context_length": 128000},
            {"id": "gpt-4-turbo", "name": "GPT-4 Turbo", "context_length": 128000},
            {"id": "gpt-3.5-turbo", "name": "GPT-3.5 Turbo", "context_length": 16385},
        ],
    },
    "anthropic": {
        "name": "Anthropic",
        "description": "Anthropic Claude API",
        "models": [
            {
                "id": "claude-3-5-sonnet-20241022",
                "name": "Claude 3.5 Sonnet",
                "context_length": 200000,
            },
            {"id": "claude-3-opus-20240229", "name": "Claude 3 Opus", "context_length": 200000},
            {"id": "claude-3-haiku-20240307", "name": "Claude 3 Haiku", "context_length": 200000},
        ],
    },
    "azure_openai": {
        "name": "Azure OpenAI",
        "description": "Azure OpenAI Service",
        "models": [
            {"id": "gpt-4o", "name": "GPT-4o (Azure)", "context_length": 128000},
        ],
    },
    "openrouter": {
        "name": "OpenRouter",
        "description": "100+ models via unified API",
        "models": [
            {"id": "openai/gpt-4o", "name": "GPT-4o", "context_length": 128000},
            {
                "id": "anthropic/claude-3.5-sonnet",
                "name": "Claude 3.5 Sonnet",
                "context_length": 200000,
            },
            {
                "id": "meta-llama/llama-3.1-405b-instruct",
                "name": "Llama 3.1 405B",
                "context_length": 128000,
            },
            {"id": "deepseek/deepseek-chat", "name": "DeepSeek Chat", "context_length": 64000},
            {"id": "google/gemini-pro-1.5", "name": "Gemini Pro 1.5", "context_length": 2000000},
        ],
    },
    "openai_compatible": {
        "name": "Compatible API",
        "description": "OpenAI-compatible APIs (DeepSeek, Moonshot, etc.)",
        "models": [
            {"id": "deepseek-chat", "name": "DeepSeek Chat", "context_length": 64000},
            {"id": "moonshot-v1-8k", "name": "Moonshot V1", "context_length": 8192},
        ],
    },
    "ollama": {
        "name": "Ollama",
        "description": "Local Ollama server",
        "models": [
            {"id": "deepseek-r1:latest", "name": "DeepSeek R1 7B", "context_length": 64000},
            {"id": "deepseek-r1:1.5b", "name": "DeepSeek R1 1.5B", "context_length": 64000},
            {"id": "phi4:latest", "name": "Phi-4 14B", "context_length": 128000},
            {"id": "llama3.3", "name": "Llama 3.3", "context_length": 128000},
            {"id": "qwen2.5", "name": "Qwen 2.5", "context_length": 32768},
            {"id": "mistral", "name": "Mistral", "context_length": 32768},
            {"id": "codellama", "name": "Code Llama", "context_length": 16384},
        ],
    },
    "deepseek": {
        "name": "DeepSeek",
        "description": "DeepSeek官方API (深度求索)",
        "models": [
            {"id": "deepseek-chat", "name": "DeepSeek Chat", "context_length": 128000},
            {"id": "deepseek-coder", "name": "DeepSeek Coder", "context_length": 128000},
            {"id": "deepseek-reasoner", "name": "DeepSeek R1 (推理模型)", "context_length": 64000},
        ],
    },
    "kimi": {
        "name": "Kimi (月之暗面)",
        "description": "Moonshot AI Kimi API",
        "models": [
            {"id": "moonshot-v1-8k", "name": "Kimi 8K", "context_length": 8192},
            {"id": "moonshot-v1-32k", "name": "Kimi 32K", "context_length": 32768},
            {"id": "moonshot-v1-128k", "name": "Kimi 128K", "context_length": 131072},
        ],
    },
    "minimax": {
        "name": "MiniMax",
        "description": "MiniMax API (稀土掘金)",
        "models": [
            {"id": "abab6.5s-chat", "name": "ABAB 6.5S (快速)", "context_length": 245760},
            {"id": "abab6.5-chat", "name": "ABAB 6.5", "context_length": 8192},
            {"id": "abab5.5-chat", "name": "ABAB 5.5", "context_length": 16384},
        ],
    },
}


def _check_provider_configured(provider_type: str) -> bool:
    """Check if a provider has required configuration."""
    settings = get_settings()
    llm_config = settings.llm

    checks = {
        "legacy": True,  # Always available
        "vllm": True,
        "openai": bool(llm_config.openai_api_key),
        "anthropic": bool(llm_config.anthropic_api_key),
        "azure_openai": bool(llm_config.azure_api_key and llm_config.azure_endpoint),
        "openrouter": bool(llm_config.openrouter_api_key),
        "openai_compatible": bool(llm_config.compatible_api_key and llm_config.compatible_base_url),
        "ollama": True,  # Ollama is local, assume available
        "deepseek": bool(getattr(llm_config, "deepseek_api_key", None)),
        "kimi": bool(
            getattr(llm_config, "kimi_api_key", None)
            or getattr(llm_config, "moonshot_api_key", None)
        ),
        "minimax": bool(
            getattr(llm_config, "minimax_api_key", None)
            and getattr(llm_config, "minimax_group_id", None)
        ),
    }
    return checks.get(provider_type, False)


# ============================================
# Routes
# ============================================


@router.get("/providers")
async def list_providers(
    current_user: TokenData = Depends(get_current_user_with_org),
) -> dict:
    """List available LLM providers with dynamic model discovery."""
    add_span_attribute("user_id", current_user.user_id)
    add_span_attribute("organization_id", str(current_user.organization_id))

    providers = []

    for provider_id, info in PROVIDER_DEFINITIONS.items():
        models = info["models"]

        # Dynamic model discovery for Ollama
        if provider_id == "ollama":
            ollama_models = await _get_ollama_models()
            if ollama_models:
                models = ollama_models  # Use discovered models

        providers.append(
            ProviderInfo(
                id=provider_id,
                name=info["name"],
                description=info["description"],
                models=[ModelInfo(**m) for m in models],
                isConfigured=_check_provider_configured(provider_id),
            )
        )

    return {"providers": providers}


@router.get("/models")
async def list_models(
    current_user: TokenData = Depends(get_current_user_with_org),
    provider: str | None = None,
) -> dict:
    """List available models for a provider."""
    add_span_attribute("user_id", current_user.user_id)
    add_span_attribute("organization_id", str(current_user.organization_id))

    if provider == "ollama":
        # Dynamic discovery for Ollama
        ollama_models = await _get_ollama_models()
        if ollama_models:
            return {"models": [ModelInfo(**m) for m in ollama_models]}

    if provider and provider in PROVIDER_DEFINITIONS:
        models = [ModelInfo(**m) for m in PROVIDER_DEFINITIONS[provider]["models"]]
    else:
        # Return all models from all providers
        models = []
        for info in PROVIDER_DEFINITIONS.values():
            models.extend([ModelInfo(**m) for m in info["models"]])
    return {"models": models}


class OllamaPullRequest(BaseModel):
    """Request to pull an Ollama model."""

    model: str = Field(..., description="Model name to pull (e.g., 'llama3.3', 'deepseek-r1')")


@router.post("/ollama/pull")
async def pull_ollama_model(
    request: OllamaPullRequest,
    current_user: TokenData = Depends(get_current_user_with_org),
):
    """
    Pull/download an Ollama model.
    Returns streaming progress updates.
    """
    add_span_attribute("user_id", current_user.user_id)
    add_span_attribute("organization_id", str(current_user.organization_id))

    settings = get_settings()
    base_url = settings.llm.ollama_base_url

    async def stream_progress():
        try:
            async with (
                httpx.AsyncClient(timeout=None) as client,
                client.stream(
                    "POST",
                    f"{base_url}/api/pull",
                    json={"name": request.model, "stream": True},
                ) as response,
            ):
                async for line in response.aiter_lines():
                    if line:
                        try:
                            data = json.loads(line)
                            yield {"data": json.dumps(data)}
                        except json.JSONDecodeError:
                            continue
        except Exception as e:
            yield {"data": json.dumps({"error": str(e)})}

    return EventSourceResponse(stream_progress())


@router.get("/ollama/status")
async def ollama_status(
    current_user: TokenData = Depends(get_current_user_with_org),
) -> dict:
    """Check Ollama server status and running models."""
    add_span_attribute("user_id", current_user.user_id)
    add_span_attribute("organization_id", str(current_user.organization_id))

    settings = get_settings()
    base_url = settings.llm.ollama_base_url

    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            # Check if Ollama is running
            response = await client.get(f"{base_url}/api/tags")
            if response.status_code != 200:
                return {"status": "error", "message": "Ollama server not responding"}

            models = response.json().get("models", [])

            # Check for running models
            try:
                ps_response = await client.get(f"{base_url}/api/ps")
                running = (
                    ps_response.json().get("models", []) if ps_response.status_code == 200 else []
                )
            except Exception:
                running = []

            return {
                "status": "online",
                "base_url": base_url,
                "installed_models": len(models),
                "running_models": [m.get("name") for m in running],
            }
    except httpx.ConnectError:
        return {"status": "offline", "message": "Cannot connect to Ollama server"}
    except Exception as e:
        return {"status": "error", "message": str(e)}


class EnsureOllamaReadyRequest(BaseModel):
    """Request to ensure Ollama is ready with a specific model."""

    model: str | None = Field(
        default=None,
        description="Model to ensure is available. Uses default if not specified.",
    )


@router.post("/ollama/ensure-ready")
async def ensure_ollama_ready(
    request: EnsureOllamaReadyRequest = EnsureOllamaReadyRequest(),
    current_user: TokenData = Depends(get_current_user_with_org),
) -> dict:
    """
    Ensure Ollama service is running and model is available.

    This endpoint will:
    1. Check if Ollama is installed
    2. Start Ollama service if not running
    3. Pull the requested model if not available
    4. Return status when ready

    Use this before sending chat messages to ensure the LLM backend is ready.
    """
    add_span_attribute("user_id", current_user.user_id)
    add_span_attribute("organization_id", str(current_user.organization_id))

    from ...services.ollama_manager import get_ollama_manager

    settings = get_settings()
    manager = get_ollama_manager(
        base_url=settings.llm.ollama_base_url,
        default_model=request.model or settings.llm.ollama_model or "gpt-oss",
    )

    state = await manager.ensure_ready(model=request.model)
    return state.to_dict()


@router.get("/ollama/ensure-status")
async def get_ollama_ensure_status(
    current_user: TokenData = Depends(get_current_user_with_org),
) -> dict:
    """
    Get current Ollama service and model status without starting anything.

    Returns the current state including:
    - service_status: running, stopped, starting, error, not_installed
    - model_status: ready, pulling, not_found, error
    - installed_models: list of available models
    - running_models: list of currently loaded models
    """
    add_span_attribute("user_id", current_user.user_id)
    add_span_attribute("organization_id", str(current_user.organization_id))

    from ...services.ollama_manager import get_ollama_manager

    settings = get_settings()
    manager = get_ollama_manager(
        base_url=settings.llm.ollama_base_url,
        default_model=settings.llm.ollama_model or "gpt-oss",
    )

    state = await manager.get_status()
    return state.to_dict()


class FetchModelsRequest(BaseModel):
    """Request to fetch models from a provider."""

    api_key: str | None = Field(default=None, description="API key for the provider")
    base_url: str | None = Field(default=None, description="Base URL for local providers")


class FetchedModel(BaseModel):
    """Fetched model information with capabilities."""

    id: str
    name: str
    context_length: int = 8192
    capabilities: list[str] = Field(default_factory=lambda: ["chat", "streaming"])
    pricing: dict | None = None


@router.post("/providers/{provider_id}/models")
async def fetch_provider_models(
    provider_id: str,
    request: FetchModelsRequest,
    current_user: TokenData = Depends(get_current_user_with_org),
) -> dict:
    """
    Dynamically fetch available models from a provider's API.

    Supports:
    - openrouter: Fetches from OpenRouter API (requires api_key)
    - ollama: Fetches from local Ollama server (requires base_url)
    - vllm: Fetches from local vLLM server (requires base_url, optional api_key)
    """
    add_span_attribute("user_id", current_user.user_id)
    add_span_attribute("organization_id", str(current_user.organization_id))

    supported_providers = ["openrouter", "ollama", "vllm"]

    if provider_id not in supported_providers:
        raise HTTPException(
            status_code=400,
            detail=f"Provider '{provider_id}' does not support dynamic model fetching. "
            f"Supported providers: {', '.join(supported_providers)}",
        )

    models = []
    error = None

    try:
        if provider_id == "openrouter":
            if not request.api_key:
                raise HTTPException(status_code=400, detail="API key required for OpenRouter")
            models = await _get_openrouter_models(request.api_key)

        elif provider_id == "ollama":
            base_url = request.base_url or "http://localhost:11434"
            models = await _get_ollama_models(base_url)

        elif provider_id == "vllm":
            base_url = request.base_url or "http://localhost:8000"
            models = await _get_vllm_models(base_url, request.api_key)

    except HTTPException:
        raise
    except Exception as e:
        error = str(e)

    if not models and not error:
        error = f"No models found or could not connect to {provider_id}"

    return {
        "provider": provider_id,
        "models": [FetchedModel(**m) for m in models] if models else [],
        "count": len(models),
        "error": error,
    }


@router.get("/capabilities", response_model=CapabilitiesResponse)
async def get_model_capabilities(
    current_user: TokenData = Depends(get_current_user_with_org),
) -> CapabilitiesResponse:
    """
    Get capabilities of the currently configured LLM model.

    Returns information about what the current model supports:
    - vision: Can the model understand images?
    - streaming: Does the model support streaming responses?
    - function_calling: Can the model call functions/tools?
    - json_mode: Can the model output structured JSON?
    - max_context_length: Maximum context window size
    """
    add_span_attribute("user_id", current_user.user_id)
    add_span_attribute("organization_id", str(current_user.organization_id))

    settings = get_settings()
    llm = settings.llm

    # Determine the current model based on provider
    model_map = {
        LLMProviderType.OPENAI: llm.openai_model,
        LLMProviderType.ANTHROPIC: llm.anthropic_model,
        LLMProviderType.AZURE_OPENAI: llm.azure_deployment,
        LLMProviderType.OPENROUTER: llm.openrouter_model,
        LLMProviderType.OPENAI_COMPATIBLE: llm.compatible_model,
        LLMProviderType.OLLAMA: llm.ollama_model,
    }
    current_model = model_map.get(llm.provider, "default") or "default"

    # Get capabilities for the current model
    capabilities = _get_model_capabilities(llm.provider.value, current_model)

    return CapabilitiesResponse(
        provider=llm.provider.value,
        model=current_model,
        capabilities=capabilities,
    )


@router.get("/config")
async def get_config(
    current_user: TokenData = Depends(get_current_user_with_org),
) -> LLMConfig:
    """Get current LLM configuration."""
    add_span_attribute("user_id", current_user.user_id)
    add_span_attribute("organization_id", str(current_user.organization_id))

    settings = get_settings()
    llm = settings.llm

    # Determine the current model based on provider
    model_map = {
        LLMProviderType.OPENAI: llm.openai_model,
        LLMProviderType.ANTHROPIC: llm.anthropic_model,
        LLMProviderType.AZURE_OPENAI: llm.azure_deployment,
        LLMProviderType.OPENROUTER: llm.openrouter_model,
        LLMProviderType.OPENAI_COMPATIBLE: llm.compatible_model,
        LLMProviderType.OLLAMA: llm.ollama_model,
    }
    current_model = model_map.get(llm.provider, "default")

    return LLMConfig(
        provider=llm.provider.value,
        model=current_model or "default",
        temperature=llm.default_temperature,
        max_tokens=llm.default_max_tokens,
    )


@router.post("/chat/completions")
async def chat_completions(
    request: ChatCompletionRequest,
    current_user: TokenData = Depends(get_current_user_with_org),
):
    """OpenAI-compatible chat completions endpoint with streaming support."""
    add_span_attribute("user_id", current_user.user_id)
    add_span_attribute("organization_id", str(current_user.organization_id))

    from services.dependencies import get_llm_client
    from services.llm_client import UnifiedLLMClient

    llm_client = get_llm_client()
    if llm_client is None:
        raise HTTPException(status_code=503, detail="LLM client not initialized")

    # Convert messages to dict format
    messages = [{"role": m.role, "content": m.content} for m in request.messages]

    # Check if using unified client (supports additional parameters)
    is_unified = isinstance(llm_client, UnifiedLLMClient)

    # Build generation kwargs for unified client
    gen_kwargs = {}
    if is_unified:
        if request.temperature is not None:
            gen_kwargs["temperature"] = request.temperature
        if request.max_tokens is not None:
            gen_kwargs["max_tokens"] = request.max_tokens

    if request.stream:

        async def stream_generator() -> Any:
            try:
                if is_unified:
                    stream = llm_client.chat_completion_stream(messages, **gen_kwargs)
                else:
                    stream = llm_client.chat_completion_stream(messages)
                async for chunk in stream:
                    if chunk.get("done"):
                        break
                    content = llm_client.extract_content(chunk)
                    if content:
                        # OpenAI-compatible streaming format
                        # EventSourceResponse adds "data: " prefix automatically for dict
                        data: dict[str, Any] = {
                            "choices": [
                                {
                                    "delta": {"content": content},
                                    "index": 0,
                                }
                            ]
                        }
                        # Include usage stats if present (typically in final chunks)
                        if "usage" in chunk:
                            data["usage"] = chunk["usage"]
                        yield {"data": json.dumps(data, ensure_ascii=False)}
            except Exception as e:
                yield {"data": json.dumps({"error": str(e)})}
            yield {"data": "[DONE]"}

        return EventSourceResponse(stream_generator())

    # Non-streaming response
    try:
        if is_unified:
            response = await llm_client.chat_completion(messages, **gen_kwargs)
        else:
            response = await llm_client.chat_completion(messages)
        content = llm_client.extract_content(response) or ""

        return {
            "choices": [
                {
                    "message": {"role": "assistant", "content": content},
                    "index": 0,
                    "finish_reason": "stop",
                }
            ],
            "model": request.model or "default",
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
