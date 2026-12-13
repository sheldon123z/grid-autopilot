"""
Remote API Provider Implementations.

This module provides LLM providers for various remote APIs:
- OpenAI API
- Anthropic Claude API
- Azure OpenAI Service
- Generic OpenAI-compatible APIs (DeepSeek, Moonshot, etc.)
"""

import json
import time
from collections.abc import AsyncIterator, Iterator
from datetime import datetime
from typing import Any, Dict, List, Optional

import httpx

from shared.llm.config import (AnthropicConfig, AzureOpenAIConfig,
                               OpenAICompatibleConfig, OpenAIConfig)
from shared.llm.provider import (GenerationConfig, InvalidRequestError,
                                 LLMProvider, LLMResponse, Message,
                                 MessageRole, ProviderCapabilities,
                                 StreamChunk, UsageStats)
from shared.llm.providers.http_client_mixin import (HTTPClientMixin,
                                                    OpenAIFormatMixin,
                                                    StandardErrorHandler)


class OpenAIProvider(LLMProvider, HTTPClientMixin, OpenAIFormatMixin, StandardErrorHandler):
    """
    Provider for OpenAI API.

    Supports GPT-4o, GPT-4o-mini, o1-preview, o1-mini, and other OpenAI models.

    Example:
        config = OpenAIConfig(
            api_key="sk-...",
            model="gpt-4o",
        )
        provider = OpenAIProvider(config)
        response = provider.generate("What is the capital of France?")
    """

    def __init__(self, config: OpenAIConfig):
        """Initialize OpenAI provider."""
        super().__init__(model=config.model)
        self._config = config
        self._api_key = config.api_key.get_secret_value()
        self._base_url_str = config.base_url or "https://api.openai.com/v1"
        self._organization = config.organization
        self._timeout_val = config.timeout

        self._default_config = GenerationConfig(
            temperature=config.default_temperature,
            max_tokens=config.default_max_tokens,
        )

        self._sync_client: httpx.Client | None = None
        self._async_client: httpx.AsyncClient | None = None

    @property
    def provider_name(self) -> str:
        return "openai"

    @property
    def _timeout(self) -> float:
        return self._timeout_val

    @property
    def capabilities(self) -> ProviderCapabilities:
        is_o1 = self._model.startswith("o1")
        return ProviderCapabilities(
            streaming=not is_o1,
            function_calling=not is_o1,
            vision="vision" in self._model or self._model in ("gpt-4o", "gpt-4o-mini"),
            embeddings=False,
            json_mode=True,
            system_messages=not is_o1,
            max_context_length=128000 if "gpt-4" in self._model else 16385,
        )

    def _get_base_url(self) -> str:
        return self._base_url_str

    def _get_headers(self) -> dict[str, str]:
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self._api_key}",
        }
        if self._organization:
            headers["OpenAI-Organization"] = self._organization
        return headers

    def _build_request_body(
        self,
        messages: list[Message],
        config: GenerationConfig,
        stream: bool = False,
    ) -> dict[str, Any]:
        """Build request body for OpenAI API."""
        body: dict[str, Any] = {
            "model": self._model,
            "messages": [msg.to_dict() for msg in messages],
            "stream": stream,
        }

        is_o1 = self._model.startswith("o1")

        if not is_o1:
            if config.temperature is not None:
                body["temperature"] = config.temperature
            if config.top_p is not None:
                body["top_p"] = config.top_p
            if config.frequency_penalty != 0.0:
                body["frequency_penalty"] = config.frequency_penalty
            if config.presence_penalty != 0.0:
                body["presence_penalty"] = config.presence_penalty

        if config.max_tokens is not None:
            body["max_tokens"] = config.max_tokens
        if config.stop:
            body["stop"] = config.stop
        if config.seed is not None:
            body["seed"] = config.seed
        if config.n != 1:
            body["n"] = config.n
        if config.response_format:
            body["response_format"] = config.response_format
        if config.tools and not is_o1:
            body["tools"] = config.tools
        if config.tool_choice and not is_o1:
            body["tool_choice"] = config.tool_choice

        return body

    def _handle_error(self, response: httpx.Response) -> None:
        self._handle_http_error(response)

    def _parse_response(self, response_data: dict[str, Any], latency_ms: float) -> LLMResponse:
        return self._parse_openai_response(response_data, latency_ms)

    # Synchronous methods
    def generate(
        self,
        prompt: str,
        config: GenerationConfig | None = None,
        **kwargs: Any,
    ) -> LLMResponse:
        return self.chat(self._messages_from_prompt(prompt), config, **kwargs)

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
        yield from self.stream_chat(self._messages_from_prompt(prompt), config, **kwargs)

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
            yield from self._iter_openai_stream(response)

    # Async methods
    async def agenerate(
        self,
        prompt: str,
        config: GenerationConfig | None = None,
        **kwargs: Any,
    ) -> LLMResponse:
        return await self.achat(self._messages_from_prompt(prompt), config, **kwargs)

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
        async for chunk in self.astream_chat(self._messages_from_prompt(prompt), config, **kwargs):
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
            async for chunk in self._aiter_openai_stream(response):
                yield chunk


