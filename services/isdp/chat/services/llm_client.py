"""
LLM Client for Chat Service.

This module provides a unified LLM client that supports multiple providers
through the shared LLM module, including:
- Local vLLM service
- OpenAI
- Anthropic Claude
- Azure OpenAI
- OpenRouter (100+ models)
- Other OpenAI-compatible APIs

Production Features:
- Retry with exponential backoff for transient failures
- Circuit breaker pattern to prevent cascade failures
- Granular timeout configuration (connect/read/write/pool)
- Detailed error classification
"""

import asyncio
import json
import logging
import os
import sys
import time
import warnings
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, AsyncGenerator, Optional, Union

import httpx

logger = logging.getLogger(__name__)

# Add shared module to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../../../../"))

from shared.llm import (
    GenerationConfig,
    LLMConfig,
    Message,
    MessageRole,
    ProviderType,
    create_provider,
    get_llm_config,
)
from shared.llm.config import (
    AnthropicConfig,
    AzureOpenAIConfig,
    OllamaConfig,
    OpenAICompatibleConfig,
    OpenAIConfig,
    OpenRouterConfig,
)
from shared.llm.factory import ProviderManager
from shared.llm.provider import LLMProvider

from ..config import LLMEngineConfig, LLMProviderType, UnifiedLLMConfig


def build_llm_config_from_unified(config: UnifiedLLMConfig) -> LLMConfig:
    """
    Build a shared LLMConfig from chat service's UnifiedLLMConfig.

    This converts the flat configuration structure used in the chat service
    to the nested structure expected by the shared LLM module.

    Args:
        config: Chat service unified LLM configuration

    Returns:
        LLMConfig for the shared LLM module
    """
    # Map chat service provider types to shared module provider types
    provider_map = {
        LLMProviderType.VLLM: ProviderType.VLLM,
        LLMProviderType.OPENAI: ProviderType.OPENAI,
        LLMProviderType.ANTHROPIC: ProviderType.ANTHROPIC,
        LLMProviderType.AZURE_OPENAI: ProviderType.AZURE_OPENAI,
        LLMProviderType.OPENAI_COMPATIBLE: ProviderType.OPENAI_COMPATIBLE,
        LLMProviderType.OPENROUTER: ProviderType.OPENROUTER,
        LLMProviderType.OLLAMA: ProviderType.OLLAMA,
    }

    # Build provider-specific configs
    openai_config = None
    if config.openai_api_key:
        openai_config = OpenAIConfig(
            api_key=config.openai_api_key,
            model=config.openai_model,
            base_url=config.openai_base_url,
            default_temperature=config.default_temperature,
            default_max_tokens=config.default_max_tokens,
            timeout=config.timeout,
        )

    anthropic_config = None
    if config.anthropic_api_key:
        anthropic_config = AnthropicConfig(
            api_key=config.anthropic_api_key,
            model=config.anthropic_model,
            default_temperature=config.default_temperature,
            default_max_tokens=config.default_max_tokens,
            timeout=config.timeout,
        )

    azure_config = None
    if config.azure_api_key and config.azure_endpoint:
        azure_config = AzureOpenAIConfig(
            api_key=config.azure_api_key,
            endpoint=config.azure_endpoint,
            deployment=config.azure_deployment or "gpt-4o",
            api_version=config.azure_api_version,
            default_temperature=config.default_temperature,
            default_max_tokens=config.default_max_tokens,
            timeout=config.timeout,
        )

    openrouter_config = None
    if config.openrouter_api_key:
        openrouter_config = OpenRouterConfig(
            api_key=config.openrouter_api_key,
            model=config.openrouter_model,
            site_url=config.openrouter_site_url,
            site_name=config.openrouter_site_name,
            default_temperature=config.default_temperature,
            default_max_tokens=config.default_max_tokens,
            timeout=config.timeout,
        )

    compatible_config = None
    if config.compatible_api_key and config.compatible_base_url:
        compatible_config = OpenAICompatibleConfig(
            api_key=config.compatible_api_key,
            base_url=config.compatible_base_url,
            model=config.compatible_model or "default",
            default_temperature=config.default_temperature,
            default_max_tokens=config.default_max_tokens,
            timeout=config.timeout,
        )

    # Ollama config (always create since it has defaults and no API key required)
    ollama_config = OllamaConfig(
        base_url=config.ollama_base_url,
        model=config.ollama_model,
        keep_alive=config.ollama_keep_alive,
        num_ctx=config.ollama_num_ctx,
        num_gpu=config.ollama_num_gpu,
        default_temperature=config.default_temperature,
        default_max_tokens=config.default_max_tokens,
        timeout=config.timeout,
    )

    # Map fallback providers
    fallback_providers = [
        provider_map[p]
        for p in config.fallback_providers
        if p in provider_map and p != LLMProviderType.LEGACY
    ]

    # Determine primary provider
    primary_provider = provider_map.get(config.provider, ProviderType.OPENAI)

    return LLMConfig(
        provider=primary_provider,
        openai=openai_config,
        anthropic=anthropic_config,
        azure_openai=azure_config,
        openrouter=openrouter_config,
        openai_compatible=compatible_config,
        ollama=ollama_config,
        fallback_providers=fallback_providers,
    )


