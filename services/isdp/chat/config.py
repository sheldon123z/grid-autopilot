"""Configuration for ISDP Chat Service."""

from typing import Optional

from pydantic import BaseModel, Field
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
            return f"postgresql://{self.user}:{self.password}@{self.host}:{self.port}/{self.database}"
        return f"postgresql://{self.user}@{self.host}:{self.port}/{self.database}"


class LLMEngineConfig(BaseModel):
    """LLM engine configuration."""

    base_url: str = Field(default="http://localhost:8101")
    timeout: float = Field(default=120.0, ge=1.0, le=600.0)
    max_retries: int = Field(default=3, ge=0, le=10)
    model: Optional[str] = Field(default=None)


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
    log_level: str = Field(default="INFO")

    database: DatabaseConfig = Field(default_factory=DatabaseConfig)
    llm_engine: LLMEngineConfig = Field(default_factory=LLMEngineConfig)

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
