"""
LLM Inference Service for ISDP LLM Engine.

Provides unified interface for LLM inference with support for:
- Mock backend for testing
- vLLM backend for production
- OpenAI-compatible backends
- Streaming responses
"""

import asyncio
import json
import logging
import time
import uuid
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import AsyncGenerator, Optional

from config import ModelBackend, ServiceConfig, get_config

logger = logging.getLogger(__name__)


class InferenceError(Exception):
    """Base exception for inference errors."""

    pass


class ModelNotReadyError(InferenceError):
    """Raised when the model is not ready for inference."""

    pass


class RequestTimeoutError(InferenceError):
    """Raised when a request times out."""

    pass


class FinishReason(str, Enum):
    """Reason for generation completion."""

    STOP = "stop"
    LENGTH = "length"
    CONTENT_FILTER = "content_filter"
    ERROR = "error"


@dataclass
class Message:
    """Chat message."""

    role: str
    content: str
    name: Optional[str] = None

    def to_dict(self) -> dict:
        """Convert to dictionary."""
        d = {"role": self.role, "content": self.content}
        if self.name:
            d["name"] = self.name
        return d


@dataclass
class GenerationConfig:
    """Configuration for text generation."""

    max_tokens: int = 2048
    temperature: float = 0.7
    top_p: float = 0.9
    top_k: int = 50
    repetition_penalty: float = 1.05
    frequency_penalty: float = 0.0
    presence_penalty: float = 0.0
    stop: list[str] = field(default_factory=list)
    stream: bool = False

    @classmethod
    def from_config(cls, config: ServiceConfig) -> "GenerationConfig":
        """Create from service configuration."""
        return cls(
            max_tokens=config.llm.max_tokens,
            temperature=config.llm.temperature,
            top_p=config.llm.top_p,
            top_k=config.llm.top_k,
            repetition_penalty=config.llm.repetition_penalty,
            frequency_penalty=config.llm.frequency_penalty,
            presence_penalty=config.llm.presence_penalty,
            stop=config.llm.stop_tokens.copy(),
        )


@dataclass
class TokenUsage:
    """Token usage statistics."""

    prompt_tokens: int = 0
    completion_tokens: int = 0
    total_tokens: int = 0


@dataclass
class CompletionChoice:
    """Single completion choice."""

    index: int
    text: str
    finish_reason: FinishReason
    logprobs: Optional[dict] = None


@dataclass
class ChatChoice:
    """Single chat completion choice."""

    index: int
    message: Message
    finish_reason: FinishReason


@dataclass
class CompletionResponse:
    """Completion response."""

    id: str
    object: str
    created: int
    model: str
    choices: list[CompletionChoice]
    usage: TokenUsage
    latency_ms: float = 0.0

    def to_dict(self) -> dict:
        """Convert to dictionary."""
        return {
            "id": self.id,
            "object": self.object,
            "created": self.created,
            "model": self.model,
            "choices": [
                {
                    "index": c.index,
                    "text": c.text,
                    "finish_reason": c.finish_reason.value,
                    "logprobs": c.logprobs,
                }
                for c in self.choices
            ],
            "usage": {
                "prompt_tokens": self.usage.prompt_tokens,
                "completion_tokens": self.usage.completion_tokens,
                "total_tokens": self.usage.total_tokens,
            },
        }


@dataclass
class ChatCompletionResponse:
    """Chat completion response."""

    id: str
    object: str
    created: int
    model: str
    choices: list[ChatChoice]
    usage: TokenUsage
    latency_ms: float = 0.0

    def to_dict(self) -> dict:
        """Convert to dictionary."""
        return {
            "id": self.id,
            "object": self.object,
            "created": self.created,
            "model": self.model,
            "choices": [
                {
                    "index": c.index,
                    "message": c.message.to_dict(),
                    "finish_reason": c.finish_reason.value,
                }
                for c in self.choices
            ],
            "usage": {
                "prompt_tokens": self.usage.prompt_tokens,
                "completion_tokens": self.usage.completion_tokens,
                "total_tokens": self.usage.total_tokens,
            },
        }


