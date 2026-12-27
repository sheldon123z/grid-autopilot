"""Configuration for ISDP Chat Service."""

import os
from enum import Enum, StrEnum
from typing import Optional
from urllib.parse import urlparse

from pydantic import BaseModel, Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


def _convert_database_url(url: str, async_driver: bool = True) -> str:
    """Convert database URL to use the appropriate driver."""
    if not url:
        return url
    if async_driver:
        if url.startswith("postgres://"):
            return url.replace("postgres://", "postgresql+asyncpg://", 1)
        if url.startswith("postgresql://"):
            return url.replace("postgresql://", "postgresql+asyncpg://", 1)
    return url


class DatabaseConfig(BaseModel):
    """Database configuration with DATABASE_URL support."""

    # Primary: Use DATABASE_URL if set (12-factor app standard)
    database_url: str | None = Field(default=None, alias="DATABASE_URL")

    # Fallback: Individual connection parameters
    host: str = Field(default="localhost")
    port: int = Field(default=5432, ge=1, le=65535)
    database: str = Field(default="grid_autopilot")
    user: str = Field(default="grid_user")
    password: str = Field(default="DEV_ONLY_PASSWORD")
    min_connections: int = Field(default=5, ge=1, le=100)
    max_connections: int = Field(default=20, ge=1, le=200)

    def __init__(self, **data):
        # Check environment variable first
        env_url = os.environ.get("DATABASE_URL") or os.environ.get("CHAT_DATABASE_URL")
        if env_url and "database_url" not in data:
            data["database_url"] = env_url
        super().__init__(**data)

    @property
    def dsn(self) -> str:
        """Get database connection string (sync driver)."""
        if self.database_url:
            url = self.database_url
            # Ensure sync driver for DSN
            if url.startswith("postgresql+asyncpg://"):
                url = url.replace("postgresql+asyncpg://", "postgresql://", 1)
            elif url.startswith("postgres://"):
                url = url.replace("postgres://", "postgresql://", 1)
            return url
        if self.password:
            return (
                f"postgresql://{self.user}:{self.password}@{self.host}:{self.port}/{self.database}"
            )
        return f"postgresql://{self.user}@{self.host}:{self.port}/{self.database}"

    @property
    def async_dsn(self) -> str:
        """Get database connection string (async driver)."""
        if self.database_url:
            return _convert_database_url(self.database_url, async_driver=True)
        base = self.dsn
        return _convert_database_url(base, async_driver=True)


class LLMEngineConfig(BaseModel):
    """Legacy LLM engine configuration (HTTP-based)."""

    base_url: str = Field(default="http://localhost:8101")
    timeout: float = Field(default=120.0, ge=1.0, le=600.0)
    max_retries: int = Field(default=3, ge=0, le=10)
    model: str | None = Field(default=None)


class LLMProviderType(StrEnum):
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
    openai_api_key: SecretStr | None = Field(default=None)
    openai_model: str = Field(default="gpt-4o")
    openai_base_url: str | None = Field(default=None)

    # Anthropic configuration
    anthropic_api_key: SecretStr | None = Field(default=None)
    anthropic_model: str = Field(default="claude-3-5-sonnet-20241022")

    # Azure OpenAI configuration
    azure_api_key: SecretStr | None = Field(default=None)
    azure_endpoint: str | None = Field(default=None)
    azure_deployment: str | None = Field(default=None)
    azure_api_version: str = Field(default="2024-02-15-preview")

    # OpenRouter configuration
    openrouter_api_key: SecretStr | None = Field(default=None)
    openrouter_model: str = Field(default="openai/gpt-4o")
    openrouter_site_url: str | None = Field(default=None)
    openrouter_site_name: str | None = Field(default="Grid AutoPilot")

    # OpenAI-compatible configuration (DeepSeek, Moonshot, etc.)
    compatible_api_key: SecretStr | None = Field(default=None)
    compatible_base_url: str | None = Field(default=None)
    compatible_model: str | None = Field(default=None)

    # Ollama configuration (local LLM server)
    ollama_base_url: str = Field(default="http://localhost:11434")
    ollama_model: str = Field(default="llama3.3")
    ollama_keep_alive: str = Field(default="5m")
    ollama_num_ctx: int | None = Field(default=None)
    ollama_num_gpu: int | None = Field(default=None)

    # Common generation parameters
    default_temperature: float = Field(default=0.7, ge=0.0, le=2.0)
    default_max_tokens: int | None = Field(default=4096, ge=1, le=128000)
    timeout: float = Field(default=120.0, ge=1.0, le=600.0)

    # Fallback providers (in order of preference)
    fallback_providers: list[LLMProviderType] = Field(default_factory=list)


