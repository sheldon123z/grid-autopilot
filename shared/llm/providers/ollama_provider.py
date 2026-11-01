"""
Ollama Provider Implementation.

Ollama provides a simple way to run LLMs locally with an OpenAI-compatible API.
This provider supports both the native Ollama API and the OpenAI-compatible endpoint.

Documentation: https://ollama.com/
API Reference: https://github.com/ollama/ollama/blob/main/docs/api.md
"""

import time
from collections.abc import AsyncIterator, Iterator
from datetime import datetime
from typing import Any, Dict, List, Optional

import httpx

from shared.llm.config import OllamaConfig
from shared.llm.provider import (GenerationConfig, LLMProvider,
                                 LLMProviderError, LLMResponse, Message,
                                 MessageRole, ProviderCapabilities,
                                 StreamChunk, UsageStats)


class OllamaProvider(LLMProvider):
    """
    Provider for Ollama local LLM server.

    Ollama is a lightweight framework for running LLMs locally. It supports
    many popular models including:
    - llama3.3: Meta's latest Llama model
    - qwen2.5: Alibaba's Qwen 2.5 series
    - deepseek-r1: DeepSeek's reasoning model
    - mistral: Mistral AI's models
    - codellama: Code-specialized Llama
    - phi3: Microsoft's Phi-3 model

    Example:
        config = OllamaConfig(
            base_url="http://localhost:11434",
            model="llama3.3",
        )
        provider = OllamaProvider(config)

        response = provider.generate("What is the capital of France?")

        # Streaming
        for chunk in provider.stream("Tell me a story"):
            print(chunk.content, end="", flush=True)

    This provider uses Ollama's OpenAI-compatible API endpoint (/v1/chat/completions)
    for compatibility with the unified LLM interface.
    """

    # Default context window sizes for popular models
    MODEL_CONTEXT_SIZES = {
        "llama3.3": 128000,
        "llama3.2": 128000,
        "llama3.1": 128000,
        "qwen2.5": 32768,
        "qwen2.5:72b": 128000,
        "deepseek-r1": 64000,
        "mistral": 32768,
        "codellama": 16384,
        "phi3": 128000,
        "gemma2": 8192,
    }

    def __init__(self, config: OllamaConfig):
        """Initialize Ollama provider."""
        super().__init__(model=config.model)
        self._config = config
        self._base_url = config.base_url
        self._timeout = config.timeout

        self._default_config = GenerationConfig(
            temperature=config.default_temperature,
            max_tokens=config.default_max_tokens,
            top_p=config.default_top_p,
        )

        self._sync_client: httpx.Client | None = None
        self._async_client: httpx.AsyncClient | None = None

    @property
    def provider_name(self) -> str:
        return "ollama"

    @property
    def capabilities(self) -> ProviderCapabilities:
        # Get approximate context size based on model
        context_size = 4096  # default
        for model_prefix, size in self.MODEL_CONTEXT_SIZES.items():
            if self._model.startswith(model_prefix):
                context_size = size
                break

        return ProviderCapabilities(
            streaming=True,
            function_calling=False,  # Ollama has limited function calling support
            vision=self._model.startswith("llava") or "vision" in self._model,
            embeddings=True,  # Ollama supports embeddings
            json_mode=True,
            system_messages=True,
            max_context_length=context_size,
        )

    def _get_headers(self) -> dict[str, str]:
        """Get request headers."""
        return {
            "Content-Type": "application/json",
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
        """Build request body for Ollama OpenAI-compatible API."""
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

        # Add Ollama-specific options
        options: dict[str, Any] = {}
        if self._config.num_ctx is not None:
            options["num_ctx"] = self._config.num_ctx
        if self._config.num_gpu is not None:
            options["num_gpu"] = self._config.num_gpu
        if options:
            body["options"] = options

        if self._config.keep_alive:
            body["keep_alive"] = self._config.keep_alive

        return body

    def _handle_error(self, response: httpx.Response) -> None:
        """Handle error responses from Ollama."""
        if response.status_code == 404:
            raise LLMProviderError(
                f"Model '{self._model}' not found. Run 'ollama pull {self._model}' to download it.",
                provider=self.provider_name,
                status_code=404,
            )
        if response.status_code >= 400:
            error_msg = "Ollama API error"
            try:
                error_data = response.json()
                if "error" in error_data:
                    error_msg = error_data["error"]
            except Exception:
                pass
            raise LLMProviderError(
                f"{error_msg}: {response.status_code}",
                provider=self.provider_name,
                status_code=response.status_code,
                response_body=response.text,
            )

    def _parse_response(self, response_data: dict[str, Any], latency_ms: float) -> LLMResponse:
        """Parse Ollama API response (OpenAI-compatible format)."""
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

        response = client.post("/v1/chat/completions", json=body)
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

        with client.stream("POST", "/v1/chat/completions", json=body) as response:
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

        response = await client.post("/v1/chat/completions", json=body)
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

        async with client.stream("POST", "/v1/chat/completions", json=body) as response:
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

    # Ollama-specific methods
    def list_local_models(self) -> list[dict[str, Any]]:
        """
        List models available locally on Ollama.

        Returns:
            List of model information dictionaries
        """
        client = self._get_sync_client()
        response = client.get("/api/tags")
        self._handle_error(response)
        return response.json().get("models", [])

    async def alist_local_models(self) -> list[dict[str, Any]]:
        """
        Async list models available locally on Ollama.

        Returns:
            List of model information dictionaries
        """
        client = self._get_async_client()
        response = await client.get("/api/tags")
        self._handle_error(response)
        return response.json().get("models", [])

    def pull_model(self, model_name: str) -> dict[str, Any]:
        """
        Pull/download a model from Ollama registry.

        Args:
            model_name: Name of the model to pull

        Returns:
            Pull status information
        """
        client = self._get_sync_client()
        response = client.post("/api/pull", json={"name": model_name})
        self._handle_error(response)
        return response.json()

    async def apull_model(self, model_name: str) -> dict[str, Any]:
        """
        Async pull/download a model from Ollama registry.

        Args:
            model_name: Name of the model to pull

        Returns:
            Pull status information
        """
        client = self._get_async_client()
        response = await client.post("/api/pull", json={"name": model_name})
        self._handle_error(response)
        return response.json()

    def get_embeddings(self, text: str) -> list[float]:
        """
        Get embeddings for text using Ollama.

        Args:
            text: Text to embed

        Returns:
            List of embedding floats
        """
        client = self._get_sync_client()
        response = client.post(
            "/api/embeddings",
            json={"model": self._model, "prompt": text},
        )
        self._handle_error(response)
        return response.json().get("embedding", [])

    async def aget_embeddings(self, text: str) -> list[float]:
        """
        Async get embeddings for text using Ollama.

        Args:
            text: Text to embed

        Returns:
            List of embedding floats
        """
        client = self._get_async_client()
        response = await client.post(
            "/api/embeddings",
            json={"model": self._model, "prompt": text},
        )
        self._handle_error(response)
        return response.json().get("embedding", [])
