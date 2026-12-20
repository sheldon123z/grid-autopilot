"""Tests for shared/llm/config.py - LLM Configuration Management."""

import os
from unittest.mock import patch

import pytest
from pydantic import SecretStr, ValidationError

from shared.llm.config import (AnthropicConfig, AzureOpenAIConfig, LLMConfig,
                               OpenAICompatibleConfig, OpenAIConfig,
                               ProviderType, RetryConfig, VLLMConfig,
                               clear_config_cache, get_llm_config,
                               get_llm_config_from_env)


class TestProviderType:
    """Test ProviderType enum."""

    def test_all_provider_types_exist(self):
        """Verify all expected provider types are defined."""
        assert ProviderType.VLLM.value == "vllm"
        assert ProviderType.OPENAI.value == "openai"
        assert ProviderType.ANTHROPIC.value == "anthropic"
        assert ProviderType.AZURE_OPENAI.value == "azure_openai"
        assert ProviderType.OPENAI_COMPATIBLE.value == "openai_compatible"

    def test_provider_type_from_string(self):
        """Test creating provider type from string."""
        assert ProviderType("vllm") == ProviderType.VLLM
        assert ProviderType("openai") == ProviderType.OPENAI


class TestRetryConfig:
    """Test RetryConfig model."""

    def test_default_values(self):
        """Test default retry configuration."""
        config = RetryConfig()
        assert config.max_retries == 3
        assert config.initial_delay == 1.0
        assert config.max_delay == 60.0
        assert config.exponential_base == 2.0
        assert config.retry_on_timeout is True
        assert config.retry_on_rate_limit is True

    def test_custom_values(self):
        """Test custom retry configuration."""
        config = RetryConfig(
            max_retries=5,
            initial_delay=2.0,
            max_delay=120.0,
            exponential_base=3.0,
            retry_on_timeout=False,
        )
        assert config.max_retries == 5
        assert config.initial_delay == 2.0
        assert config.retry_on_timeout is False

    def test_validation_constraints(self):
        """Test validation constraints on retry config."""
        with pytest.raises(ValidationError):
            RetryConfig(max_retries=-1)

        with pytest.raises(ValidationError):
            RetryConfig(max_retries=20)

        with pytest.raises(ValidationError):
            RetryConfig(initial_delay=0.0)


class TestVLLMConfig:
    """Test VLLMConfig model."""

    def test_default_values(self):
        """Test default vLLM configuration."""
        config = VLLMConfig()
        assert config.base_url == "http://localhost:8000/v1"
        assert config.model == "Qwen/Qwen2.5-72B-Instruct"
        assert config.api_key is None
        assert config.timeout == 120.0
        assert config.default_temperature == 0.7
        assert config.default_max_tokens == 2048

    def test_custom_values(self):
        """Test custom vLLM configuration."""
        config = VLLMConfig(
            base_url="http://custom:8080/v1",
            model="custom-model",
            api_key="test-key",
            timeout=60.0,
        )
        assert config.base_url == "http://custom:8080/v1"
        assert config.model == "custom-model"
        assert config.api_key.get_secret_value() == "test-key"

    def test_base_url_strips_trailing_slash(self):
        """Test that trailing slashes are removed from base_url."""
        config = VLLMConfig(base_url="http://localhost:8000/v1/")
        assert config.base_url == "http://localhost:8000/v1"

    def test_validation_constraints(self):
        """Test validation constraints."""
        with pytest.raises(ValidationError):
            VLLMConfig(timeout=0.5)

        with pytest.raises(ValidationError):
            VLLMConfig(default_temperature=3.0)


class TestOpenAIConfig:
    """Test OpenAIConfig model."""

    def test_required_api_key(self):
        """Test that api_key is required."""
        with pytest.raises(ValidationError):
            OpenAIConfig()

    def test_api_key_from_string(self):
        """Test api_key conversion from string."""
        config = OpenAIConfig(api_key="sk-test-key")
        assert isinstance(config.api_key, SecretStr)
        assert config.api_key.get_secret_value() == "sk-test-key"

    def test_default_model(self):
        """Test default model is gpt-4o."""
        config = OpenAIConfig(api_key="sk-test")
        assert config.model == "gpt-4o"

    def test_custom_configuration(self):
        """Test custom OpenAI configuration."""
        config = OpenAIConfig(
            api_key="sk-test",
            model="gpt-3.5-turbo",
            organization="org-123",
            base_url="https://proxy.example.com/v1",
            timeout=30.0,
        )
        assert config.model == "gpt-3.5-turbo"
        assert config.organization == "org-123"
        assert config.base_url == "https://proxy.example.com/v1"

    def test_empty_api_key_rejected(self):
        """Test that empty API key is rejected."""
        with pytest.raises(ValidationError):
            OpenAIConfig(api_key="")


