"""
Configuration for user-management service.
"""
from typing import Optional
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
        return (
            self.JWT_SECRET_KEY not in insecure_defaults
            and len(self.JWT_SECRET_KEY) >= 32
        )

    # Password
    PASSWORD_MIN_LENGTH: int = 8
    PASSWORD_BCRYPT_ROUNDS: int = 12

    # Security - Account Protection
    MAX_LOGIN_ATTEMPTS: int = 5
    ACCOUNT_LOCKOUT_MINUTES: int = 30

    # P0 SECURITY FIX: Configurable Rate Limiting
    # OWASP Reference: A05:2021 - Security Misconfiguration
    # These values should be tuned based on traffic patterns and adjusted via environment variables
    RATE_LIMIT_LOGIN_MAX: int = 5          # Max login attempts per window
    RATE_LIMIT_LOGIN_WINDOW: int = 60      # Window in seconds (1 minute)
    RATE_LIMIT_API_MAX: int = 100          # Max API requests per window
    RATE_LIMIT_API_WINDOW: int = 60        # Window in seconds (1 minute)
    RATE_LIMIT_TRUSTED_IPS: list[str] = [] # IPs exempt from rate limiting (e.g., internal services)

    # Deprecated: Use RATE_LIMIT_LOGIN_MAX instead
    RATE_LIMIT_LOGIN: int = 5  # requests per minute (kept for backward compatibility)

    # Query Limits (Performance & Security)
    MAX_ROWS_PER_QUERY: int = 1000  # Hard limit to prevent resource exhaustion
    DEFAULT_PAGE_SIZE: int = 20      # Default pagination size
    MAX_PAGE_SIZE: int = 100         # Maximum allowed page size

    # CORS
    CORS_ORIGINS: list[str] = ["http://localhost:3000", "http://localhost:5173"]

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",
    )


settings = Settings()
