"""LLM engine client for chat service."""

import json
from typing import Any, AsyncGenerator, Optional

import httpx

from config import LLMEngineConfig


class LLMEngineClient:
    """HTTP client for LLM engine (OpenAI-compatible)."""

    def __init__(self, config: LLMEngineConfig) -> None:
        self._config = config
        self._client = httpx.AsyncClient(timeout=config.timeout)

    async def close(self) -> None:
        await self._client.aclose()

    async def chat_completion(
        self,
        messages: list[dict[str, str]],
    ) -> dict[str, Any]:
        payload = {
            "messages": messages,
            "stream": False,
        }
        if self._config.model:
            payload["model"] = self._config.model
        response = await self._client.post(
            f"{self._config.base_url}/v1/chat/completions",
            json=payload,
        )
        response.raise_for_status()
        return response.json()

    async def chat_completion_stream(
        self,
        messages: list[dict[str, str]],
    ) -> AsyncGenerator[dict[str, Any], None]:
        payload = {
            "messages": messages,
            "stream": True,
        }
        if self._config.model:
            payload["model"] = self._config.model
        async with self._client.stream(
            "POST",
            f"{self._config.base_url}/v1/chat/completions",
            json=payload,
        ) as response:
            response.raise_for_status()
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
                except json.JSONDecodeError:
                    continue

                yield parsed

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
