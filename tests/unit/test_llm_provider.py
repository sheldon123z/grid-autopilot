"""
Unit tests for LLM Provider module.

Tests cover:
- Message and response data classes
- Configuration validation
- Provider factory functions
- Mock provider implementations
"""

import os

import pytest

from shared.llm.config import (AnthropicConfig, LLMConfig,
                               OpenAICompatibleConfig, OpenAIConfig,
                               ProviderType, VLLMConfig, clear_config_cache,
                               get_llm_config_from_env)
from shared.llm.factory import ProviderManager, create_provider
from shared.llm.provider import (GenerationConfig, InvalidRequestError,
                                 LLMProvider, LLMProviderError, LLMResponse,
                                 Message, MessageRole, ProviderCapabilities,
                                 RateLimitError, StreamChunk, UsageStats)


class TestMessage:
    """Tests for Message data class."""

    def test_create_user_message(self):
        """Test creating a user message."""
        msg = Message.user("Hello, world!")
        assert msg.role == MessageRole.USER
        assert msg.content == "Hello, world!"

    def test_create_system_message(self):
        """Test creating a system message."""
        msg = Message.system("You are a helpful assistant.")
        assert msg.role == MessageRole.SYSTEM
        assert msg.content == "You are a helpful assistant."

    def test_create_assistant_message(self):
        """Test creating an assistant message."""
        msg = Message.assistant("Hello! How can I help?")
        assert msg.role == MessageRole.ASSISTANT
        assert msg.content == "Hello! How can I help?"

    def test_message_to_dict(self):
        """Test converting message to dictionary."""
        msg = Message(role=MessageRole.USER, content="Hello")
        d = msg.to_dict()
        assert d["role"] == "user"
        assert d["content"] == "Hello"

    def test_message_to_dict_with_optional_fields(self):
        """Test converting message with optional fields."""
        msg = Message(
            role=MessageRole.FUNCTION,
            content="result",
            name="my_function",
            tool_call_id="call_123",
        )
        d = msg.to_dict()
        assert d["role"] == "function"
        assert d["name"] == "my_function"
        assert d["tool_call_id"] == "call_123"

    def test_message_from_dict(self):
        """Test creating message from dictionary."""
        data = {"role": "user", "content": "Hello"}
        msg = Message.from_dict(data)
        assert msg.role == MessageRole.USER
        assert msg.content == "Hello"

    def test_message_from_dict_with_role_enum(self):
        """Test creating message when role is already enum."""
        data = {"role": MessageRole.ASSISTANT, "content": "Hi"}
        msg = Message.from_dict(data)
        assert msg.role == MessageRole.ASSISTANT


class TestUsageStats:
    """Tests for UsageStats data class."""

    def test_usage_stats_creation(self):
        """Test creating usage stats."""
        usage = UsageStats(prompt_tokens=100, completion_tokens=50, total_tokens=150)
        assert usage.prompt_tokens == 100
        assert usage.completion_tokens == 50
        assert usage.total_tokens == 150

    def test_usage_stats_defaults(self):
        """Test usage stats default values."""
        usage = UsageStats()
        assert usage.prompt_tokens == 0
        assert usage.completion_tokens == 0
        assert usage.total_tokens == 0

    def test_usage_stats_to_dict(self):
        """Test converting usage stats to dictionary."""
        usage = UsageStats(prompt_tokens=10, completion_tokens=20, total_tokens=30)
        d = usage.to_dict()
        assert d == {"prompt_tokens": 10, "completion_tokens": 20, "total_tokens": 30}