class UnifiedLLMClient:
    """
    Unified LLM client with multi-provider support.

    This client uses the shared LLM module to support multiple providers
    with automatic fallback capabilities.

    Example:
        client = UnifiedLLMClient()

        # Single completion
        response = await client.chat_completion([
            {"role": "system", "content": "You are a helpful assistant."},
            {"role": "user", "content": "Hello!"}
        ])

        # Streaming
        async for chunk in client.chat_completion_stream(messages):
            content = client.extract_content(chunk)
            if content:
                print(content, end="", flush=True)
    """

    def __init__(
        self,
        llm_config: Optional[LLMConfig] = None,
        provider_type: Optional[ProviderType] = None,
    ) -> None:
        """
        Initialize the unified LLM client.

        Args:
            llm_config: Optional LLM configuration. If not provided,
                       loads from environment variables.
            provider_type: Optional explicit provider type to use.
        """
        self._config = llm_config or get_llm_config()
        self._provider_type = provider_type
        self._provider: Optional[LLMProvider] = None
        self._manager: Optional[ProviderManager] = None

        # If fallback providers are configured, use ProviderManager
        if self._config.fallback_providers:
            self._manager = ProviderManager(self._config)
        else:
            self._provider = create_provider(self._config, provider_type)

    async def close(self) -> None:
        """Close the client and cleanup resources."""
        if self._provider:
            await self._provider.aclose()
        if self._manager:
            await self._manager.aclose()

    def _convert_messages(self, messages: list[dict[str, str]]) -> list[Message]:
        """Convert dict messages to Message objects."""
        return [
            Message(
                role=MessageRole(msg.get("role", "user")),
                content=msg.get("content", ""),
                name=msg.get("name"),
            )
            for msg in messages
        ]

    async def chat_completion(
        self,
        messages: list[dict[str, str]],
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
        **kwargs: Any,
    ) -> dict[str, Any]:
        """
        Generate a chat completion.

        Args:
            messages: List of message dictionaries with 'role' and 'content'
            temperature: Optional sampling temperature
            max_tokens: Optional maximum tokens to generate
            **kwargs: Additional provider-specific options

        Returns:
            OpenAI-compatible response dictionary
        """
        converted_messages = self._convert_messages(messages)

        config = GenerationConfig(
            temperature=temperature or 0.7,
            max_tokens=max_tokens,
        )

        if self._manager:
            response = await self._manager.achat(converted_messages, config=config, **kwargs)
        else:
            response = await self._provider.achat(converted_messages, config=config, **kwargs)

        # Convert to OpenAI-compatible format
        return {
            "id": f"chatcmpl-{id(response)}",
            "object": "chat.completion",
            "model": response.model or "unknown",
            "choices": [
                {
                    "index": 0,
                    "message": {
                        "role": "assistant",
                        "content": response.content,
                    },
                    "finish_reason": response.finish_reason or "stop",
                }
            ],
            "usage": {
                "prompt_tokens": response.usage.prompt_tokens if response.usage else 0,
                "completion_tokens": response.usage.completion_tokens if response.usage else 0,
                "total_tokens": response.usage.total_tokens if response.usage else 0,
            },
        }

    async def chat_completion_stream(
        self,
        messages: list[dict[str, str]],
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
        **kwargs: Any,
    ) -> AsyncGenerator[dict[str, Any], None]:
        """
        Stream a chat completion.

        Args:
            messages: List of message dictionaries with 'role' and 'content'
            temperature: Optional sampling temperature
            max_tokens: Optional maximum tokens to generate
            **kwargs: Additional provider-specific options

        Yields:
            OpenAI-compatible streaming chunk dictionaries
        """
        converted_messages = self._convert_messages(messages)

        config = GenerationConfig(
            temperature=temperature or 0.7,
            max_tokens=max_tokens,
        )

        provider = self._manager.get_primary_provider() if self._manager else self._provider
        if provider is None:
            raise RuntimeError("LLM provider not initialized. Check configuration.")

        async for chunk in provider.astream_chat(converted_messages, config=config, **kwargs):
            # Convert to OpenAI-compatible streaming format
            result: dict[str, Any] = {
                "id": "chatcmpl-stream",
                "object": "chat.completion.chunk",
                "model": provider.model,
                "choices": [
                    {
                        "index": 0,
                        "delta": {
                            "content": chunk.content,
                        },
                        "finish_reason": chunk.finish_reason,
                    }
                ],
            }

            # Include usage stats if available (typically in final chunk)
            if chunk.usage:
                result["usage"] = {
                    "prompt_tokens": chunk.usage.prompt_tokens,
                    "completion_tokens": chunk.usage.completion_tokens,
                    "total_tokens": chunk.usage.total_tokens,
                }

            yield result

            if chunk.is_final:
                yield {"done": True}
                break

    def extract_content(self, chunk: dict[str, Any]) -> Optional[str]:
        """Extract content from a streaming chunk."""
        choices = chunk.get("choices") or []
        if not choices:
            return None
        choice = choices[0]
        delta = choice.get("delta") or {}
        if "content" in delta:
            return delta["content"]
        message = choice.get("message") or {}
        return message.get("content")

    @property
    def provider_name(self) -> str:
        """Get the current provider name."""
        if self._manager:
            return self._manager.get_primary_provider().provider_name
        return self._provider.provider_name if self._provider else "unknown"

    @property
    def model(self) -> str:
        """Get the current model name."""
        if self._manager:
            return self._manager.get_primary_provider().model
        return self._provider.model if self._provider else "unknown"


