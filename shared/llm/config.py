"""
LLM Configuration Management.

This module provides configuration models and utilities for
managing LLM provider settings via environment variables or config files.
"""

import os
from enum import Enum
from functools import lru_cache
from typing import Any, Dict, List, Optional, Union

from pydantic import BaseModel, Field, SecretStr, field_validator, model_validator


class ProviderType(str, Enum):
    """Supported LLM provider types."""

    VLLM = "vllm"
    OPENAI = "openai"
    ANTHROPIC = "anthropic"
    AZURE_OPENAI = "azure_openai"
    OPENAI_COMPATIBLE = "openai_compatible"
    OPENROUTER = "openrouter"
    OLLAMA = "ollama"
    DEEPSEEK = "deepseek"
    KIMI = "kimi"
    MINIMAX = "minimax"


class RetryConfig(BaseModel):
    """Configuration for retry behavior."""

    max_retries: int = Field(default=3, ge=0, le=10, description="Maximum retry attempts")
    initial_delay: float = Field(
        default=1.0, ge=0.1, le=60.0, description="Initial delay in seconds"
    )
    max_delay: float = Field(
        default=60.0, ge=1.0, le=300.0, description="Maximum delay in seconds"
    )
    exponential_base: float = Field(
        default=2.0, ge=1.0, le=10.0, description="Exponential backoff base"
    )
    retry_on_timeout: bool = Field(default=True, description="Retry on timeout errors")
    retry_on_rate_limit: bool = Field(
        default=True, description="Retry on rate limit errors"
    )


class VLLMConfig(BaseModel):
    """Configuration for local vLLM service."""

    base_url: str = Field(
        default="http://localhost:8000/v1",
        description="vLLM server base URL",
    )
    model: str = Field(
        default="Qwen/Qwen2.5-72B-Instruct",
        description="Model name to use",
    )
    api_key: Optional[SecretStr] = Field(
        default=None,
        description="API key if required by vLLM server",
    )
    timeout: float = Field(
        default=120.0, ge=1.0, le=600.0, description="Request timeout in seconds"
    )

    # Generation defaults
    default_temperature: float = Field(default=0.7, ge=0.0, le=2.0)
    default_max_tokens: int = Field(default=2048, ge=1, le=32768)
    default_top_p: float = Field(default=0.9, ge=0.0, le=1.0)

    @field_validator("base_url")
    @classmethod
    def validate_base_url(cls, v: str) -> str:
        """Ensure base_url doesn't have trailing slash."""
        return v.rstrip("/")


class OpenAIConfig(BaseModel):
    """Configuration for OpenAI API."""

    api_key: SecretStr = Field(description="OpenAI API key")
    model: str = Field(default="gpt-4o", description="Model to use")
    organization: Optional[str] = Field(default=None, description="Organization ID")
    base_url: Optional[str] = Field(
        default=None,
        description="Custom base URL (for proxies)",
    )
    timeout: float = Field(
        default=60.0, ge=1.0, le=600.0, description="Request timeout in seconds"
    )

    # Generation defaults
    default_temperature: float = Field(default=0.7, ge=0.0, le=2.0)
    default_max_tokens: Optional[int] = Field(default=None, ge=1, le=128000)

    @field_validator("api_key", mode="before")
    @classmethod
    def validate_api_key(cls, v: Any) -> SecretStr:
        """Convert string to SecretStr if needed."""
        if isinstance(v, SecretStr):
            return v
        if isinstance(v, str) and v:
            return SecretStr(v)
        raise ValueError("API key is required")


class AnthropicConfig(BaseModel):
    """Configuration for Anthropic Claude API."""

    api_key: SecretStr = Field(description="Anthropic API key")
    model: str = Field(default="claude-sonnet-4-20250514", description="Model to use")
    base_url: Optional[str] = Field(
        default=None,
        description="Custom base URL",
    )
    timeout: float = Field(
        default=60.0, ge=1.0, le=600.0, description="Request timeout in seconds"
    )
    max_retries: int = Field(default=2, ge=0, le=10, description="Maximum retries")

    # Generation defaults
    default_temperature: float = Field(default=0.7, ge=0.0, le=1.0)
    default_max_tokens: int = Field(default=4096, ge=1, le=200000)

    @field_validator("api_key", mode="before")
    @classmethod
    def validate_api_key(cls, v: Any) -> SecretStr:
        """Convert string to SecretStr if needed."""
        if isinstance(v, SecretStr):
            return v
        if isinstance(v, str) and v:
            return SecretStr(v)
        raise ValueError("API key is required")