class TestLLMResponse:
    """Tests for LLMResponse data class."""

    def test_response_creation(self):
        """Test creating LLM response."""
        response = LLMResponse(
            content="Hello!",
            finish_reason="stop",
            model="gpt-4o",
            provider="openai",
        )
        assert response.content == "Hello!"
        assert response.finish_reason == "stop"
        assert response.model == "gpt-4o"
        assert response.provider == "openai"

    def test_response_with_usage(self):
        """Test response with usage stats."""
        usage = UsageStats(prompt_tokens=10, completion_tokens=5, total_tokens=15)
        response = LLMResponse(content="Test", usage=usage)
        assert response.usage.total_tokens == 15

    def test_response_to_dict(self):
        """Test converting response to dictionary."""
        response = LLMResponse(
            content="Hello",
            finish_reason="stop",
            model="gpt-4o",
            provider="openai",
            latency_ms=150.5,
        )
        d = response.to_dict()
        assert d["content"] == "Hello"
        assert d["finish_reason"] == "stop"
        assert d["latency_ms"] == 150.5


class TestStreamChunk:
    """Tests for StreamChunk data class."""

    def test_chunk_creation(self):
        """Test creating stream chunk."""
        chunk = StreamChunk(content="Hello", is_final=False)
        assert chunk.content == "Hello"
        assert chunk.is_final is False

    def test_final_chunk(self):
        """Test creating final chunk."""
        chunk = StreamChunk(finish_reason="stop", is_final=True)
        assert chunk.finish_reason == "stop"
        assert chunk.is_final is True


class TestGenerationConfig:
    """Tests for GenerationConfig data class."""

    def test_default_values(self):
        """Test default generation config values."""
        config = GenerationConfig()
        assert config.temperature == 0.7
        assert config.max_tokens is None
        assert config.top_p == 1.0
        assert config.frequency_penalty == 0.0
        assert config.presence_penalty == 0.0

    def test_custom_values(self):
        """Test custom generation config values."""
        config = GenerationConfig(
            temperature=0.5,
            max_tokens=1000,
            top_p=0.9,
            stop=["END"],
        )
        assert config.temperature == 0.5
        assert config.max_tokens == 1000
        assert config.top_p == 0.9
        assert config.stop == ["END"]

    def test_to_dict_excludes_defaults(self):
        """Test that to_dict excludes certain default values."""
        config = GenerationConfig(temperature=0.5, max_tokens=100)
        d = config.to_dict()
        assert "temperature" in d
        assert "max_tokens" in d
        # frequency_penalty is 0.0 (default) so should not be included
        assert "frequency_penalty" not in d


class TestProviderCapabilities:
    """Tests for ProviderCapabilities data class."""

    def test_default_capabilities(self):
        """Test default provider capabilities."""
        caps = ProviderCapabilities()
        assert caps.streaming is True
        assert caps.function_calling is False
        assert caps.vision is False
        assert caps.max_context_length == 4096

    def test_custom_capabilities(self):
        """Test custom provider capabilities."""
        caps = ProviderCapabilities(
            streaming=True,
            function_calling=True,
            vision=True,
            max_context_length=128000,
        )
        assert caps.function_calling is True
        assert caps.vision is True
        assert caps.max_context_length == 128000


class TestVLLMConfig:
    """Tests for VLLMConfig."""

    def test_default_config(self):
        """Test default vLLM configuration."""
        config = VLLMConfig()
        assert config.base_url == "http://localhost:8000/v1"
        assert config.model == "Qwen/Qwen2.5-72B-Instruct"
        assert config.timeout == 120.0

    def test_custom_config(self):
        """Test custom vLLM configuration."""
        config = VLLMConfig(
            base_url="http://gpu-server:8080/v1/",
            model="Qwen/Qwen2.5-14B-Instruct",
            default_temperature=0.5,
        )
        # URL should have trailing slash stripped
        assert config.base_url == "http://gpu-server:8080/v1"
        assert config.model == "Qwen/Qwen2.5-14B-Instruct"
        assert config.default_temperature == 0.5


