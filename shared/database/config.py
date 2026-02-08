"""
Unified database configuration for Grid AutoPilot services.

This module provides a standardized way to configure database connections
across all microservices, supporting:
- DATABASE_URL environment variable (12-factor app standard)
- Automatic URL scheme conversion (postgres:// → postgresql+asyncpg://)
- Read-write split configuration (optional)
- Connection pool settings

Usage:
    from shared.database import DatabaseSettings, get_database_url

    settings = DatabaseSettings()
    url = get_database_url()  # Returns asyncpg-compatible URL
"""

import os
from typing import Optional

from pydantic_settings import BaseSettings, SettingsConfigDict


def convert_database_url(url: str, async_driver: bool = True) -> str:
    """
    Convert database URL to use the appropriate driver.

    Args:
        url: Original database URL
        async_driver: If True, use asyncpg driver for async support

    Returns:
        Converted URL with correct driver prefix

    Examples:
        postgres://user:pass@host/db → postgresql+asyncpg://user:pass@host/db
        postgresql://user:pass@host/db → postgresql+asyncpg://user:pass@host/db
    """
    if not url:
        return url

    if async_driver:
        # Convert to asyncpg driver for async support
        if url.startswith("postgres://"):
            return url.replace("postgres://", "postgresql+asyncpg://", 1)
        if url.startswith("postgresql://"):
            return url.replace("postgresql://", "postgresql+asyncpg://", 1)
    else:
        # Convert to sync driver
        if url.startswith("postgres://"):
            return url.replace("postgres://", "postgresql://", 1)
        if url.startswith("postgresql+asyncpg://"):
            return url.replace("postgresql+asyncpg://", "postgresql://", 1)

    return url


class DatabaseSettings(BaseSettings):
    """
    Database configuration settings.

    All services should use these settings for database configuration.
    Settings are loaded from environment variables with sensible defaults
    for local development.
    """

    # Primary database URL
    # Default: Local PostgreSQL with Docker credentials
    DATABASE_URL: str = (
        "postgresql+asyncpg://grid_user:grid_password_change_me@localhost:5432/grid_autopilot"
    )

    # Connection pool settings
    DB_POOL_SIZE: int = 20
    DB_MAX_OVERFLOW: int = 10
    DB_POOL_RECYCLE: int = 3600  # seconds
    DB_POOL_TIMEOUT: int = 30  # seconds
    DB_ECHO: bool = False  # Log SQL statements

    # Read-write split configuration (optional)
    RW_ENABLE: bool = False
    READ_REPLICA_URLS: list[str] | None = None
    RW_LOAD_BALANCE_STRATEGY: str = "random"  # "random" or "round_robin"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",
    )

    def __init__(self, **kwargs):
        # Pre-process DATABASE_URL from environment before pydantic loads it
        _preprocess_database_url()
        super().__init__(**kwargs)

    @property
    def async_database_url(self) -> str:
        """Get the database URL with asyncpg driver."""
        return convert_database_url(self.DATABASE_URL, async_driver=True)

    @property
    def sync_database_url(self) -> str:
        """Get the database URL with sync driver (for Alembic)."""
        return convert_database_url(self.DATABASE_URL, async_driver=False)


def _preprocess_database_url():
    """
    Pre-process DATABASE_URL environment variable.

    Railway/Heroku provide postgresql:// or postgres:// which use psycopg2 (sync).
    We need postgresql+asyncpg:// for async support.
    """
    db_url = os.environ.get("DATABASE_URL")
    if db_url:
        converted = convert_database_url(db_url, async_driver=True)
        if converted != db_url:
            os.environ["DATABASE_URL"] = converted


def get_database_url(async_driver: bool = True) -> str:
    """
    Get the database URL from environment.

    Args:
        async_driver: If True, return URL with asyncpg driver

    Returns:
        Database URL string
    """
    settings = DatabaseSettings()
    return settings.async_database_url if async_driver else settings.sync_database_url


# Pre-process on module load
_preprocess_database_url()