# ============================================================
# Circuit Breaker and Retry Infrastructure for LLMEngineClient
# ============================================================


class LLMCircuitState(Enum):
    """Circuit breaker states for LLM client."""
    CLOSED = "closed"  # Normal operation
    OPEN = "open"  # Failing, reject requests
    HALF_OPEN = "half_open"  # Testing if service recovered


@dataclass
class LLMCircuitBreaker:
    """Thread-safe circuit breaker for LLM API calls."""

    threshold: int = 5  # Failures before opening
    timeout: float = 60.0  # Seconds to wait before half-open
    failure_count: int = 0
    last_failure_time: float = 0.0
    state: LLMCircuitState = LLMCircuitState.CLOSED
    _lock: asyncio.Lock = field(default_factory=asyncio.Lock, repr=False)
    _half_open_allowed: bool = True

    async def record_success(self) -> None:
        """Record a successful request."""
        async with self._lock:
            self.failure_count = 0
            self.state = LLMCircuitState.CLOSED
            self._half_open_allowed = True

    async def record_failure(self) -> None:
        """Record a failed request."""
        async with self._lock:
            self.failure_count += 1
            self.last_failure_time = time.time()
            if self.failure_count >= self.threshold:
                self.state = LLMCircuitState.OPEN
                logger.warning(f"LLM circuit breaker OPEN after {self.failure_count} failures")

    async def can_proceed(self) -> bool:
        """Check if request can proceed."""
        async with self._lock:
            if self.state == LLMCircuitState.CLOSED:
                return True

            if self.state == LLMCircuitState.OPEN:
                if time.time() - self.last_failure_time >= self.timeout:
                    self.state = LLMCircuitState.HALF_OPEN
                    self._half_open_allowed = True
                    logger.info("LLM circuit breaker entering HALF_OPEN state")
                    return True
                return False

            # HALF_OPEN: allow one test request
            if self._half_open_allowed:
                self._half_open_allowed = False
                return True
            return False


class LLMClientError(Exception):
    """Base exception for LLM client errors."""

    def __init__(self, message: str, status_code: int = 0, retryable: bool = False):
        super().__init__(message)
        self.status_code = status_code
        self.retryable = retryable