class AzureOpenAIConfig(BaseModel):
    """Configuration for Azure OpenAI."""

    api_key: SecretStr = Field(description="Azure OpenAI API key")
    endpoint: str = Field(description="Azure OpenAI endpoint URL")
    deployment_name: str = Field(description="Deployment name")
    api_version: str = Field(default="2024-02-15-preview", description="API version")
    timeout: float = Field(
        default=60.0, ge=1.0, le=600.0, description="Request timeout in seconds"
    )

    # Generation defaults
    default_temperature: float = Field(default=0.7, ge=0.0, le=2.0)
    default_max_tokens: Optional[int] = Field(default=None, ge=1, le=128000)

    @field_validator("api_key", mode="before")
    @classmethod
    def validate_api_key(cls, v: Any) -> SecretStr:
        """Convert string to SecretStr if needed."""
        if isinstance(v, SecretStr):
            return v
        if isinstance(v, str) and v:
            return SecretStr(v)
        raise ValueError("API key is required")

    @field_validator("endpoint")
    @classmethod
    def validate_endpoint(cls, v: str) -> str:
        """Ensure endpoint doesn't have trailing slash."""
        return v.rstrip("/")


class OpenAICompatibleConfig(BaseModel):
    """Configuration for OpenAI-compatible APIs (DeepSeek, Moonshot, etc.)."""

    provider_name: str = Field(description="Name of the provider (for logging)")
    base_url: str = Field(description="API base URL")
    api_key: SecretStr = Field(description="API key")
    model: str = Field(description="Model name to use")
    timeout: float = Field(
        default=60.0, ge=1.0, le=600.0, description="Request timeout in seconds"
    )

    # Generation defaults
    default_temperature: float = Field(default=0.7, ge=0.0, le=2.0)
    default_max_tokens: Optional[int] = Field(default=None, ge=1, le=128000)

    # Feature flags (not all compatible APIs support all features)
    supports_function_calling: bool = Field(
        default=True, description="Whether the API supports function calling"
    )
    supports_streaming: bool = Field(
        default=True, description="Whether the API supports streaming"
    )
    supports_system_messages: bool = Field(
        default=True, description="Whether the API supports system messages"
    )

    @field_validator("api_key", mode="before")
    @classmethod
    def validate_api_key(cls, v: Any) -> SecretStr:
        """Convert string to SecretStr if needed."""
        if isinstance(v, SecretStr):
            return v
        if isinstance(v, str) and v:
            return SecretStr(v)
        raise ValueError("API key is required")

    @field_validator("base_url")
    @classmethod
    def validate_base_url(cls, v: str) -> str:
        """Ensure base_url doesn't have trailing slash."""
        return v.rstrip("/")


class OllamaConfig(BaseModel):
    """
    Configuration for Ollama local LLM server.

    Ollama provides a simple way to run LLMs locally. It exposes an
    OpenAI-compatible API at /v1/chat/completions.

    Popular models:
    - llama3.3: Meta's latest Llama model
    - qwen2.5: Alibaba's Qwen 2.5 series
    - deepseek-r1: DeepSeek's reasoning model
    - mistral: Mistral AI's models
    - codellama: Code-specialized Llama
    - phi3: Microsoft's Phi-3 model

    See https://ollama.com/library for available models.
    """

    base_url: str = Field(
        default="http://localhost:11434",
        description="Ollama server base URL (default: http://localhost:11434)",
    )
    model: str = Field(
        default="llama3.3",
        description="Model name to use (e.g., 'llama3.3', 'qwen2.5', 'deepseek-r1')",
    )
    timeout: float = Field(
        default=120.0, ge=1.0, le=600.0, description="Request timeout in seconds"
    )

    # Generation defaults
    default_temperature: float = Field(default=0.7, ge=0.0, le=2.0)
    default_max_tokens: Optional[int] = Field(default=4096, ge=1, le=128000)
    default_top_p: float = Field(default=0.9, ge=0.0, le=1.0)

    # Ollama-specific options
    keep_alive: Optional[str] = Field(
        default="5m",
        description="How long to keep model loaded in memory (e.g., '5m', '1h', '-1' for forever)",
    )
    num_ctx: Optional[int] = Field(
        default=None,
        description="Context window size (overrides model default)",
    )
    num_gpu: Optional[int] = Field(
        default=None,
        description="Number of GPU layers to use (0 = CPU only, -1 = all)",
    )

    @field_validator("base_url")
    @classmethod
    def validate_base_url(cls, v: str) -> str:
        """Ensure base_url doesn't have trailing slash."""
        return v.rstrip("/")


