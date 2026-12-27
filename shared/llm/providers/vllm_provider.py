"""
vLLM Provider Implementation.

This module provides an LLM provider for local vLLM service,
which exposes an OpenAI-compatible API for serving models like Qwen2.5.
"""

import time
from collections.abc import AsyncIterator, Iterator
from datetime import datetime
from typing import Any, Dict, List, Optional

import httpx

from shared.llm.config import VLLMConfig
from shared.llm.provider import (GenerationConfig, LLMProvider,
                                 LLMProviderError, LLMResponse, Message,
                                 MessageRole, ProviderCapabilities,
                                 RateLimitError, StreamChunk, UsageStats)


class VLLMProvider(LLMProvider):
    """
    Provider for local vLLM service.

    vLLM provides an OpenAI-compatible API for serving various models
    including Qwen2.5, LLaMA, Mixtral, etc.

    Example:
        config = VLLMConfig(
            base_url="http://localhost:8000/v1",
            model="Qwen/Qwen2.5-72B-Instruct",
        )
        provider = VLLMProvider(config)

        response = provider.generate("What is the capital of France?")
        print(response.content)
    """

    def __init__(self, config: VLLMConfig):
        """
        Initialize vLLM provider.

        Args:
            config: vLLM configuration
        """
        super().__init__(model=config.model)
        self._config = config
        self._base_url = config.base_url
        self._api_key = config.api_key.get_secret_value() if config.api_key else None
        self._timeout = config.timeout

        # Set default generation config
        self._default_config = GenerationConfig(
            temperature=config.default_temperature,
            max_tokens=config.default_max_tokens,
            top_p=config.default_top_p,
        )

        # HTTP clients
        self._sync_client: httpx.Client | None = None
        self._async_client: httpx.AsyncClient | None = None

    @property
    def provider_name(self) -> str:
        """Get the provider name."""
        return "vllm"

    @property
    def capabilities(self) -> ProviderCapabilities:
        """Get provider capabilities."""
        return ProviderCapabilities(
            streaming=True,
            function_calling=True,  # vLLM supports function calling
            vision=False,  # Depends on model
            embeddings=False,
            json_mode=True,
            system_messages=True,
            max_context_length=32768,  # Depends on model
        )

    def _get_sync_client(self) -> httpx.Client:
        """Get or create sync HTTP client."""
        if self._sync_client is None:
            headers = {"Content-Type": "application/json"}
            if self._api_key:
                headers["Authorization"] = f"Bearer {self._api_key}"
            self._sync_client = httpx.Client(
                base_url=self._base_url,
                headers=headers,
                timeout=self._timeout,
            )
        return self._sync_client

    def _get_async_client(self) -> httpx.AsyncClient:
        """Get or create async HTTP client."""
        if self._async_client is None:
            headers = {"Content-Type": "application/json"}
            if self._api_key:
                headers["Authorization"] = f"Bearer {self._api_key}"
            self._async_client = httpx.AsyncClient(
                base_url=self._base_url,
                headers=headers,
                timeout=self._timeout,
            )
        return self._async_client

    def _build_request_body(
        self,
        messages: list[Message],
        config: GenerationConfig,
        stream: bool = False,
    ) -> dict[str, Any]:
        """Build request body for API call."""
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
        if config.n != 1:
            body["n"] = config.n
        if config.response_format:
            body["response_format"] = config.response_format
        if config.tools:
            body["tools"] = config.tools
        if config.tool_choice:
            body["tool_choice"] = config.tool_choice

        return body

    def _parse_response(
        self,
        response_data: dict[str, Any],
        latency_ms: float,
    ) -> LLMResponse:
        """Parse API response into LLMResponse."""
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

    def _handle_error(self, response: httpx.Response) -> None:
        """Handle error responses."""
        if response.status_code == 429:
            raise RateLimitError(
                "Rate limit exceeded",
                provider=self.provider_name,
                status_code=429,
                response_body=response.text,
            )
        if response.status_code >= 400:
            raise LLMProviderError(
                f"vLLM API error: {response.status_code}",
                provider=self.provider_name,
                status_code=response.status_code,
                response_body=response.text,
            )

    def _messages_from_prompt(self, prompt: str) -> list[Message]:
        """Convert a single prompt to messages list."""
        return [Message(role=MessageRole.USER, content=prompt)]

    # ==================== Synchronous Methods ====================

    def generate(
        self,
        prompt: str,
        config: GenerationConfig | None = None,
        **kwargs: Any,
    ) -> LLMResponse:
        """Generate text from a single prompt."""
        messages = self._messages_from_prompt(prompt)
        return self.chat(messages, config, **kwargs)

    def chat(
        self,
        messages: list[Message],
        config: GenerationConfig | None = None,
        **kwargs: Any,
    ) -> LLMResponse:
        """Generate response from a conversation."""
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
        """Stream generated text from a single prompt."""
        messages = self._messages_from_prompt(prompt)
        yield from self.stream_chat(messages, config, **kwargs)

    def stream_chat(
        self,
        messages: list[Message],
        config: GenerationConfig | None = None,
        **kwargs: Any,
    ) -> Iterator[StreamChunk]:
        """Stream response from a conversation."""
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

                        yield StreamChunk(
                            content=delta.get("content", ""),
                            finish_reason=choice.get("finish_reason"),
                            function_call=delta.get("function_call"),
                            tool_calls=delta.get("tool_calls"),
                            is_final=choice.get("finish_reason") is not None,
                        )
                    except json.JSONDecodeError:
                        continue

    # ==================== Asynchronous Methods ====================

    async def agenerate(
        self,
        prompt: str,
        config: GenerationConfig | None = None,
        **kwargs: Any,
    ) -> LLMResponse:
        """Async generate text from a single prompt."""
        messages = self._messages_from_prompt(prompt)
        return await self.achat(messages, config, **kwargs)

    async def achat(
        self,
        messages: list[Message],
        config: GenerationConfig | None = None,
        **kwargs: Any,
    ) -> LLMResponse:
        """Async generate response from a conversation."""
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
        """Async stream generated text from a single prompt."""
        messages = self._messages_from_prompt(prompt)
        async for chunk in self.astream_chat(messages, config, **kwargs):
            yield chunk

    async def astream_chat(
        self,
        messages: list[Message],
        config: GenerationConfig | None = None,
        **kwargs: Any,
    ) -> AsyncIterator[StreamChunk]:
        """Async stream response from a conversation."""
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

                        yield StreamChunk(
                            content=delta.get("content", ""),
                            finish_reason=choice.get("finish_reason"),
                            function_call=delta.get("function_call"),
                            tool_calls=delta.get("tool_calls"),
                            is_final=choice.get("finish_reason") is not None,
                        )
                    except json.JSONDecodeError:
                        continue

    # ==================== Cleanup Methods ====================

    def close(self) -> None:
        """Close provider and cleanup resources."""
        if self._sync_client:
            self._sync_client.close()
            self._sync_client = None

    async def aclose(self) -> None:
        """Async close provider and cleanup resources."""
        if self._async_client:
            await self._async_client.aclose()
            self._async_client = None