class LLMServiceUnavailable(LLMClientError):
    """Raised when LLM service is unavailable (circuit open)."""
    pass


class LLMRateLimitError(LLMClientError):
    """Raised on HTTP 429 rate limit."""
    pass


class LLMEngineClient:
    """
    Legacy HTTP client for LLM engine (OpenAI-compatible).

    .. deprecated::
        ``LLMEngineClient`` is deprecated and will be removed in a future
        release.  Use ``UnifiedLLMClient`` with an appropriate provider
        (e.g., ``ProviderType.VLLM`` or ``ProviderType.OPENAI_COMPATIBLE``)
        for all new integrations.  Set ``use_unified_llm=True`` in chat
        service configuration to migrate.

    Production Features:
    - Retry with exponential backoff (transient failures)
    - Circuit breaker to prevent cascade failures
    - Granular timeout configuration
    - Detailed error classification
    """

    def __init__(self, config: LLMEngineConfig) -> None:
        warnings.warn(
            "LLMEngineClient is deprecated. Migrate to UnifiedLLMClient by "
            "setting use_unified_llm=True in service configuration.",
            DeprecationWarning,
            stacklevel=2,
        )
        self._config = config
        # Granular timeout: connect=5s, read=config.timeout, write=10s, pool=30s
        timeout = httpx.Timeout(
            connect=5.0,
            read=config.timeout,
            write=10.0,
            pool=30.0,
        )
        self._client = httpx.AsyncClient(timeout=timeout)
        self._circuit_breaker = LLMCircuitBreaker(
            threshold=config.max_retries + 2,  # Allow some failures before opening
            timeout=60.0,
        )

    async def close(self) -> None:
        await self._client.aclose()

    async def _retry_with_backoff(
        self,
        operation: str,
        coro_factory,
        max_retries: int = 3,
        initial_delay: float = 0.5,
        max_delay: float = 30.0,
    ):
        """Execute operation with retry and circuit breaker protection."""
        # Check circuit breaker first
        if not await self._circuit_breaker.can_proceed():
            raise LLMServiceUnavailable(
                f"LLM service unavailable (circuit open): {self._config.base_url}",
                status_code=503,
            )

        last_exception = None
        for attempt in range(max_retries):
            try:
                result = await coro_factory()
                await self._circuit_breaker.record_success()
                return result

            except httpx.TimeoutException as e:
                last_exception = LLMClientError(
                    f"Timeout during {operation}: {e}",
                    status_code=408,
                    retryable=True,
                )
            except httpx.ConnectError as e:
                last_exception = LLMClientError(
                    f"Connection failed to {self._config.base_url}: {e}",
                    status_code=503,
                    retryable=True,
                )
            except httpx.HTTPStatusError as e:
                status = e.response.status_code
                if status == 429:
                    # Rate limit - retry with longer delay
                    last_exception = LLMRateLimitError(
                        f"Rate limited by LLM service",
                        status_code=429,
                        retryable=True,
                    )
                elif status >= 500:
                    # Server error - retryable
                    last_exception = LLMClientError(
                        f"LLM server error {status}: {e.response.text[:200]}",
                        status_code=status,
                        retryable=True,
                    )
                else:
                    # Client error (4xx except 429) - not retryable
                    await self._circuit_breaker.record_failure()
                    raise LLMClientError(
                        f"LLM request error {status}: {e.response.text[:200]}",
                        status_code=status,
                        retryable=False,
                    )

            # Record failure and maybe retry
            await self._circuit_breaker.record_failure()

            if attempt < max_retries - 1 and last_exception and last_exception.retryable:
                delay = min(initial_delay * (2 ** attempt), max_delay)
                logger.warning(
                    f"LLM {operation} retry {attempt + 1}/{max_retries} after {delay:.1f}s: {last_exception}"
                )
                await asyncio.sleep(delay)

        # All retries exhausted
        raise last_exception or LLMClientError("All retries failed", retryable=False)

    async def chat_completion(
        self,
        messages: list[dict[str, str]],
    ) -> dict[str, Any]:
        """Chat completion with retry and circuit breaker protection."""
        payload = {
            "messages": messages,
            "stream": False,
        }
        if self._config.model:
            payload["model"] = self._config.model

        async def _do_request():
            response = await self._client.post(
                f"{self._config.base_url}/v1/chat/completions",
                json=payload,
            )
            response.raise_for_status()
            return response.json()

        return await self._retry_with_backoff(
            "chat_completion",
            _do_request,
            max_retries=self._config.max_retries,
        )

    async def chat_completion_stream(
        self,
        messages: list[dict[str, str]],
    ) -> AsyncGenerator[dict[str, Any], None]:
        """Streaming chat completion with circuit breaker protection.

        Note: Stream operations don't use retry (partial responses can't be retried).
        Circuit breaker still applies to prevent cascade failures.
        """
        # Check circuit breaker before starting stream
        if not await self._circuit_breaker.can_proceed():
            raise LLMServiceUnavailable(
                f"LLM service unavailable (circuit open): {self._config.base_url}",
                status_code=503,
            )

        payload = {
            "messages": messages,
            "stream": True,
        }
        if self._config.model:
            payload["model"] = self._config.model

        chunk_count = 0
        try:
            async with self._client.stream(
                "POST",
                f"{self._config.base_url}/v1/chat/completions",
                json=payload,
            ) as response:
                response.raise_for_status()
                await self._circuit_breaker.record_success()

                async for line in response.aiter_lines():
                    if not line:
                        continue
                    if not line.startswith("data:"):
                        continue

                    data = line[len("data:") :].strip()
                    if data == "[DONE]":
                        yield {"done": True}
                        break

                    try:
                        parsed = json.loads(data)
                        chunk_count += 1
                        yield parsed
                    except json.JSONDecodeError as e:
                        logger.warning(f"Failed to parse LLM chunk {chunk_count}: {e}")
                        continue

        except httpx.TimeoutException as e:
            await self._circuit_breaker.record_failure()
            logger.error(f"LLM stream timeout after {chunk_count} chunks: {e}")
            raise LLMClientError(f"Stream timeout: {e}", status_code=408, retryable=False)
        except httpx.ConnectError as e:
            await self._circuit_breaker.record_failure()
            raise LLMClientError(f"Stream connection failed: {e}", status_code=503, retryable=False)
        except httpx.HTTPStatusError as e:
            await self._circuit_breaker.record_failure()
            raise LLMClientError(
                f"Stream HTTP error {e.response.status_code}",
                status_code=e.response.status_code,
                retryable=False,
            )

    def extract_content(self, chunk: dict[str, Any]) -> Optional[str]:
        choices = chunk.get("choices") or []
        if not choices:
            return None
        choice = choices[0]
        delta = choice.get("delta") or {}
        if "content" in delta:
            return delta["content"]
        message = choice.get("message") or {}
        return message.get("content")