class TestAnthropicConfig:
    """Test AnthropicConfig model."""

    def test_required_api_key(self):
        """Test that api_key is required."""
        with pytest.raises(ValidationError):
            AnthropicConfig()

    def test_default_model(self):
        """Test default model."""
        config = AnthropicConfig(api_key="test-key")
        assert "claude" in config.model.lower()

    def test_temperature_max_is_1(self):
        """Test that Anthropic temperature max is 1.0."""
        config = AnthropicConfig(api_key="test", default_temperature=1.0)
        assert config.default_temperature == 1.0

        with pytest.raises(ValidationError):
            AnthropicConfig(api_key="test", default_temperature=1.5)


class TestAzureOpenAIConfig:
    """Test AzureOpenAIConfig model."""

    def test_required_fields(self):
        """Test required fields validation."""
        with pytest.raises(ValidationError):
            AzureOpenAIConfig(api_key="key")

    def test_complete_configuration(self):
        """Test complete Azure configuration."""
        config = AzureOpenAIConfig(
            api_key="azure-key",
            endpoint="https://myinstance.openai.azure.com",
            deployment_name="gpt4-deployment",
        )
        assert config.api_key.get_secret_value() == "azure-key"
        assert config.endpoint == "https://myinstance.openai.azure.com"
        assert config.deployment_name == "gpt4-deployment"
        assert config.api_version == "2024-02-15-preview"

    def test_endpoint_strips_trailing_slash(self):
        """Test that trailing slash is removed from endpoint."""
        config = AzureOpenAIConfig(
            api_key="key",
            endpoint="https://instance.openai.azure.com/",
            deployment_name="deploy",
        )
        assert not config.endpoint.endswith("/")


class TestOpenAICompatibleConfig:
    """Test OpenAICompatibleConfig model."""

    def test_required_fields(self):
        """Test required fields."""
        with pytest.raises(ValidationError):
            OpenAICompatibleConfig(provider_name="test")

    def test_complete_configuration(self):
        """Test complete configuration."""
        config = OpenAICompatibleConfig(
            provider_name="deepseek",
            base_url="https://api.deepseek.com/v1",
            api_key="sk-deepseek",
            model="deepseek-chat",
        )
        assert config.provider_name == "deepseek"
        assert config.supports_function_calling is True
        assert config.supports_streaming is True

    def test_feature_flags(self):
        """Test feature flags configuration."""
        config = OpenAICompatibleConfig(
            provider_name="limited",
            base_url="https://api.example.com",
            api_key="key",
            model="model",
            supports_function_calling=False,
            supports_streaming=False,
        )
        assert config.supports_function_calling is False
        assert config.supports_streaming is False


class TestLLMConfig:
    """Test main LLMConfig model."""

    def test_default_is_vllm(self):
        """Test default provider is vLLM."""
        config = LLMConfig()
        assert config.provider == ProviderType.VLLM
        assert config.vllm is not None

    def test_vllm_auto_configured(self):
        """Test vLLM is auto-configured when provider is vLLM."""
        config = LLMConfig(provider=ProviderType.VLLM)
        assert config.vllm is not None
        assert config.vllm.base_url == "http://localhost:8000/v1"

    def test_openai_requires_config(self):
        """Test OpenAI provider requires config."""
        with pytest.raises(ValidationError):
            LLMConfig(provider=ProviderType.OPENAI)

    def test_openai_with_config(self):
        """Test OpenAI provider with config."""
        config = LLMConfig(
            provider=ProviderType.OPENAI,
            openai=OpenAIConfig(api_key="sk-test"),
        )
        assert config.provider == ProviderType.OPENAI
        assert config.openai.api_key.get_secret_value() == "sk-test"

    def test_anthropic_requires_config(self):
        """Test Anthropic provider requires config."""
        with pytest.raises(ValidationError):
            LLMConfig(provider=ProviderType.ANTHROPIC)

    def test_fallback_providers(self):
        """Test fallback providers configuration."""
        config = LLMConfig(
            provider=ProviderType.OPENAI,
            openai=OpenAIConfig(api_key="sk-test"),
            anthropic=AnthropicConfig(api_key="ant-test"),
            fallback_providers=[ProviderType.ANTHROPIC],
        )
        assert len(config.fallback_providers) == 1
        assert ProviderType.ANTHROPIC in config.fallback_providers

    def test_get_provider_config(self):
        """Test get_provider_config method."""
        config = LLMConfig(
            provider=ProviderType.OPENAI,
            openai=OpenAIConfig(api_key="sk-test"),
            anthropic=AnthropicConfig(api_key="ant-test"),
        )

        openai_config = config.get_provider_config(ProviderType.OPENAI)
        assert isinstance(openai_config, OpenAIConfig)

        anthropic_config = config.get_provider_config(ProviderType.ANTHROPIC)
        assert isinstance(anthropic_config, AnthropicConfig)

    def test_get_provider_config_raises_for_missing(self):
        """Test get_provider_config raises for missing provider config."""
        config = LLMConfig()

        with pytest.raises(ValueError):
            config.get_provider_config(ProviderType.OPENAI)

    def test_common_settings(self):
        """Test common settings."""
        config = LLMConfig(
            enable_caching=False,
            cache_ttl=7200,
        )
        assert config.enable_caching is False
        assert config.cache_ttl == 7200


