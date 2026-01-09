"""Tests for shared/llm/factory.py - LLM Provider Factory."""

import pytest
from unittest.mock import Mock, patch, MagicMock

from shared.llm.config import (
    AnthropicConfig,
    AzureOpenAIConfig,
    LLMConfig,
    OllamaConfig,
    OpenAICompatibleConfig,
    OpenAIConfig,
    OpenRouterConfig,
    ProviderType,
    VLLMConfig,
)
from shared.llm.factory import (
    ProviderManager,
    clear_default_provider,
    create_provider,
    get_default_provider,
)
from shared.llm.provider import LLMProvider, LLMProviderError, LLMResponse


class TestCreateProvider:
    """Test create_provider factory function."""

    @patch("shared.llm.factory.VLLMProvider")
    def test_create_vllm_provider_from_config(self, mock_vllm_class):
        """Test creating vLLM provider from VLLMConfig."""
        mock_provider = Mock(spec=LLMProvider)
        mock_vllm_class.return_value = mock_provider

        config = VLLMConfig(
            base_url="http://localhost:8000/v1",
            model="test-model",
        )
        provider = create_provider(config)

        mock_vllm_class.assert_called_once_with(config)
        assert provider == mock_provider

    @patch("shared.llm.factory.OpenAIProvider")
    def test_create_openai_provider_from_config(self, mock_openai_class):
        """Test creating OpenAI provider from OpenAIConfig."""
        mock_provider = Mock(spec=LLMProvider)
        mock_openai_class.return_value = mock_provider

        config = OpenAIConfig(api_key="sk-test", model="gpt-4")
        provider = create_provider(config)

        mock_openai_class.assert_called_once_with(config)
        assert provider == mock_provider

    @patch("shared.llm.factory.AnthropicProvider")
    def test_create_anthropic_provider_from_config(self, mock_anthropic_class):
        """Test creating Anthropic provider from AnthropicConfig."""
        mock_provider = Mock(spec=LLMProvider)
        mock_anthropic_class.return_value = mock_provider

        config = AnthropicConfig(api_key="ant-test")
        provider = create_provider(config)

        mock_anthropic_class.assert_called_once_with(config)
        assert provider == mock_provider

    @patch("shared.llm.factory.AzureOpenAIProvider")
    def test_create_azure_provider_from_config(self, mock_azure_class):
        """Test creating Azure OpenAI provider from AzureOpenAIConfig."""
        mock_provider = Mock(spec=LLMProvider)
        mock_azure_class.return_value = mock_provider

        config = AzureOpenAIConfig(
            api_key="azure-key",
            endpoint="https://instance.openai.azure.com",
            deployment_name="deploy",
        )
        provider = create_provider(config)

        mock_azure_class.assert_called_once_with(config)
        assert provider == mock_provider

    @patch("shared.llm.factory.OpenAICompatibleProvider")
    def test_create_compatible_provider_from_config(self, mock_compat_class):
        """Test creating OpenAI-compatible provider."""
        mock_provider = Mock(spec=LLMProvider)
        mock_compat_class.return_value = mock_provider

        config = OpenAICompatibleConfig(
            provider_name="deepseek",
            base_url="https://api.deepseek.com/v1",
            api_key="sk-deepseek",
            model="deepseek-chat",
        )
        provider = create_provider(config)

        mock_compat_class.assert_called_once_with(config)
        assert provider == mock_provider

    @patch("shared.llm.factory.OpenRouterProvider")
    def test_create_openrouter_provider_from_config(self, mock_openrouter_class):
        """Test creating OpenRouter provider from OpenRouterConfig."""
        mock_provider = Mock(spec=LLMProvider)
        mock_openrouter_class.return_value = mock_provider

        config = OpenRouterConfig(
            api_key="sk-or-v1-test",
            model="openai/gpt-4o",
        )
        provider = create_provider(config)

        mock_openrouter_class.assert_called_once_with(config)
        assert provider == mock_provider

    @patch("shared.llm.factory.OllamaProvider")
    def test_create_ollama_provider_from_config(self, mock_ollama_class):
        """Test creating Ollama provider from OllamaConfig."""
        mock_provider = Mock(spec=LLMProvider)
        mock_ollama_class.return_value = mock_provider

        config = OllamaConfig(
            base_url="http://localhost:11434",
            model="llama3.3",
        )
        provider = create_provider(config)

        mock_ollama_class.assert_called_once_with(config)
        assert provider == mock_provider

    @patch("shared.llm.factory.VLLMProvider")
    def test_create_provider_from_llm_config_vllm(self, mock_vllm_class):
        """Test creating provider from LLMConfig with vLLM."""
        mock_provider = Mock(spec=LLMProvider)
        mock_vllm_class.return_value = mock_provider

        config = LLMConfig(provider=ProviderType.VLLM)
        provider = create_provider(config)

        assert mock_vllm_class.called
        assert provider == mock_provider

    @patch("shared.llm.factory.OpenAIProvider")
    def test_create_provider_from_llm_config_openai(self, mock_openai_class):
        """Test creating provider from LLMConfig with OpenAI."""
        mock_provider = Mock(spec=LLMProvider)
        mock_openai_class.return_value = mock_provider

        config = LLMConfig(
            provider=ProviderType.OPENAI,
            openai=OpenAIConfig(api_key="sk-test"),
        )
        provider = create_provider(config)

        assert mock_openai_class.called
        assert provider == mock_provider

    def test_create_provider_missing_openai_config_raises(self):
        """Test that missing OpenAI config raises error."""
        config = LLMConfig()  # Default vLLM
        config.provider = ProviderType.OPENAI
        config.openai = None

        with pytest.raises(LLMProviderError) as exc_info:
            create_provider(config)
        assert "OpenAI configuration is required" in str(exc_info.value)

    def test_create_provider_missing_anthropic_config_raises(self):
        """Test that missing Anthropic config raises error."""
        config = LLMConfig()
        config.provider = ProviderType.ANTHROPIC
        config.anthropic = None

        with pytest.raises(LLMProviderError) as exc_info:
            create_provider(config)
        assert "Anthropic configuration is required" in str(exc_info.value)

    def test_create_provider_missing_azure_config_raises(self):
        """Test that missing Azure config raises error."""
        config = LLMConfig()
        config.provider = ProviderType.AZURE_OPENAI
        config.azure_openai = None

        with pytest.raises(LLMProviderError) as exc_info:
            create_provider(config)
        assert "Azure OpenAI configuration is required" in str(exc_info.value)

    def test_create_provider_missing_compatible_config_raises(self):
        """Test that missing compatible config raises error."""
        config = LLMConfig()
        config.provider = ProviderType.OPENAI_COMPATIBLE
        config.openai_compatible = None

        with pytest.raises(LLMProviderError) as exc_info:
            create_provider(config)
        assert "OpenAI-compatible configuration is required" in str(exc_info.value)

    @patch("shared.llm.factory.OpenAIProvider")
    def test_create_provider_with_explicit_provider_type(self, mock_openai_class):
        """Test creating provider with explicit provider_type override."""
        mock_provider = Mock(spec=LLMProvider)
        mock_openai_class.return_value = mock_provider

        config = LLMConfig(
            provider=ProviderType.VLLM,  # Default to vLLM
            openai=OpenAIConfig(api_key="sk-test"),
        )
        # Override to OpenAI
        provider = create_provider(config, provider_type=ProviderType.OPENAI)

        mock_openai_class.assert_called_once()
        assert provider == mock_provider

    def test_create_provider_unsupported_config_type(self):
        """Test that unsupported config type raises error."""
        with pytest.raises(LLMProviderError) as exc_info:
            create_provider({"invalid": "config"})
        assert "Unsupported config type" in str(exc_info.value)