def create_llm_client(
    use_unified: bool = True,
    legacy_config: Optional[LLMEngineConfig] = None,
    llm_config: Optional[LLMConfig] = None,
    unified_config: Optional[UnifiedLLMConfig] = None,
    provider_type: Optional[ProviderType] = None,
) -> Union[UnifiedLLMClient, LLMEngineClient]:
    """
    Factory function to create an LLM client.

    Args:
        use_unified: If True, use the UnifiedLLMClient with multi-provider support.
                    If False, use the legacy HTTP-based client.
        legacy_config: Configuration for the legacy HTTP client
        llm_config: Shared LLM module configuration for the unified client
        unified_config: Chat service UnifiedLLMConfig (will be converted to LLMConfig)
        provider_type: Explicit provider type for the unified client

    Returns:
        LLMEngineClient or UnifiedLLMClient instance

    Example:
        # Use legacy HTTP client
        client = create_llm_client(use_unified=False, legacy_config=settings.llm_engine)

        # Use unified client with chat service config
        client = create_llm_client(use_unified=True, unified_config=settings.llm)

        # Use unified client with shared LLM config
        client = create_llm_client(use_unified=True, llm_config=get_llm_config())
    """
    if use_unified:
        # Convert chat service config to shared LLM config if provided
        if unified_config is not None:
            llm_config = build_llm_config_from_unified(unified_config)
        return UnifiedLLMClient(llm_config, provider_type)
    else:
        if legacy_config is None:
            raise ValueError("legacy_config is required when use_unified=False")
        logger.warning(
            "Using deprecated LLMEngineClient. Set use_unified_llm=True "
            "in service configuration to migrate to UnifiedLLMClient."
        )
        return LLMEngineClient(legacy_config)
