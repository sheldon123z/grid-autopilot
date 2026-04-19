"""
LLM Provider Factory.

This module provides factory functions for creating LLM providers
based on configuration.
"""

from functools import lru_cache
from inspect import isawaitable
from typing import Optional, Union

from shared.llm.config import (AnthropicConfig, AzureOpenAIConfig,
                               DeepSeekConfig, KimiConfig, LLMConfig,
                               MiniMaxConfig, OllamaConfig,
                               OpenAICompatibleConfig, OpenAIConfig,
                               OpenRouterConfig, ProviderType, VLLMConfig,
                               get_llm_config)
from shared.llm.provider import LLMProvider, LLMProviderError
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


def create_provider(
    config: (
        LLMConfig
        | VLLMConfig
        | OpenAIConfig
        | AnthropicConfig
        | AzureOpenAIConfig
        | OpenAICompatibleConfig
        | OpenRouterConfig
        | OllamaConfig
        | DeepSeekConfig
        | KimiConfig
        | MiniMaxConfig
    ),
    provider_type: ProviderType | None = None,
) -> LLMProvider:
    """
    Create an LLM provider based on configuration.

    Args:
        config: Configuration for the provider. Can be:
            - LLMConfig: Main config with provider selection
            - Provider-specific config (VLLMConfig, OpenAIConfig, etc.)
        provider_type: Optional explicit provider type (for LLMConfig)

    Returns:
        Configured LLMProvider instance

    Raises:
        LLMProviderError: If provider cannot be created

    Example:
        # From environment variables
        provider = create_provider(get_llm_config())

        # From specific config
        config = OpenAIConfig(api_key="sk-...", model="gpt-4o")
        provider = create_provider(config)

        # With LLMConfig and explicit provider
        config = get_llm_config()
        provider = create_provider(config, provider_type=ProviderType.OPENAI)
    """
    # Handle direct provider configs
    if isinstance(config, VLLMConfig):
        return VLLMProvider(config)
    if isinstance(config, OpenAIConfig):
        return OpenAIProvider(config)
    if isinstance(config, AnthropicConfig):
        return AnthropicProvider(config)
    if isinstance(config, AzureOpenAIConfig):
        return AzureOpenAIProvider(config)
    if isinstance(config, OpenAICompatibleConfig):
        return OpenAICompatibleProvider(config)
    if isinstance(config, OpenRouterConfig):
        return OpenRouterProvider(config)
    if isinstance(config, OllamaConfig):
        return OllamaProvider(config)
    if isinstance(config, DeepSeekConfig):
        return DeepSeekProvider(config)
    if isinstance(config, KimiConfig):
        return KimiProvider(config)
    if isinstance(config, MiniMaxConfig):
        return MiniMaxProvider(config)

    # Handle LLMConfig
    if not isinstance(config, LLMConfig):
        raise LLMProviderError(f"Unsupported config type: {type(config)}")

    provider = provider_type or config.provider

    if provider == ProviderType.VLLM:
        if config.vllm is None:
            raise LLMProviderError("vLLM configuration is required")
        return VLLMProvider(config.vllm)

    if provider == ProviderType.OPENAI:
        if config.openai is None:
            raise LLMProviderError("OpenAI configuration is required")
        return OpenAIProvider(config.openai)

    if provider == ProviderType.ANTHROPIC:
        if config.anthropic is None:
            raise LLMProviderError("Anthropic configuration is required")
        return AnthropicProvider(config.anthropic)

    if provider == ProviderType.AZURE_OPENAI:
        if config.azure_openai is None:
            raise LLMProviderError("Azure OpenAI configuration is required")
        return AzureOpenAIProvider(config.azure_openai)

    if provider == ProviderType.OPENAI_COMPATIBLE:
        if config.openai_compatible is None:
            raise LLMProviderError("OpenAI-compatible configuration is required")
        return OpenAICompatibleProvider(config.openai_compatible)

    if provider == ProviderType.OPENROUTER:
        if config.openrouter is None:
            raise LLMProviderError("OpenRouter configuration is required")
        return OpenRouterProvider(config.openrouter)

    if provider == ProviderType.OLLAMA:
        if config.ollama is None:
            raise LLMProviderError("Ollama configuration is required")
        return OllamaProvider(config.ollama)

    if provider == ProviderType.DEEPSEEK:
        if config.deepseek is None:
            raise LLMProviderError("DeepSeek configuration is required")
        return DeepSeekProvider(config.deepseek)

    if provider == ProviderType.KIMI:
        if config.kimi is None:
            raise LLMProviderError("Kimi configuration is required")
        return KimiProvider(config.kimi)

    if provider == ProviderType.MINIMAX:
        if config.minimax is None:
            raise LLMProviderError("MiniMax configuration is required")
        return MiniMaxProvider(config.minimax)

    raise LLMProviderError(f"Unknown provider type: {provider}")


@lru_cache(maxsize=1)
def get_default_provider() -> LLMProvider:
    """
    Get the default LLM provider based on environment configuration.

    This function caches the provider instance for reuse.
    Call clear_default_provider() to clear the cache.

    Returns:
        Default LLMProvider instance

    Example:
        provider = get_default_provider()
        response = provider.generate("Hello!")
    """
    config = get_llm_config()
    return create_provider(config)