class TestOpenAIConfig:
    """Tests for OpenAIConfig."""

    def test_valid_config(self):
        """Test valid OpenAI configuration."""
        config = OpenAIConfig(api_key="sk-test123", model="gpt-4o")
        assert config.api_key.get_secret_value() == "sk-test123"
        assert config.model == "gpt-4o"

    def test_missing_api_key(self):
        """Test that missing API key raises error."""
        with pytest.raises(ValueError):
            OpenAIConfig(api_key="")


class TestAnthropicConfig:
    """Tests for AnthropicConfig."""

    def test_valid_config(self):
        """Test valid Anthropic configuration."""
        config = AnthropicConfig(
            api_key="sk-ant-test123",
            model="claude-sonnet-4-20250514",
        )
        assert config.api_key.get_secret_value() == "sk-ant-test123"
        assert config.default_max_tokens == 4096

    def test_temperature_bounds(self):
        """Test temperature bounds for Anthropic."""
        # Anthropic temperature is 0.0-1.0 (not 2.0 like OpenAI)
        config = AnthropicConfig(api_key="test", default_temperature=1.0)
        assert config.default_temperature == 1.0


class TestLLMConfig:
    """Tests for main LLMConfig."""

    def test_default_provider_is_vllm(self):
        """Test that default provider is vLLM."""
        config = LLMConfig()
        assert config.provider == ProviderType.VLLM
        assert config.vllm is not None

    def test_openai_provider_requires_config(self):
        """Test that OpenAI provider requires configuration."""
        with pytest.raises(ValueError, match="OpenAI configuration required"):
            LLMConfig(provider=ProviderType.OPENAI)

    def test_openai_provider_with_config(self):
        """Test OpenAI provider with valid configuration."""
        config = LLMConfig(
            provider=ProviderType.OPENAI,
            openai=OpenAIConfig(api_key="sk-test"),
        )
        assert config.provider == ProviderType.OPENAI
        assert config.openai is not None

    def test_get_provider_config(self):
        """Test getting provider-specific configuration."""
        config = LLMConfig(
            provider=ProviderType.OPENAI,
            openai=OpenAIConfig(api_key="sk-test"),
        )
        openai_config = config.get_provider_config()
        assert isinstance(openai_config, OpenAIConfig)

    def test_fallback_providers(self):
        """Test fallback providers configuration."""
        config = LLMConfig(
            provider=ProviderType.OPENAI,
            openai=OpenAIConfig(api_key="sk-test"),
            anthropic=AnthropicConfig(api_key="sk-ant-test"),
            fallback_providers=[ProviderType.ANTHROPIC],
        )
        assert ProviderType.ANTHROPIC in config.fallback_providers


class TestConfigFromEnv:
    """Tests for loading configuration from environment."""

    def test_default_env_config(self):
        """Test loading config with no environment variables."""
        # Clear any existing env vars
        env_vars = [
            "LLM_PROVIDER",
            "VLLM_BASE_URL",
            "OPENAI_API_KEY",
            "ANTHROPIC_API_KEY",
        ]
        original_values = {}
        for var in env_vars:
            original_values[var] = os.environ.pop(var, None)

        try:
            clear_config_cache()
            config = get_llm_config_from_env()
            assert config.provider == ProviderType.VLLM
        finally:
            # Restore original values
            for var, value in original_values.items():
                if value is not None:
                    os.environ[var] = value

    def test_openai_env_config(self):
        """Test loading OpenAI config from environment."""
        original_values = {
            "LLM_PROVIDER": os.environ.get("LLM_PROVIDER"),
            "OPENAI_API_KEY": os.environ.get("OPENAI_API_KEY"),
            "OPENAI_MODEL": os.environ.get("OPENAI_MODEL"),
        }

        try:
            os.environ["LLM_PROVIDER"] = "openai"
            os.environ["OPENAI_API_KEY"] = "sk-test123"
            os.environ["OPENAI_MODEL"] = "gpt-4o-mini"

            clear_config_cache()
            config = get_llm_config_from_env()

            assert config.provider == ProviderType.OPENAI
            assert config.openai is not None
            assert config.openai.model == "gpt-4o-mini"
        finally:
            for var, value in original_values.items():
                if value is not None:
                    os.environ[var] = value
                elif var in os.environ:
                    del os.environ[var]