class LLMConfig(BaseModel):
    """
    Main LLM configuration.

    Supports multiple providers with fallback configuration.
    """

    provider: ProviderType = Field(
        default=ProviderType.VLLM,
        description="Primary provider to use",
    )

    # Provider-specific configurations
    vllm: Optional[VLLMConfig] = Field(default=None, description="vLLM configuration")
    openai: Optional[OpenAIConfig] = Field(
        default=None, description="OpenAI configuration"
    )
    anthropic: Optional[AnthropicConfig] = Field(
        default=None, description="Anthropic configuration"
    )
    azure_openai: Optional[AzureOpenAIConfig] = Field(
        default=None, description="Azure OpenAI configuration"
    )
    openai_compatible: Optional[OpenAICompatibleConfig] = Field(
        default=None, description="OpenAI-compatible API configuration"
    )
    openrouter: Optional["OpenRouterConfig"] = Field(
        default=None, description="OpenRouter unified API configuration"
    )
    ollama: Optional[OllamaConfig] = Field(
        default=None, description="Ollama local LLM configuration"
    )
    deepseek: Optional["DeepSeekConfig"] = Field(
        default=None, description="DeepSeek API configuration"
    )
    kimi: Optional["KimiConfig"] = Field(
        default=None, description="Kimi (Moonshot) API configuration"
    )
    minimax: Optional["MiniMaxConfig"] = Field(
        default=None, description="MiniMax API configuration"
    )

    # Common settings
    retry: RetryConfig = Field(default_factory=RetryConfig, description="Retry config")
    enable_caching: bool = Field(
        default=True, description="Enable response caching"
    )
    cache_ttl: int = Field(
        default=3600, ge=60, le=86400, description="Cache TTL in seconds"
    )

    # Fallback providers (in order of preference)
    fallback_providers: List[ProviderType] = Field(
        default_factory=list,
        description="Fallback providers if primary fails",
    )

    @model_validator(mode="after")
    def validate_provider_config(self) -> "LLMConfig":
        """Ensure the selected provider has configuration."""
        provider = self.provider
        if provider == ProviderType.VLLM and self.vllm is None:
            # Use defaults for vLLM
            self.vllm = VLLMConfig()
        elif provider == ProviderType.OPENAI and self.openai is None:
            raise ValueError("OpenAI configuration required when provider is 'openai'")
        elif provider == ProviderType.ANTHROPIC and self.anthropic is None:
            raise ValueError(
                "Anthropic configuration required when provider is 'anthropic'"
            )
        elif provider == ProviderType.AZURE_OPENAI and self.azure_openai is None:
            raise ValueError(
                "Azure OpenAI configuration required when provider is 'azure_openai'"
            )
        elif (
            provider == ProviderType.OPENAI_COMPATIBLE
            and self.openai_compatible is None
        ):
            raise ValueError(
                "OpenAI-compatible configuration required when provider is "
                "'openai_compatible'"
            )
        elif provider == ProviderType.OPENROUTER and self.openrouter is None:
            raise ValueError(
                "OpenRouter configuration required when provider is 'openrouter'"
            )
        elif provider == ProviderType.OLLAMA and self.ollama is None:
            # Use defaults for Ollama
            self.ollama = OllamaConfig()
        elif provider == ProviderType.DEEPSEEK and self.deepseek is None:
            raise ValueError(
                "DeepSeek configuration required when provider is 'deepseek'"
            )
        elif provider == ProviderType.KIMI and self.kimi is None:
            raise ValueError(
                "Kimi configuration required when provider is 'kimi'"
            )
        elif provider == ProviderType.MINIMAX and self.minimax is None:
            raise ValueError(
                "MiniMax configuration required when provider is 'minimax'"
            )
        return self

    def get_provider_config(
        self, provider: Optional[ProviderType] = None
    ) -> Union[
        VLLMConfig,
        OpenAIConfig,
        AnthropicConfig,
        AzureOpenAIConfig,
        OpenAICompatibleConfig,
        "OpenRouterConfig",
        OllamaConfig,
        "DeepSeekConfig",
        "KimiConfig",
        "MiniMaxConfig",
    ]:
        """Get configuration for a specific provider."""
        provider = provider or self.provider
        config_map = {
            ProviderType.VLLM: self.vllm,
            ProviderType.OPENAI: self.openai,
            ProviderType.ANTHROPIC: self.anthropic,
            ProviderType.AZURE_OPENAI: self.azure_openai,
            ProviderType.OPENAI_COMPATIBLE: self.openai_compatible,
            ProviderType.OPENROUTER: self.openrouter,
            ProviderType.OLLAMA: self.ollama,
            ProviderType.DEEPSEEK: self.deepseek,
            ProviderType.KIMI: self.kimi,
            ProviderType.MINIMAX: self.minimax,
        }
        config = config_map.get(provider)
        if config is None:
            raise ValueError(f"No configuration found for provider: {provider}")
        return config


