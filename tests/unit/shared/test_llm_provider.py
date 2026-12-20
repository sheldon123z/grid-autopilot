"""Tests for shared/llm/provider.py - LLM Provider Interface."""

from datetime import datetime

import pytest

from shared.llm.provider import (AuthenticationError, GenerationConfig,
                                 InvalidRequestError, LLMProvider,
                                 LLMProviderError, LLMResponse, Message,
                                 MessageRole, ModelNotFoundError,
                                 ProviderCapabilities, RateLimitError,
                                 StreamChunk, UsageStats)


class TestMessageRole:
    """Test MessageRole enum."""

    def test_all_roles_exist(self):
        """Verify all message roles are defined."""
        assert MessageRole.SYSTEM.value == "system"
        assert MessageRole.USER.value == "user"
        assert MessageRole.ASSISTANT.value == "assistant"
        assert MessageRole.FUNCTION.value == "function"
        assert MessageRole.TOOL.value == "tool"


class TestMessage:
    """Test Message dataclass."""

    def test_basic_message_creation(self):
        """Test creating a basic message."""
        msg = Message(role=MessageRole.USER, content="Hello")
        assert msg.role == MessageRole.USER
        assert msg.content == "Hello"
        assert msg.name is None
        assert msg.function_call is None
        assert msg.tool_calls is None
        assert msg.tool_call_id is None

    def test_message_with_optional_fields(self):
        """Test message with optional fields."""
        msg = Message(
            role=MessageRole.FUNCTION,
            content="result",
            name="get_weather",
            function_call={"name": "get_weather", "arguments": "{}"},
        )
        assert msg.name == "get_weather"
        assert msg.function_call is not None

    def test_to_dict(self):
        """Test message to_dict conversion."""
        msg = Message(
            role=MessageRole.USER,
            content="Test message",
            name="test_func",
        )
        d = msg.to_dict()
        assert d["role"] == "user"
        assert d["content"] == "Test message"
        assert d["name"] == "test_func"
        assert "function_call" not in d  # None values excluded

    def test_to_dict_with_tool_calls(self):
        """Test to_dict includes tool_calls when present."""
        msg = Message(
            role=MessageRole.ASSISTANT,
            content="",
            tool_calls=[{"id": "call_1", "function": {"name": "test"}}],
        )
        d = msg.to_dict()
        assert "tool_calls" in d
        assert len(d["tool_calls"]) == 1

    def test_from_dict_basic(self):
        """Test creating message from dict."""
        data = {"role": "user", "content": "Hello from dict"}
        msg = Message.from_dict(data)
        assert msg.role == MessageRole.USER
        assert msg.content == "Hello from dict"

    def test_from_dict_with_all_fields(self):
        """Test from_dict with all fields."""
        data = {
            "role": "tool",
            "content": "Tool result",
            "name": "calculator",
            "tool_call_id": "call_123",
        }
        msg = Message.from_dict(data)
        assert msg.role == MessageRole.TOOL
        assert msg.tool_call_id == "call_123"

    def test_factory_methods(self):
        """Test factory methods for creating messages."""
        system_msg = Message.system("You are helpful")
        assert system_msg.role == MessageRole.SYSTEM
        assert system_msg.content == "You are helpful"

        user_msg = Message.user("What time is it?")
        assert user_msg.role == MessageRole.USER
        assert user_msg.content == "What time is it?"

        assistant_msg = Message.assistant("It's 3pm")
        assert assistant_msg.role == MessageRole.ASSISTANT
        assert assistant_msg.content == "It's 3pm"