class MockProvider(LLMProvider):
    """Mock LLM provider for testing."""

    def __init__(self, model: str = "mock-model"):
        super().__init__(model=model)
        self._responses = []
        self._call_count = 0

    @property
    def provider_name(self) -> str:
        return "mock"

    @property
    def capabilities(self) -> ProviderCapabilities:
        return ProviderCapabilities(
            streaming=True,
            function_calling=True,
        )

    def set_response(self, response: LLMResponse):
        """Set the response to return."""
        self._responses = [response]

    def set_responses(self, responses: list):
        """Set multiple responses."""
        self._responses = responses

    def generate(self, prompt, config=None, **kwargs):
        self._call_count += 1
        if self._responses:
            return self._responses.pop(0)
        return LLMResponse(content=f"Mock response to: {prompt}")

    def chat(self, messages, config=None, **kwargs):
        self._call_count += 1
        if self._responses:
            return self._responses.pop(0)
        return LLMResponse(content="Mock chat response")

    def stream(self, prompt, config=None, **kwargs):
        yield StreamChunk(content="Mock ", is_final=False)
        yield StreamChunk(content="stream", is_final=False)
        yield StreamChunk(is_final=True, finish_reason="stop")

    def stream_chat(self, messages, config=None, **kwargs):
        yield from self.stream("", config, **kwargs)

    async def agenerate(self, prompt, config=None, **kwargs):
        return self.generate(prompt, config, **kwargs)

    async def achat(self, messages, config=None, **kwargs):
        return self.chat(messages, config, **kwargs)

    async def astream(self, prompt, config=None, **kwargs):
        for chunk in self.stream(prompt, config, **kwargs):
            yield chunk

    async def astream_chat(self, messages, config=None, **kwargs):
        async for chunk in self.astream("", config, **kwargs):
            yield chunk


class TestLLMProviderBase:
    """Tests for LLMProvider base class functionality."""

    def test_message_validation(self):
        """Test message validation."""
        provider = MockProvider()

        # Empty messages should raise error
        with pytest.raises(InvalidRequestError):
            provider.validate_messages([])

        # Valid messages should pass
        messages = [Message.user("Hello")]
        assert provider.validate_messages(messages) is True

    def test_config_merge(self):
        """Test configuration merging."""
        provider = MockProvider()
        provider.set_default_config(GenerationConfig(temperature=0.5, max_tokens=100))

        # Override some values
        custom = GenerationConfig(temperature=0.9)
        merged = provider._merge_config(custom)

        assert merged.temperature == 0.9  # Overridden
        assert merged.max_tokens == 100  # From default

    def test_context_manager(self):
        """Test context manager support."""
        with MockProvider() as provider:
            response = provider.generate("Hello")
            assert response.content is not None

    def test_health_check(self):
        """Test health check."""
        provider = MockProvider()
        assert provider.health_check() is True


class TestProviderFactory:
    """Tests for provider factory functions."""

    def test_create_vllm_provider(self):
        """Test creating vLLM provider from config."""
        config = VLLMConfig(base_url="http://localhost:8000/v1")
        provider = create_provider(config)
        assert provider.provider_name == "vllm"

    def test_create_provider_from_llm_config(self):
        """Test creating provider from LLMConfig."""
        config = LLMConfig(provider=ProviderType.VLLM)
        provider = create_provider(config)
        assert provider.provider_name == "vllm"

    def test_create_provider_invalid_config(self):
        """Test that invalid config raises error."""
        with pytest.raises(LLMProviderError):
            create_provider("invalid")  # type: ignore

    def test_create_openai_compatible_provider(self):
        """Test creating OpenAI-compatible provider."""
        config = OpenAICompatibleConfig(
            provider_name="deepseek",
            base_url="https://api.deepseek.com/v1",
            api_key="test-key",
            model="deepseek-chat",
        )
        provider = create_provider(config)
        assert "deepseek" in provider.provider_name