class FeedbackConfig(BaseModel):
    """Feedback storage configuration."""

    enabled: bool = Field(default=True)
    storage_path: str = Field(default="data/feedback/feedback.json")


class RAGFlowConfig(BaseModel):
    """RAGFlow knowledge base integration configuration."""

    # RAGFlow API endpoint
    api_url: str = Field(
        default="http://localhost:9380/api/v1",
        description="RAGFlow API base URL",
    )

    # RAGFlow API key (generated in RAGFlow Web UI)
    api_key: str | None = Field(
        default=None,
        description="RAGFlow API key for authentication",
    )

    # Request configuration
    timeout: float = Field(default=60.0, ge=1.0, le=300.0)
    max_retries: int = Field(default=3, ge=0, le=10)

    # Circuit breaker configuration
    circuit_breaker_threshold: int = Field(
        default=5,
        ge=1,
        le=20,
        description="Number of consecutive failures before opening circuit",
    )
    circuit_breaker_timeout: float = Field(
        default=60.0,
        ge=10.0,
        le=300.0,
        description="Seconds to wait before attempting recovery",
    )

    # Retrieval defaults
    default_top_k: int = Field(default=6, ge=1, le=100)
    default_similarity_threshold: float = Field(default=0.2, ge=0.0, le=1.0)
    default_vector_similarity_weight: float = Field(default=0.3, ge=0.0, le=1.0)

    # File upload limits
    max_file_size_mb: int = Field(default=50, ge=1, le=500)
    allowed_extensions: list[str] = Field(
        default_factory=lambda: [
            ".pdf",
            ".docx",
            ".doc",
            ".txt",
            ".md",
            ".html",
            ".xlsx",
            ".xls",
            ".csv",
            ".json",
            ".pptx",
            ".ppt",
            ".png",
            ".jpg",
            ".jpeg",
            ".gif",
            ".bmp",
        ]
    )

    @property
    def is_configured(self) -> bool:
        """Check if RAGFlow is properly configured."""
        return bool(self.api_key)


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
    port: int = Field(default=8110, ge=1, le=65535)
    debug: bool = Field(default=False)
    # Environment (development, staging, production)
    environment: str = Field(default="development", env="ENVIRONMENT")

    # JWT Authentication
    # WARNING: Must be set via environment variable in production!
    jwt_secret_key: str = Field(
        default="DEV_ONLY_INSECURE_KEY_DO_NOT_USE_IN_PRODUCTION",
        env="JWT_SECRET_KEY",
        description="JWT secret key for token verification",
    )
    log_level: str = Field(default="INFO")

    database: DatabaseConfig = Field(default_factory=DatabaseConfig)
    llm_engine: LLMEngineConfig = Field(default_factory=LLMEngineConfig)
    llm: UnifiedLLMConfig = Field(default_factory=UnifiedLLMConfig)
    feedback: FeedbackConfig = Field(default_factory=FeedbackConfig)
    ragflow: RAGFlowConfig = Field(default_factory=RAGFlowConfig)

    # Whether to use unified multi-provider LLM client
    use_unified_llm: bool = Field(
        default=False,
        description="Use unified LLM client with multi-provider support instead of legacy HTTP client",
    )

    max_history_messages: int = Field(default=50, ge=1, le=200)
    default_system_prompt: str = Field(
        default="你是Grid AutoPilot电网调度助手，帮助调度员分析和处理电网相关问题。"
    )

    # Security validation properties
    @property
    def is_jwt_secret_secure(self) -> bool:
        """Check if JWT secret is properly configured."""
        insecure_defaults = [
            "dev-secret-key-change-in-production",
            "DEV_ONLY_INSECURE_KEY_DO_NOT_USE_IN_PRODUCTION",
            "secret",
            "changeme",
        ]
        return self.jwt_secret_key not in insecure_defaults and len(self.jwt_secret_key) >= 32

    @property
    def is_database_password_secure(self) -> bool:
        """Check if database password is not an insecure default."""
        insecure_patterns = ["DEV_ONLY_PASSWORD", "grid_password_change_me", "changeme"]
        return self.database.password not in insecure_patterns

    @property
    def is_production(self) -> bool:
        """Check if running in production environment."""
        return self.environment.lower() == "production"

    def validate_production_security(self) -> list[str]:
        """Validate all security settings for production."""
        errors = []
        if not self.is_jwt_secret_secure:
            errors.append(
                "JWT_SECRET_KEY is insecure. Generate with: "
                'python -c "import secrets; print(secrets.token_urlsafe(64))"'
            )
        if not self.is_database_password_secure:
            errors.append("Database password is insecure. Set via environment variable.")
        return errors


_settings: ServiceSettings | None = None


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