def get_llm_config_from_env() -> LLMConfig:
    """
    Load LLM configuration from environment variables.

    Environment variables:
        LLM_PROVIDER: Provider type (vllm, openai, anthropic, azure_openai, openai_compatible)

        For vLLM:
            VLLM_BASE_URL: vLLM server URL
            VLLM_MODEL: Model name
            VLLM_API_KEY: API key (optional)

        For OpenAI:
            OPENAI_API_KEY: API key
            OPENAI_MODEL: Model name
            OPENAI_ORG_ID: Organization ID (optional)
            OPENAI_BASE_URL: Custom base URL (optional)

        For Anthropic:
            ANTHROPIC_API_KEY: API key
            ANTHROPIC_MODEL: Model name

        For Azure OpenAI:
            AZURE_OPENAI_API_KEY: API key
            AZURE_OPENAI_ENDPOINT: Endpoint URL
            AZURE_OPENAI_DEPLOYMENT: Deployment name
            AZURE_OPENAI_API_VERSION: API version

        For OpenAI-compatible:
            OPENAI_COMPATIBLE_PROVIDER: Provider name
            OPENAI_COMPATIBLE_BASE_URL: Base URL
            OPENAI_COMPATIBLE_API_KEY: API key
            OPENAI_COMPATIBLE_MODEL: Model name

    Returns:
        LLMConfig instance
    """
    provider_str = os.environ.get("LLM_PROVIDER", "vllm").lower()
    provider = ProviderType(provider_str)

    config_dict: Dict[str, Any] = {"provider": provider}

    # Load vLLM config
    if os.environ.get("VLLM_BASE_URL") or provider == ProviderType.VLLM:
        config_dict["vllm"] = VLLMConfig(
            base_url=os.environ.get("VLLM_BASE_URL", "http://localhost:8000/v1"),
            model=os.environ.get("VLLM_MODEL", "Qwen/Qwen2.5-72B-Instruct"),
            api_key=os.environ.get("VLLM_API_KEY"),
        )

    # Load OpenAI config
    openai_key = os.environ.get("OPENAI_API_KEY")
    if openai_key:
        config_dict["openai"] = OpenAIConfig(
            api_key=openai_key,
            model=os.environ.get("OPENAI_MODEL", "gpt-4o"),
            organization=os.environ.get("OPENAI_ORG_ID"),
            base_url=os.environ.get("OPENAI_BASE_URL"),
        )

    # Load Anthropic config
    anthropic_key = os.environ.get("ANTHROPIC_API_KEY")
    if anthropic_key:
        config_dict["anthropic"] = AnthropicConfig(
            api_key=anthropic_key,
            model=os.environ.get("ANTHROPIC_MODEL", "claude-sonnet-4-20250514"),
        )

    # Load Azure OpenAI config
    azure_key = os.environ.get("AZURE_OPENAI_API_KEY")
    azure_endpoint = os.environ.get("AZURE_OPENAI_ENDPOINT")
    azure_deployment = os.environ.get("AZURE_OPENAI_DEPLOYMENT")
    if azure_key and azure_endpoint and azure_deployment:
        config_dict["azure_openai"] = AzureOpenAIConfig(
            api_key=azure_key,
            endpoint=azure_endpoint,
            deployment_name=azure_deployment,
            api_version=os.environ.get(
                "AZURE_OPENAI_API_VERSION", "2024-02-15-preview"
            ),
        )

    # Load OpenAI-compatible config
    compat_url = os.environ.get("OPENAI_COMPATIBLE_BASE_URL")
    compat_key = os.environ.get("OPENAI_COMPATIBLE_API_KEY")
    compat_model = os.environ.get("OPENAI_COMPATIBLE_MODEL")
    if compat_url and compat_key and compat_model:
        config_dict["openai_compatible"] = OpenAICompatibleConfig(
            provider_name=os.environ.get("OPENAI_COMPATIBLE_PROVIDER", "custom"),
            base_url=compat_url,
            api_key=compat_key,
            model=compat_model,
        )

    # Load OpenRouter config
    openrouter_key = os.environ.get("OPENROUTER_API_KEY")
    if openrouter_key:
        config_dict["openrouter"] = OpenRouterConfig(
            api_key=openrouter_key,
            model=os.environ.get("OPENROUTER_MODEL", "openai/gpt-4o"),
            site_url=os.environ.get("OPENROUTER_SITE_URL"),
            site_name=os.environ.get("OPENROUTER_SITE_NAME", "Grid AutoPilot"),
        )

    # Load Ollama config
    ollama_url = os.environ.get("OLLAMA_BASE_URL")
    ollama_model = os.environ.get("OLLAMA_MODEL")
    if ollama_url or ollama_model or provider == ProviderType.OLLAMA:
        config_dict["ollama"] = OllamaConfig(
            base_url=ollama_url or "http://localhost:11434",
            model=ollama_model or "llama3.3",
            keep_alive=os.environ.get("OLLAMA_KEEP_ALIVE", "5m"),
            num_ctx=int(os.environ["OLLAMA_NUM_CTX"]) if os.environ.get("OLLAMA_NUM_CTX") else None,
            num_gpu=int(os.environ["OLLAMA_NUM_GPU"]) if os.environ.get("OLLAMA_NUM_GPU") else None,
        )

    # Load DeepSeek config
    deepseek_key = os.environ.get("DEEPSEEK_API_KEY")
    if deepseek_key:
        config_dict["deepseek"] = DeepSeekConfig(
            api_key=deepseek_key,
            model=os.environ.get("DEEPSEEK_MODEL", "deepseek-chat"),
            base_url=os.environ.get("DEEPSEEK_BASE_URL", "https://api.deepseek.com"),
        )

    # Load Kimi (Moonshot) config
    kimi_key = os.environ.get("KIMI_API_KEY") or os.environ.get("MOONSHOT_API_KEY")
    if kimi_key:
        config_dict["kimi"] = KimiConfig(
            api_key=kimi_key,
            model=os.environ.get("KIMI_MODEL", os.environ.get("MOONSHOT_MODEL", "moonshot-v1-32k")),
            base_url=os.environ.get("KIMI_BASE_URL", "https://api.moonshot.cn/v1"),
        )

    # Load MiniMax config
    minimax_key = os.environ.get("MINIMAX_API_KEY")
    minimax_group = os.environ.get("MINIMAX_GROUP_ID")
    if minimax_key and minimax_group:
        config_dict["minimax"] = MiniMaxConfig(
            api_key=minimax_key,
            group_id=minimax_group,
            model=os.environ.get("MINIMAX_MODEL", "abab6.5s-chat"),
            base_url=os.environ.get("MINIMAX_BASE_URL", "https://api.minimax.chat/v1"),
        )

    # Load fallback providers
    fallback_str = os.environ.get("LLM_FALLBACK_PROVIDERS", "")
    if fallback_str:
        fallback_providers = [
            ProviderType(p.strip()) for p in fallback_str.split(",") if p.strip()
        ]
        config_dict["fallback_providers"] = fallback_providers

    return LLMConfig(**config_dict)


