"""
Base configuration classes for Grid AutoPilot services.

This module provides the foundational configuration classes that all
microservices should inherit from to ensure consistent configuration
management across the entire platform.

Usage:
    ```python
    from shared.config.base import BaseServiceSettings, preprocess_env_list

    # Pre-process list environment variables
    preprocess_env_list(["CORS_ORIGINS", "ALLOWED_HOSTS"])

    class MyServiceSettings(BaseServiceSettings):
        SERVICE_NAME: str = "my-service"
        PORT: int = 8001
        # Service-specific settings
        BATCH_SIZE: int = 100

    settings = MyServiceSettings()
    ```
"""

import os
from typing import Optional, List, Any
from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


def preprocess_env_list(field_names: List[str]) -> None:
    """
    Convert comma-separated environment variables to JSON arrays.

    This function should be called BEFORE creating settings instances,
    as pydantic_settings parses environment variables during initialization.

    Args:
        field_names: List of environment variable names to process

    Example:
        ```python
        # Before: CORS_ORIGINS="http://localhost:3000, http://localhost:5173"
        preprocess_env_list(["CORS_ORIGINS"])
        # After: CORS_ORIGINS='["http://localhost:3000", "http://localhost:5173"]'
        ```
    """
    for field in field_names:
        env_value = os.environ.get(field)
        if env_value and not env_value.strip().startswith("["):
            # Convert comma-separated string to JSON array
            items = [item.strip() for item in env_value.split(",") if item.strip()]
            os.environ[field] = str(items).replace("'", '"')


def preprocess_database_url(field_name: str = "DATABASE_URL") -> None:
    """
    Convert DATABASE_URL to use asyncpg driver for async support.

    Railway/Heroku provide postgresql:// or postgres:// which use psycopg2 (sync).
    This function converts them to postgresql+asyncpg:// for async support.

    Args:
        field_name: The environment variable name for database URL
    """
    db_url = os.environ.get(field_name)
    if db_url:
        if db_url.startswith("postgresql://"):
            os.environ[field_name] = db_url.replace(
                "postgresql://", "postgresql+asyncpg://", 1
            )
        elif db_url.startswith("postgres://"):
            os.environ[field_name] = db_url.replace(
                "postgres://", "postgresql+asyncpg://", 1
            )


class BaseServiceSettings(BaseSettings):
    """
    Base settings class for all Grid AutoPilot microservices.

    All services should inherit from this class to ensure consistent
    configuration across the platform.

    Attributes:
        SERVICE_NAME: Unique identifier for the service (e.g., "gmcp-data-ingestion")
        SERVICE_VERSION: Semantic version of the service
        HOST: Host address to bind to
        PORT: Port number for the service
        DEBUG: Enable debug mode (affects logging, tracing, etc.)
        LOG_LEVEL: Logging level (DEBUG, INFO, WARNING, ERROR, CRITICAL)
        WORKERS: Number of uvicorn workers (ignored in debug mode)
        JWT_SECRET_KEY: Secret key for JWT token signing/verification
        JWT_ALGORITHM: Algorithm for JWT tokens
        CORS_ORIGINS: List of allowed CORS origins
        JAEGER_ENDPOINT: Jaeger collector endpoint for distributed tracing
        SAMPLING_RATE: Trace sampling rate (0.0 to 1.0)
        ENVIRONMENT: Deployment environment (development, staging, production)
    """

    # Service Identification
    SERVICE_NAME: str = Field(
        default="grid-autopilot-service",
        description="Unique service identifier"
    )
    SERVICE_VERSION: str = Field(
        default="1.0.0",
        description="Service version (semver)"
    )

    # Server Configuration
    HOST: str = Field(
        default="0.0.0.0",
        description="Host address to bind"
    )
    PORT: int = Field(
        default=8000,
        ge=1,
        le=65535,
        description="Port number"
    )
    DEBUG: bool = Field(
        default=False,
        description="Enable debug mode"
    )
    LOG_LEVEL: str = Field(
        default="INFO",
        description="Logging level"
    )
    WORKERS: int = Field(
        default=4,
        ge=1,
        le=32,
        description="Number of uvicorn workers"
    )

    # Security - JWT
    JWT_SECRET_KEY: str = Field(
        default="CHANGE_THIS_IN_PRODUCTION_GENERATE_SECURE_KEY",
        description="JWT signing secret key"
    )
    JWT_ALGORITHM: str = Field(
        default="HS256",
        description="JWT algorithm"
    )
    JWT_ACCESS_TOKEN_EXPIRE_MINUTES: int = Field(
        default=30,
        ge=1,
        description="Access token expiration in minutes"
    )

    # CORS Configuration
    CORS_ORIGINS: List[str] = Field(
        default=["http://localhost:3000", "http://localhost:5173"],
        description="Allowed CORS origins"
    )

    # Observability - Distributed Tracing
    JAEGER_ENDPOINT: Optional[str] = Field(
        default=None,
        description="Jaeger collector endpoint (e.g., http://jaeger:14268/api/traces)"
    )
    SAMPLING_RATE: float = Field(
        default=0.1,
        ge=0.0,
        le=1.0,
        description="Trace sampling rate (0.0 to 1.0)"
    )

    # Environment
    ENVIRONMENT: str = Field(
        default="development",
        description="Deployment environment"
    )

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",
    )

    @field_validator("LOG_LEVEL")
    @classmethod
    def validate_log_level(cls, v: str) -> str:
        """Validate and normalize log level."""
        valid_levels = {"DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"}
        v_upper = v.upper()
        if v_upper not in valid_levels:
            raise ValueError(f"Invalid log level: {v}. Must be one of {valid_levels}")
        return v_upper

    @field_validator("ENVIRONMENT")
    @classmethod
    def validate_environment(cls, v: str) -> str:
        """Validate deployment environment."""
        valid_envs = {"development", "staging", "production", "testing"}
        v_lower = v.lower()
        if v_lower not in valid_envs:
            raise ValueError(f"Invalid environment: {v}. Must be one of {valid_envs}")
        return v_lower

    @property
    def is_production(self) -> bool:
        """Check if running in production environment."""
        return self.ENVIRONMENT == "production"

    @property
    def is_debug(self) -> bool:
        """Check if debug mode is enabled."""
        return self.DEBUG

    @property
    def is_jwt_secret_secure(self) -> bool:
        """
        Check if JWT secret is properly configured for production.

        Returns:
            True if the JWT secret is secure, False otherwise
        """
        insecure_defaults = [
            "your-secret-key-change-this-in-production",
            "CHANGE_THIS_IN_PRODUCTION_GENERATE_SECURE_KEY",
            "secret",
            "changeme",
            "dev-secret-key",
            "test-secret-key",
        ]
        return (
            self.JWT_SECRET_KEY not in insecure_defaults
            and len(self.JWT_SECRET_KEY) >= 32
        )

    @property
    def effective_workers(self) -> int:
        """Get effective worker count (1 in debug mode)."""
        return 1 if self.DEBUG else self.WORKERS

    @property
    def effective_sampling_rate(self) -> float:
        """Get effective sampling rate (1.0 in debug mode for full tracing)."""
        return 1.0 if self.DEBUG else self.SAMPLING_RATE

    def validate_production_config(self) -> List[str]:
        """
        Validate configuration for production deployment.

        Returns:
            List of validation error messages (empty if valid)
        """
        errors = []

        if self.is_production:
            if not self.is_jwt_secret_secure:
                errors.append(
                    "JWT_SECRET_KEY is not secure. "
                    "Generate with: python -c \"import secrets; print(secrets.token_urlsafe(64))\""
                )

            if self.DEBUG:
                errors.append("DEBUG mode should be disabled in production")

            if "*" in self.CORS_ORIGINS or "http://localhost" in str(self.CORS_ORIGINS):
                errors.append("CORS_ORIGINS should not contain wildcard or localhost in production")

        return errors