class TestGetLLMConfigFromEnv:
    """Test environment variable configuration loading."""

    def test_default_vllm_from_env(self):
        """Test default vLLM configuration from environment."""
        with patch.dict(os.environ, {}, clear=True):
            clear_config_cache()
            config = get_llm_config_from_env()
            assert config.provider == ProviderType.VLLM
            assert config.vllm is not None

    def test_openai_from_env(self):
        """Test OpenAI configuration from environment."""
        env = {
            "LLM_PROVIDER": "openai",
            "OPENAI_API_KEY": "sk-test-env",
            "OPENAI_MODEL": "gpt-4",
            "OPENAI_ORG_ID": "org-123",
        }
        with patch.dict(os.environ, env, clear=True):
            clear_config_cache()
            config = get_llm_config_from_env()
            assert config.provider == ProviderType.OPENAI
            assert config.openai is not None
            assert config.openai.api_key.get_secret_value() == "sk-test-env"
            assert config.openai.model == "gpt-4"
            assert config.openai.organization == "org-123"

    def test_anthropic_from_env(self):
        """Test Anthropic configuration from environment."""
        env = {
            "LLM_PROVIDER": "anthropic",
            "ANTHROPIC_API_KEY": "ant-test-env",
            "ANTHROPIC_MODEL": "claude-3-opus-20240229",
        }
        with patch.dict(os.environ, env, clear=True):
            clear_config_cache()
            config = get_llm_config_from_env()
            assert config.provider == ProviderType.ANTHROPIC
            assert config.anthropic is not None
            assert config.anthropic.model == "claude-3-opus-20240229"

    def test_azure_from_env(self):
        """Test Azure OpenAI configuration from environment."""
        env = {
            "LLM_PROVIDER": "azure_openai",
            "AZURE_OPENAI_API_KEY": "azure-key",
            "AZURE_OPENAI_ENDPOINT": "https://myinstance.openai.azure.com",
            "AZURE_OPENAI_DEPLOYMENT": "gpt4-deploy",
            "AZURE_OPENAI_API_VERSION": "2024-01-01",
        }
        with patch.dict(os.environ, env, clear=True):
            clear_config_cache()
            config = get_llm_config_from_env()
            assert config.provider == ProviderType.AZURE_OPENAI
            assert config.azure_openai is not None
            assert config.azure_openai.api_version == "2024-01-01"

    def test_openai_compatible_from_env(self):
        """Test OpenAI-compatible configuration from environment."""
        env = {
            "LLM_PROVIDER": "openai_compatible",
            "OPENAI_COMPATIBLE_PROVIDER": "deepseek",
            "OPENAI_COMPATIBLE_BASE_URL": "https://api.deepseek.com/v1",
            "OPENAI_COMPATIBLE_API_KEY": "sk-deepseek",
            "OPENAI_COMPATIBLE_MODEL": "deepseek-chat",
        }
        with patch.dict(os.environ, env, clear=True):
            clear_config_cache()
            config = get_llm_config_from_env()
            assert config.provider == ProviderType.OPENAI_COMPATIBLE
            assert config.openai_compatible is not None
            assert config.openai_compatible.provider_name == "deepseek"

    def test_fallback_providers_from_env(self):
        """Test fallback providers from environment."""
        env = {
            "LLM_PROVIDER": "openai",
            "OPENAI_API_KEY": "sk-test",
            "ANTHROPIC_API_KEY": "ant-test",
            "LLM_FALLBACK_PROVIDERS": "anthropic,vllm",
        }
        with patch.dict(os.environ, env, clear=True):
            clear_config_cache()
            config = get_llm_config_from_env()
            assert len(config.fallback_providers) == 2
            assert ProviderType.ANTHROPIC in config.fallback_providers
            assert ProviderType.VLLM in config.fallback_providers

    def test_vllm_custom_config_from_env(self):
        """Test custom vLLM configuration from environment."""
        env = {
            "LLM_PROVIDER": "vllm",
            "VLLM_BASE_URL": "http://custom:9000/v1",
            "VLLM_MODEL": "Llama-2-70b",
            "VLLM_API_KEY": "vllm-api-key",
        }
        with patch.dict(os.environ, env, clear=True):
            clear_config_cache()
            config = get_llm_config_from_env()
            assert config.vllm.base_url == "http://custom:9000/v1"
            assert config.vllm.model == "Llama-2-70b"
            assert config.vllm.api_key.get_secret_value() == "vllm-api-key"


class TestConfigCaching:
    """Test configuration caching."""

    def test_config_is_cached(self):
        """Test that config is cached."""
        clear_config_cache()
        config1 = get_llm_config()
        config2 = get_llm_config()
        assert config1 is config2

    def test_cache_can_be_cleared(self):
        """Test that cache can be cleared."""
        clear_config_cache()
        with patch.dict(os.environ, {"LLM_PROVIDER": "vllm"}, clear=True):
            config1 = get_llm_config()
            clear_config_cache()
            config2 = get_llm_config()
            # After clearing, a new instance should be created
            # (but may be equal if env is the same)
            assert config1 is not config2
