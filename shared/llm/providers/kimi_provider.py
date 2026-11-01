"""
Kimi (Moonshot AI) Provider Implementation.

Kimi provides powerful Chinese language models with OpenAI-compatible API:
- moonshot-v1-8k: 8K context window
- moonshot-v1-32k: 32K context window
- moonshot-v1-128k: 128K context window

Documentation: https://platform.moonshot.cn/docs
"""

import json
import time
from collections.abc import AsyncIterator, Iterator
from datetime import datetime
from typing import Any, Dict, List, Optional

import httpx

from shared.llm.config import KimiConfig
from shared.llm.provider import (AuthenticationError, GenerationConfig,
                                 LLMProvider, LLMProviderError, LLMResponse,
                                 Message, MessageRole, ProviderCapabilities,
                                 RateLimitError, StreamChunk, UsageStats)


class KimiProvider(LLMProvider):
    """
    Provider for Kimi (Moonshot AI) API.

    Kimi provides powerful Chinese language models:
    - moonshot-v1-8k: 8K context window
    - moonshot-v1-32k: 32K context window
    - moonshot-v1-128k: 128K context window

    Example:
        config = KimiConfig(
            api_key="sk-...",
            model="moonshot-v1-32k",
        )
        provider = KimiProvider(config)

        response = provider.generate("你好，请介绍一下自己")

        # Streaming
        for chunk in provider.stream("讲一个故事"):
            print(chunk.content, end="", flush=True)
    """

    MODEL_INFO = {
        "moonshot-v1-8k": {"context": 8192, "vision": False},
        "moonshot-v1-32k": {"context": 32768, "vision": False},
        "moonshot-v1-128k": {"context": 131072, "vision": False},
    }

    def __init__(self, config: KimiConfig):
        """Initialize Kimi provider."""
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
        return "kimi"

    @property
    def capabilities(self) -> ProviderCapabilities:
        model_info = self.MODEL_INFO.get(self._model, {})
        return ProviderCapabilities(
            streaming=True,
            function_calling=True,
            vision=model_info.get("vision", False),
            embeddings=False,
            json_mode=True,
            system_messages=True,
            max_context_length=model_info.get("context", 32768),
        )

    def _get_headers(self) -> dict[str, str]:
        """Get request headers."""
        return {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self._api_key}",
        }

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
        """Build request body for Kimi API."""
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
        if config.response_format:
            body["response_format"] = config.response_format
        if config.tools:
            body["tools"] = config.tools
        if config.tool_choice:
            body["tool_choice"] = config.tool_choice

        return body

    def _handle_error(self, response: httpx.Response) -> None:
        """Handle error responses from Kimi."""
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
        if response.status_code >= 400:
            error_msg = "Kimi API error"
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
        """Parse Kimi API response."""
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

                    try:
                        chunk_data = json.loads(data)
                        choice = chunk_data.get("choices", [{}])[0]
                        delta = choice.get("delta", {})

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

                    try:
                        chunk_data = json.loads(data)
                        choice = chunk_data.get("choices", [{}])[0]
                        delta = choice.get("delta", {})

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
