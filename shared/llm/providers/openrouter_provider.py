"""
OpenRouter Provider Implementation.

OpenRouter provides unified access to 100+ AI models through a single API,
including OpenAI, Anthropic, Google, Meta, and many more.

Documentation: https://openrouter.ai/docs
"""

import time
from collections.abc import AsyncIterator, Iterator
from datetime import datetime
from typing import Any, Dict, List, Optional

import httpx

from shared.llm.config import OpenRouterConfig
from shared.llm.provider import (AuthenticationError, GenerationConfig,
                                 LLMProvider, LLMProviderError, LLMResponse,
                                 Message, MessageRole, ProviderCapabilities,
                                 RateLimitError, StreamChunk, UsageStats)


class OpenRouterProvider(LLMProvider):
    """
    Provider for OpenRouter unified API.

    Supports 100+ models from various providers through a single API:
    - OpenAI: gpt-4o, gpt-4o-mini, o1-preview, o1-mini
    - Anthropic: claude-3.5-sonnet, claude-3-opus, claude-3-haiku
    - Google: gemini-pro, gemini-1.5-pro, gemini-1.5-flash
    - Meta: llama-3.1-70b, llama-3.1-405b
    - Mistral: mistral-large, mistral-medium
    - And many more...

    Example:
        config = OpenRouterConfig(
            api_key="sk-or-v1-...",
            model="anthropic/claude-3.5-sonnet",
        )
        provider = OpenRouterProvider(config)

        response = provider.generate("What is the capital of France?")

        # Streaming
        for chunk in provider.stream("Tell me a story"):
            print(chunk.content, end="", flush=True)

    Model naming convention:
        provider/model-name
        Examples:
        - openai/gpt-4o
        - anthropic/claude-3-opus
        - google/gemini-pro
        - meta-llama/llama-3.1-70b-instruct
    """

    # Popular models available on OpenRouter
    POPULAR_MODELS = {
        # OpenAI
        "openai/gpt-4o": {"context": 128000, "vision": True},
        "openai/gpt-4o-mini": {"context": 128000, "vision": True},
        "openai/o1-preview": {"context": 128000, "vision": False},
        "openai/o1-mini": {"context": 128000, "vision": False},
        # Anthropic
        "anthropic/claude-3.5-sonnet": {"context": 200000, "vision": True},
        "anthropic/claude-3-opus": {"context": 200000, "vision": True},
        "anthropic/claude-3-haiku": {"context": 200000, "vision": True},
        # Google
        "google/gemini-pro-1.5": {"context": 1000000, "vision": True},
        "google/gemini-flash-1.5": {"context": 1000000, "vision": True},
        # Meta
        "meta-llama/llama-3.1-405b-instruct": {"context": 131072, "vision": False},
        "meta-llama/llama-3.1-70b-instruct": {"context": 131072, "vision": False},
        # Mistral
        "mistralai/mistral-large": {"context": 128000, "vision": False},
        # Qwen
        "qwen/qwen-2.5-72b-instruct": {"context": 32768, "vision": False},
        # DeepSeek
        "deepseek/deepseek-chat": {"context": 64000, "vision": False},
    }

    def __init__(self, config: OpenRouterConfig):
        """Initialize OpenRouter provider."""
        super().__init__(model=config.model)
        self._config = config
        self._api_key = config.api_key.get_secret_value()
        self._base_url = config.base_url
        self._timeout = config.timeout

        self._default_config = GenerationConfig(
            temperature=config.default_temperature,
            max_tokens=config.default_max_tokens,
        )

        self._sync_client: httpx.Client | None = None
        self._async_client: httpx.AsyncClient | None = None

    @property
    def provider_name(self) -> str:
        return "openrouter"

    @property
    def capabilities(self) -> ProviderCapabilities:
        # Get model info if available
        model_info = self.POPULAR_MODELS.get(self._model, {})
        return ProviderCapabilities(
            streaming=True,
            function_calling=True,
            vision=model_info.get("vision", False),
            embeddings=False,
            json_mode=True,
            system_messages=True,
            max_context_length=model_info.get("context", 128000),
        )

    def _get_headers(self) -> dict[str, str]:
        """Get request headers with OpenRouter-specific fields."""
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self._api_key}",
        }

        # Add optional OpenRouter headers
        if self._config.site_url:
            headers["HTTP-Referer"] = self._config.site_url
        if self._config.site_name:
            headers["X-Title"] = self._config.site_name

        return headers

    def _get_sync_client(self) -> httpx.Client:
        if self._sync_client is None:
            self._sync_client = httpx.Client(
                base_url=self._base_url,
                headers=self._get_headers(),
                timeout=self._timeout,
            )
        return self._sync_client

    def _get_async_client(self) -> httpx.AsyncClient:
        if self._async_client is None:
            self._async_client = httpx.AsyncClient(
                base_url=self._base_url,
                headers=self._get_headers(),
                timeout=self._timeout,
            )
        return self._async_client

    def _build_request_body(
        self,
        messages: list[Message],
        config: GenerationConfig,
        stream: bool = False,
    ) -> dict[str, Any]:
        """Build request body for OpenRouter API."""
        body: dict[str, Any] = {
            "model": self._model,
            "messages": [msg.to_dict() for msg in messages],
            "stream": stream,
        }

        # Add generation parameters
        if config.temperature is not None:
            body["temperature"] = config.temperature
        if config.max_tokens is not None:
            body["max_tokens"] = config.max_tokens
        if config.top_p is not None:
            body["top_p"] = config.top_p
        if config.frequency_penalty != 0.0:
            body["frequency_penalty"] = config.frequency_penalty
        if config.presence_penalty != 0.0:
            body["presence_penalty"] = config.presence_penalty
        if config.stop:
            body["stop"] = config.stop
        if config.seed is not None:
            body["seed"] = config.seed
        if config.response_format:
            body["response_format"] = config.response_format
        if config.tools:
            body["tools"] = config.tools
        if config.tool_choice:
            body["tool_choice"] = config.tool_choice

        # Add OpenRouter-specific options
        if self._config.provider_preferences is not None:
            body["provider"] = self._config.provider_preferences

        return body

    def _handle_error(self, response: httpx.Response) -> None:
        """Handle error responses from OpenRouter."""
        if response.status_code == 401:
            raise AuthenticationError(
                "Invalid API key",
                provider=self.provider_name,
                status_code=401,
            )
        if response.status_code == 429:
            raise RateLimitError(
                "Rate limit exceeded",
                provider=self.provider_name,
                status_code=429,
            )
        if response.status_code == 402:
            raise LLMProviderError(
                "Insufficient credits",
                provider=self.provider_name,
                status_code=402,
            )
        if response.status_code >= 400:
            error_msg = "OpenRouter API error"
            try:
                error_data = response.json()
                if "error" in error_data:
                    error_msg = error_data["error"].get("message", error_msg)
            except Exception:
                pass
            raise LLMProviderError(
                f"{error_msg}: {response.status_code}",
                provider=self.provider_name,
                status_code=response.status_code,
                response_body=response.text,
            )

    def _parse_response(self, response_data: dict[str, Any], latency_ms: float) -> LLMResponse:
        """Parse OpenRouter API response."""
        choice = response_data.get("choices", [{}])[0]
        message = choice.get("message", {})

        usage_data = response_data.get("usage", {})
        usage = UsageStats(
            prompt_tokens=usage_data.get("prompt_tokens", 0),
            completion_tokens=usage_data.get("completion_tokens", 0),
            total_tokens=usage_data.get("total_tokens", 0),
        )

        return LLMResponse(
            content=message.get("content", ""),
            finish_reason=choice.get("finish_reason"),
            model=response_data.get("model", self._model),
            usage=usage,
            function_call=message.get("function_call"),
            tool_calls=message.get("tool_calls"),
            raw_response=response_data,
            created_at=datetime.now(),
            provider=self.provider_name,
            latency_ms=latency_ms,
        )

    def _messages_from_prompt(self, prompt: str) -> list[Message]:
        return [Message(role=MessageRole.USER, content=prompt)]

    # Synchronous methods
    def generate(
        self,
        prompt: str,
        config: GenerationConfig | None = None,
        **kwargs: Any,
    ) -> LLMResponse:
        messages = self._messages_from_prompt(prompt)
        return self.chat(messages, config, **kwargs)

    def chat(
        self,
        messages: list[Message],
        config: GenerationConfig | None = None,
        **kwargs: Any,
    ) -> LLMResponse:
        self.validate_messages(messages)
        merged_config = self._merge_config(config)

        body = self._build_request_body(messages, merged_config, stream=False)
        body.update(kwargs)

        client = self._get_sync_client()
        start_time = time.perf_counter()

        response = client.post("/chat/completions", json=body)
        latency_ms = (time.perf_counter() - start_time) * 1000

        self._handle_error(response)
        return self._parse_response(response.json(), latency_ms)

    def stream(
        self,
        prompt: str,
        config: GenerationConfig | None = None,
        **kwargs: Any,
    ) -> Iterator[StreamChunk]:
        messages = self._messages_from_prompt(prompt)
        yield from self.stream_chat(messages, config, **kwargs)

    def stream_chat(
        self,
        messages: list[Message],
        config: GenerationConfig | None = None,
        **kwargs: Any,
    ) -> Iterator[StreamChunk]:
        self.validate_messages(messages)
        merged_config = self._merge_config(config)

        body = self._build_request_body(messages, merged_config, stream=True)
        body.update(kwargs)

        client = self._get_sync_client()

        with client.stream("POST", "/chat/completions", json=body) as response:
            self._handle_error(response)

            for line in response.iter_lines():
                if not line or line.startswith(":"):
                    continue

                if line.startswith("data: "):
                    data = line[6:]
                    if data == "[DONE]":
                        yield StreamChunk(is_final=True)
                        break

                    import json

                    try:
                        chunk_data = json.loads(data)
                        choice = chunk_data.get("choices", [{}])[0]
                        delta = choice.get("delta", {})

                        # Extract usage if present (sent in final chunk)
                        usage = None
                        usage_data = chunk_data.get("usage")
                        if usage_data:
                            usage = UsageStats(
                                prompt_tokens=usage_data.get("prompt_tokens", 0),
                                completion_tokens=usage_data.get("completion_tokens", 0),
                                total_tokens=usage_data.get("total_tokens", 0),
                            )

                        yield StreamChunk(
                            content=delta.get("content", ""),
                            finish_reason=choice.get("finish_reason"),
                            function_call=delta.get("function_call"),
                            tool_calls=delta.get("tool_calls"),
                            is_final=choice.get("finish_reason") is not None,
                            usage=usage,
                        )
                    except json.JSONDecodeError:
                        continue

    # Async methods
    async def agenerate(
        self,
        prompt: str,
        config: GenerationConfig | None = None,
        **kwargs: Any,
    ) -> LLMResponse:
        messages = self._messages_from_prompt(prompt)
        return await self.achat(messages, config, **kwargs)

    async def achat(
        self,
        messages: list[Message],
        config: GenerationConfig | None = None,
        **kwargs: Any,
    ) -> LLMResponse:
        self.validate_messages(messages)
        merged_config = self._merge_config(config)

        body = self._build_request_body(messages, merged_config, stream=False)
        body.update(kwargs)

        client = self._get_async_client()
        start_time = time.perf_counter()

        response = await client.post("/chat/completions", json=body)
        latency_ms = (time.perf_counter() - start_time) * 1000

        self._handle_error(response)
        return self._parse_response(response.json(), latency_ms)

    async def astream(
        self,
        prompt: str,
        config: GenerationConfig | None = None,
        **kwargs: Any,
    ) -> AsyncIterator[StreamChunk]:
        messages = self._messages_from_prompt(prompt)
        async for chunk in self.astream_chat(messages, config, **kwargs):
            yield chunk

    async def astream_chat(
        self,
        messages: list[Message],
        config: GenerationConfig | None = None,
        **kwargs: Any,
    ) -> AsyncIterator[StreamChunk]:
        self.validate_messages(messages)
        merged_config = self._merge_config(config)

        body = self._build_request_body(messages, merged_config, stream=True)
        body.update(kwargs)

        client = self._get_async_client()

        async with client.stream("POST", "/chat/completions", json=body) as response:
            self._handle_error(response)

            async for line in response.aiter_lines():
                if not line or line.startswith(":"):
                    continue

                if line.startswith("data: "):
                    data = line[6:]
                    if data == "[DONE]":
                        yield StreamChunk(is_final=True)
                        break

                    import json

                    try:
                        chunk_data = json.loads(data)
                        choice = chunk_data.get("choices", [{}])[0]
                        delta = choice.get("delta", {})

                        # Extract usage if present (sent in final chunk)
                        usage = None
                        usage_data = chunk_data.get("usage")
                        if usage_data:
                            usage = UsageStats(
                                prompt_tokens=usage_data.get("prompt_tokens", 0),
                                completion_tokens=usage_data.get("completion_tokens", 0),
                                total_tokens=usage_data.get("total_tokens", 0),
                            )

                        yield StreamChunk(
                            content=delta.get("content", ""),
                            finish_reason=choice.get("finish_reason"),
                            function_call=delta.get("function_call"),
                            tool_calls=delta.get("tool_calls"),
                            is_final=choice.get("finish_reason") is not None,
                            usage=usage,
                        )
                    except json.JSONDecodeError:
                        continue

    def close(self) -> None:
        if self._sync_client:
            self._sync_client.close()
            self._sync_client = None

    async def aclose(self) -> None:
        if self._async_client:
            await self._async_client.aclose()
            self._async_client = None

    # OpenRouter-specific methods
    def list_models(self) -> list[dict[str, Any]]:
        """
        List available models on OpenRouter.

        Returns:
            List of model information dictionaries
        """
        client = self._get_sync_client()
        response = client.get("/models")
        self._handle_error(response)
        return response.json().get("data", [])

    async def alist_models(self) -> list[dict[str, Any]]:
        """
        Async list available models on OpenRouter.

        Returns:
            List of model information dictionaries
        """
        client = self._get_async_client()
        response = await client.get("/models")
        self._handle_error(response)
        return response.json().get("data", [])

    def get_generation_stats(self, generation_id: str) -> dict[str, Any]:
        """
        Get generation statistics for a specific request.

        Args:
            generation_id: The generation ID from a response

        Returns:
            Generation statistics including costs
        """
        client = self._get_sync_client()
        response = client.get(f"/generation?id={generation_id}")
        self._handle_error(response)
        return response.json()

    async def aget_generation_stats(self, generation_id: str) -> dict[str, Any]:
        """
        Async get generation statistics.

        Args:
            generation_id: The generation ID from a response

        Returns:
            Generation statistics including costs
        """
        client = self._get_async_client()
        response = await client.get(f"/generation?id={generation_id}")
        self._handle_error(response)
        return response.json()
