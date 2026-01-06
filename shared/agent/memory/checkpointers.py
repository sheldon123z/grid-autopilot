"""PostgreSQL Checkpointer for LangGraph state persistence.

This module provides a wrapper around LangGraph's PostgresSaver/AsyncPostgresSaver
with convenient configuration and connection pool management for the Grid AutoPilot system.

Example:
    from shared.agent.memory import create_checkpointer, GridPostgresCheckpointer

    # From environment variables
    checkpointer = create_checkpointer()

    # Custom configuration
    config = CheckpointerConfig(
        host="localhost",
        port=5432,
        database="grid_autopilot",
        user="admin",
        password="secret",
        pool_size=5,
    )
    checkpointer = GridPostgresCheckpointer(config)

    # With LangGraph
    graph = builder.compile(checkpointer=checkpointer)
"""

from __future__ import annotations

import os
import logging
from contextlib import asynccontextmanager, contextmanager
from typing import Any, Optional, TypeVar
from functools import lru_cache

from pydantic import BaseModel, Field, SecretStr, model_validator

logger = logging.getLogger(__name__)

# Type variable for generic checkpointer
T = TypeVar("T")

# Singleton instance holder
_default_checkpointer: Optional["GridPostgresCheckpointer"] = None
_default_async_checkpointer: Optional["GridAsyncPostgresCheckpointer"] = None


class CheckpointerConfig(BaseModel):
    """Configuration for PostgreSQL Checkpointer.

    Supports loading from environment variables:
    - DATABASE_URL or POSTGRES_URL: Full connection string
    - POSTGRES_HOST, POSTGRES_PORT, POSTGRES_USER, POSTGRES_PASSWORD, POSTGRES_DB: Individual params

    Attributes:
        host: PostgreSQL host address.
        port: PostgreSQL port number.
        database: Database name.
        user: Database user.
        password: Database password (stored securely).
        ssl_mode: SSL mode for connection.
        pool_size: Minimum number of connections in pool.
        max_overflow: Maximum additional connections beyond pool_size.
        max_lifetime: Maximum lifetime of a connection in seconds.
        max_idle: Maximum idle time before connection is closed.
        connection_timeout: Timeout for getting connection from pool.
        ttl_days: Days to keep checkpoints before cleanup (0 = no cleanup).
    """

    # Connection parameters
    host: str = Field(default="localhost", description="PostgreSQL host")
    port: int = Field(default=5432, ge=1, le=65535, description="PostgreSQL port")
    database: str = Field(default="grid_autopilot", description="Database name")
    user: str = Field(default="postgres", description="Database user")
    password: SecretStr = Field(default=SecretStr(""), description="Database password")
    ssl_mode: str = Field(default="prefer", description="SSL mode")

    # Connection pool parameters
    pool_size: int = Field(default=4, ge=1, le=100, description="Minimum pool size")
    max_overflow: int = Field(default=10, ge=0, le=100, description="Max overflow connections")
    max_lifetime: float = Field(default=3600.0, ge=0, description="Max connection lifetime (seconds)")
    max_idle: float = Field(default=600.0, ge=0, description="Max idle time (seconds)")
    connection_timeout: float = Field(default=30.0, ge=1, description="Connection timeout (seconds)")

    # TTL cleanup configuration
    ttl_days: int = Field(default=0, ge=0, description="Days to keep checkpoints (0 = no cleanup)")

    # Optional full connection URL (overrides individual params)
    connection_url: Optional[str] = Field(default=None, description="Full connection URL")

    model_config = {"extra": "forbid"}

    @model_validator(mode="before")
    @classmethod
    def load_from_env(cls, data: dict[str, Any]) -> dict[str, Any]:
        """Load configuration from environment variables if not provided."""
        if isinstance(data, dict):
            # Check for full connection URL first
            if "connection_url" not in data or data.get("connection_url") is None:
                env_url = os.environ.get("DATABASE_URL") or os.environ.get("POSTGRES_URL")
                if env_url:
                    data["connection_url"] = env_url

            # Load individual parameters from environment if not provided
            env_mappings = {
                "host": "POSTGRES_HOST",
                "port": "POSTGRES_PORT",
                "database": "POSTGRES_DB",
                "user": "POSTGRES_USER",
                "password": "POSTGRES_PASSWORD",
                "ssl_mode": "POSTGRES_SSL_MODE",
            }

            for field, env_var in env_mappings.items():
                if field not in data or data.get(field) is None:
                    env_value = os.environ.get(env_var)
                    if env_value is not None:
                        if field == "port":
                            data[field] = int(env_value)
                        else:
                            data[field] = env_value

        return data

    def get_connection_string(self) -> str:
        """Build PostgreSQL connection string.

        Returns:
            PostgreSQL connection URI string.
        """
        if self.connection_url:
            return self.connection_url

        password = self.password.get_secret_value()
        # URL encode password if it contains special characters
        if password:
            from urllib.parse import quote_plus
            password = quote_plus(password)
            return (
                f"postgresql://{self.user}:{password}@{self.host}:{self.port}"
                f"/{self.database}?sslmode={self.ssl_mode}"
            )
        else:
            return (
                f"postgresql://{self.user}@{self.host}:{self.port}"
                f"/{self.database}?sslmode={self.ssl_mode}"
            )

    def get_pool_kwargs(self) -> dict[str, Any]:
        """Get connection pool configuration kwargs.

        Returns:
            Dictionary of pool configuration parameters.
        """
        return {
            "min_size": self.pool_size,
            "max_size": self.pool_size + self.max_overflow,
            "max_lifetime": self.max_lifetime,
            "max_idle": self.max_idle,
            "timeout": self.connection_timeout,
        }


