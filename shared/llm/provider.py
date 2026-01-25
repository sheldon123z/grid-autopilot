"""
Unified LLM Provider Interface.

This module defines the abstract base class for all LLM providers,
along with common data types for messages, responses, and configuration.
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import datetime
from enum import Enum
from typing import (
    Any,
    AsyncIterator,
    Dict,
    Iterator,
    List,
    Optional,
    Union,
)


class MessageRole(str, Enum):
    """Role of message sender in conversation."""

    SYSTEM = "system"
    USER = "user"
    ASSISTANT = "assistant"
    FUNCTION = "function"
    TOOL = "tool"


@dataclass
class Message:
    """
    A message in the conversation.

    Attributes:
        role: The role of the message sender
        content: The text content of the message
        name: Optional name for function/tool messages
        function_call: Optional function call information
        tool_calls: Optional tool call information
        tool_call_id: Optional tool call ID for tool response messages
    """

    role: MessageRole
    content: str
    name: Optional[str] = None
    function_call: Optional[Dict[str, Any]] = None
    tool_calls: Optional[List[Dict[str, Any]]] = None
    tool_call_id: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        """Convert message to dictionary format."""
        result: Dict[str, Any] = {
            "role": self.role.value if isinstance(self.role, MessageRole) else self.role,
            "content": self.content,
        }
        if self.name:
            result["name"] = self.name
        if self.function_call:
            result["function_call"] = self.function_call
        if self.tool_calls:
            result["tool_calls"] = self.tool_calls
        if self.tool_call_id:
            result["tool_call_id"] = self.tool_call_id
        return result

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Message":
        """Create message from dictionary."""
        role = data.get("role", "user")
        if isinstance(role, str):
            role = MessageRole(role)
        return cls(
            role=role,
            content=data.get("content", ""),
            name=data.get("name"),
            function_call=data.get("function_call"),
            tool_calls=data.get("tool_calls"),
            tool_call_id=data.get("tool_call_id"),
        )

    @classmethod
    def system(cls, content: str) -> "Message":
        """Create a system message."""
        return cls(role=MessageRole.SYSTEM, content=content)

    @classmethod
    def user(cls, content: str) -> "Message":
        """Create a user message."""
        return cls(role=MessageRole.USER, content=content)

    @classmethod
    def assistant(cls, content: str) -> "Message":
        """Create an assistant message."""
        return cls(role=MessageRole.ASSISTANT, content=content)


@dataclass
class UsageStats:
    """Token usage statistics."""

    prompt_tokens: int = 0
    completion_tokens: int = 0
    total_tokens: int = 0

    def to_dict(self) -> Dict[str, int]:
        """Convert to dictionary."""
        return {
            "prompt_tokens": self.prompt_tokens,
            "completion_tokens": self.completion_tokens,
            "total_tokens": self.total_tokens,
        }


@dataclass
class LLMResponse:
    """
    Response from LLM provider.

    Attributes:
        content: Generated text content
        finish_reason: Reason for completion (stop, length, etc.)
        model: Model used for generation
        usage: Token usage statistics
        function_call: Function call if requested
        tool_calls: Tool calls if requested
        raw_response: Raw response from provider for debugging
        created_at: Timestamp of response
        provider: Name of the provider
        latency_ms: Request latency in milliseconds
    """

    content: str
    finish_reason: Optional[str] = None
    model: Optional[str] = None
    usage: Optional[UsageStats] = None
    function_call: Optional[Dict[str, Any]] = None
    tool_calls: Optional[List[Dict[str, Any]]] = None
    raw_response: Optional[Dict[str, Any]] = None
    created_at: Optional[datetime] = None
    provider: Optional[str] = None
    latency_ms: Optional[float] = None

    def to_dict(self) -> Dict[str, Any]:
        """Convert response to dictionary."""
        result: Dict[str, Any] = {
            "content": self.content,
            "finish_reason": self.finish_reason,
            "model": self.model,
            "provider": self.provider,
        }
        if self.usage:
            result["usage"] = self.usage.to_dict()
        if self.function_call:
            result["function_call"] = self.function_call
        if self.tool_calls:
            result["tool_calls"] = self.tool_calls
        if self.created_at:
            result["created_at"] = self.created_at.isoformat()
        if self.latency_ms is not None:
            result["latency_ms"] = self.latency_ms
        return result


@dataclass
class StreamChunk:
    """
    A chunk from streaming response.

    Attributes:
        content: Text content delta
        finish_reason: Reason for completion if this is final chunk
        function_call: Partial function call if streaming
        tool_calls: Partial tool calls if streaming
        is_final: Whether this is the final chunk
        usage: Token usage statistics (typically only in final chunk)
    """

    content: str = ""
    finish_reason: Optional[str] = None
    function_call: Optional[Dict[str, Any]] = None
    tool_calls: Optional[List[Dict[str, Any]]] = None
    is_final: bool = False
    usage: Optional[UsageStats] = None


@dataclass
class GenerationConfig:
    """
    Configuration for text generation.

    Attributes:
        temperature: Sampling temperature (0.0 to 2.0)
        max_tokens: Maximum tokens to generate
        top_p: Nucleus sampling probability
        top_k: Top-k sampling (not supported by all providers)
        frequency_penalty: Frequency penalty (-2.0 to 2.0)
        presence_penalty: Presence penalty (-2.0 to 2.0)
        stop: Stop sequences
        seed: Random seed for reproducibility
        logprobs: Whether to return log probabilities
        n: Number of completions to generate
        response_format: Response format specification
        tools: Tool definitions for function calling
        tool_choice: Tool choice mode (auto, none, or specific)
    """

    temperature: float = 0.7
    max_tokens: Optional[int] = None
    top_p: float = 1.0
    top_k: Optional[int] = None
    frequency_penalty: float = 0.0
    presence_penalty: float = 0.0
    stop: Optional[List[str]] = None
    seed: Optional[int] = None
    logprobs: bool = False
    n: int = 1
    response_format: Optional[Dict[str, Any]] = None
    tools: Optional[List[Dict[str, Any]]] = None
    tool_choice: Optional[Union[str, Dict[str, Any]]] = None

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary, excluding None values."""
        result: Dict[str, Any] = {}
        if self.temperature is not None:
            result["temperature"] = self.temperature
        if self.max_tokens is not None:
            result["max_tokens"] = self.max_tokens
        if self.top_p is not None:
            result["top_p"] = self.top_p
        if self.top_k is not None:
            result["top_k"] = self.top_k
        if self.frequency_penalty != 0.0:
            result["frequency_penalty"] = self.frequency_penalty
        if self.presence_penalty != 0.0:
            result["presence_penalty"] = self.presence_penalty
        if self.stop:
            result["stop"] = self.stop
        if self.seed is not None:
            result["seed"] = self.seed
        if self.logprobs:
            result["logprobs"] = self.logprobs
        if self.n != 1:
            result["n"] = self.n
        if self.response_format:
            result["response_format"] = self.response_format
        if self.tools:
            result["tools"] = self.tools
        if self.tool_choice:
            result["tool_choice"] = self.tool_choice
        return result