@lru_cache(maxsize=1)
def get_llm_config() -> LLMConfig:
    """
    Get cached LLM configuration.

    Returns:
        LLMConfig instance
    """
    return get_llm_config_from_env()


def clear_config_cache() -> None:
    """Clear the configuration cache."""
    get_llm_config.cache_clear()


# Predefined configurations for common providers
DEEPSEEK_CONFIG = OpenAICompatibleConfig(
    provider_name="deepseek",
    base_url="https://api.deepseek.com/v1",
    api_key=SecretStr("placeholder"),  # Must be set by user
    model="deepseek-chat",
    supports_function_calling=True,
    supports_streaming=True,
)

MOONSHOT_CONFIG = OpenAICompatibleConfig(
    provider_name="moonshot",
    base_url="https://api.moonshot.cn/v1",
    api_key=SecretStr("placeholder"),  # Must be set by user
    model="moonshot-v1-8k",
    supports_function_calling=True,
    supports_streaming=True,
)

ZHIPU_CONFIG = OpenAICompatibleConfig(
    provider_name="zhipu",
    base_url="https://open.bigmodel.cn/api/paas/v4",
    api_key=SecretStr("placeholder"),  # Must be set by user
    model="glm-4",
    supports_function_calling=True,
    supports_streaming=True,
)

