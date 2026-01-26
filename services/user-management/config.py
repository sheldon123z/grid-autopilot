"""
Configuration for user-management service.
"""

from typing import Optional, Union
from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings."""

    # Service Info
    SERVICE_NAME: str = "user-management"
    VERSION: str = "0.1.0"
    DEBUG: bool = False

    # Database
    DATABASE_URL: str = "postgresql+asyncpg://postgres:postgres@localhost:5432/grid_autopilot"
    DB_POOL_SIZE: int = 20
    DB_MAX_OVERFLOW: int = 10
    DB_POOL_RECYCLE: int = 3600
    DB_ECHO: bool = False

    # Read-Write Split Configuration (Phase 2.8.5)
    # If not configured, all operations use primary database
    READ_REPLICA_URLS: Optional[list[str]] = None
    RW_LOAD_BALANCE_STRATEGY: str = "random"  # "random" or "round_robin"
    RW_ENABLE: bool = False  # Enable read-write split

    @field_validator("READ_REPLICA_URLS", mode="before")
    @classmethod
    def parse_replica_urls(cls, v: Union[str, list[str], None]) -> Optional[list[str]]:
        """Parse READ_REPLICA_URLS from string or list."""
        if v is None or v == "":
            return None
        if isinstance(v, str):
            return [url.strip() for url in v.split(",") if url.strip()]
        return v

    # JWT Token
    # SECURITY: Must be set via environment variable in production
    # Generate with: python -c "import secrets; print(secrets.token_urlsafe(64))"
    JWT_SECRET_KEY: str = "CHANGE_THIS_IN_PRODUCTION_GENERATE_SECURE_KEY"
    JWT_ALGORITHM: str = "HS256"
    JWT_ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    JWT_REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    # Security validation
    @property
    def is_jwt_secret_secure(self) -> bool:
        """Check if JWT secret is properly configured."""
        insecure_defaults = [
            "your-secret-key-change-this-in-production",
            "CHANGE_THIS_IN_PRODUCTION_GENERATE_SECURE_KEY",
            "secret",
            "changeme",
        ]
        return self.JWT_SECRET_KEY not in insecure_defaults and len(self.JWT_SECRET_KEY) >= 32

    # Password
    PASSWORD_MIN_LENGTH: int = 8
    PASSWORD_BCRYPT_ROUNDS: int = 12

    # Security - Account Protection
    MAX_LOGIN_ATTEMPTS: int = 5
    ACCOUNT_LOCKOUT_MINUTES: int = 30

    # P0 SECURITY FIX: Configurable Rate Limiting
    # OWASP Reference: A05:2021 - Security Misconfiguration
    # These values should be tuned based on traffic patterns and adjusted via environment variables
    RATE_LIMIT_LOGIN_MAX: int = 5  # Max login attempts per window
    RATE_LIMIT_LOGIN_WINDOW: int = 60  # Window in seconds (1 minute)
    RATE_LIMIT_API_MAX: int = 100  # Max API requests per window
    RATE_LIMIT_API_WINDOW: int = 60  # Window in seconds (1 minute)
    RATE_LIMIT_TRUSTED_IPS: list[str] = []  # IPs exempt from rate limiting

    @field_validator("RATE_LIMIT_TRUSTED_IPS", mode="before")
    @classmethod
    def parse_trusted_ips(cls, v: Union[str, list[str]]) -> list[str]:
        """Parse RATE_LIMIT_TRUSTED_IPS from string or list."""
        if isinstance(v, str):
            return [ip.strip() for ip in v.split(",") if ip.strip()]
        return v

    # Deprecated: Use RATE_LIMIT_LOGIN_MAX instead
    RATE_LIMIT_LOGIN: int = 5  # requests per minute (kept for backward compatibility)

    # Query Limits (Performance & Security)
    MAX_ROWS_PER_QUERY: int = 1000  # Hard limit to prevent resource exhaustion
    DEFAULT_PAGE_SIZE: int = 20  # Default pagination size
    MAX_PAGE_SIZE: int = 100  # Maximum allowed page size

    # CORS
    CORS_ORIGINS: list[str] = ["http://localhost:3000", "http://localhost:5173"]

    @field_validator("CORS_ORIGINS", mode="before")
    @classmethod
    def parse_cors_origins(cls, v: Union[str, list[str]]) -> list[str]:
        """
        Parse CORS_ORIGINS from string or list.

        Supports both formats:
        - JSON array: ["https://example.com","http://localhost:3000"]
        - Comma-separated: https://example.com,http://localhost:3000
        """
        if isinstance(v, str):
            # If it's a string, split by comma
            return [origin.strip() for origin in v.split(",") if origin.strip()]
        return v

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",
    )


settings = Settings()