@dataclass
class ProviderCapabilities:
    """
    Capabilities of an LLM provider.

    Attributes:
        streaming: Supports streaming responses
        function_calling: Supports function/tool calling
        vision: Supports vision/image inputs
        embeddings: Supports embeddings generation
        json_mode: Supports structured JSON output
        system_messages: Supports system messages
        max_context_length: Maximum context window size
    """

    streaming: bool = True
    function_calling: bool = False
    vision: bool = False
    embeddings: bool = False
    json_mode: bool = False
    system_messages: bool = True
    max_context_length: int = 4096


class LLMProviderError(Exception):
    """Base exception for LLM provider errors."""

    def __init__(
        self,
        message: str,
        provider: Optional[str] = None,
        status_code: Optional[int] = None,
        response_body: Optional[str] = None,
    ):
        super().__init__(message)
        self.provider = provider
        self.status_code = status_code
        self.response_body = response_body


class RateLimitError(LLMProviderError):
    """Rate limit exceeded error."""

    pass


class AuthenticationError(LLMProviderError):
    """Authentication failed error."""

    pass


class InvalidRequestError(LLMProviderError):
    """Invalid request error."""

    pass


class ModelNotFoundError(LLMProviderError):
    """Model not found error."""

    pass


class LLMProvider(ABC):
    """
    Abstract base class for LLM providers.

    All LLM provider implementations must inherit from this class and
    implement the abstract methods for generation and streaming.

    Example usage:
        provider = create_provider(config)

        # Single completion
        response = provider.generate("What is the capital of France?")

        # Chat completion
        messages = [
            Message.system("You are a helpful assistant."),
            Message.user("What is the capital of France?"),
        ]
        response = provider.chat(messages)

        # Streaming
        for chunk in provider.stream("Tell me a story"):
            print(chunk.content, end="", flush=True)

        # Async usage
        response = await provider.agenerate("Hello")
        async for chunk in provider.astream("Hello"):
            print(chunk.content, end="", flush=True)
    """

    def __init__(self, model: str, **kwargs: Any):
        """
        Initialize the provider.

        Args:
            model: Model identifier to use
            **kwargs: Additional provider-specific options
        """
        self._model = model
        self._default_config = GenerationConfig()

    @property
    def model(self) -> str:
        """Get the model identifier."""
        return self._model

    @property
    @abstractmethod
    def provider_name(self) -> str:
        """Get the provider name."""
        pass

    @property
    @abstractmethod
    def capabilities(self) -> ProviderCapabilities:
        """Get provider capabilities."""
        pass

    def set_default_config(self, config: GenerationConfig) -> None:
        """Set default generation configuration."""
        self._default_config = config

    def _merge_config(self, config: Optional[GenerationConfig]) -> GenerationConfig:
        """Merge provided config with defaults."""
        if config is None:
            return self._default_config
        # Create a new config with defaults where not specified
        merged = GenerationConfig(
            temperature=(
                config.temperature
                if config.temperature is not None
                else self._default_config.temperature
            ),
            max_tokens=(
                config.max_tokens
                if config.max_tokens is not None
                else self._default_config.max_tokens
            ),
            top_p=config.top_p if config.top_p is not None else self._default_config.top_p,
            top_k=config.top_k if config.top_k is not None else self._default_config.top_k,
            frequency_penalty=config.frequency_penalty,
            presence_penalty=config.presence_penalty,
            stop=config.stop if config.stop else self._default_config.stop,
            seed=config.seed if config.seed is not None else self._default_config.seed,
            logprobs=config.logprobs,
            n=config.n,
            response_format=(
                config.response_format
                if config.response_format
                else self._default_config.response_format
            ),
            tools=config.tools if config.tools else self._default_config.tools,
            tool_choice=(
                config.tool_choice if config.tool_choice else self._default_config.tool_choice
            ),
        )
        return merged

    # ==================== Synchronous Methods ====================

    @abstractmethod
    def generate(
        self,
        prompt: str,
        config: Optional[GenerationConfig] = None,
        **kwargs: Any,
    ) -> LLMResponse:
        """
        Generate text from a single prompt.

        Args:
            prompt: The input prompt
            config: Generation configuration
            **kwargs: Additional provider-specific options

        Returns:
            LLMResponse with generated content
        """
        pass

    @abstractmethod
    def chat(
        self,
        messages: List[Message],
        config: Optional[GenerationConfig] = None,
        **kwargs: Any,
    ) -> LLMResponse:
        """
        Generate response from a conversation.

        Args:
            messages: List of conversation messages
            config: Generation configuration
            **kwargs: Additional provider-specific options

        Returns:
            LLMResponse with generated content
        """
        pass

    @abstractmethod
    def stream(
        self,
        prompt: str,
        config: Optional[GenerationConfig] = None,
        **kwargs: Any,
    ) -> Iterator[StreamChunk]:
        """
        Stream generated text from a single prompt.

        Args:
            prompt: The input prompt
            config: Generation configuration
            **kwargs: Additional provider-specific options

        Yields:
            StreamChunk with content deltas
        """
        pass

    @abstractmethod
    def stream_chat(
        self,
        messages: List[Message],
        config: Optional[GenerationConfig] = None,
        **kwargs: Any,
    ) -> Iterator[StreamChunk]:
        """
        Stream response from a conversation.

        Args:
            messages: List of conversation messages
            config: Generation configuration
            **kwargs: Additional provider-specific options

        Yields:
            StreamChunk with content deltas
        """
        pass

    # ==================== Asynchronous Methods ====================

    @abstractmethod
    async def agenerate(
        self,
        prompt: str,
        config: Optional[GenerationConfig] = None,
        **kwargs: Any,
    ) -> LLMResponse:
        """
        Async generate text from a single prompt.

        Args:
            prompt: The input prompt
            config: Generation configuration
            **kwargs: Additional provider-specific options

        Returns:
            LLMResponse with generated content
        """
        pass

    @abstractmethod
    async def achat(
        self,
        messages: List[Message],
        config: Optional[GenerationConfig] = None,
        **kwargs: Any,
    ) -> LLMResponse:
        """
        Async generate response from a conversation.

        Args:
            messages: List of conversation messages
            config: Generation configuration
            **kwargs: Additional provider-specific options

        Returns:
            LLMResponse with generated content
        """
        pass

    @abstractmethod
    async def astream(
        self,
        prompt: str,
        config: Optional[GenerationConfig] = None,
        **kwargs: Any,
    ) -> AsyncIterator[StreamChunk]:
        """
        Async stream generated text from a single prompt.

        Args:
            prompt: The input prompt
            config: Generation configuration
            **kwargs: Additional provider-specific options

        Yields:
            StreamChunk with content deltas
        """
        pass

    @abstractmethod
    async def astream_chat(
        self,
        messages: List[Message],
        config: Optional[GenerationConfig] = None,
        **kwargs: Any,
    ) -> AsyncIterator[StreamChunk]:
        """
        Async stream response from a conversation.

        Args:
            messages: List of conversation messages
            config: Generation configuration
            **kwargs: Additional provider-specific options

        Yields:
            StreamChunk with content deltas
        """
        pass

    # ==================== Optional Methods ====================

    def count_tokens(self, text: str) -> int:
        """
        Count tokens in text.

        Default implementation raises NotImplementedError.
        Providers may override this with accurate tokenization.

        Args:
            text: Text to count tokens for

        Returns:
            Token count
        """
        raise NotImplementedError(f"{self.provider_name} does not support token counting")

    def validate_messages(self, messages: List[Message]) -> bool:
        """
        Validate message list.

        Args:
            messages: Messages to validate

        Returns:
            True if valid

        Raises:
            InvalidRequestError if invalid
        """
        if not messages:
            raise InvalidRequestError("Messages list cannot be empty")
        return True

    def health_check(self) -> bool:
        """
        Check if provider is healthy and reachable.

        Returns:
            True if healthy
        """
        try:
            self.generate("Hello", config=GenerationConfig(max_tokens=5))
            return True
        except Exception:
            return False

    async def ahealth_check(self) -> bool:
        """
        Async health check.

        Returns:
            True if healthy
        """
        try:
            await self.agenerate("Hello", config=GenerationConfig(max_tokens=5))
            return True
        except Exception:
            return False

    def close(self) -> None:
        """Close provider and cleanup resources."""
        pass

    async def aclose(self) -> None:
        """Async close provider and cleanup resources."""
        pass

    def __enter__(self) -> "LLMProvider":
        """Context manager entry."""
        return self

    def __exit__(self, exc_type: Any, exc_val: Any, exc_tb: Any) -> None:
        """Context manager exit."""
        self.close()

    async def __aenter__(self) -> "LLMProvider":
        """Async context manager entry."""
        return self

    async def __aexit__(self, exc_type: Any, exc_val: Any, exc_tb: Any) -> None:
        """Async context manager exit."""
        await self.aclose()