class AnthropicProvider(LLMProvider, HTTPClientMixin, StandardErrorHandler):
    """
    Provider for Anthropic Claude API.

    Supports Claude 3.5 Sonnet, Claude 3 Opus, Claude 3 Haiku, etc.

    Example:
        config = AnthropicConfig(
            api_key="sk-ant-...",
            model="claude-sonnet-4-20250514",
        )
        provider = AnthropicProvider(config)
        response = provider.generate("What is the capital of France?")
    """

    def __init__(self, config: AnthropicConfig):
        """Initialize Anthropic provider."""
        super().__init__(model=config.model)
        self._config = config
        self._api_key = config.api_key.get_secret_value()
        self._base_url_str = config.base_url or "https://api.anthropic.com"
        self._timeout_val = config.timeout

        self._default_config = GenerationConfig(
            temperature=config.default_temperature,
            max_tokens=config.default_max_tokens,
        )

        self._sync_client: httpx.Client | None = None
        self._async_client: httpx.AsyncClient | None = None

    @property
    def provider_name(self) -> str:
        return "anthropic"

    @property
    def _timeout(self) -> float:
        return self._timeout_val

    @property
    def capabilities(self) -> ProviderCapabilities:
        return ProviderCapabilities(
            streaming=True,
            function_calling=True,
            vision=True,
            embeddings=False,
            json_mode=True,
            system_messages=True,
            max_context_length=200000,
        )

    def _get_base_url(self) -> str:
        return self._base_url_str

    def _get_headers(self) -> dict[str, str]:
        return {
            "Content-Type": "application/json",
            "x-api-key": self._api_key,
            "anthropic-version": "2023-06-01",
        }

    def _get_error_prefix(self) -> str:
        return "Anthropic"

    def _convert_messages(self, messages: list[Message]) -> tuple[str | None, list[dict[str, Any]]]:
        """Convert messages to Anthropic format, extracting system message."""
        system_prompt = None
        converted = []

        for msg in messages:
            if msg.role == MessageRole.SYSTEM:
                system_prompt = msg.content
            else:
                role = "user" if msg.role == MessageRole.USER else "assistant"
                converted.append({"role": role, "content": msg.content})

        return system_prompt, converted

    def _build_request_body(
        self,
        messages: list[Message],
        config: GenerationConfig,
        stream: bool = False,
    ) -> dict[str, Any]:
        """Build request body for Anthropic API."""
        system_prompt, converted_messages = self._convert_messages(messages)

        body: dict[str, Any] = {
            "model": self._model,
            "messages": converted_messages,
            "max_tokens": config.max_tokens or 4096,
            "stream": stream,
        }

        if system_prompt:
            body["system"] = system_prompt
        if config.temperature is not None:
            body["temperature"] = config.temperature
        if config.top_p is not None:
            body["top_p"] = config.top_p
        if config.top_k is not None:
            body["top_k"] = config.top_k
        if config.stop:
            body["stop_sequences"] = config.stop
        if config.tools:
            body["tools"] = config.tools
        if config.tool_choice:
            body["tool_choice"] = config.tool_choice

        return body

    def _handle_error(self, response: httpx.Response) -> None:
        self._handle_http_error(response)

    def _parse_response(self, response_data: dict[str, Any], latency_ms: float) -> LLMResponse:
        """Parse Anthropic API response."""
        content_blocks = response_data.get("content", [])
        text_content = ""
        tool_calls = []

        for block in content_blocks:
            if block.get("type") == "text":
                text_content += block.get("text", "")
            elif block.get("type") == "tool_use":
                tool_calls.append(block)

        usage_data = response_data.get("usage", {})
        usage = UsageStats(
            prompt_tokens=usage_data.get("input_tokens", 0),
            completion_tokens=usage_data.get("output_tokens", 0),
            total_tokens=usage_data.get("input_tokens", 0) + usage_data.get("output_tokens", 0),
        )

        return LLMResponse(
            content=text_content,
            finish_reason=response_data.get("stop_reason"),
            model=response_data.get("model", self._model),
            usage=usage,
            tool_calls=tool_calls if tool_calls else None,
            raw_response=response_data,
            created_at=datetime.now(),
            provider=self.provider_name,
            latency_ms=latency_ms,
        )

    def _messages_from_prompt(self, prompt: str) -> list[Message]:
        return [Message(role=MessageRole.USER, content=prompt)]

    def _parse_anthropic_stream_event(self, event_data: dict[str, Any]) -> StreamChunk | None:
        """Parse a single Anthropic SSE event."""
        event_type = event_data.get("type")

        if event_type == "content_block_delta":
            delta = event_data.get("delta", {})
            if delta.get("type") == "text_delta":
                return StreamChunk(content=delta.get("text", ""), is_final=False)
        elif event_type == "message_stop":
            return StreamChunk(is_final=True)
        elif event_type == "message_delta":
            return StreamChunk(
                finish_reason=event_data.get("delta", {}).get("stop_reason"),
                is_final=True,
            )

        return None

    def _iter_anthropic_stream(self, response: httpx.Response) -> Iterator[StreamChunk]:
        """Iterate over Anthropic SSE stream."""
        for line in response.iter_lines():
            if not line or not line.startswith("data: "):
                continue

            try:
                event_data = json.loads(line[6:])
                chunk = self._parse_anthropic_stream_event(event_data)
                if chunk is not None:
                    yield chunk
                    if chunk.is_final:
                        break
            except json.JSONDecodeError:
                continue

    async def _aiter_anthropic_stream(self, response: httpx.Response) -> AsyncIterator[StreamChunk]:
        """Iterate over Anthropic SSE stream (async)."""
        async for line in response.aiter_lines():
            if not line or not line.startswith("data: "):
                continue

            try:
                event_data = json.loads(line[6:])
                chunk = self._parse_anthropic_stream_event(event_data)
                if chunk is not None:
                    yield chunk
                    if chunk.is_final:
                        break
            except json.JSONDecodeError:
                continue

    # Synchronous methods
    def generate(
        self,
        prompt: str,
        config: GenerationConfig | None = None,
        **kwargs: Any,
    ) -> LLMResponse:
        return self.chat(self._messages_from_prompt(prompt), config, **kwargs)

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

        response = client.post("/v1/messages", json=body)
        latency_ms = (time.perf_counter() - start_time) * 1000

        self._handle_error(response)
        return self._parse_response(response.json(), latency_ms)

    def stream(
        self,
        prompt: str,
        config: GenerationConfig | None = None,
        **kwargs: Any,
    ) -> Iterator[StreamChunk]:
        yield from self.stream_chat(self._messages_from_prompt(prompt), config, **kwargs)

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

        with client.stream("POST", "/v1/messages", json=body) as response:
            self._handle_error(response)
            yield from self._iter_anthropic_stream(response)

    # Async methods
    async def agenerate(
        self,
        prompt: str,
        config: GenerationConfig | None = None,
        **kwargs: Any,
    ) -> LLMResponse:
        return await self.achat(self._messages_from_prompt(prompt), config, **kwargs)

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

        response = await client.post("/v1/messages", json=body)
        latency_ms = (time.perf_counter() - start_time) * 1000

        self._handle_error(response)
        return self._parse_response(response.json(), latency_ms)

    async def astream(
        self,
        prompt: str,
        config: GenerationConfig | None = None,
        **kwargs: Any,
    ) -> AsyncIterator[StreamChunk]:
        async for chunk in self.astream_chat(self._messages_from_prompt(prompt), config, **kwargs):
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

        async with client.stream("POST", "/v1/messages", json=body) as response:
            self._handle_error(response)
            async for chunk in self._aiter_anthropic_stream(response):
                yield chunk


