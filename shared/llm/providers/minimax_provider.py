"""
MiniMax Provider Implementation.

MiniMax provides advanced AI models with their proprietary API:
- abab6.5s-chat: Fast chat model
- abab6.5-chat: Standard chat model
- abab5.5-chat: Legacy chat model

Documentation: https://platform.minimaxi.com/document
"""

import json
import time
from datetime import datetime
from typing import Any, AsyncIterator, Dict, Iterator, List, Optional

import httpx

from shared.llm.provider import (
    GenerationConfig,
    LLMProvider,
    LLMProviderError,
    LLMResponse,
    Message,
    MessageRole,
    ProviderCapabilities,
    RateLimitError,
    AuthenticationError,
    StreamChunk,
    UsageStats,
)
from shared.llm.config import MiniMaxConfig


class MiniMaxProvider(LLMProvider):
    """
    Provider for MiniMax API.

    MiniMax provides advanced AI models:
    - abab6.5s-chat: Fast chat model
    - abab6.5-chat: Standard chat model
    - abab5.5-chat: Legacy chat model

    Note: MiniMax API requires both API key and Group ID.

    Example:
        config = MiniMaxConfig(
            api_key="...",
            group_id="...",
            model="abab6.5s-chat",
        )
        provider = MiniMaxProvider(config)

        response = provider.generate("你好，请介绍一下自己")

        # Streaming
        for chunk in provider.stream("讲一个故事"):
            print(chunk.content, end="", flush=True)
    """

    MODEL_INFO = {
        "abab6.5s-chat": {"context": 245760, "vision": False},
        "abab6.5-chat": {"context": 8192, "vision": False},
        "abab5.5s-chat": {"context": 8192, "vision": False},
        "abab5.5-chat": {"context": 16384, "vision": False},
    }

    def __init__(self, config: MiniMaxConfig):
        """Initialize MiniMax provider."""
        super().__init__(model=config.model)
        self._config = config
        self._api_key = config.api_key.get_secret_value()
        self._group_id = config.group_id
        self._base_url = config.base_url
        self._timeout = config.timeout

        self._default_config = GenerationConfig(
            temperature=config.default_temperature,
            max_tokens=config.default_max_tokens,
        )

        self._sync_client: Optional[httpx.Client] = None
        self._async_client: Optional[httpx.AsyncClient] = None

    @property
    def provider_name(self) -> str:
        return "minimax"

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
            max_context_length=model_info.get("context", 8192),
        )

    def _get_headers(self) -> Dict[str, str]:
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

    def _convert_messages(self, messages: List[Message]) -> List[Dict[str, Any]]:
        """Convert messages to MiniMax format."""
        result = []
        for msg in messages:
            role = msg.role.value
            # MiniMax uses 'BOT' instead of 'assistant'
            if role == "assistant":
                role = "BOT"
            elif role == "user":
                role = "USER"
            elif role == "system":
                role = "USER"  # System messages as user in MiniMax

            result.append({
                "sender_type": role,
                "sender_name": role,
                "text": msg.content,
            })
        return result

    def _build_request_body(
        self,
        messages: List[Message],
        config: GenerationConfig,
        stream: bool = False,
    ) -> Dict[str, Any]:
        """Build request body for MiniMax API."""
        # Extract system prompt if present
        system_prompt = ""
        chat_messages = []
        for msg in messages:
            if msg.role == MessageRole.SYSTEM:
                system_prompt = msg.content
            else:
                chat_messages.append(msg)

        body: Dict[str, Any] = {
            "model": self._model,
            "messages": self._convert_messages(chat_messages),
            "stream": stream,
        }

        if system_prompt:
            body["bot_setting"] = [
                {
                    "bot_name": "AI",
                    "content": system_prompt,
                }
            ]

        if config.temperature is not None:
            body["temperature"] = config.temperature
        if config.max_tokens is not None:
            body["tokens_to_generate"] = config.max_tokens
        if config.top_p is not None:
            body["top_p"] = config.top_p

        # MiniMax-specific settings
        body["reply_constraints"] = {"sender_type": "BOT", "sender_name": "AI"}

        return body

    def _handle_error(self, response: httpx.Response) -> None:
        """Handle error responses from MiniMax."""
        if response.status_code == 401:
            raise AuthenticationError(
                "Invalid API key or Group ID",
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
            error_msg = "MiniMax API error"
            try:
                error_data = response.json()
                if "base_resp" in error_data:
                    error_msg = error_data["base_resp"].get("status_msg", error_msg)
            except Exception:
                pass
            raise LLMProviderError(
                f"{error_msg}: {response.status_code}",
                provider=self.provider_name,
                status_code=response.status_code,
                response_body=response.text,
            )

    def _check_api_error(self, response_data: Dict[str, Any]) -> None:
        """Check for API-level errors in MiniMax response."""
        base_resp = response_data.get("base_resp", {})
        status_code = base_resp.get("status_code", 0)
        if status_code != 0:
            raise LLMProviderError(
                f"MiniMax API error: {base_resp.get('status_msg', 'Unknown error')}",
                provider=self.provider_name,
                status_code=status_code,
            )

    def _parse_response(
        self, response_data: Dict[str, Any], latency_ms: float
    ) -> LLMResponse:
        """Parse MiniMax API response."""
        self._check_api_error(response_data)

        choices = response_data.get("choices", [{}])
        if choices:
            message = choices[0].get("messages", [{}])
            content = message[0].get("text", "") if message else ""
            finish_reason = choices[0].get("finish_reason")
        else:
            content = response_data.get("reply", "")
            finish_reason = "stop"

        usage_data = response_data.get("usage", {})
        usage = UsageStats(
            prompt_tokens=usage_data.get("prompt_tokens", 0),
            completion_tokens=usage_data.get("completion_tokens", 0),
            total_tokens=usage_data.get("total_tokens", 0),
        )

        return LLMResponse(
            content=content,
            finish_reason=finish_reason,
            model=self._model,
            usage=usage,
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
            f"/text/chatcompletion_v2?GroupId={self._group_id}",
            json=body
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
            f"/text/chatcompletion_v2?GroupId={self._group_id}",
            json=body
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

                    try:
                        chunk_data = json.loads(data)
                        self._check_api_error(chunk_data)

                        choices = chunk_data.get("choices", [{}])
                        if choices:
                            delta = choices[0].get("messages", [{}])
                            content = delta[0].get("text", "") if delta else ""
                            finish_reason = choices[0].get("finish_reason")
                        else:
                            content = ""
                            finish_reason = None

                        usage = None
                        usage_data = chunk_data.get("usage")
                        if usage_data:
                            usage = UsageStats(
                                prompt_tokens=usage_data.get("prompt_tokens", 0),
                                completion_tokens=usage_data.get("completion_tokens", 0),
                                total_tokens=usage_data.get("total_tokens", 0),
                            )

                        yield StreamChunk(
                            content=content,
                            finish_reason=finish_reason,
                            is_final=finish_reason is not None,
                            usage=usage,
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
            f"/text/chatcompletion_v2?GroupId={self._group_id}",
            json=body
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
            f"/text/chatcompletion_v2?GroupId={self._group_id}",
            json=body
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

                    try:
                        chunk_data = json.loads(data)
                        self._check_api_error(chunk_data)

                        choices = chunk_data.get("choices", [{}])
                        if choices:
                            delta = choices[0].get("messages", [{}])
                            content = delta[0].get("text", "") if delta else ""
                            finish_reason = choices[0].get("finish_reason")
                        else:
                            content = ""
                            finish_reason = None

                        usage = None
                        usage_data = chunk_data.get("usage")
                        if usage_data:
                            usage = UsageStats(
                                prompt_tokens=usage_data.get("prompt_tokens", 0),
                                completion_tokens=usage_data.get("completion_tokens", 0),
                                total_tokens=usage_data.get("total_tokens", 0),
                            )

                        yield StreamChunk(
                            content=content,
                            finish_reason=finish_reason,
                            is_final=finish_reason is not None,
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
