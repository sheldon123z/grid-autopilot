# -*- coding: utf-8 -*-
"""
State Checkpointing for Agent Execution.

Provides state persistence and recovery using LangGraph's PostgresSaver
with additional convenience wrappers for checkpoint management.
"""

from __future__ import annotations

import json
import logging
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Any, Optional

logger = logging.getLogger(__name__)


@dataclass
class CheckpointMetadata:
    """
    Metadata for a checkpoint.

    Attributes:
        checkpoint_id: Unique identifier
        session_id: Session this checkpoint belongs to
        thread_id: LangGraph thread ID
        version: Checkpoint version number
        created_at: When the checkpoint was created
        agent_state: Current agent in the workflow
        step_count: Number of steps taken
        is_terminal: Whether this is a terminal state
        custom_data: Additional custom metadata
    """

    checkpoint_id: str
    session_id: str
    thread_id: str
    version: int = 1
    created_at: datetime = field(default_factory=datetime.utcnow)
    agent_state: str = ""
    step_count: int = 0
    is_terminal: bool = False
    custom_data: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary for storage."""
        return {
            "checkpoint_id": self.checkpoint_id,
            "session_id": self.session_id,
            "thread_id": self.thread_id,
            "version": self.version,
            "created_at": self.created_at.isoformat(),
            "agent_state": self.agent_state,
            "step_count": self.step_count,
            "is_terminal": self.is_terminal,
            "custom_data": self.custom_data,
        }


class StateCheckpointer:
    """
    Wrapper around LangGraph PostgresSaver for checkpoint management.

    Provides:
    - Convenient checkpoint creation
    - Resume from checkpoint
    - List checkpoints for a session
    - Cleanup old checkpoints

    Example:
        # Initialize with database connection
        checkpointer = StateCheckpointer(db_pool=async_pool)

        # Create a checkpoint
        metadata = await checkpointer.create_checkpoint(
            session_id="sess-123",
            thread_id="thread-456",
            state={"messages": [...], "current_agent": "deep_research"},
        )

        # Later, resume from checkpoint
        state = await checkpointer.resume_from_checkpoint(
            checkpoint_id=metadata.checkpoint_id,
        )

        # List all checkpoints for a session
        checkpoints = await checkpointer.list_checkpoints(session_id="sess-123")

        # Cleanup old checkpoints (keep last 5)
        await checkpointer.cleanup_old_checkpoints(session_id="sess-123", keep=5)
    """

    def __init__(
        self,
        db_pool: Optional[Any] = None,
        repository: Optional[Any] = None,
        saver: Optional[Any] = None,
    ):
        """
        Initialize the checkpointer.

        Args:
            db_pool: AsyncPG connection pool for direct LangGraph integration
            repository: Optional repository for metadata storage
            saver: Optional pre-configured LangGraph PostgresSaver
        """
        self.db_pool = db_pool
        self.repository = repository
        self._saver = saver
        self._metadata_cache: dict[str, CheckpointMetadata] = {}

    async def get_saver(self) -> Any:
        """
        Get or create the LangGraph PostgresSaver.

        Returns:
            Configured PostgresSaver instance
        """
        if self._saver is not None:
            return self._saver

        if self.db_pool is None:
            raise ValueError("Database pool required for checkpointing")

        try:
            from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver

            self._saver = AsyncPostgresSaver(self.db_pool)
            await self._saver.setup()
            return self._saver
        except ImportError:
            logger.warning(
                "langgraph-checkpoint-postgres not installed. "
                "Install with: pip install langgraph-checkpoint-postgres"
            )
            raise

    async def create_checkpoint(
        self,
        session_id: str,
        thread_id: str,
        state: dict[str, Any],
        agent_state: str = "",
        step_count: int = 0,
        is_terminal: bool = False,
        custom_data: Optional[dict[str, Any]] = None,
    ) -> CheckpointMetadata:
        """
        Create a new checkpoint.

        Args:
            session_id: Session identifier
            thread_id: LangGraph thread ID
            state: The state to checkpoint
            agent_state: Current agent in workflow
            step_count: Number of steps taken
            is_terminal: Whether this is a terminal state
            custom_data: Additional custom metadata

        Returns:
            CheckpointMetadata with the checkpoint details
        """
        import uuid

        checkpoint_id = str(uuid.uuid4())

        # Create metadata
        metadata = CheckpointMetadata(
            checkpoint_id=checkpoint_id,
            session_id=session_id,
            thread_id=thread_id,
            agent_state=agent_state,
            step_count=step_count,
            is_terminal=is_terminal,
            custom_data=custom_data or {},
        )

        # Store via repository if available
        if self.repository:
            await self.repository.save_checkpoint(
                checkpoint_id=checkpoint_id,
                session_id=session_id,
                thread_id=thread_id,
                state_data=json.dumps(state),
                metadata=metadata.to_dict(),
            )
        else:
            # Cache in memory
            self._metadata_cache[checkpoint_id] = metadata

        logger.info(
            f"Created checkpoint {checkpoint_id} for session {session_id}, "
            f"step {step_count}, agent: {agent_state}"
        )

        return metadata

    async def resume_from_checkpoint(
        self,
        checkpoint_id: Optional[str] = None,
        session_id: Optional[str] = None,
    ) -> Optional[dict[str, Any]]:
        """
        Resume from a checkpoint.

        Args:
            checkpoint_id: Specific checkpoint to resume from
            session_id: Session ID to get latest checkpoint from

        Returns:
            The checkpointed state, or None if not found
        """
        if checkpoint_id is None and session_id is None:
            raise ValueError("Either checkpoint_id or session_id required")

        # If only session_id provided, get latest checkpoint
        if checkpoint_id is None:
            checkpoints = await self.list_checkpoints(session_id, limit=1)
            if not checkpoints:
                return None
            checkpoint_id = checkpoints[0].checkpoint_id

        if self.repository:
            record = await self.repository.get_checkpoint(checkpoint_id)
            if record:
                return json.loads(record["state_data"])
        elif checkpoint_id in self._metadata_cache:
            # For in-memory, we'd need to store state separately
            logger.warning("In-memory checkpointing doesn't persist state data")

        return None

    async def list_checkpoints(
        self,
        session_id: str,
        limit: int = 10,
        include_terminal: bool = True,
    ) -> list[CheckpointMetadata]:
        """
        List checkpoints for a session.

        Args:
            session_id: Session to query
            limit: Maximum checkpoints to return
            include_terminal: Include terminal state checkpoints

        Returns:
            List of CheckpointMetadata sorted by creation time (newest first)
        """
        if self.repository:
            records = await self.repository.list_checkpoints(
                session_id=session_id,
                limit=limit,
            )
            checkpoints = []
            for record in records:
                meta = record.get("metadata", {})
                if not include_terminal and meta.get("is_terminal", False):
                    continue
                checkpoints.append(
                    CheckpointMetadata(
                        checkpoint_id=record["checkpoint_id"],
                        session_id=record["session_id"],
                        thread_id=record["thread_id"],
                        version=meta.get("version", 1),
                        agent_state=meta.get("agent_state", ""),
                        step_count=meta.get("step_count", 0),
                        is_terminal=meta.get("is_terminal", False),
                        custom_data=meta.get("custom_data", {}),
                    )
                )
            return checkpoints[:limit]
        else:
            # In-memory query
            checkpoints = [
                m
                for m in self._metadata_cache.values()
                if m.session_id == session_id
                and (include_terminal or not m.is_terminal)
            ]
            checkpoints.sort(key=lambda x: x.created_at, reverse=True)
            return checkpoints[:limit]

    async def get_latest_checkpoint(
        self,
        session_id: str,
    ) -> Optional[CheckpointMetadata]:
        """
        Get the latest checkpoint for a session.

        Args:
            session_id: Session to query

        Returns:
            Latest CheckpointMetadata or None
        """
        checkpoints = await self.list_checkpoints(session_id, limit=1)
        return checkpoints[0] if checkpoints else None

    async def cleanup_old_checkpoints(
        self,
        session_id: Optional[str] = None,
        keep: int = 5,
        older_than: Optional[timedelta] = None,
    ) -> int:
        """
        Cleanup old checkpoints.

        Args:
            session_id: If provided, only cleanup this session's checkpoints
            keep: Number of recent checkpoints to keep per session
            older_than: Delete checkpoints older than this duration

        Returns:
            Number of checkpoints deleted
        """
        deleted_count = 0

        if self.repository:
            if older_than:
                cutoff = datetime.utcnow() - older_than
                deleted_count = await self.repository.delete_checkpoints_before(
                    session_id=session_id,
                    before=cutoff,
                )
            else:
                deleted_count = await self.repository.cleanup_checkpoints(
                    session_id=session_id,
                    keep=keep,
                )
        else:
            # In-memory cleanup
            if session_id:
                checkpoints = [
                    (k, v)
                    for k, v in self._metadata_cache.items()
                    if v.session_id == session_id
                ]
            else:
                checkpoints = list(self._metadata_cache.items())

            checkpoints.sort(key=lambda x: x[1].created_at, reverse=True)

            to_delete = checkpoints[keep:]
            for checkpoint_id, _ in to_delete:
                del self._metadata_cache[checkpoint_id]
                deleted_count += 1

        logger.info(f"Cleaned up {deleted_count} old checkpoints")
        return deleted_count

    async def delete_checkpoint(self, checkpoint_id: str) -> bool:
        """
        Delete a specific checkpoint.

        Args:
            checkpoint_id: Checkpoint to delete

        Returns:
            True if deleted, False if not found
        """
        if self.repository:
            return await self.repository.delete_checkpoint(checkpoint_id)
        elif checkpoint_id in self._metadata_cache:
            del self._metadata_cache[checkpoint_id]
            return True
        return False

    async def get_thread_config(
        self,
        session_id: str,
        create_if_missing: bool = True,
    ) -> dict[str, Any]:
        """
        Get LangGraph thread configuration for a session.

        This returns the config dict that should be passed to graph.invoke()
        or graph.stream() for checkpoint integration.

        Args:
            session_id: Session identifier
            create_if_missing: Create thread ID if not found

        Returns:
            LangGraph configurable dict with thread_id
        """
        # Get or create thread_id for this session
        latest = await self.get_latest_checkpoint(session_id)

        if latest:
            thread_id = latest.thread_id
        elif create_if_missing:
            import uuid

            thread_id = str(uuid.uuid4())
        else:
            raise ValueError(f"No checkpoint found for session {session_id}")

        return {
            "configurable": {
                "thread_id": thread_id,
            }
        }