class TestUsageStats:
    """Test UsageStats dataclass."""

    def test_default_values(self):
        """Test default usage stats."""
        usage = UsageStats()
        assert usage.prompt_tokens == 0
        assert usage.completion_tokens == 0
        assert usage.total_tokens == 0

    def test_custom_values(self):
        """Test custom usage stats."""
        usage = UsageStats(
            prompt_tokens=100,
            completion_tokens=50,
            total_tokens=150,
        )
        assert usage.prompt_tokens == 100
        assert usage.total_tokens == 150

    def test_to_dict(self):
        """Test to_dict conversion."""
        usage = UsageStats(prompt_tokens=10, completion_tokens=5, total_tokens=15)
        d = usage.to_dict()
        assert d == {
            "prompt_tokens": 10,
            "completion_tokens": 5,
            "total_tokens": 15,
        }


class TestLLMResponse:
    """Test LLMResponse dataclass."""

    def test_minimal_response(self):
        """Test minimal response with only content."""
        response = LLMResponse(content="Hello world")
        assert response.content == "Hello world"
        assert response.finish_reason is None
        assert response.model is None
        assert response.usage is None

    def test_full_response(self):
        """Test full response with all fields."""
        usage = UsageStats(prompt_tokens=10, completion_tokens=5, total_tokens=15)
        now = datetime.now()
        response = LLMResponse(
            content="Generated text",
            finish_reason="stop",
            model="gpt-4",
            usage=usage,
            function_call={"name": "test"},
            created_at=now,
            provider="openai",
            latency_ms=150.5,
        )
        assert response.finish_reason == "stop"
        assert response.model == "gpt-4"
        assert response.usage.total_tokens == 15
        assert response.latency_ms == 150.5

    def test_to_dict(self):
        """Test response to_dict conversion."""
        usage = UsageStats(prompt_tokens=10, completion_tokens=5, total_tokens=15)
        response = LLMResponse(
            content="Test",
            finish_reason="stop",
            model="test-model",
            usage=usage,
            provider="test",
        )
        d = response.to_dict()
        assert d["content"] == "Test"
        assert d["finish_reason"] == "stop"
        assert "usage" in d
        assert d["usage"]["total_tokens"] == 15


class TestStreamChunk:
    """Test StreamChunk dataclass."""

    def test_default_chunk(self):
        """Test default stream chunk."""
        chunk = StreamChunk()
        assert chunk.content == ""
        assert chunk.finish_reason is None
        assert chunk.is_final is False

    def test_content_chunk(self):
        """Test content stream chunk."""
        chunk = StreamChunk(content="Hello")
        assert chunk.content == "Hello"

    def test_final_chunk(self):
        """Test final stream chunk."""
        chunk = StreamChunk(
            content="",
            finish_reason="stop",
            is_final=True,
        )
        assert chunk.is_final is True
        assert chunk.finish_reason == "stop"


class TestGenerationConfig:
    """Test GenerationConfig dataclass."""

    def test_default_values(self):
        """Test default generation config."""
        config = GenerationConfig()
        assert config.temperature == 0.7
        assert config.max_tokens is None
        assert config.top_p == 1.0
        assert config.top_k is None
        assert config.frequency_penalty == 0.0
        assert config.presence_penalty == 0.0
        assert config.stop is None
        assert config.seed is None
        assert config.n == 1

    def test_custom_values(self):
        """Test custom generation config."""
        config = GenerationConfig(
            temperature=0.5,
            max_tokens=1000,
            top_p=0.9,
            stop=["END", "STOP"],
            seed=42,
        )
        assert config.temperature == 0.5
        assert config.max_tokens == 1000
        assert config.stop == ["END", "STOP"]
        assert config.seed == 42

    def test_to_dict_excludes_none_and_defaults(self):
        """Test to_dict excludes None values and certain defaults."""
        config = GenerationConfig(temperature=0.5)
        d = config.to_dict()
        assert "temperature" in d
        assert d["temperature"] == 0.5
        # n=1 is default, excluded
        assert "n" not in d
        # max_tokens is None, excluded
        assert "max_tokens" not in d

    def test_to_dict_includes_custom_values(self):
        """Test to_dict includes custom values."""
        config = GenerationConfig(
            temperature=1.0,
            max_tokens=500,
            frequency_penalty=0.5,
            stop=["<end>"],
            logprobs=True,
            n=2,
        )
        d = config.to_dict()
        assert d["max_tokens"] == 500
        assert d["frequency_penalty"] == 0.5
        assert d["stop"] == ["<end>"]
        assert d["logprobs"] is True
        assert d["n"] == 2

    def test_tools_configuration(self):
        """Test tools configuration."""
        tools = [
            {
                "type": "function",
                "function": {"name": "get_weather", "parameters": {}},
            }
        ]
        config = GenerationConfig(
            tools=tools,
            tool_choice="auto",
        )
        d = config.to_dict()
        assert "tools" in d
        assert d["tool_choice"] == "auto"