QWEN_API_CONFIG = OpenAICompatibleConfig(
    provider_name="qwen",
    base_url="https://dashscope.aliyuncs.com/compatible-mode/v1",
    api_key=SecretStr("placeholder"),  # Must be set by user
    model="qwen-max",
    supports_function_calling=True,
    supports_streaming=True,
)


class OpenRouterConfig(BaseModel):
    """Configuration for OpenRouter unified API."""

    api_key: SecretStr = Field(description="OpenRouter API key")
    model: str = Field(
        default="openai/gpt-4o",
        description="Model identifier (e.g., 'openai/gpt-4o', 'anthropic/claude-3.5-sonnet')",
    )
    base_url: str = Field(
        default="https://openrouter.ai/api/v1",
        description="OpenRouter API base URL",
    )
    timeout: float = Field(
        default=120.0, ge=1.0, le=600.0, description="Request timeout in seconds"
    )

    # Generation defaults
    default_temperature: float = Field(default=0.7, ge=0.0, le=2.0)
    default_max_tokens: Optional[int] = Field(default=None, ge=1, le=200000)

    # OpenRouter-specific options
    site_url: Optional[str] = Field(
        default=None,
        description="Your site URL for ranking on openrouter.ai",
    )
    site_name: Optional[str] = Field(
        default=None,
        description="Your site name for display on openrouter.ai",
    )
    provider_preferences: Optional[Dict[str, Any]] = Field(
        default=None,
        description="Provider routing preferences (e.g., prefer specific providers)",
    )

    @field_validator("api_key", mode="before")
    @classmethod
    def validate_api_key(cls, v: Any) -> SecretStr:
        """Convert string to SecretStr if needed."""
        if isinstance(v, SecretStr):
            return v
        if isinstance(v, str) and v:
            return SecretStr(v)
        raise ValueError("API key is required")

    @field_validator("base_url")
    @classmethod
    def validate_base_url(cls, v: str) -> str:
        """Ensure base_url doesn't have trailing slash."""
        return v.rstrip("/")