@dataclass
class StreamChunk:
    """Streaming response chunk."""

    id: str
    object: str
    created: int
    model: str
    delta: str
    finish_reason: Optional[FinishReason] = None

    def to_dict(self) -> dict:
        """Convert to dictionary."""
        return {
            "id": self.id,
            "object": self.object,
            "created": self.created,
            "model": self.model,
            "choices": [
                {
                    "index": 0,
                    "delta": {"content": self.delta} if self.delta else {},
                    "finish_reason": self.finish_reason.value if self.finish_reason else None,
                }
            ],
        }


class LLMBackend(ABC):
    """Abstract base class for LLM backends."""

    @abstractmethod
    async def initialize(self) -> None:
        """Initialize the backend."""
        pass

    @abstractmethod
    async def shutdown(self) -> None:
        """Shutdown the backend."""
        pass

    @abstractmethod
    async def is_ready(self) -> bool:
        """Check if the backend is ready."""
        pass

    @abstractmethod
    async def complete(
        self,
        prompt: str,
        config: GenerationConfig,
    ) -> CompletionResponse:
        """Generate text completion."""
        pass

    @abstractmethod
    async def chat(
        self,
        messages: list[Message],
        config: GenerationConfig,
    ) -> ChatCompletionResponse:
        """Generate chat completion."""
        pass

    @abstractmethod
    async def stream_complete(
        self,
        prompt: str,
        config: GenerationConfig,
    ) -> AsyncGenerator[StreamChunk, None]:
        """Stream text completion."""
        pass

    @abstractmethod
    async def stream_chat(
        self,
        messages: list[Message],
        config: GenerationConfig,
    ) -> AsyncGenerator[StreamChunk, None]:
        """Stream chat completion."""
        pass