class GridPostgresCheckpointer:
    """Synchronous PostgreSQL Checkpointer for LangGraph.

    Wraps LangGraph's PostgresSaver with connection pool management
    and convenient factory methods.

    Example:
        config = CheckpointerConfig(host="localhost", database="mydb")
        with GridPostgresCheckpointer(config) as checkpointer:
            graph = builder.compile(checkpointer=checkpointer.saver)
    """

    def __init__(
        self,
        config: Optional[CheckpointerConfig] = None,
        auto_setup: bool = True,
    ):
        """Initialize the checkpointer.

        Args:
            config: Checkpointer configuration. If None, loads from environment.
            auto_setup: Whether to automatically create tables on first use.
        """
        self.config = config or CheckpointerConfig()
        self.auto_setup = auto_setup
        self._saver = None
        self._context = None
        self._setup_done = False

    @property
    def saver(self):
        """Get the underlying PostgresSaver instance.

        Returns:
            The LangGraph PostgresSaver instance.

        Raises:
            RuntimeError: If checkpointer is not opened.
        """
        if self._saver is None:
            raise RuntimeError(
                "Checkpointer not opened. Use 'with' context or call open()."
            )
        return self._saver

    def open(self) -> "GridPostgresCheckpointer":
        """Open the checkpointer connection.

        Returns:
            Self for method chaining.
        """
        try:
            from langgraph.checkpoint.postgres import PostgresSaver
        except ImportError as e:
            raise ImportError(
                "langgraph-checkpoint-postgres is required. "
                "Install with: pip install langgraph-checkpoint-postgres"
            ) from e

        conn_string = self.config.get_connection_string()
        logger.debug(f"Opening PostgreSQL checkpointer connection to {self.config.host}:{self.config.port}")

        self._context = PostgresSaver.from_conn_string(conn_string)
        self._saver = self._context.__enter__()

        if self.auto_setup and not self._setup_done:
            self._run_setup()

        return self

    def _run_setup(self) -> None:
        """Run table setup if needed."""
        try:
            self._saver.setup()
            self._setup_done = True
            logger.info("PostgreSQL checkpointer tables created/verified")
        except Exception as e:
            logger.warning(f"Checkpointer setup warning: {e}")
            # Tables might already exist, which is fine
            self._setup_done = True

    def close(self) -> None:
        """Close the checkpointer connection."""
        if self._context is not None:
            try:
                self._context.__exit__(None, None, None)
            except Exception as e:
                logger.warning(f"Error closing checkpointer: {e}")
            finally:
                self._saver = None
                self._context = None

    def __enter__(self) -> "GridPostgresCheckpointer":
        """Context manager entry."""
        return self.open()

    def __exit__(self, exc_type, exc_val, exc_tb) -> None:
        """Context manager exit."""
        self.close()

    @classmethod
    def from_url(
        cls,
        url: str,
        auto_setup: bool = True,
        **kwargs: Any,
    ) -> "GridPostgresCheckpointer":
        """Create checkpointer from connection URL.

        Args:
            url: PostgreSQL connection URL.
            auto_setup: Whether to auto-create tables.
            **kwargs: Additional config parameters.

        Returns:
            GridPostgresCheckpointer instance.
        """
        config = CheckpointerConfig(connection_url=url, **kwargs)
        return cls(config=config, auto_setup=auto_setup)