class DeepSeekConfig(BaseModel):
    """
    Configuration for DeepSeek API.

    DeepSeek provides powerful AI models including:
    - deepseek-chat: General chat model
    - deepseek-coder: Code-specialized model
    - deepseek-reasoner: Reasoning model (DeepSeek-R1)

    API Documentation: https://platform.deepseek.com/api-docs
    """

    api_key: SecretStr = Field(description="DeepSeek API key")
    model: str = Field(
        default="deepseek-chat",
        description="Model name (deepseek-chat, deepseek-coder, deepseek-reasoner)",
    )
    base_url: str = Field(
        default="https://api.deepseek.com",
        description="DeepSeek API base URL",
    )
    timeout: float = Field(
        default=120.0, ge=1.0, le=600.0, description="Request timeout in seconds"
    )

    # Generation defaults
    default_temperature: float = Field(default=0.7, ge=0.0, le=2.0)
    default_max_tokens: Optional[int] = Field(default=4096, ge=1, le=64000)

    @field_validator("api_key", mode="before")
    @classmethod
    def validate_api_key(cls, v: Any) -> SecretStr:
        if isinstance(v, SecretStr):
            return v
        if isinstance(v, str) and v:
            return SecretStr(v)
        raise ValueError("API key is required")

    @field_validator("base_url")
    @classmethod
    def validate_base_url(cls, v: str) -> str:
        return v.rstrip("/")


class KimiConfig(BaseModel):
    """
    Configuration for Kimi (Moonshot AI) API.

    Kimi provides powerful Chinese language models:
    - moonshot-v1-8k: 8K context window
    - moonshot-v1-32k: 32K context window
    - moonshot-v1-128k: 128K context window

    API Documentation: https://platform.moonshot.cn/docs
    """

    api_key: SecretStr = Field(description="Moonshot API key")
    model: str = Field(
        default="moonshot-v1-32k",
        description="Model name (moonshot-v1-8k, moonshot-v1-32k, moonshot-v1-128k)",
    )
    base_url: str = Field(
        default="https://api.moonshot.cn/v1",
        description="Moonshot API base URL",
    )
    timeout: float = Field(
        default=120.0, ge=1.0, le=600.0, description="Request timeout in seconds"
    )

    # Generation defaults
    default_temperature: float = Field(default=0.7, ge=0.0, le=1.0)
    default_max_tokens: Optional[int] = Field(default=4096, ge=1, le=128000)

    @field_validator("api_key", mode="before")
    @classmethod
    def validate_api_key(cls, v: Any) -> SecretStr:
        if isinstance(v, SecretStr):
            return v
        if isinstance(v, str) and v:
            return SecretStr(v)
        raise ValueError("API key is required")

    @field_validator("base_url")
    @classmethod
    def validate_base_url(cls, v: str) -> str:
        return v.rstrip("/")


class MiniMaxConfig(BaseModel):
    """
    Configuration for MiniMax API.

    MiniMax provides advanced AI models:
    - abab6.5s-chat: Fast chat model
    - abab6.5-chat: Standard chat model
    - abab5.5-chat: Legacy chat model

    API Documentation: https://platform.minimaxi.com/document
    """

    api_key: SecretStr = Field(description="MiniMax API key")
    group_id: str = Field(description="MiniMax Group ID")
    model: str = Field(
        default="abab6.5s-chat",
        description="Model name (abab6.5s-chat, abab6.5-chat, abab5.5-chat)",
    )
    base_url: str = Field(
        default="https://api.minimax.chat/v1",
        description="MiniMax API base URL",
    )
    timeout: float = Field(
        default=120.0, ge=1.0, le=600.0, description="Request timeout in seconds"
    )

    # Generation defaults
    default_temperature: float = Field(default=0.7, ge=0.0, le=2.0)
    default_max_tokens: Optional[int] = Field(default=4096, ge=1, le=16000)

    # MiniMax-specific options
    tokens_to_generate: Optional[int] = Field(
        default=None,
        description="Number of tokens to generate (alternative to max_tokens)",
    )

    @field_validator("api_key", mode="before")
    @classmethod
    def validate_api_key(cls, v: Any) -> SecretStr:
        if isinstance(v, SecretStr):
            return v
        if isinstance(v, str) and v:
            return SecretStr(v)
        raise ValueError("API key is required")

    @field_validator("base_url")
    @classmethod
    def validate_base_url(cls, v: str) -> str:
        return v.rstrip("/")