class MockLLMBackend(LLMBackend):
    """
    Mock LLM backend for testing without actual model.

    Generates realistic-looking responses for power grid domain.
    """

    def __init__(self, model_name: str = "mock-qwen2.5-72b"):
        self.model_name = model_name
        self._ready = False
        self._request_count = 0

    async def initialize(self) -> None:
        """Initialize mock backend."""
        logger.info("Initializing mock LLM backend...")
        await asyncio.sleep(0.1)  # Simulate initialization
        self._ready = True
        logger.info("Mock LLM backend ready")

    async def shutdown(self) -> None:
        """Shutdown mock backend."""
        self._ready = False
        logger.info("Mock LLM backend shut down")

    async def is_ready(self) -> bool:
        """Check if mock backend is ready."""
        return self._ready

    def _generate_mock_response(
        self,
        prompt: str,
        is_chat: bool = False,
    ) -> str:
        """Generate a mock response based on prompt content."""
        prompt_lower = prompt.lower()

        # Check for scheduling-related keywords
        if any(word in prompt_lower for word in ["schedule", "dispatch", "计划", "调度"]):
            return self._generate_scheduling_response()

        # Check for ticket-related keywords
        if any(word in prompt_lower for word in ["ticket", "order", "permit", "操作票", "工作票"]):
            return self._generate_ticket_response()

        # Check for diagnosis-related keywords
        if any(word in prompt_lower for word in ["fault", "diagnosis", "alarm", "故障", "诊断"]):
            return self._generate_diagnosis_response()

        # Default response
        return self._generate_default_response()

    def _generate_scheduling_response(self) -> str:
        """Generate mock scheduling response."""
        return json.dumps(
            {
                "schedule_date": datetime.now().strftime("%Y-%m-%d"),
                "hourly_dispatch": [
                    {
                        "hour": i,
                        "generation_units": [
                            {"unit_id": "G1", "power_mw": 800 + i * 10, "status": "online"},
                            {"unit_id": "G2", "power_mw": 600 + i * 5, "status": "online"},
                        ],
                        "total_generation_mw": 1400 + i * 15,
                        "load_mw": 1350 + i * 15,
                        "reserve_mw": 50,
                    }
                    for i in range(24)
                ],
                "unit_commitments": [
                    {"unit_id": "G1", "start_time": "00:00", "stop_time": "24:00"},
                    {"unit_id": "G2", "start_time": "00:00", "stop_time": "24:00"},
                ],
                "warnings": ["Peak load expected at 19:00-21:00"],
                "notes": ["All units operating within normal parameters"],
            },
            ensure_ascii=False,
            indent=2,
        )

    def _generate_ticket_response(self) -> str:
        """Generate mock ticket response."""
        return json.dumps(
            {
                "ticket_type": "switching_order",
                "ticket_number": f"SW-{datetime.now().strftime('%Y%m%d')}-001",
                "equipment_id": "CB-220kV-Bay3",
                "operation_purpose": "Maintenance isolation",
                "pre_operation_checks": [
                    {
                        "check_id": "CHK-001",
                        "description": "Verify load transfer completed",
                        "expected_result": "No load on feeder",
                        "verification_method": "SCADA display",
                    },
                ],
                "switching_steps": [
                    {
                        "step_number": 1,
                        "action": "Open circuit breaker CB-220kV-Bay3",
                        "equipment": "CB-220kV-Bay3",
                        "expected_indication": "Breaker open, green light",
                        "safety_notes": "Verify zero current before proceeding",
                    },
                    {
                        "step_number": 2,
                        "action": "Open disconnector DS-220kV-Bay3-1",
                        "equipment": "DS-220kV-Bay3-1",
                        "expected_indication": "Disconnector open",
                        "safety_notes": "Wait for interlock release",
                    },
                ],
                "safety_warnings": [
                    "High voltage equipment - maintain safe distance",
                    "Verify no-voltage before any physical access",
                ],
            },
            ensure_ascii=False,
            indent=2,
        )

    def _generate_diagnosis_response(self) -> str:
        """Generate mock diagnosis response."""
        return json.dumps(
            {
                "analysis_id": f"DIAG-{datetime.now().strftime('%Y%m%d%H%M%S')}",
                "root_cause": {
                    "primary_cause": "Single-phase ground fault on Line-220kV-001",
                    "contributing_factors": [
                        "Weather conditions: Heavy rainfall",
                        "Insulator contamination detected during last inspection",
                    ],
                    "confidence_level": 0.85,
                    "evidence": [
                        "Distance relay Zone 1 operation at 14:30:05.123",
                        "Ground fault current: 2.5kA detected",
                    ],
                },
                "event_sequence": [
                    {
                        "sequence_number": 1,
                        "timestamp": "14:30:05.100",
                        "event": "Fault inception",
                        "equipment": "Line-220kV-001",
                        "significance": "Initial fault event",
                    },
                    {
                        "sequence_number": 2,
                        "timestamp": "14:30:05.123",
                        "event": "Distance relay Zone 1 trip",
                        "equipment": "Relay-21-Line1",
                        "significance": "Protection operation",
                    },
                ],
                "impact_assessment": {
                    "load_lost_mw": 150,
                    "customers_affected": 0,
                    "duration_minutes": 45,
                    "equipment_damage": [],
                    "grid_stability_impact": "Minor - N-1 contingency maintained",
                },
                "immediate_actions": [
                    {
                        "priority": "High",
                        "action": "Patrol line for fault location",
                        "responsible": "Field crew",
                        "deadline": "Within 1 hour",
                    },
                ],
            },
            ensure_ascii=False,
            indent=2,
        )

    def _generate_default_response(self) -> str:
        """Generate default mock response."""
        return (
            "Based on my analysis of the power grid operational data, "
            "I recommend the following actions:\n\n"
            "1. Continue monitoring the current load levels\n"
            "2. Ensure all protection systems are in normal state\n"
            "3. Verify communication links with remote substations\n\n"
            "The grid is currently operating within normal parameters. "
            "No immediate concerns have been identified."
        )

    def _estimate_tokens(self, text: str) -> int:
        """Estimate token count (rough approximation)."""
        # Rough estimate: 1 token per 4 characters for English, 1 token per 2 characters for Chinese
        return len(text) // 3

    async def complete(
        self,
        prompt: str,
        config: GenerationConfig,
    ) -> CompletionResponse:
        """Generate mock text completion."""
        if not self._ready:
            raise ModelNotReadyError("Mock backend not initialized")

        start_time = time.time()
        self._request_count += 1

        # Simulate processing time
        await asyncio.sleep(0.1 + len(prompt) / 10000)

        response_text = self._generate_mock_response(prompt)

        # Truncate if needed
        if len(response_text) > config.max_tokens * 4:
            response_text = response_text[: config.max_tokens * 4]

        latency_ms = (time.time() - start_time) * 1000

        return CompletionResponse(
            id=f"cmpl-{uuid.uuid4().hex[:8]}",
            object="text_completion",
            created=int(time.time()),
            model=self.model_name,
            choices=[
                CompletionChoice(
                    index=0,
                    text=response_text,
                    finish_reason=FinishReason.STOP,
                )
            ],
            usage=TokenUsage(
                prompt_tokens=self._estimate_tokens(prompt),
                completion_tokens=self._estimate_tokens(response_text),
                total_tokens=self._estimate_tokens(prompt) + self._estimate_tokens(response_text),
            ),
            latency_ms=latency_ms,
        )

    async def chat(
        self,
        messages: list[Message],
        config: GenerationConfig,
    ) -> ChatCompletionResponse:
        """Generate mock chat completion."""
        if not self._ready:
            raise ModelNotReadyError("Mock backend not initialized")

        start_time = time.time()
        self._request_count += 1

        # Combine messages for context
        combined_prompt = "\n".join(f"{msg.role}: {msg.content}" for msg in messages)

        # Simulate processing time
        await asyncio.sleep(0.1 + len(combined_prompt) / 10000)

        response_text = self._generate_mock_response(combined_prompt, is_chat=True)

        latency_ms = (time.time() - start_time) * 1000

        return ChatCompletionResponse(
            id=f"chatcmpl-{uuid.uuid4().hex[:8]}",
            object="chat.completion",
            created=int(time.time()),
            model=self.model_name,
            choices=[
                ChatChoice(
                    index=0,
                    message=Message(role="assistant", content=response_text),
                    finish_reason=FinishReason.STOP,
                )
            ],
            usage=TokenUsage(
                prompt_tokens=self._estimate_tokens(combined_prompt),
                completion_tokens=self._estimate_tokens(response_text),
                total_tokens=self._estimate_tokens(combined_prompt)
                + self._estimate_tokens(response_text),
            ),
            latency_ms=latency_ms,
        )

    async def stream_complete(
        self,
        prompt: str,
        config: GenerationConfig,
    ) -> AsyncGenerator[StreamChunk, None]:
        """Stream mock text completion."""
        if not self._ready:
            raise ModelNotReadyError("Mock backend not initialized")

        self._request_count += 1
        response_text = self._generate_mock_response(prompt)
        chunk_id = f"cmpl-{uuid.uuid4().hex[:8]}"
        created = int(time.time())

        # Stream in chunks
        chunk_size = 20
        for i in range(0, len(response_text), chunk_size):
            chunk_text = response_text[i : i + chunk_size]
            is_final = i + chunk_size >= len(response_text)

            yield StreamChunk(
                id=chunk_id,
                object="text_completion.chunk",
                created=created,
                model=self.model_name,
                delta=chunk_text,
                finish_reason=FinishReason.STOP if is_final else None,
            )

            await asyncio.sleep(0.02)  # Simulate streaming delay

    async def stream_chat(
        self,
        messages: list[Message],
        config: GenerationConfig,
    ) -> AsyncGenerator[StreamChunk, None]:
        """Stream mock chat completion."""
        if not self._ready:
            raise ModelNotReadyError("Mock backend not initialized")

        self._request_count += 1
        combined_prompt = "\n".join(f"{msg.role}: {msg.content}" for msg in messages)
        response_text = self._generate_mock_response(combined_prompt, is_chat=True)
        chunk_id = f"chatcmpl-{uuid.uuid4().hex[:8]}"
        created = int(time.time())

        # Stream in chunks
        chunk_size = 20
        for i in range(0, len(response_text), chunk_size):
            chunk_text = response_text[i : i + chunk_size]
            is_final = i + chunk_size >= len(response_text)

            yield StreamChunk(
                id=chunk_id,
                object="chat.completion.chunk",
                created=created,
                model=self.model_name,
                delta=chunk_text,
                finish_reason=FinishReason.STOP if is_final else None,
            )

            await asyncio.sleep(0.02)  # Simulate streaming delay