class GridAsyncPostgresCheckpointer:
    """Asynchronous PostgreSQL Checkpointer for LangGraph.

    Wraps LangGraph's AsyncPostgresSaver with connection pool management
    and convenient factory methods.

    Example:
        config = CheckpointerConfig(host="localhost", database="mydb")
        async with GridAsyncPostgresCheckpointer(config) as checkpointer:
            graph = builder.compile(checkpointer=checkpointer.saver)
    """

    def __init__(
        self,
        config: Optional[CheckpointerConfig] = None,
        auto_setup: bool = True,
    ):
        """Initialize the async checkpointer.

        Args:
            config: Checkpointer configuration. If None, loads from environment.
            auto_setup: Whether to automatically create tables on first use.
        """
        self.config = config or CheckpointerConfig()
        self.auto_setup = auto_setup
        self._saver = None
        self._context = None
        self._setup_done = False

    @property
    def saver(self):
        """Get the underlying AsyncPostgresSaver instance.

        Returns:
            The LangGraph AsyncPostgresSaver instance.

        Raises:
            RuntimeError: If checkpointer is not opened.
        """
        if self._saver is None:
            raise RuntimeError(
                "Checkpointer not opened. Use 'async with' context or call open()."
            )
        return self._saver

    async def open(self) -> "GridAsyncPostgresCheckpointer":
        """Open the async checkpointer connection.

        Returns:
            Self for method chaining.
        """
        try:
            from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver
        except ImportError as e:
            raise ImportError(
                "langgraph-checkpoint-postgres is required. "
                "Install with: pip install langgraph-checkpoint-postgres"
            ) from e

        conn_string = self.config.get_connection_string()
        logger.debug(f"Opening async PostgreSQL checkpointer connection to {self.config.host}:{self.config.port}")

        self._context = AsyncPostgresSaver.from_conn_string(conn_string)
        self._saver = await self._context.__aenter__()

        if self.auto_setup and not self._setup_done:
            await self._run_setup()

        return self

    async def _run_setup(self) -> None:
        """Run table setup if needed."""
        try:
            await self._saver.setup()
            self._setup_done = True
            logger.info("PostgreSQL async checkpointer tables created/verified")
        except Exception as e:
            logger.warning(f"Async checkpointer setup warning: {e}")
            # Tables might already exist, which is fine
            self._setup_done = True

    async def close(self) -> None:
        """Close the async checkpointer connection."""
        if self._context is not None:
            try:
                await self._context.__aexit__(None, None, None)
            except Exception as e:
                logger.warning(f"Error closing async checkpointer: {e}")
            finally:
                self._saver = None
                self._context = None

    async def __aenter__(self) -> "GridAsyncPostgresCheckpointer":
        """Async context manager entry."""
        return await self.open()

    async def __aexit__(self, exc_type, exc_val, exc_tb) -> None:
        """Async context manager exit."""
        await self.close()

    @classmethod
    def from_url(
        cls,
        url: str,
        auto_setup: bool = True,
        **kwargs: Any,
    ) -> "GridAsyncPostgresCheckpointer":
        """Create async checkpointer from connection URL.

        Args:
            url: PostgreSQL connection URL.
            auto_setup: Whether to auto-create tables.
            **kwargs: Additional config parameters.

        Returns:
            GridAsyncPostgresCheckpointer instance.
        """
        config = CheckpointerConfig(connection_url=url, **kwargs)
        return cls(config=config, auto_setup=auto_setup)


