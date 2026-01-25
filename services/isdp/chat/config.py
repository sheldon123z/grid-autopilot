"""Configuration for ISDP Chat Service."""

from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class DatabaseConfig(BaseModel):
    """Database configuration."""

    host: str = Field(default="localhost")
    port: int = Field(default=5432, ge=1, le=65535)
    database: str = Field(default="gmcp")
    user: str = Field(default="gmcp")
    password: str = Field(default="")
    min_connections: int = Field(default=5, ge=1, le=100)
    max_connections: int = Field(default=20, ge=1, le=200)

    @property
    def dsn(self) -> str:
        if self.password:
            return (
                f"postgresql://{self.user}:{self.password}@{self.host}:{self.port}/{self.database}"
            )
        return f"postgresql://{self.user}@{self.host}:{self.port}/{self.database}"


class LLMEngineConfig(BaseModel):
    """Legacy LLM engine configuration (HTTP-based)."""

    base_url: str = Field(default="http://localhost:8101")
    timeout: float = Field(default=120.0, ge=1.0, le=600.0)
    max_retries: int = Field(default=3, ge=0, le=10)
    model: Optional[str] = Field(default=None)


class LLMProviderType(str, Enum):
    """Supported LLM provider types."""

    LEGACY = "legacy"  # HTTP-based local vLLM service
    VLLM = "vllm"
    OPENAI = "openai"
    ANTHROPIC = "anthropic"
    AZURE_OPENAI = "azure_openai"
    OPENAI_COMPATIBLE = "openai_compatible"
    OPENROUTER = "openrouter"
    OLLAMA = "ollama"


class UnifiedLLMConfig(BaseModel):
    """Unified LLM configuration for multi-provider support."""

    provider: LLMProviderType = Field(
        default=LLMProviderType.LEGACY,
        description="LLM provider type to use",
    )

    # OpenAI configuration
    openai_api_key: Optional[SecretStr] = Field(default=None)
    openai_model: str = Field(default="gpt-4o")
    openai_base_url: Optional[str] = Field(default=None)

    # Anthropic configuration
    anthropic_api_key: Optional[SecretStr] = Field(default=None)
    anthropic_model: str = Field(default="claude-3-5-sonnet-20241022")

    # Azure OpenAI configuration
    azure_api_key: Optional[SecretStr] = Field(default=None)
    azure_endpoint: Optional[str] = Field(default=None)
    azure_deployment: Optional[str] = Field(default=None)
    azure_api_version: str = Field(default="2024-02-15-preview")

    # OpenRouter configuration
    openrouter_api_key: Optional[SecretStr] = Field(default=None)
    openrouter_model: str = Field(default="openai/gpt-4o")
    openrouter_site_url: Optional[str] = Field(default=None)
    openrouter_site_name: Optional[str] = Field(default="Grid AutoPilot")

    # OpenAI-compatible configuration (DeepSeek, Moonshot, etc.)
    compatible_api_key: Optional[SecretStr] = Field(default=None)
    compatible_base_url: Optional[str] = Field(default=None)
    compatible_model: Optional[str] = Field(default=None)

    # Ollama configuration (local LLM server)
    ollama_base_url: str = Field(default="http://localhost:11434")
    ollama_model: str = Field(default="llama3.3")
    ollama_keep_alive: str = Field(default="5m")
    ollama_num_ctx: Optional[int] = Field(default=None)
    ollama_num_gpu: Optional[int] = Field(default=None)

    # Common generation parameters
    default_temperature: float = Field(default=0.7, ge=0.0, le=2.0)
    default_max_tokens: Optional[int] = Field(default=4096, ge=1, le=128000)
    timeout: float = Field(default=120.0, ge=1.0, le=600.0)

    # Fallback providers (in order of preference)
    fallback_providers: list[LLMProviderType] = Field(default_factory=list)


class FeedbackConfig(BaseModel):
    """Feedback storage configuration."""

    enabled: bool = Field(default=True)
    storage_path: str = Field(default="data/feedback/feedback.json")


class ServiceSettings(BaseSettings):
    """Chat service settings with environment variable support."""

    model_config = SettingsConfigDict(
        env_prefix="CHAT_",
        env_nested_delimiter="__",
        case_sensitive=False,
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    service_name: str = Field(default="isdp-chat")
    host: str = Field(default="0.0.0.0")
    port: int = Field(default=8102, ge=1, le=65535)
    debug: bool = Field(default=False)
    # JWT Authentication
    jwt_secret_key: str = Field(
        default="dev-secret-key-change-in-production",
        env="JWT_SECRET_KEY",
        description="JWT secret key for token verification",
    )
    log_level: str = Field(default="INFO")

    database: DatabaseConfig = Field(default_factory=DatabaseConfig)
    llm_engine: LLMEngineConfig = Field(default_factory=LLMEngineConfig)
    llm: UnifiedLLMConfig = Field(default_factory=UnifiedLLMConfig)
    feedback: FeedbackConfig = Field(default_factory=FeedbackConfig)

    # Whether to use unified multi-provider LLM client
    use_unified_llm: bool = Field(
        default=False,
        description="Use unified LLM client with multi-provider support instead of legacy HTTP client",
    )

    max_history_messages: int = Field(default=50, ge=1, le=200)
    default_system_prompt: str = Field(
        default="你是Grid AutoPilot电网调度助手，帮助调度员分析和处理电网相关问题。"
    )


_settings: Optional[ServiceSettings] = None


def get_settings() -> ServiceSettings:
    """Get the service settings singleton."""
    global _settings
    if _settings is None:
        _settings = ServiceSettings()
    return _settings


def reload_settings() -> ServiceSettings:
    """Reload settings from environment."""
    global _settings
    _settings = ServiceSettings()
    return _settings