class TestProviderCapabilities:
    """Test ProviderCapabilities dataclass."""

    def test_default_capabilities(self):
        """Test default capabilities."""
        caps = ProviderCapabilities()
        assert caps.streaming is True
        assert caps.function_calling is False
        assert caps.vision is False
        assert caps.embeddings is False
        assert caps.json_mode is False
        assert caps.system_messages is True
        assert caps.max_context_length == 4096

    def test_custom_capabilities(self):
        """Test custom capabilities."""
        caps = ProviderCapabilities(
            streaming=True,
            function_calling=True,
            vision=True,
            json_mode=True,
            max_context_length=128000,
        )
        assert caps.function_calling is True
        assert caps.vision is True
        assert caps.max_context_length == 128000


class TestLLMProviderError:
    """Test LLM provider error classes."""

    def test_base_error(self):
        """Test base provider error."""
        error = LLMProviderError(
            "Something went wrong",
            provider="openai",
            status_code=500,
            response_body="Internal Server Error",
        )
        assert str(error) == "Something went wrong"
        assert error.provider == "openai"
        assert error.status_code == 500
        assert error.response_body == "Internal Server Error"

    def test_rate_limit_error(self):
        """Test rate limit error."""
        error = RateLimitError("Rate limit exceeded", provider="openai")
        assert isinstance(error, LLMProviderError)
        assert error.provider == "openai"

    def test_authentication_error(self):
        """Test authentication error."""
        error = AuthenticationError("Invalid API key", status_code=401)
        assert isinstance(error, LLMProviderError)
        assert error.status_code == 401

    def test_invalid_request_error(self):
        """Test invalid request error."""
        error = InvalidRequestError("Bad request")
        assert isinstance(error, LLMProviderError)

    def test_model_not_found_error(self):
        """Test model not found error."""
        error = ModelNotFoundError("Model gpt-5 not found")
        assert isinstance(error, LLMProviderError)


class MockProvider(LLMProvider):
    """Mock provider for testing abstract class functionality."""

    @property
    def provider_name(self) -> str:
        return "mock"

    @property
    def capabilities(self) -> ProviderCapabilities:
        return ProviderCapabilities(function_calling=True)

    def generate(self, prompt, config=None, **kwargs):
        return LLMResponse(content=f"Generated: {prompt}")

    def chat(self, messages, config=None, **kwargs):
        return LLMResponse(content="Chat response")

    def stream(self, prompt, config=None, **kwargs):
        yield StreamChunk(content="Streaming")
        yield StreamChunk(content="", is_final=True)

    def stream_chat(self, messages, config=None, **kwargs):
        yield StreamChunk(content="Chat streaming")
        yield StreamChunk(content="", is_final=True)

    async def agenerate(self, prompt, config=None, **kwargs):
        return LLMResponse(content=f"Async generated: {prompt}")

    async def achat(self, messages, config=None, **kwargs):
        return LLMResponse(content="Async chat response")

    async def astream(self, prompt, config=None, **kwargs):
        yield StreamChunk(content="Async streaming")
        yield StreamChunk(content="", is_final=True)

    async def astream_chat(self, messages, config=None, **kwargs):
        yield StreamChunk(content="Async chat streaming")
        yield StreamChunk(content="", is_final=True)


