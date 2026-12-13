"""
HTTP Client Mixin for LLM Providers.

This module provides a reusable mixin class that handles HTTP client lifecycle
and common operations for LLM providers using httpx.
"""

import json
import time
from abc import abstractmethod
from collections.abc import AsyncIterator, Iterator
from datetime import datetime
from typing import Any, Dict, List, Optional

import httpx

from shared.llm.provider import (AuthenticationError, GenerationConfig,
                                 LLMProviderError, LLMResponse, Message,
                                 MessageRole, RateLimitError, StreamChunk,
                                 UsageStats)


class HTTPClientMixin:
    """
    Mixin providing HTTP client management for LLM providers.

    This mixin handles:
    - Sync and async httpx client lifecycle
    - Common request/response patterns
    - Client cleanup

    Subclasses must implement:
    - _get_base_url() -> str
    - _get_headers() -> Dict[str, str]
    - _timeout property
    """

    _sync_client: httpx.Client | None = None
    _async_client: httpx.AsyncClient | None = None

    @abstractmethod
    def _get_base_url(self) -> str:
        """Return the base URL for API requests."""
        raise NotImplementedError

    @abstractmethod
    def _get_headers(self) -> dict[str, str]:
        """Return headers for API requests."""
        raise NotImplementedError

    @property
    @abstractmethod
    def _timeout(self) -> float:
        """Return the timeout for API requests."""
        raise NotImplementedError

    def _get_sync_client(self) -> httpx.Client:
        """Get or create synchronous HTTP client."""
        if self._sync_client is None:
            self._sync_client = httpx.Client(
                base_url=self._get_base_url(),
                headers=self._get_headers(),
                timeout=self._timeout,
            )
        return self._sync_client

    def _get_async_client(self) -> httpx.AsyncClient:
        """Get or create asynchronous HTTP client."""
        if self._async_client is None:
            self._async_client = httpx.AsyncClient(
                base_url=self._get_base_url(),
                headers=self._get_headers(),
                timeout=self._timeout,
            )
        return self._async_client

    def close(self) -> None:
        """Close synchronous HTTP client."""
        if self._sync_client:
            self._sync_client.close()
            self._sync_client = None

    async def aclose(self) -> None:
        """Close asynchronous HTTP client."""
        if self._async_client:
            await self._async_client.aclose()
            self._async_client = None


class OpenAIFormatMixin:
    """
    Mixin for providers using OpenAI-compatible API format.

    This mixin provides:
    - Standard OpenAI response parsing
    - OpenAI SSE stream parsing
    - Common message conversion
    """

    @property
    @abstractmethod
    def provider_name(self) -> str:
        """Return the provider name for error messages."""
        raise NotImplementedError

    @property
    @abstractmethod
    def _model(self) -> str:
        """Return the model name."""
        raise NotImplementedError

    def _messages_from_prompt(self, prompt: str) -> list[Message]:
        """Convert a prompt string to a list of messages."""
        return [Message(role=MessageRole.USER, content=prompt)]

    def _parse_openai_response(
        self, response_data: dict[str, Any], latency_ms: float
    ) -> LLMResponse:
        """Parse standard OpenAI-format API response."""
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

    def _parse_openai_stream_line(self, line: str) -> StreamChunk | None:
        """
        Parse a single line from OpenAI SSE stream.

        Returns None if line should be skipped, StreamChunk otherwise.
        Returns StreamChunk with is_final=True for [DONE] marker.
        """
        if not line or line.startswith(":"):
            return None

        if not line.startswith("data: "):
            return None

        data = line[6:]
        if data == "[DONE]":
            return StreamChunk(is_final=True)

        try:
            chunk_data = json.loads(data)
            choice = chunk_data.get("choices", [{}])[0]
            delta = choice.get("delta", {})

            return StreamChunk(
                content=delta.get("content", ""),
                finish_reason=choice.get("finish_reason"),
                function_call=delta.get("function_call"),
                tool_calls=delta.get("tool_calls"),
                is_final=choice.get("finish_reason") is not None,
            )
        except json.JSONDecodeError:
            return None

    def _iter_openai_stream(self, response: httpx.Response) -> Iterator[StreamChunk]:
        """Iterate over OpenAI-format SSE stream (sync)."""
        for line in response.iter_lines():
            chunk = self._parse_openai_stream_line(line)
            if chunk is not None:
                yield chunk
                if chunk.is_final:
                    break

    async def _aiter_openai_stream(self, response: httpx.Response) -> AsyncIterator[StreamChunk]:
        """Iterate over OpenAI-format SSE stream (async)."""
        async for line in response.aiter_lines():
            chunk = self._parse_openai_stream_line(line)
            if chunk is not None:
                yield chunk
                if chunk.is_final:
                    break


class StandardErrorHandler:
    """
    Standard HTTP error handling for LLM providers.

    Provides consistent error handling across providers with customizable
    error message prefixes.
    """

    @property
    @abstractmethod
    def provider_name(self) -> str:
        """Return the provider name for error messages."""
        raise NotImplementedError

    def _get_error_prefix(self) -> str:
        """Return the prefix for error messages. Override for custom prefix."""
        return self.provider_name.replace("_", " ").title()

    def _handle_http_error(self, response: httpx.Response) -> None:
        """Handle HTTP error responses with standard error types."""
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
            raise LLMProviderError(
                f"{self._get_error_prefix()} API error: {response.status_code}",
                provider=self.provider_name,
                status_code=response.status_code,
                response_body=response.text,
            )
