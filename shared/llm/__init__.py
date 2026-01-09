"""
Grid AutoPilot - LLM Provider Module

Unified interface for interacting with various LLM providers including:
- Local vLLM service (Qwen2.5, LLaMA, etc.)
- OpenAI API
- Anthropic Claude API
- Azure OpenAI
- Generic OpenAI-compatible APIs (DeepSeek, Moonshot, etc.)
"""

from shared.llm.provider import (
    LLMProvider,
    Message,
    MessageRole,
    LLMResponse,
    StreamChunk,
    GenerationConfig,
    ProviderCapabilities,
)
from shared.llm.config import (
    LLMConfig,
    OllamaConfig,
    OpenRouterConfig,
    ProviderType,
    get_llm_config,
)
from shared.llm.factory import (
    create_provider,
    get_default_provider,
)

__all__ = [
    # Base classes and types
    "LLMProvider",
    "Message",
    "MessageRole",
    "LLMResponse",
    "StreamChunk",
    "GenerationConfig",
    "ProviderCapabilities",
    # Configuration
    "LLMConfig",
    "OllamaConfig",
    "OpenRouterConfig",
    "ProviderType",
    "get_llm_config",
    # Factory
    "create_provider",
    "get_default_provider",
]