class TestProviderManager:
    """Tests for ProviderManager with fallback support."""

    def test_manager_initialization(self):
        """Test manager initialization."""
        config = LLMConfig(provider=ProviderType.VLLM)
        manager = ProviderManager(config)
        assert manager._config == config
        assert manager._initialized is False

    def test_manager_lazy_initialization(self):
        """Test that manager initializes lazily."""
        config = LLMConfig(provider=ProviderType.VLLM)
        manager = ProviderManager(config)

        # Not initialized yet
        assert manager._initialized is False

        # Access provider triggers initialization
        provider = manager.get_primary_provider()
        assert manager._initialized is True
        assert provider is not None

    def test_manager_context_manager(self):
        """Test manager as context manager."""
        config = LLMConfig(provider=ProviderType.VLLM)
        with ProviderManager(config) as manager:
            provider = manager.get_primary_provider()
            assert provider is not None


class TestProviderErrors:
    """Tests for provider error handling."""

    def test_llm_provider_error(self):
        """Test LLMProviderError."""
        error = LLMProviderError(
            "Test error",
            provider="test",
            status_code=500,
            response_body="Error details",
        )
        assert str(error) == "Test error"
        assert error.provider == "test"
        assert error.status_code == 500

    def test_rate_limit_error(self):
        """Test RateLimitError."""
        error = RateLimitError("Rate limited", provider="openai", status_code=429)
        assert isinstance(error, LLMProviderError)
        assert error.status_code == 429

    def test_invalid_request_error(self):
        """Test InvalidRequestError."""
        error = InvalidRequestError("Bad request", provider="test")
        assert isinstance(error, LLMProviderError)


class TestStreamingBehavior:
    """Tests for streaming behavior."""

    def test_stream_chunks(self):
        """Test streaming generates proper chunks."""
        provider = MockProvider()
        chunks = list(provider.stream("Hello"))

        assert len(chunks) == 3
        assert chunks[0].content == "Mock "
        assert chunks[1].content == "stream"
        assert chunks[2].is_final is True

    @pytest.mark.asyncio
    async def test_async_stream_chunks(self):
        """Test async streaming generates proper chunks."""
        provider = MockProvider()
        chunks = []
        async for chunk in provider.astream("Hello"):
            chunks.append(chunk)

        assert len(chunks) == 3
        assert chunks[-1].is_final is True


class TestOpenAICompatibleProviders:
    """Tests for OpenAI-compatible provider configurations."""

    def test_deepseek_config(self):
        """Test DeepSeek configuration."""
        from shared.llm.config import DEEPSEEK_CONFIG

        assert DEEPSEEK_CONFIG.provider_name == "deepseek"
        assert "deepseek.com" in DEEPSEEK_CONFIG.base_url

    def test_moonshot_config(self):
        """Test Moonshot configuration."""
        from shared.llm.config import MOONSHOT_CONFIG

        assert MOONSHOT_CONFIG.provider_name == "moonshot"
        assert "moonshot.cn" in MOONSHOT_CONFIG.base_url

    def test_zhipu_config(self):
        """Test Zhipu configuration."""
        from shared.llm.config import ZHIPU_CONFIG

        assert ZHIPU_CONFIG.provider_name == "zhipu"
        assert "bigmodel.cn" in ZHIPU_CONFIG.base_url

    def test_qwen_api_config(self):
        """Test Qwen API configuration."""
        from shared.llm.config import QWEN_API_CONFIG

        assert QWEN_API_CONFIG.provider_name == "qwen"
        assert "dashscope" in QWEN_API_CONFIG.base_url