class VLLMBackend(LLMBackend):
    """
    vLLM backend for production inference.

    Connects to a vLLM server via OpenAI-compatible API.
    """

    def __init__(self, config: ServiceConfig):
        self.config = config
        self.model_name = config.llm.model_name
        self._ready = False
        self._client = None
        self._base_url = f"http://{config.vllm.host}:{config.vllm.port}/v1"

    async def initialize(self) -> None:
        """Initialize vLLM backend."""
        try:
            import httpx

            self._client = httpx.AsyncClient(
                base_url=self._base_url,
                timeout=self.config.vllm.request_timeout,
            )

            # Check server health
            response = await self._client.get("/models")
            if response.status_code == 200:
                self._ready = True
                logger.info(f"vLLM backend connected to {self._base_url}")
            else:
                logger.warning(f"vLLM server returned {response.status_code}")

        except ImportError:
            logger.error("httpx not installed, cannot use vLLM backend")
            raise InferenceError("httpx required for vLLM backend")
        except Exception as e:
            logger.warning(f"Failed to connect to vLLM server: {e}")
            # Don't raise - allow fallback to mock

    async def shutdown(self) -> None:
        """Shutdown vLLM backend."""
        if self._client:
            await self._client.aclose()
        self._ready = False
        logger.info("vLLM backend shut down")

    async def is_ready(self) -> bool:
        """Check if vLLM backend is ready."""
        return self._ready

    @staticmethod
    def _parse_finish_reason(raw: str) -> FinishReason:
        """Parse finish_reason safely, falling back to STOP for unknown values."""
        try:
            return FinishReason(raw)
        except ValueError:
            logger.debug(f"Unknown finish_reason '{raw}', defaulting to STOP")
            return FinishReason.STOP

    async def complete(
        self,
        prompt: str,
        config: GenerationConfig,
    ) -> CompletionResponse:
        """Generate text completion via vLLM."""
        if not self._ready or not self._client:
            raise ModelNotReadyError("vLLM backend not ready")

        start_time = time.time()

        payload = {
            "model": self.model_name,
            "prompt": prompt,
            "max_tokens": config.max_tokens,
            "temperature": config.temperature,
            "top_p": config.top_p,
            "stop": config.stop if config.stop else None,
        }

        try:
            response = await self._client.post("/completions", json=payload)
            response.raise_for_status()
            data = response.json()

            latency_ms = (time.time() - start_time) * 1000

            raw_choices = data.get("choices", [])
            if not raw_choices:
                raise InferenceError("No choices returned from vLLM completion")

            return CompletionResponse(
                id=data.get("id", f"cmpl-{uuid.uuid4().hex[:8]}"),
                object="text_completion",
                created=data.get("created", int(time.time())),
                model=data.get("model", self.model_name),
                choices=[
                    CompletionChoice(
                        index=c.get("index", 0),
                        text=c.get("text", ""),
                        finish_reason=self._parse_finish_reason(c.get("finish_reason", "stop")),
                    )
                    for c in raw_choices
                ],
                usage=TokenUsage(
                    prompt_tokens=data.get("usage", {}).get("prompt_tokens", 0),
                    completion_tokens=data.get("usage", {}).get("completion_tokens", 0),
                    total_tokens=data.get("usage", {}).get("total_tokens", 0),
                ),
                latency_ms=latency_ms,
            )

        except Exception as e:
            logger.error(f"vLLM completion error: {e}")
            raise InferenceError(f"Completion failed: {e}")

    async def chat(
        self,
        messages: list[Message],
        config: GenerationConfig,
    ) -> ChatCompletionResponse:
        """Generate chat completion via vLLM."""
        if not self._ready or not self._client:
            raise ModelNotReadyError("vLLM backend not ready")

        start_time = time.time()

        payload = {
            "model": self.model_name,
            "messages": [msg.to_dict() for msg in messages],
            "max_tokens": config.max_tokens,
            "temperature": config.temperature,
            "top_p": config.top_p,
            "stop": config.stop if config.stop else None,
        }

        try:
            response = await self._client.post("/chat/completions", json=payload)
            response.raise_for_status()
            data = response.json()

            latency_ms = (time.time() - start_time) * 1000

            raw_choices = data.get("choices", [])
            if not raw_choices:
                raise InferenceError("No choices returned from vLLM chat completion")

            return ChatCompletionResponse(
                id=data.get("id", f"chatcmpl-{uuid.uuid4().hex[:8]}"),
                object="chat.completion",
                created=data.get("created", int(time.time())),
                model=data.get("model", self.model_name),
                choices=[
                    ChatChoice(
                        index=c.get("index", 0),
                        message=Message(
                            role=c.get("message", {}).get("role", "assistant"),
                            content=c.get("message", {}).get("content", ""),
                        ),
                        finish_reason=self._parse_finish_reason(c.get("finish_reason", "stop")),
                    )
                    for c in raw_choices
                ],
                usage=TokenUsage(
                    prompt_tokens=data.get("usage", {}).get("prompt_tokens", 0),
                    completion_tokens=data.get("usage", {}).get("completion_tokens", 0),
                    total_tokens=data.get("usage", {}).get("total_tokens", 0),
                ),
                latency_ms=latency_ms,
            )

        except Exception as e:
            logger.error(f"vLLM chat error: {e}")
            raise InferenceError(f"Chat completion failed: {e}")

    async def stream_complete(
        self,
        prompt: str,
        config: GenerationConfig,
    ) -> AsyncGenerator[StreamChunk, None]:
        """Stream text completion via vLLM."""
        # Placeholder - would implement SSE streaming
        response = await self.complete(prompt, config)
        yield StreamChunk(
            id=response.id,
            object="text_completion.chunk",
            created=response.created,
            model=response.model,
            delta=response.choices[0].text if response.choices else "",
            finish_reason=FinishReason.STOP,
        )

    async def stream_chat(
        self,
        messages: list[Message],
        config: GenerationConfig,
    ) -> AsyncGenerator[StreamChunk, None]:
        """Stream chat completion via vLLM."""
        # Placeholder - would implement SSE streaming
        response = await self.chat(messages, config)
        yield StreamChunk(
            id=response.id,
            object="chat.completion.chunk",
            created=response.created,
            model=response.model,
            delta=response.choices[0].message.content if response.choices else "",
            finish_reason=FinishReason.STOP,
        )


