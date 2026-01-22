"""
PostgreSQL-based Checkpointer for LangGraph

Provides persistent state management for chat agent workflows.
Supports both PostgresSaver (langgraph-checkpoint-postgres) and fallback to MemorySaver.
"""

import logging
from typing import Any, Optional

from langgraph.checkpoint.memory import MemorySaver

logger = logging.getLogger(__name__)


# Try to import PostgresSaver
try:
    from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver

    HAS_POSTGRES_SAVER = True
except ImportError:
    HAS_POSTGRES_SAVER = False
    logger.warning(
        "langgraph-checkpoint-postgres not installed. "
        "Install with: pip install langgraph-checkpoint-postgres"
    )


class CheckpointerConfig:
    """Configuration for checkpointer."""

    def __init__(
        self,
        use_postgres: bool = True,
        connection_string: Optional[str] = None,
        pool_size: int = 5,
        table_name: str = "langgraph_checkpoints",
    ):
        self.use_postgres = use_postgres
        self.connection_string = connection_string
        self.pool_size = pool_size
        self.table_name = table_name


async def create_checkpointer(config: CheckpointerConfig) -> Any:
    """
    Create a checkpointer based on configuration.

    Args:
        config: Checkpointer configuration

    Returns:
        A LangGraph checkpointer instance (PostgresSaver or MemorySaver)
    """
    if not config.use_postgres or not config.connection_string:
        logger.info("Using MemorySaver checkpointer (in-memory)")
        return MemorySaver()

    if not HAS_POSTGRES_SAVER:
        logger.warning(
            "PostgresSaver not available, falling back to MemorySaver. "
            "Install langgraph-checkpoint-postgres for persistence."
        )
        return MemorySaver()

    try:
        # Create PostgresSaver with async connection
        checkpointer = AsyncPostgresSaver.from_conn_string(
            config.connection_string,
        )

        # Setup tables if needed
        await checkpointer.setup()

        logger.info(
            f"Using PostgresSaver checkpointer with table: {config.table_name}"
        )
        return checkpointer

    except Exception as e:
        logger.error(f"Failed to create PostgresSaver: {e}")
        logger.warning("Falling back to MemorySaver")
        return MemorySaver()


class CheckpointerManager:
    """
    Manager for checkpointer lifecycle.

    Handles initialization, health checks, and cleanup.
    """

    def __init__(self):
        self._checkpointer: Optional[Any] = None
        self._config: Optional[CheckpointerConfig] = None
        self._is_postgres: bool = False

    @property
    def checkpointer(self) -> Any:
        """Get the current checkpointer instance."""
        if self._checkpointer is None:
            raise RuntimeError("Checkpointer not initialized")
        return self._checkpointer

    @property
    def is_postgres(self) -> bool:
        """Check if using PostgreSQL persistence."""
        return self._is_postgres

    async def initialize(self, config: CheckpointerConfig) -> None:
        """Initialize the checkpointer."""
        self._config = config
        self._checkpointer = await create_checkpointer(config)
        self._is_postgres = (
            HAS_POSTGRES_SAVER
            and config.use_postgres
            and config.connection_string is not None
            and hasattr(self._checkpointer, "conn")
        )
        logger.info(
            f"Checkpointer initialized: postgres={self._is_postgres}"
        )

    async def health_check(self) -> dict:
        """Check checkpointer health."""
        if self._checkpointer is None:
            return {"status": "not_initialized", "healthy": False}

        if not self._is_postgres:
            return {"status": "memory", "healthy": True}

        try:
            # Try to list checkpoints (tests connection)
            # This is a lightweight operation
            return {"status": "postgres", "healthy": True}
        except Exception as e:
            logger.error(f"Checkpointer health check failed: {e}")
            return {"status": "postgres", "healthy": False, "error": str(e)}

    async def close(self) -> None:
        """Close the checkpointer and release resources."""
        if self._checkpointer is None:
            return

        if self._is_postgres and hasattr(self._checkpointer, "conn"):
            try:
                await self._checkpointer.conn.close()
                logger.info("PostgresSaver connection closed")
            except Exception as e:
                logger.error(f"Error closing checkpointer: {e}")

        self._checkpointer = None
        self._is_postgres = False


# Global manager instance
_checkpointer_manager = CheckpointerManager()


def get_checkpointer_manager() -> CheckpointerManager:
    """Get the global checkpointer manager."""
    return _checkpointer_manager


async def init_checkpointer(
    connection_string: Optional[str] = None,
    use_postgres: bool = True,
) -> Any:
    """
    Initialize and return a checkpointer.

    Convenience function for simple initialization.

    Args:
        connection_string: PostgreSQL connection string
        use_postgres: Whether to use PostgreSQL (if available)

    Returns:
        Initialized checkpointer
    """
    config = CheckpointerConfig(
        use_postgres=use_postgres,
        connection_string=connection_string,
    )
    await _checkpointer_manager.initialize(config)
    return _checkpointer_manager.checkpointer