class AzureOpenAIProvider(LLMProvider, HTTPClientMixin, OpenAIFormatMixin, StandardErrorHandler):
    """
    Provider for Azure OpenAI Service.

    Example:
        config = AzureOpenAIConfig(
            api_key="...",
            endpoint="https://myresource.openai.azure.com",
            deployment_name="gpt-4o",
        )
        provider = AzureOpenAIProvider(config)
        response = provider.generate("What is the capital of France?")
    """

    def __init__(self, config: AzureOpenAIConfig):
        """Initialize Azure OpenAI provider."""
        super().__init__(model=config.deployment_name)
        self._config = config
        self._api_key = config.api_key.get_secret_value()
        self._endpoint = config.endpoint
        self._deployment = config.deployment_name
        self._api_version = config.api_version
        self._timeout_val = config.timeout

        self._default_config = GenerationConfig(
            temperature=config.default_temperature,
            max_tokens=config.default_max_tokens,
        )

        self._sync_client: httpx.Client | None = None
        self._async_client: httpx.AsyncClient | None = None

    @property
    def provider_name(self) -> str:
        return "azure_openai"

    @property
    def _timeout(self) -> float:
        return self._timeout_val

    @property
    def capabilities(self) -> ProviderCapabilities:
        return ProviderCapabilities(
            streaming=True,
            function_calling=True,
            vision=True,
            embeddings=False,
            json_mode=True,
            system_messages=True,
            max_context_length=128000,
        )

    def _get_base_url(self) -> str:
        return f"{self._endpoint}/openai/deployments/{self._deployment}"

    def _get_headers(self) -> dict[str, str]:
        return {
            "Content-Type": "application/json",
            "api-key": self._api_key,
        }

    def _get_error_prefix(self) -> str:
        return "Azure OpenAI"

    def _get_chat_endpoint(self) -> str:
        return f"/chat/completions?api-version={self._api_version}"

    def _build_request_body(
        self,
        messages: list[Message],
        config: GenerationConfig,
        stream: bool = False,
    ) -> dict[str, Any]:
        """Build request body for Azure OpenAI API."""
        body: dict[str, Any] = {
            "messages": [msg.to_dict() for msg in messages],
            "stream": stream,
        }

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
        if config.n != 1:
            body["n"] = config.n
        if config.response_format:
            body["response_format"] = config.response_format
        if config.tools:
            body["tools"] = config.tools
        if config.tool_choice:
            body["tool_choice"] = config.tool_choice

        return body

    def _handle_error(self, response: httpx.Response) -> None:
        self._handle_http_error(response)

    def _parse_response(self, response_data: dict[str, Any], latency_ms: float) -> LLMResponse:
        return self._parse_openai_response(response_data, latency_ms)

    # Synchronous methods
    def generate(
        self,
        prompt: str,
        config: GenerationConfig | None = None,
        **kwargs: Any,
    ) -> LLMResponse:
        return self.chat(self._messages_from_prompt(prompt), config, **kwargs)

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

        response = client.post(self._get_chat_endpoint(), json=body)
        latency_ms = (time.perf_counter() - start_time) * 1000

        self._handle_error(response)
        return self._parse_response(response.json(), latency_ms)

    def stream(
        self,
        prompt: str,
        config: GenerationConfig | None = None,
        **kwargs: Any,
    ) -> Iterator[StreamChunk]:
        yield from self.stream_chat(self._messages_from_prompt(prompt), config, **kwargs)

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

        with client.stream("POST", self._get_chat_endpoint(), json=body) as response:
            self._handle_error(response)
            yield from self._iter_openai_stream(response)

    # Async methods
    async def agenerate(
        self,
        prompt: str,
        config: GenerationConfig | None = None,
        **kwargs: Any,
    ) -> LLMResponse:
        return await self.achat(self._messages_from_prompt(prompt), config, **kwargs)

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

        response = await client.post(self._get_chat_endpoint(), json=body)
        latency_ms = (time.perf_counter() - start_time) * 1000

        self._handle_error(response)
        return self._parse_response(response.json(), latency_ms)

    async def astream(
        self,
        prompt: str,
        config: GenerationConfig | None = None,
        **kwargs: Any,
    ) -> AsyncIterator[StreamChunk]:
        async for chunk in self.astream_chat(self._messages_from_prompt(prompt), config, **kwargs):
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

        async with client.stream("POST", self._get_chat_endpoint(), json=body) as response:
            self._handle_error(response)
            async for chunk in self._aiter_openai_stream(response):
                yield chunk