class InferenceService:
    """
    Main inference service that manages backends and provides unified API.
    """

    def __init__(self, config: Optional[ServiceConfig] = None):
        """
        Initialize inference service.

        Args:
            config: Service configuration
        """
        self.config = config or get_config()
        self._backend: Optional[LLMBackend] = None
        self._default_config: Optional[GenerationConfig] = None
        self._initialized = False

    async def initialize(self) -> None:
        """Initialize the inference service and backend."""
        if self._initialized:
            return

        logger.info(f"Initializing inference service with backend: {self.config.backend}")

        # Create backend based on configuration
        if self.config.backend == ModelBackend.MOCK:
            self._backend = MockLLMBackend(self.config.llm.model_name)
        elif self.config.backend == ModelBackend.VLLM:
            self._backend = VLLMBackend(self.config)
        else:
            logger.warning(f"Unknown backend {self.config.backend}, falling back to mock")
            self._backend = MockLLMBackend(self.config.llm.model_name)

        await self._backend.initialize()
        self._default_config = GenerationConfig.from_config(self.config)

        if not await self._backend.is_ready():
            logger.warning(
                f"Backend {self.config.backend} initialized but not ready "
                "(vLLM server may be unreachable)"
            )

        self._initialized = True
        logger.info("Inference service initialized")

    async def shutdown(self) -> None:
        """Shutdown the inference service."""
        if self._backend:
            await self._backend.shutdown()
        self._initialized = False
        logger.info("Inference service shut down")

    async def is_ready(self) -> bool:
        """Check if the service is ready for inference."""
        if not self._initialized or not self._backend:
            return False
        return await self._backend.is_ready()

    async def complete(
        self,
        prompt: str,
        max_tokens: Optional[int] = None,
        temperature: Optional[float] = None,
        top_p: Optional[float] = None,
        stop: Optional[list[str]] = None,
        stream: bool = False,
    ) -> CompletionResponse | AsyncGenerator[StreamChunk, None]:
        """
        Generate text completion.

        Args:
            prompt: Input prompt
            max_tokens: Maximum tokens to generate
            temperature: Sampling temperature
            top_p: Top-p sampling parameter
            stop: Stop sequences
            stream: Whether to stream the response

        Returns:
            CompletionResponse or AsyncGenerator for streaming
        """
        if not await self.is_ready():
            raise ModelNotReadyError("Inference service not ready")

        config = GenerationConfig(
            max_tokens=max_tokens if max_tokens is not None else self._default_config.max_tokens,
            temperature=(
                temperature if temperature is not None else self._default_config.temperature
            ),
            top_p=top_p if top_p is not None else self._default_config.top_p,
            stop=stop or self._default_config.stop.copy(),
            stream=stream,
        )

        if stream:
            return self._backend.stream_complete(prompt, config)
        else:
            return await self._backend.complete(prompt, config)

    async def chat(
        self,
        messages: list[dict[str, str]] | list[Message],
        max_tokens: Optional[int] = None,
        temperature: Optional[float] = None,
        top_p: Optional[float] = None,
        stop: Optional[list[str]] = None,
        stream: bool = False,
    ) -> ChatCompletionResponse | AsyncGenerator[StreamChunk, None]:
        """
        Generate chat completion.

        Args:
            messages: Chat messages (list of dicts with 'role' and 'content')
            max_tokens: Maximum tokens to generate
            temperature: Sampling temperature
            top_p: Top-p sampling parameter
            stop: Stop sequences
            stream: Whether to stream the response

        Returns:
            ChatCompletionResponse or AsyncGenerator for streaming
        """
        if not await self.is_ready():
            raise ModelNotReadyError("Inference service not ready")

        # Convert dict messages to Message objects
        msg_objects = []
        for msg in messages:
            if isinstance(msg, Message):
                msg_objects.append(msg)
            else:
                msg_objects.append(
                    Message(
                        role=msg.get("role", "user"),
                        content=msg.get("content", ""),
                        name=msg.get("name"),
                    )
                )

        config = GenerationConfig(
            max_tokens=max_tokens if max_tokens is not None else self._default_config.max_tokens,
            temperature=(
                temperature if temperature is not None else self._default_config.temperature
            ),
            top_p=top_p if top_p is not None else self._default_config.top_p,
            stop=stop or self._default_config.stop.copy(),
            stream=stream,
        )

        if stream:
            return self._backend.stream_chat(msg_objects, config)
        else:
            return await self._backend.chat(msg_objects, config)


# Global inference service instance
_inference_service: Optional[InferenceService] = None
_inference_service_lock: asyncio.Lock = asyncio.Lock()


async def get_inference_service() -> InferenceService:
    """Get the global inference service instance."""
    global _inference_service
    if _inference_service is not None:
        return _inference_service
    async with _inference_service_lock:
        if _inference_service is None:
            _inference_service = InferenceService()
            await _inference_service.initialize()
    return _inference_service


async def create_inference_service(config: ServiceConfig) -> InferenceService:
    """Create and set the global inference service."""
    global _inference_service
    async with _inference_service_lock:
        if _inference_service is not None:
            await _inference_service.shutdown()
        _inference_service = InferenceService(config)
        await _inference_service.initialize()
    return _inference_service