def clear_default_provider() -> None:
    """Clear the cached default provider."""
    get_default_provider.cache_clear()


async def _maybe_await(value):
    if isawaitable(value):
        return await value
    return value


class ProviderManager:
    """
    Manager for multiple LLM providers with fallback support.

    Provides automatic failover between providers based on configuration.

    Example:
        config = LLMConfig(
            provider=ProviderType.OPENAI,
            openai=OpenAIConfig(api_key="..."),
            anthropic=AnthropicConfig(api_key="..."),
            fallback_providers=[ProviderType.ANTHROPIC],
        )
        manager = ProviderManager(config)

        # Will try OpenAI first, then fallback to Anthropic
        response = manager.generate("Hello!")
    """

    def __init__(self, config: LLMConfig):
        """
        Initialize provider manager.

        Args:
            config: LLM configuration with primary and fallback providers
        """
        self._config = config
        self._primary_provider: LLMProvider | None = None
        self._fallback_providers: list[LLMProvider] = []
        self._initialized = False

    def _initialize(self) -> None:
        """Initialize providers lazily."""
        if self._initialized:
            return

        # Create primary provider
        try:
            self._primary_provider = create_provider(self._config)
        except LLMProviderError as exc:
            raise LLMProviderError(f"Primary provider initialization failed: {exc}") from exc

        # Create fallback providers
        for provider_type in self._config.fallback_providers:
            try:
                provider = create_provider(self._config, provider_type=provider_type)
                self._fallback_providers.append(provider)
            except LLMProviderError:
                # Skip providers that can't be initialized
                pass

        self._initialized = True

    def get_primary_provider(self) -> LLMProvider:
        """Get the primary provider."""
        self._initialize()
        if self._primary_provider is None:
            raise LLMProviderError("No primary provider available")
        return self._primary_provider

    def get_all_providers(self) -> list[LLMProvider]:
        """Get all providers (primary + fallbacks)."""
        self._initialize()
        providers = []
        if self._primary_provider:
            providers.append(self._primary_provider)
        providers.extend(self._fallback_providers)
        return providers

    def generate(
        self,
        prompt: str,
        **kwargs,
    ):
        """
        Generate with automatic failover.

        Tries primary provider first, then fallbacks in order.

        Args:
            prompt: Input prompt
            **kwargs: Additional arguments passed to provider

        Returns:
            LLMResponse from first successful provider

        Raises:
            LLMProviderError: If all providers fail
        """

        self._initialize()
        providers = self.get_all_providers()
        last_error: Exception | None = None

        for provider in providers:
            try:
                return provider.generate(prompt, **kwargs)
            except Exception as e:
                last_error = e
                continue

        raise LLMProviderError(f"All providers failed. Last error: {last_error}")

    async def agenerate(
        self,
        prompt: str,
        **kwargs,
    ):
        """
        Async generate with automatic failover.

        Args:
            prompt: Input prompt
            **kwargs: Additional arguments passed to provider

        Returns:
            LLMResponse from first successful provider

        Raises:
            LLMProviderError: If all providers fail
        """
        self._initialize()
        providers = self.get_all_providers()
        last_error: Exception | None = None

        for provider in providers:
            try:
                result = provider.agenerate(prompt, **kwargs)
                return await _maybe_await(result)
            except Exception as e:
                last_error = e
                continue

        raise LLMProviderError(f"All providers failed. Last error: {last_error}")

    def chat(
        self,
        messages,
        **kwargs,
    ):
        """
        Chat with automatic failover.

        Args:
            messages: List of messages
            **kwargs: Additional arguments passed to provider

        Returns:
            LLMResponse from first successful provider

        Raises:
            LLMProviderError: If all providers fail
        """
        self._initialize()
        providers = self.get_all_providers()
        last_error: Exception | None = None

        for provider in providers:
            try:
                return provider.chat(messages, **kwargs)
            except Exception as e:
                last_error = e
                continue

        raise LLMProviderError(f"All providers failed. Last error: {last_error}")

    async def achat(
        self,
        messages,
        **kwargs,
    ):
        """
        Async chat with automatic failover.

        Args:
            messages: List of messages
            **kwargs: Additional arguments passed to provider

        Returns:
            LLMResponse from first successful provider

        Raises:
            LLMProviderError: If all providers fail
        """
        self._initialize()
        providers = self.get_all_providers()
        last_error: Exception | None = None

        for provider in providers:
            try:
                result = provider.achat(messages, **kwargs)
                return await _maybe_await(result)
            except Exception as e:
                last_error = e
                continue

        raise LLMProviderError(f"All providers failed. Last error: {last_error}")

    def close(self) -> None:
        """Close all providers."""
        if self._primary_provider:
            self._primary_provider.close()
        for provider in self._fallback_providers:
            provider.close()

    async def aclose(self) -> None:
        """Async close all providers."""
        if self._primary_provider:
            await _maybe_await(self._primary_provider.aclose())
        for provider in self._fallback_providers:
            await _maybe_await(provider.aclose())

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        await self.aclose()
