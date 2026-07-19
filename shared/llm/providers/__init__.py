"""
LLM Provider Implementations.

This package contains implementations for various LLM providers:
- VLLMProvider: Local vLLM service (OpenAI-compatible)
- OpenAIProvider: OpenAI API
- AnthropicProvider: Anthropic Claude API
- AzureOpenAIProvider: Azure OpenAI Service
- OpenAICompatibleProvider: Generic OpenAI-compatible APIs
- OpenRouterProvider: OpenRouter unified API (100+ models)
- OllamaProvider: Ollama local LLM server
- DeepSeekProvider: DeepSeek API
- KimiProvider: Kimi (Moonshot) API
- MiniMaxProvider: MiniMax API
"""

from shared.llm.providers.api_provider import (AnthropicProvider,
                                               AzureOpenAIProvider,
                                               OpenAICompatibleProvider,
                                               OpenAIProvider)
from shared.llm.providers.deepseek_provider import DeepSeekProvider
from shared.llm.providers.kimi_provider import KimiProvider
from shared.llm.providers.minimax_provider import MiniMaxProvider
from shared.llm.providers.ollama_provider import OllamaProvider
from shared.llm.providers.openrouter_provider import OpenRouterProvider
from shared.llm.providers.vllm_provider import VLLMProvider

__all__ = [
    "VLLMProvider",
    "OpenAIProvider",
    "AnthropicProvider",
    "AzureOpenAIProvider",
    "OpenAICompatibleProvider",
    "OpenRouterProvider",
    "OllamaProvider",
    "DeepSeekProvider",
    "KimiProvider",
    "MiniMaxProvider",
]