class TestGetDefaultProvider:
    """Test get_default_provider function."""

    @patch("shared.llm.factory.get_llm_config")
    @patch("shared.llm.factory.create_provider")
    def test_get_default_provider_calls_create(
        self, mock_create, mock_get_config
    ):
        """Test get_default_provider creates provider from config."""
        mock_config = LLMConfig()
        mock_get_config.return_value = mock_config
        mock_provider = Mock(spec=LLMProvider)
        mock_create.return_value = mock_provider

        clear_default_provider()
        provider = get_default_provider()

        mock_get_config.assert_called()
        mock_create.assert_called_with(mock_config)
        assert provider == mock_provider

    @patch("shared.llm.factory.get_llm_config")
    @patch("shared.llm.factory.create_provider")
    def test_get_default_provider_is_cached(self, mock_create, mock_get_config):
        """Test get_default_provider caches the result."""
        mock_config = LLMConfig()
        mock_get_config.return_value = mock_config
        mock_provider = Mock(spec=LLMProvider)
        mock_create.return_value = mock_provider

        clear_default_provider()
        provider1 = get_default_provider()
        provider2 = get_default_provider()

        # Should only create once due to caching
        assert mock_create.call_count == 1
        assert provider1 is provider2


class TestClearDefaultProvider:
    """Test clear_default_provider function."""

    @patch("shared.llm.factory.get_llm_config")
    @patch("shared.llm.factory.create_provider")
    def test_clear_allows_recreation(self, mock_create, mock_get_config):
        """Test clearing cache allows recreation."""
        mock_config = LLMConfig()
        mock_get_config.return_value = mock_config

        provider1 = Mock(spec=LLMProvider)
        provider2 = Mock(spec=LLMProvider)
        mock_create.side_effect = [provider1, provider2]

        clear_default_provider()
        p1 = get_default_provider()

        clear_default_provider()
        p2 = get_default_provider()

        assert p1 is not p2
        assert mock_create.call_count == 2