class DatabaseSettings(BaseSettings):
    """
    Database configuration settings.

    Can be used as a nested configuration in service settings.

    Example:
        ```python
        class MyServiceSettings(BaseServiceSettings):
            database: DatabaseSettings = Field(default_factory=DatabaseSettings)
        ```
    """

    URL: str = Field(
        default="postgresql+asyncpg://postgres:postgres@localhost:5432/grid_autopilot",
        description="Database connection URL"
    )
    POOL_SIZE: int = Field(
        default=20,
        ge=1,
        le=100,
        description="Connection pool size"
    )
    MAX_OVERFLOW: int = Field(
        default=10,
        ge=0,
        le=50,
        description="Max overflow connections"
    )
    POOL_RECYCLE: int = Field(
        default=3600,
        ge=60,
        description="Connection recycle time in seconds"
    )
    ECHO: bool = Field(
        default=False,
        description="Echo SQL statements"
    )

    model_config = SettingsConfigDict(
        env_prefix="DB_",
        case_sensitive=True,
        extra="ignore",
    )


class RedisSettings(BaseSettings):
    """
    Redis configuration settings.

    Can be used as a nested configuration in service settings.
    """

    URL: str = Field(
        default="redis://localhost:6379/0",
        description="Redis connection URL"
    )
    MAX_CONNECTIONS: int = Field(
        default=10,
        ge=1,
        le=100,
        description="Maximum number of connections"
    )
    DECODE_RESPONSES: bool = Field(
        default=True,
        description="Decode responses to strings"
    )

    model_config = SettingsConfigDict(
        env_prefix="REDIS_",
        case_sensitive=True,
        extra="ignore",
    )


class KafkaSettings(BaseSettings):
    """
    Kafka configuration settings.

    Can be used as a nested configuration in service settings.
    """

    BOOTSTRAP_SERVERS: str = Field(
        default="localhost:9092",
        description="Kafka bootstrap servers"
    )
    CONSUMER_GROUP_ID: Optional[str] = Field(
        default=None,
        description="Consumer group ID"
    )
    AUTO_OFFSET_RESET: str = Field(
        default="latest",
        description="Auto offset reset policy"
    )

    model_config = SettingsConfigDict(
        env_prefix="KAFKA_",
        case_sensitive=True,
        extra="ignore",
    )