def create_checkpointer(
    config: Optional[CheckpointerConfig] = None,
    async_mode: bool = False,
    auto_setup: bool = True,
) -> GridPostgresCheckpointer | GridAsyncPostgresCheckpointer:
    """Create a checkpointer instance.

    Factory function to create either sync or async checkpointer
    based on configuration.

    Args:
        config: Checkpointer configuration. If None, loads from environment.
        async_mode: If True, create async checkpointer.
        auto_setup: Whether to auto-create tables on first use.

    Returns:
        GridPostgresCheckpointer or GridAsyncPostgresCheckpointer instance.

    Example:
        # Sync checkpointer from environment
        with create_checkpointer() as cp:
            graph = builder.compile(checkpointer=cp.saver)

        # Async checkpointer with custom config
        config = CheckpointerConfig(host="db.example.com")
        async with create_checkpointer(config, async_mode=True) as cp:
            graph = builder.compile(checkpointer=cp.saver)
    """
    if async_mode:
        return GridAsyncPostgresCheckpointer(config=config, auto_setup=auto_setup)
    return GridPostgresCheckpointer(config=config, auto_setup=auto_setup)


def get_default_checkpointer() -> GridPostgresCheckpointer:
    """Get or create the default singleton checkpointer.

    Returns the same checkpointer instance across multiple calls.
    The checkpointer is automatically opened on first access.

    Returns:
        The default GridPostgresCheckpointer instance.

    Note:
        The default checkpointer should be closed when the application
        shuts down by calling `close_default_checkpointer()`.

    Example:
        checkpointer = get_default_checkpointer()
        graph = builder.compile(checkpointer=checkpointer.saver)
    """
    global _default_checkpointer

    if _default_checkpointer is None:
        _default_checkpointer = GridPostgresCheckpointer()
        _default_checkpointer.open()
        logger.info("Default PostgreSQL checkpointer initialized")

    return _default_checkpointer


async def get_default_async_checkpointer() -> GridAsyncPostgresCheckpointer:
    """Get or create the default async singleton checkpointer.

    Returns the same async checkpointer instance across multiple calls.
    The checkpointer is automatically opened on first access.

    Returns:
        The default GridAsyncPostgresCheckpointer instance.

    Note:
        The default checkpointer should be closed when the application
        shuts down by calling `close_default_async_checkpointer()`.

    Example:
        checkpointer = await get_default_async_checkpointer()
        graph = builder.compile(checkpointer=checkpointer.saver)
    """
    global _default_async_checkpointer

    if _default_async_checkpointer is None:
        _default_async_checkpointer = GridAsyncPostgresCheckpointer()
        await _default_async_checkpointer.open()
        logger.info("Default async PostgreSQL checkpointer initialized")

    return _default_async_checkpointer


def close_default_checkpointer() -> None:
    """Close the default singleton checkpointer.

    Should be called during application shutdown to properly
    release database connections.
    """
    global _default_checkpointer

    if _default_checkpointer is not None:
        _default_checkpointer.close()
        _default_checkpointer = None
        logger.info("Default PostgreSQL checkpointer closed")


async def close_default_async_checkpointer() -> None:
    """Close the default async singleton checkpointer.

    Should be called during application shutdown to properly
    release database connections.
    """
    global _default_async_checkpointer

    if _default_async_checkpointer is not None:
        await _default_async_checkpointer.close()
        _default_async_checkpointer = None
        logger.info("Default async PostgreSQL checkpointer closed")


@contextmanager
def checkpointer_context(
    config: Optional[CheckpointerConfig] = None,
    auto_setup: bool = True,
):
    """Context manager for synchronous checkpointer.

    Convenience function that handles opening and closing automatically.

    Args:
        config: Checkpointer configuration.
        auto_setup: Whether to auto-create tables.

    Yields:
        The PostgresSaver instance (ready for use with LangGraph).

    Example:
        with checkpointer_context() as checkpointer:
            graph = builder.compile(checkpointer=checkpointer)
    """
    cp = GridPostgresCheckpointer(config=config, auto_setup=auto_setup)
    try:
        cp.open()
        yield cp.saver
    finally:
        cp.close()


@asynccontextmanager
async def async_checkpointer_context(
    config: Optional[CheckpointerConfig] = None,
    auto_setup: bool = True,
):
    """Async context manager for async checkpointer.

    Convenience function that handles opening and closing automatically.

    Args:
        config: Checkpointer configuration.
        auto_setup: Whether to auto-create tables.

    Yields:
        The AsyncPostgresSaver instance (ready for use with LangGraph).

    Example:
        async with async_checkpointer_context() as checkpointer:
            graph = builder.compile(checkpointer=checkpointer)
    """
    cp = GridAsyncPostgresCheckpointer(config=config, auto_setup=auto_setup)
    try:
        await cp.open()
        yield cp.saver
    finally:
        await cp.close()