class OpenAICompatibleProvider(
    LLMProvider, HTTPClientMixin, OpenAIFormatMixin, StandardErrorHandler
):
    """
    Provider for OpenAI-compatible APIs.

    Supports various providers that implement the OpenAI API format:
    - DeepSeek
    - Moonshot (Kimi)
    - Zhipu (GLM)
    - Qwen (Dashscope)
    - And other OpenAI-compatible services

    Example:
        config = OpenAICompatibleConfig(
            provider_name="deepseek",
            base_url="https://api.deepseek.com/v1",
            api_key="sk-...",
            model="deepseek-chat",
        )
        provider = OpenAICompatibleProvider(config)
        response = provider.generate("What is the capital of France?")
    """

    def __init__(self, config: OpenAICompatibleConfig):
        """Initialize OpenAI-compatible provider."""
        super().__init__(model=config.model)
        self._config = config
        self._api_key = config.api_key.get_secret_value()
        self._base_url_str = config.base_url
        self._provider_name_custom = config.provider_name
        self._timeout_val = config.timeout

        self._default_config = GenerationConfig(
            temperature=config.default_temperature,
            max_tokens=config.default_max_tokens,
        )

        self._sync_client: httpx.Client | None = None
        self._async_client: httpx.AsyncClient | None = None

    @property
    def provider_name(self) -> str:
        return f"openai_compatible:{self._provider_name_custom}"

    @property
    def _timeout(self) -> float:
        return self._timeout_val

    @property
    def capabilities(self) -> ProviderCapabilities:
        return ProviderCapabilities(
            streaming=self._config.supports_streaming,
            function_calling=self._config.supports_function_calling,
            vision=False,
            embeddings=False,
            json_mode=True,
            system_messages=self._config.supports_system_messages,
            max_context_length=32768,
        )

    def _get_base_url(self) -> str:
        return self._base_url_str

    def _get_headers(self) -> dict[str, str]:
        return {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self._api_key}",
        }

    def _get_error_prefix(self) -> str:
        return self._provider_name_custom

    def _build_request_body(
        self,
        messages: list[Message],
        config: GenerationConfig,
        stream: bool = False,
    ) -> dict[str, Any]:
        """Build request body for OpenAI-compatible API."""
        body: dict[str, Any] = {
            "model": self._model,
            "messages": [msg.to_dict() for msg in messages],
            "stream": stream,
        }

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
        if config.n != 1:
            body["n"] = config.n
        if config.response_format:
            body["response_format"] = config.response_format
        if config.tools and self._config.supports_function_calling:
            body["tools"] = config.tools
        if config.tool_choice and self._config.supports_function_calling:
            body["tool_choice"] = config.tool_choice

        return body

    def _handle_error(self, response: httpx.Response) -> None:
        self._handle_http_error(response)

    def _parse_response(self, response_data: dict[str, Any], latency_ms: float) -> LLMResponse:
        return self._parse_openai_response(response_data, latency_ms)

    def _check_streaming_support(self) -> None:
        """Raise error if streaming is not supported."""
        if not self._config.supports_streaming:
            raise InvalidRequestError(
                f"{self._provider_name_custom} does not support streaming",
                provider=self.provider_name,
            )

    # Synchronous methods
    def generate(
        self,
        prompt: str,
        config: GenerationConfig | None = None,
        **kwargs: Any,
    ) -> LLMResponse:
        return self.chat(self._messages_from_prompt(prompt), config, **kwargs)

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
        self._check_streaming_support()
        yield from self.stream_chat(self._messages_from_prompt(prompt), config, **kwargs)

    def stream_chat(
        self,
        messages: list[Message],
        config: GenerationConfig | None = None,
        **kwargs: Any,
    ) -> Iterator[StreamChunk]:
        self._check_streaming_support()
        self.validate_messages(messages)
        merged_config = self._merge_config(config)

        body = self._build_request_body(messages, merged_config, stream=True)
        body.update(kwargs)

        client = self._get_sync_client()

        with client.stream("POST", "/chat/completions", json=body) as response:
            self._handle_error(response)
            yield from self._iter_openai_stream(response)

    # Async methods
    async def agenerate(
        self,
        prompt: str,
        config: GenerationConfig | None = None,
        **kwargs: Any,
    ) -> LLMResponse:
        return await self.achat(self._messages_from_prompt(prompt), config, **kwargs)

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
        self._check_streaming_support()
        async for chunk in self.astream_chat(self._messages_from_prompt(prompt), config, **kwargs):
            yield chunk

    async def astream_chat(
        self,
        messages: list[Message],
        config: GenerationConfig | None = None,
        **kwargs: Any,
    ) -> AsyncIterator[StreamChunk]:
        self._check_streaming_support()
        self.validate_messages(messages)
        merged_config = self._merge_config(config)

        body = self._build_request_body(messages, merged_config, stream=True)
        body.update(kwargs)

        client = self._get_async_client()

        async with client.stream("POST", "/chat/completions", json=body) as response:
            self._handle_error(response)
            async for chunk in self._aiter_openai_stream(response):
                yield chunk
