"""
Configuration for user-management service.
"""

import os
from typing import Optional

from pydantic_settings import BaseSettings, SettingsConfigDict


# Pre-process environment variables before pydantic_settings parses them
def _preprocess_env_vars():
    """
    Pre-process environment variables for compatibility.

    1. Convert comma-separated strings to JSON arrays
    2. Convert DATABASE_URL to use asyncpg driver
    """
    # Convert comma-separated strings to JSON arrays
    list_fields = ["CORS_ORIGINS", "RATE_LIMIT_TRUSTED_IPS", "READ_REPLICA_URLS"]

    for field in list_fields:
        env_value = os.environ.get(field)
        if env_value and not env_value.strip().startswith("["):
            # Convert comma-separated string to JSON array
            items = [item.strip() for item in env_value.split(",") if item.strip()]
            os.environ[field] = str(items).replace("'", '"')

    # Convert DATABASE_URL to use asyncpg driver
    # Railway/Heroku provide postgresql:// or postgres:// which use psycopg2 (sync)
    # We need postgresql+asyncpg:// for async support
    db_url = os.environ.get("DATABASE_URL")
    if db_url:
        if db_url.startswith("postgresql://"):
            os.environ["DATABASE_URL"] = db_url.replace("postgresql://", "postgresql+asyncpg://", 1)
        elif db_url.startswith("postgres://"):
            os.environ["DATABASE_URL"] = db_url.replace("postgres://", "postgresql+asyncpg://", 1)


_preprocess_env_vars()


class Settings(BaseSettings):
    """Application settings."""

    # Service Info
    SERVICE_NAME: str = "user-management"
    VERSION: str = "0.1.0"
    DEBUG: bool = False

    # Environment (development, staging, production)
    # IMPORTANT: Set to "production" to enable strict security checks
    ENVIRONMENT: str = "development"

    # Database
    # SECURITY: Must be set via environment variable - no production default
    DATABASE_URL: str = (
        "postgresql+asyncpg://grid_user:DEV_ONLY_PASSWORD@localhost:5432/grid_autopilot"
    )
    DB_POOL_SIZE: int = 20
    DB_MAX_OVERFLOW: int = 10
    DB_POOL_RECYCLE: int = 3600
    DB_ECHO: bool = False

    # Read-Write Split Configuration (Phase 2.8.5)
    # If not configured, all operations use primary database
    READ_REPLICA_URLS: list[str] | None = None
    RW_LOAD_BALANCE_STRATEGY: str = "random"  # "random" or "round_robin"
    RW_ENABLE: bool = False  # Enable read-write split

    # JWT Token
    # SECURITY: Must be set via environment variable in production!
    # Generate with: python -c "import secrets; print(secrets.token_urlsafe(64))"
    # WARNING: This default is for LOCAL DEVELOPMENT ONLY
    JWT_SECRET_KEY: str = "DEV_ONLY_INSECURE_KEY_DO_NOT_USE_IN_PRODUCTION"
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
            "DEV_ONLY_INSECURE_KEY_DO_NOT_USE_IN_PRODUCTION",
            "dev-secret-key-change-in-production",
            "secret",
            "changeme",
        ]
        return self.JWT_SECRET_KEY not in insecure_defaults and len(self.JWT_SECRET_KEY) >= 32

    @property
    def is_database_url_secure(self) -> bool:
        """Check if database URL doesn't contain insecure default passwords."""
        insecure_patterns = [
            "DEV_ONLY_PASSWORD",
            "grid_password_change_me",
            "password123",
            "changeme",
        ]
        db_url_lower = self.DATABASE_URL.lower()
        return not any(pattern.lower() in db_url_lower for pattern in insecure_patterns)

    @property
    def is_production(self) -> bool:
        """Check if running in production environment."""
        return self.ENVIRONMENT.lower() == "production"

    def validate_production_security(self) -> list[str]:
        """
        Validate all security settings for production.

        Returns:
            List of security validation error messages. Empty if all checks pass.
        """
        errors = []

        if not self.is_jwt_secret_secure:
            errors.append(
                "JWT_SECRET_KEY is insecure. Generate a secure key with: "
                'python -c "import secrets; print(secrets.token_urlsafe(64))"'
            )

        if not self.is_database_url_secure:
            errors.append(
                "DATABASE_URL contains an insecure default password. "
                "Set a strong password via environment variable."
            )

        return errors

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

    # Deprecated: Use RATE_LIMIT_LOGIN_MAX instead
    RATE_LIMIT_LOGIN: int = 5  # requests per minute (kept for backward compatibility)

    # Query Limits (Performance & Security)
    MAX_ROWS_PER_QUERY: int = 1000  # Hard limit to prevent resource exhaustion
    DEFAULT_PAGE_SIZE: int = 20  # Default pagination size
    MAX_PAGE_SIZE: int = 100  # Maximum allowed page size

    # CORS (supports both JSON array and comma-separated string)
    CORS_ORIGINS: list[str] = ["http://localhost:3000", "http://localhost:5173"]

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",
    )


settings = Settings()