class TestLLMProvider:
    """Test LLMProvider abstract base class."""

    def test_model_property(self):
        """Test model property."""
        provider = MockProvider(model="test-model")
        assert provider.model == "test-model"

    def test_provider_name(self):
        """Test provider name property."""
        provider = MockProvider(model="test")
        assert provider.provider_name == "mock"

    def test_capabilities(self):
        """Test capabilities property."""
        provider = MockProvider(model="test")
        assert provider.capabilities.function_calling is True

    def test_set_default_config(self):
        """Test setting default configuration."""
        provider = MockProvider(model="test")
        config = GenerationConfig(temperature=0.5, max_tokens=100)
        provider.set_default_config(config)
        assert provider._default_config.temperature == 0.5

    def test_merge_config_with_none(self):
        """Test merge config returns default when None provided."""
        provider = MockProvider(model="test")
        default = GenerationConfig(temperature=0.8)
        provider.set_default_config(default)
        merged = provider._merge_config(None)
        assert merged.temperature == 0.8

    def test_merge_config_with_custom(self):
        """Test merge config combines default and custom."""
        provider = MockProvider(model="test")
        default = GenerationConfig(temperature=0.7, max_tokens=100)
        provider.set_default_config(default)
        custom = GenerationConfig(temperature=0.5)
        merged = provider._merge_config(custom)
        assert merged.temperature == 0.5
        assert merged.max_tokens == 100

    def test_validate_messages_empty_raises(self):
        """Test validate_messages raises for empty list."""
        provider = MockProvider(model="test")
        with pytest.raises(InvalidRequestError):
            provider.validate_messages([])

    def test_validate_messages_success(self):
        """Test validate_messages succeeds for valid list."""
        provider = MockProvider(model="test")
        messages = [Message.user("Hello")]
        assert provider.validate_messages(messages) is True

    def test_count_tokens_not_implemented(self):
        """Test count_tokens raises NotImplementedError by default."""
        provider = MockProvider(model="test")
        with pytest.raises(NotImplementedError):
            provider.count_tokens("Hello world")

    def test_generate(self):
        """Test generate method."""
        provider = MockProvider(model="test")
        response = provider.generate("Hello")
        assert "Generated: Hello" in response.content

    def test_chat(self):
        """Test chat method."""
        provider = MockProvider(model="test")
        messages = [Message.user("Hi")]
        response = provider.chat(messages)
        assert "Chat response" in response.content

    def test_stream(self):
        """Test stream method."""
        provider = MockProvider(model="test")
        chunks = list(provider.stream("Hello"))
        assert len(chunks) == 2
        assert chunks[0].content == "Streaming"
        assert chunks[1].is_final is True

    def test_context_manager(self):
        """Test context manager protocol."""
        with MockProvider(model="test") as provider:
            response = provider.generate("Test")
            assert response.content is not None

    @pytest.mark.asyncio
    async def test_async_generate(self):
        """Test async generate method."""
        provider = MockProvider(model="test")
        response = await provider.agenerate("Hello")
        assert "Async generated: Hello" in response.content

    @pytest.mark.asyncio
    async def test_async_chat(self):
        """Test async chat method."""
        provider = MockProvider(model="test")
        messages = [Message.user("Hi")]
        response = await provider.achat(messages)
        assert "Async chat response" in response.content

    @pytest.mark.asyncio
    async def test_async_stream(self):
        """Test async stream method."""
        provider = MockProvider(model="test")
        chunks = []
        async for chunk in provider.astream("Hello"):
            chunks.append(chunk)
        assert len(chunks) == 2
        assert chunks[0].content == "Async streaming"

    @pytest.mark.asyncio
    async def test_async_context_manager(self):
        """Test async context manager protocol."""
        async with MockProvider(model="test") as provider:
            response = await provider.agenerate("Test")
            assert response.content is not None