class TestProviderManager:
    """Test ProviderManager class."""

    def test_initialization(self):
        """Test provider manager initialization."""
        config = LLMConfig()
        manager = ProviderManager(config)

        assert manager._config is config
        assert manager._primary_provider is None
        assert manager._fallback_providers == []
        assert manager._initialized is False

    @patch("shared.llm.factory.create_provider")
    def test_lazy_initialization(self, mock_create):
        """Test providers are initialized lazily."""
        config = LLMConfig()
        manager = ProviderManager(config)

        # Not initialized yet
        assert not manager._initialized
        mock_create.assert_not_called()

    @patch("shared.llm.factory.create_provider")
    def test_get_primary_provider(self, mock_create):
        """Test getting primary provider."""
        mock_provider = Mock(spec=LLMProvider)
        mock_create.return_value = mock_provider

        config = LLMConfig()
        manager = ProviderManager(config)
        provider = manager.get_primary_provider()

        assert provider == mock_provider
        assert manager._initialized is True

    @patch("shared.llm.factory.create_provider")
    def test_get_all_providers_with_fallbacks(self, mock_create):
        """Test getting all providers including fallbacks."""
        primary = Mock(spec=LLMProvider)
        fallback = Mock(spec=LLMProvider)
        mock_create.side_effect = [primary, fallback]

        config = LLMConfig(
            provider=ProviderType.OPENAI,
            openai=OpenAIConfig(api_key="sk-test"),
            anthropic=AnthropicConfig(api_key="ant-test"),
            fallback_providers=[ProviderType.ANTHROPIC],
        )
        manager = ProviderManager(config)
        providers = manager.get_all_providers()

        assert len(providers) == 2
        assert providers[0] == primary
        assert providers[1] == fallback

    @patch("shared.llm.factory.create_provider")
    def test_fallback_provider_initialization_error_skipped(self, mock_create):
        """Test that fallback provider errors are skipped."""
        primary = Mock(spec=LLMProvider)
        mock_create.side_effect = [primary, LLMProviderError("Fallback failed")]

        config = LLMConfig(
            provider=ProviderType.OPENAI,
            openai=OpenAIConfig(api_key="sk-test"),
            fallback_providers=[ProviderType.VLLM],  # Will fail
        )
        manager = ProviderManager(config)
        providers = manager.get_all_providers()

        # Only primary should be available
        assert len(providers) == 1
        assert providers[0] == primary

    @patch("shared.llm.factory.create_provider")
    def test_generate_with_fallback(self, mock_create):
        """Test generate with automatic fallback."""
        primary = Mock(spec=LLMProvider)
        primary.generate.side_effect = Exception("Primary failed")

        fallback = Mock(spec=LLMProvider)
        fallback.generate.return_value = LLMResponse(content="Fallback success")

        mock_create.side_effect = [primary, fallback]

        config = LLMConfig(
            provider=ProviderType.OPENAI,
            openai=OpenAIConfig(api_key="sk-test"),
            anthropic=AnthropicConfig(api_key="ant-test"),
            fallback_providers=[ProviderType.ANTHROPIC],
        )
        manager = ProviderManager(config)
        response = manager.generate("Test prompt")

        assert response.content == "Fallback success"
        primary.generate.assert_called_once()
        fallback.generate.assert_called_once()

    @patch("shared.llm.factory.create_provider")
    def test_generate_all_fail_raises(self, mock_create):
        """Test generate raises when all providers fail."""
        primary = Mock(spec=LLMProvider)
        primary.generate.side_effect = Exception("Primary failed")

        fallback = Mock(spec=LLMProvider)
        fallback.generate.side_effect = Exception("Fallback also failed")

        mock_create.side_effect = [primary, fallback]

        config = LLMConfig(
            provider=ProviderType.OPENAI,
            openai=OpenAIConfig(api_key="sk-test"),
            anthropic=AnthropicConfig(api_key="ant-test"),
            fallback_providers=[ProviderType.ANTHROPIC],
        )
        manager = ProviderManager(config)

        with pytest.raises(LLMProviderError) as exc_info:
            manager.generate("Test prompt")
        assert "All providers failed" in str(exc_info.value)

    @patch("shared.llm.factory.create_provider")
    def test_chat_with_fallback(self, mock_create):
        """Test chat with automatic fallback."""
        primary = Mock(spec=LLMProvider)
        primary.chat.side_effect = Exception("Primary failed")

        fallback = Mock(spec=LLMProvider)
        fallback.chat.return_value = LLMResponse(content="Fallback chat")

        mock_create.side_effect = [primary, fallback]

        config = LLMConfig(
            provider=ProviderType.OPENAI,
            openai=OpenAIConfig(api_key="sk-test"),
            anthropic=AnthropicConfig(api_key="ant-test"),
            fallback_providers=[ProviderType.ANTHROPIC],
        )
        manager = ProviderManager(config)
        response = manager.chat([])

        assert response.content == "Fallback chat"

    @pytest.mark.asyncio
    @patch("shared.llm.factory.create_provider")
    async def test_agenerate_with_fallback(self, mock_create):
        """Test async generate with fallback."""
        primary = Mock(spec=LLMProvider)
        primary.agenerate = Mock(side_effect=Exception("Primary failed"))

        fallback = Mock(spec=LLMProvider)
        fallback.agenerate = Mock(
            return_value=LLMResponse(content="Async fallback")
        )

        mock_create.side_effect = [primary, fallback]

        config = LLMConfig(
            provider=ProviderType.OPENAI,
            openai=OpenAIConfig(api_key="sk-test"),
            anthropic=AnthropicConfig(api_key="ant-test"),
            fallback_providers=[ProviderType.ANTHROPIC],
        )
        manager = ProviderManager(config)
        response = await manager.agenerate("Test")

        assert response.content == "Async fallback"

    @pytest.mark.asyncio
    @patch("shared.llm.factory.create_provider")
    async def test_achat_with_fallback(self, mock_create):
        """Test async chat with fallback."""
        primary = Mock(spec=LLMProvider)
        primary.achat = Mock(side_effect=Exception("Failed"))

        fallback = Mock(spec=LLMProvider)
        fallback.achat = Mock(
            return_value=LLMResponse(content="Async chat fallback")
        )

        mock_create.side_effect = [primary, fallback]

        config = LLMConfig(
            provider=ProviderType.OPENAI,
            openai=OpenAIConfig(api_key="sk-test"),
            anthropic=AnthropicConfig(api_key="ant-test"),
            fallback_providers=[ProviderType.ANTHROPIC],
        )
        manager = ProviderManager(config)
        response = await manager.achat([])

        assert response.content == "Async chat fallback"

    @patch("shared.llm.factory.create_provider")
    def test_close_closes_all_providers(self, mock_create):
        """Test close method closes all providers."""
        primary = Mock(spec=LLMProvider)
        fallback = Mock(spec=LLMProvider)
        mock_create.side_effect = [primary, fallback]

        config = LLMConfig(
            provider=ProviderType.OPENAI,
            openai=OpenAIConfig(api_key="sk-test"),
            anthropic=AnthropicConfig(api_key="ant-test"),
            fallback_providers=[ProviderType.ANTHROPIC],
        )
        manager = ProviderManager(config)
        manager._initialize()
        manager.close()

        primary.close.assert_called_once()
        fallback.close.assert_called_once()

    @pytest.mark.asyncio
    @patch("shared.llm.factory.create_provider")
    async def test_aclose_closes_all_providers(self, mock_create):
        """Test async close method closes all providers."""
        primary = Mock(spec=LLMProvider)
        primary.aclose = Mock()
        fallback = Mock(spec=LLMProvider)
        fallback.aclose = Mock()
        mock_create.side_effect = [primary, fallback]

        config = LLMConfig(
            provider=ProviderType.OPENAI,
            openai=OpenAIConfig(api_key="sk-test"),
            anthropic=AnthropicConfig(api_key="ant-test"),
            fallback_providers=[ProviderType.ANTHROPIC],
        )
        manager = ProviderManager(config)
        manager._initialize()
        await manager.aclose()

        primary.aclose.assert_called_once()
        fallback.aclose.assert_called_once()

    @patch("shared.llm.factory.create_provider")
    def test_context_manager(self, mock_create):
        """Test context manager protocol."""
        primary = Mock(spec=LLMProvider)
        mock_create.return_value = primary

        config = LLMConfig()

        with ProviderManager(config) as manager:
            provider = manager.get_primary_provider()
            assert provider == primary

        primary.close.assert_called_once()

    @pytest.mark.asyncio
    @patch("shared.llm.factory.create_provider")
    async def test_async_context_manager(self, mock_create):
        """Test async context manager protocol."""
        primary = Mock(spec=LLMProvider)
        primary.aclose = Mock()
        mock_create.return_value = primary

        config = LLMConfig()

        async with ProviderManager(config) as manager:
            provider = manager.get_primary_provider()
            assert provider == primary

        primary.aclose.assert_called_once()

    @patch("shared.llm.factory.create_provider")
    def test_get_primary_provider_raises_when_none(self, mock_create):
        """Test get_primary_provider raises when no provider available."""
        mock_create.side_effect = LLMProviderError("Cannot create")

        config = LLMConfig()
        manager = ProviderManager(config)

        with pytest.raises(LLMProviderError) as exc_info:
            manager._initialize()
            manager._primary_provider = None
            manager.get_primary_provider()
        # The exception might come from create_provider or get_primary_provider
        assert "provider" in str(exc_info.value).lower()
