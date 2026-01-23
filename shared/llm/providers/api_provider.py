"""
Remote API Provider Implementations.

This module provides LLM providers for various remote APIs:
- OpenAI API
- Anthropic Claude API
- Azure OpenAI Service
- Generic OpenAI-compatible APIs (DeepSeek, Moonshot, etc.)
"""

import time
from datetime import datetime
from typing import Any, AsyncIterator, Dict, Iterator, List, Optional

import httpx

from shared.llm.config import (
    AnthropicConfig,
    AzureOpenAIConfig,
    OpenAICompatibleConfig,
    OpenAIConfig,
)
from shared.llm.provider import (
    AuthenticationError,
    GenerationConfig,
    InvalidRequestError,
    LLMProvider,
    LLMProviderError,
    LLMResponse,
    Message,
    MessageRole,
    ModelNotFoundError,
    ProviderCapabilities,
    RateLimitError,
    StreamChunk,
    UsageStats,
)


class OpenAIProvider(LLMProvider):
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
        self._base_url = config.base_url or "https://api.openai.com/v1"
        self._organization = config.organization
        self._timeout = config.timeout

        # Set default generation config
        self._default_config = GenerationConfig(
            temperature=config.default_temperature,
            max_tokens=config.default_max_tokens,
        )

        self._sync_client: Optional[httpx.Client] = None
        self._async_client: Optional[httpx.AsyncClient] = None

    @property
    def provider_name(self) -> str:
        return "openai"

    @property
    def capabilities(self) -> ProviderCapabilities:
        # Capabilities vary by model
        is_o1 = self._model.startswith("o1")
        return ProviderCapabilities(
            streaming=not is_o1,  # o1 models don't support streaming
            function_calling=not is_o1,
            vision="vision" in self._model or self._model in ("gpt-4o", "gpt-4o-mini"),
            embeddings=False,
            json_mode=True,
            system_messages=not is_o1,  # o1 models don't support system messages
            max_context_length=128000 if "gpt-4" in self._model else 16385,
        )

    def _get_headers(self) -> Dict[str, str]:
        """Get request headers."""
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self._api_key}",
        }
        if self._organization:
            headers["OpenAI-Organization"] = self._organization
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
        messages: List[Message],
        config: GenerationConfig,
        stream: bool = False,
    ) -> Dict[str, Any]:
        """Build request body for OpenAI API."""
        body: Dict[str, Any] = {
            "model": self._model,
            "messages": [msg.to_dict() for msg in messages],
            "stream": stream,
        }

        # o1 models have different parameter support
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
        """Handle error responses."""
        if response.status_code == 401:
            raise AuthenticationError(
                "Invalid API key",
                provider=self.provider_name,
                status_code=401,
            )
        elif response.status_code == 429:
            raise RateLimitError(
                "Rate limit exceeded",
                provider=self.provider_name,
                status_code=429,
            )
        elif response.status_code == 404:
            raise ModelNotFoundError(
                f"Model not found: {self._model}",
                provider=self.provider_name,
                status_code=404,
            )
        elif response.status_code >= 400:
            raise LLMProviderError(
                f"OpenAI API error: {response.status_code}",
                provider=self.provider_name,
                status_code=response.status_code,
                response_body=response.text,
            )

    def _parse_response(
        self, response_data: Dict[str, Any], latency_ms: float
    ) -> LLMResponse:
        """Parse API response."""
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

    def _messages_from_prompt(self, prompt: str) -> List[Message]:
        return [Message(role=MessageRole.USER, content=prompt)]

    # Synchronous methods
    def generate(
        self,
        prompt: str,
        config: Optional[GenerationConfig] = None,
        **kwargs: Any,
    ) -> LLMResponse:
        messages = self._messages_from_prompt(prompt)
        return self.chat(messages, config, **kwargs)

    def chat(
        self,
        messages: List[Message],
        config: Optional[GenerationConfig] = None,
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
        config: Optional[GenerationConfig] = None,
        **kwargs: Any,
    ) -> Iterator[StreamChunk]:
        messages = self._messages_from_prompt(prompt)
        yield from self.stream_chat(messages, config, **kwargs)

    def stream_chat(
        self,
        messages: List[Message],
        config: Optional[GenerationConfig] = None,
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

                        yield StreamChunk(
                            content=delta.get("content", ""),
                            finish_reason=choice.get("finish_reason"),
                            function_call=delta.get("function_call"),
                            tool_calls=delta.get("tool_calls"),
                            is_final=choice.get("finish_reason") is not None,
                        )
                    except json.JSONDecodeError:
                        continue

    # Async methods
    async def agenerate(
        self,
        prompt: str,
        config: Optional[GenerationConfig] = None,
        **kwargs: Any,
    ) -> LLMResponse:
        messages = self._messages_from_prompt(prompt)
        return await self.achat(messages, config, **kwargs)

    async def achat(
        self,
        messages: List[Message],
        config: Optional[GenerationConfig] = None,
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
        config: Optional[GenerationConfig] = None,
        **kwargs: Any,
    ) -> AsyncIterator[StreamChunk]:
        messages = self._messages_from_prompt(prompt)
        async for chunk in self.astream_chat(messages, config, **kwargs):
            yield chunk

    async def astream_chat(
        self,
        messages: List[Message],
        config: Optional[GenerationConfig] = None,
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

                        yield StreamChunk(
                            content=delta.get("content", ""),
                            finish_reason=choice.get("finish_reason"),
                            function_call=delta.get("function_call"),
                            tool_calls=delta.get("tool_calls"),
                            is_final=choice.get("finish_reason") is not None,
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


class AnthropicProvider(LLMProvider):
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
        self._base_url = config.base_url or "https://api.anthropic.com"
        self._timeout = config.timeout

        self._default_config = GenerationConfig(
            temperature=config.default_temperature,
            max_tokens=config.default_max_tokens,
        )

        self._sync_client: Optional[httpx.Client] = None
        self._async_client: Optional[httpx.AsyncClient] = None

    @property
    def provider_name(self) -> str:
        return "anthropic"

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

    def _get_headers(self) -> Dict[str, str]:
        return {
            "Content-Type": "application/json",
            "x-api-key": self._api_key,
            "anthropic-version": "2023-06-01",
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

    def _convert_messages(
        self, messages: List[Message]
    ) -> tuple[Optional[str], List[Dict[str, Any]]]:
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
        messages: List[Message],
        config: GenerationConfig,
        stream: bool = False,
    ) -> Dict[str, Any]:
        """Build request body for Anthropic API."""
        system_prompt, converted_messages = self._convert_messages(messages)

        body: Dict[str, Any] = {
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
        if response.status_code == 401:
            raise AuthenticationError(
                "Invalid API key",
                provider=self.provider_name,
                status_code=401,
            )
        elif response.status_code == 429:
            raise RateLimitError(
                "Rate limit exceeded",
                provider=self.provider_name,
                status_code=429,
            )
        elif response.status_code >= 400:
            raise LLMProviderError(
                f"Anthropic API error: {response.status_code}",
                provider=self.provider_name,
                status_code=response.status_code,
                response_body=response.text,
            )

    def _parse_response(
        self, response_data: Dict[str, Any], latency_ms: float
    ) -> LLMResponse:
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
            total_tokens=usage_data.get("input_tokens", 0)
            + usage_data.get("output_tokens", 0),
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

    def _messages_from_prompt(self, prompt: str) -> List[Message]:
        return [Message(role=MessageRole.USER, content=prompt)]

    # Synchronous methods
    def generate(
        self,
        prompt: str,
        config: Optional[GenerationConfig] = None,
        **kwargs: Any,
    ) -> LLMResponse:
        messages = self._messages_from_prompt(prompt)
        return self.chat(messages, config, **kwargs)

    def chat(
        self,
        messages: List[Message],
        config: Optional[GenerationConfig] = None,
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
        config: Optional[GenerationConfig] = None,
        **kwargs: Any,
    ) -> Iterator[StreamChunk]:
        messages = self._messages_from_prompt(prompt)
        yield from self.stream_chat(messages, config, **kwargs)

    def stream_chat(
        self,
        messages: List[Message],
        config: Optional[GenerationConfig] = None,
        **kwargs: Any,
    ) -> Iterator[StreamChunk]:
        self.validate_messages(messages)
        merged_config = self._merge_config(config)

        body = self._build_request_body(messages, merged_config, stream=True)
        body.update(kwargs)

        client = self._get_sync_client()

        with client.stream("POST", "/v1/messages", json=body) as response:
            self._handle_error(response)

            for line in response.iter_lines():
                if not line:
                    continue

                if line.startswith("data: "):
                    data = line[6:]

                    import json

                    try:
                        event_data = json.loads(data)
                        event_type = event_data.get("type")

                        if event_type == "content_block_delta":
                            delta = event_data.get("delta", {})
                            if delta.get("type") == "text_delta":
                                yield StreamChunk(
                                    content=delta.get("text", ""),
                                    is_final=False,
                                )
                        elif event_type == "message_stop":
                            yield StreamChunk(is_final=True)
                            break
                        elif event_type == "message_delta":
                            yield StreamChunk(
                                finish_reason=event_data.get("delta", {}).get(
                                    "stop_reason"
                                ),
                                is_final=True,
                            )
                    except json.JSONDecodeError:
                        continue

    # Async methods
    async def agenerate(
        self,
        prompt: str,
        config: Optional[GenerationConfig] = None,
        **kwargs: Any,
    ) -> LLMResponse:
        messages = self._messages_from_prompt(prompt)
        return await self.achat(messages, config, **kwargs)

    async def achat(
        self,
        messages: List[Message],
        config: Optional[GenerationConfig] = None,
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
        config: Optional[GenerationConfig] = None,
        **kwargs: Any,
    ) -> AsyncIterator[StreamChunk]:
        messages = self._messages_from_prompt(prompt)
        async for chunk in self.astream_chat(messages, config, **kwargs):
            yield chunk

    async def astream_chat(
        self,
        messages: List[Message],
        config: Optional[GenerationConfig] = None,
        **kwargs: Any,
    ) -> AsyncIterator[StreamChunk]:
        self.validate_messages(messages)
        merged_config = self._merge_config(config)

        body = self._build_request_body(messages, merged_config, stream=True)
        body.update(kwargs)

        client = self._get_async_client()

        async with client.stream("POST", "/v1/messages", json=body) as response:
            self._handle_error(response)

            async for line in response.aiter_lines():
                if not line:
                    continue

                if line.startswith("data: "):
                    data = line[6:]

                    import json

                    try:
                        event_data = json.loads(data)
                        event_type = event_data.get("type")

                        if event_type == "content_block_delta":
                            delta = event_data.get("delta", {})
                            if delta.get("type") == "text_delta":
                                yield StreamChunk(
                                    content=delta.get("text", ""),
                                    is_final=False,
                                )
                        elif event_type == "message_stop":
                            yield StreamChunk(is_final=True)
                            break
                        elif event_type == "message_delta":
                            yield StreamChunk(
                                finish_reason=event_data.get("delta", {}).get(
                                    "stop_reason"
                                ),
                                is_final=True,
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


class AzureOpenAIProvider(LLMProvider):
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
        self._timeout = config.timeout

        self._default_config = GenerationConfig(
            temperature=config.default_temperature,
            max_tokens=config.default_max_tokens,
        )

        self._sync_client: Optional[httpx.Client] = None
        self._async_client: Optional[httpx.AsyncClient] = None

    @property
    def provider_name(self) -> str:
        return "azure_openai"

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

    def _get_headers(self) -> Dict[str, str]:
        return {
            "Content-Type": "application/json",
            "api-key": self._api_key,
        }

    def _get_sync_client(self) -> httpx.Client:
        if self._sync_client is None:
            self._sync_client = httpx.Client(
                base_url=self._get_base_url(),
                headers=self._get_headers(),
                timeout=self._timeout,
            )
        return self._sync_client

    def _get_async_client(self) -> httpx.AsyncClient:
        if self._async_client is None:
            self._async_client = httpx.AsyncClient(
                base_url=self._get_base_url(),
                headers=self._get_headers(),
                timeout=self._timeout,
            )
        return self._async_client

    def _build_request_body(
        self,
        messages: List[Message],
        config: GenerationConfig,
        stream: bool = False,
    ) -> Dict[str, Any]:
        """Build request body for Azure OpenAI API."""
        body: Dict[str, Any] = {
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
        if response.status_code == 401:
            raise AuthenticationError(
                "Invalid API key",
                provider=self.provider_name,
                status_code=401,
            )
        elif response.status_code == 429:
            raise RateLimitError(
                "Rate limit exceeded",
                provider=self.provider_name,
                status_code=429,
            )
        elif response.status_code >= 400:
            raise LLMProviderError(
                f"Azure OpenAI API error: {response.status_code}",
                provider=self.provider_name,
                status_code=response.status_code,
                response_body=response.text,
            )

    def _parse_response(
        self, response_data: Dict[str, Any], latency_ms: float
    ) -> LLMResponse:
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
            model=response_data.get("model", self._deployment),
            usage=usage,
            function_call=message.get("function_call"),
            tool_calls=message.get("tool_calls"),
            raw_response=response_data,
            created_at=datetime.now(),
            provider=self.provider_name,
            latency_ms=latency_ms,
        )

    def _messages_from_prompt(self, prompt: str) -> List[Message]:
        return [Message(role=MessageRole.USER, content=prompt)]

    # Synchronous methods
    def generate(
        self,
        prompt: str,
        config: Optional[GenerationConfig] = None,
        **kwargs: Any,
    ) -> LLMResponse:
        messages = self._messages_from_prompt(prompt)
        return self.chat(messages, config, **kwargs)

    def chat(
        self,
        messages: List[Message],
        config: Optional[GenerationConfig] = None,
        **kwargs: Any,
    ) -> LLMResponse:
        self.validate_messages(messages)
        merged_config = self._merge_config(config)

        body = self._build_request_body(messages, merged_config, stream=False)
        body.update(kwargs)

        client = self._get_sync_client()
        start_time = time.perf_counter()

        response = client.post(
            f"/chat/completions?api-version={self._api_version}",
            json=body,
        )
        latency_ms = (time.perf_counter() - start_time) * 1000

        self._handle_error(response)
        return self._parse_response(response.json(), latency_ms)

    def stream(
        self,
        prompt: str,
        config: Optional[GenerationConfig] = None,
        **kwargs: Any,
    ) -> Iterator[StreamChunk]:
        messages = self._messages_from_prompt(prompt)
        yield from self.stream_chat(messages, config, **kwargs)

    def stream_chat(
        self,
        messages: List[Message],
        config: Optional[GenerationConfig] = None,
        **kwargs: Any,
    ) -> Iterator[StreamChunk]:
        self.validate_messages(messages)
        merged_config = self._merge_config(config)

        body = self._build_request_body(messages, merged_config, stream=True)
        body.update(kwargs)

        client = self._get_sync_client()

        with client.stream(
            "POST",
            f"/chat/completions?api-version={self._api_version}",
            json=body,
        ) as response:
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

    # Async methods
    async def agenerate(
        self,
        prompt: str,
        config: Optional[GenerationConfig] = None,
        **kwargs: Any,
    ) -> LLMResponse:
        messages = self._messages_from_prompt(prompt)
        return await self.achat(messages, config, **kwargs)

    async def achat(
        self,
        messages: List[Message],
        config: Optional[GenerationConfig] = None,
        **kwargs: Any,
    ) -> LLMResponse:
        self.validate_messages(messages)
        merged_config = self._merge_config(config)

        body = self._build_request_body(messages, merged_config, stream=False)
        body.update(kwargs)

        client = self._get_async_client()
        start_time = time.perf_counter()

        response = await client.post(
            f"/chat/completions?api-version={self._api_version}",
            json=body,
        )
        latency_ms = (time.perf_counter() - start_time) * 1000

        self._handle_error(response)
        return self._parse_response(response.json(), latency_ms)

    async def astream(
        self,
        prompt: str,
        config: Optional[GenerationConfig] = None,
        **kwargs: Any,
    ) -> AsyncIterator[StreamChunk]:
        messages = self._messages_from_prompt(prompt)
        async for chunk in self.astream_chat(messages, config, **kwargs):
            yield chunk

    async def astream_chat(
        self,
        messages: List[Message],
        config: Optional[GenerationConfig] = None,
        **kwargs: Any,
    ) -> AsyncIterator[StreamChunk]:
        self.validate_messages(messages)
        merged_config = self._merge_config(config)

        body = self._build_request_body(messages, merged_config, stream=True)
        body.update(kwargs)

        client = self._get_async_client()

        async with client.stream(
            "POST",
            f"/chat/completions?api-version={self._api_version}",
            json=body,
        ) as response:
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

    def close(self) -> None:
        if self._sync_client:
            self._sync_client.close()
            self._sync_client = None

    async def aclose(self) -> None:
        if self._async_client:
            await self._async_client.aclose()
            self._async_client = None


class OpenAICompatibleProvider(LLMProvider):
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
        self._base_url = config.base_url
        self._provider_name_custom = config.provider_name
        self._timeout = config.timeout

        self._default_config = GenerationConfig(
            temperature=config.default_temperature,
            max_tokens=config.default_max_tokens,
        )

        self._sync_client: Optional[httpx.Client] = None
        self._async_client: Optional[httpx.AsyncClient] = None

    @property
    def provider_name(self) -> str:
        return f"openai_compatible:{self._provider_name_custom}"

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

    def _get_headers(self) -> Dict[str, str]:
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
        messages: List[Message],
        config: GenerationConfig,
        stream: bool = False,
    ) -> Dict[str, Any]:
        """Build request body for OpenAI-compatible API."""
        body: Dict[str, Any] = {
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
        if response.status_code == 401:
            raise AuthenticationError(
                "Invalid API key",
                provider=self.provider_name,
                status_code=401,
            )
        elif response.status_code == 429:
            raise RateLimitError(
                "Rate limit exceeded",
                provider=self.provider_name,
                status_code=429,
            )
        elif response.status_code >= 400:
            raise LLMProviderError(
                f"{self._provider_name_custom} API error: {response.status_code}",
                provider=self.provider_name,
                status_code=response.status_code,
                response_body=response.text,
            )

    def _parse_response(
        self, response_data: Dict[str, Any], latency_ms: float
    ) -> LLMResponse:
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

    def _messages_from_prompt(self, prompt: str) -> List[Message]:
        return [Message(role=MessageRole.USER, content=prompt)]

    # Synchronous methods
    def generate(
        self,
        prompt: str,
        config: Optional[GenerationConfig] = None,
        **kwargs: Any,
    ) -> LLMResponse:
        messages = self._messages_from_prompt(prompt)
        return self.chat(messages, config, **kwargs)

    def chat(
        self,
        messages: List[Message],
        config: Optional[GenerationConfig] = None,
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
        config: Optional[GenerationConfig] = None,
        **kwargs: Any,
    ) -> Iterator[StreamChunk]:
        if not self._config.supports_streaming:
            raise InvalidRequestError(
                f"{self._provider_name_custom} does not support streaming",
                provider=self.provider_name,
            )
        messages = self._messages_from_prompt(prompt)
        yield from self.stream_chat(messages, config, **kwargs)

    def stream_chat(
        self,
        messages: List[Message],
        config: Optional[GenerationConfig] = None,
        **kwargs: Any,
    ) -> Iterator[StreamChunk]:
        if not self._config.supports_streaming:
            raise InvalidRequestError(
                f"{self._provider_name_custom} does not support streaming",
                provider=self.provider_name,
            )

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

    # Async methods
    async def agenerate(
        self,
        prompt: str,
        config: Optional[GenerationConfig] = None,
        **kwargs: Any,
    ) -> LLMResponse:
        messages = self._messages_from_prompt(prompt)
        return await self.achat(messages, config, **kwargs)

    async def achat(
        self,
        messages: List[Message],
        config: Optional[GenerationConfig] = None,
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
        config: Optional[GenerationConfig] = None,
        **kwargs: Any,
    ) -> AsyncIterator[StreamChunk]:
        if not self._config.supports_streaming:
            raise InvalidRequestError(
                f"{self._provider_name_custom} does not support streaming",
                provider=self.provider_name,
            )
        messages = self._messages_from_prompt(prompt)
        async for chunk in self.astream_chat(messages, config, **kwargs):
            yield chunk

    async def astream_chat(
        self,
        messages: List[Message],
        config: Optional[GenerationConfig] = None,
        **kwargs: Any,
    ) -> AsyncIterator[StreamChunk]:
        if not self._config.supports_streaming:
            raise InvalidRequestError(
                f"{self._provider_name_custom} does not support streaming",
                provider=self.provider_name,
            )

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

    def close(self) -> None:
        if self._sync_client:
            self._sync_client.close()
            self._sync_client = None

    async def aclose(self) -> None:
        if self._async_client:
            await self._async_client.aclose()
            self._async_client = None
