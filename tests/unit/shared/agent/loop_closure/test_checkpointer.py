# -*- coding: utf-8 -*-
"""
Unit tests for StateCheckpointer.

Tests cover:
- Checkpoint creation
- Resume from checkpoint
- Listing checkpoints
- Cleanup old checkpoints
- Thread configuration
"""

import pytest
import sys
from pathlib import Path

# Add shared module path
sys.path.insert(0, str((Path(__file__).parents[6] / "shared").resolve()))

from agent.loop_closure.checkpointer import (
    CheckpointMetadata,
    StateCheckpointer,
)


class TestCheckpointMetadata:
    """Tests for CheckpointMetadata dataclass."""

    def test_default_values(self):
        """Should have sensible defaults."""
        meta = CheckpointMetadata(
            checkpoint_id="ckpt-1",
            session_id="sess-1",
            thread_id="thread-1",
        )

        assert meta.version == 1
        assert meta.step_count == 0
        assert meta.is_terminal is False
        assert meta.custom_data == {}

    def test_to_dict(self):
        """to_dict should serialize all fields."""
        meta = CheckpointMetadata(
            checkpoint_id="ckpt-1",
            session_id="sess-1",
            thread_id="thread-1",
            agent_state="deep_research",
            step_count=5,
            is_terminal=True,
        )

        data = meta.to_dict()

        assert data["checkpoint_id"] == "ckpt-1"
        assert data["session_id"] == "sess-1"
        assert data["agent_state"] == "deep_research"
        assert data["step_count"] == 5
        assert data["is_terminal"] is True


class TestStateCheckpointer:
    """Tests for StateCheckpointer class."""

    @pytest.fixture
    def checkpointer(self):
        """Create checkpointer without database."""
        return StateCheckpointer(db_pool=None, repository=None)

    @pytest.mark.asyncio
    async def test_create_checkpoint(self, checkpointer):
        """Should create checkpoint metadata."""
        state = {"messages": [{"role": "user", "content": "test"}]}

        meta = await checkpointer.create_checkpoint(
            session_id="sess-1",
            thread_id="thread-1",
            state=state,
            agent_state="supervisor",
            step_count=3,
        )

        assert meta.session_id == "sess-1"
        assert meta.thread_id == "thread-1"
        assert meta.agent_state == "supervisor"
        assert meta.step_count == 3
        assert meta.checkpoint_id  # Should be auto-generated

    @pytest.mark.asyncio
    async def test_list_checkpoints(self, checkpointer):
        """Should list checkpoints for a session."""
        # Create multiple checkpoints
        await checkpointer.create_checkpoint(
            session_id="sess-1",
            thread_id="thread-1",
            state={"step": 1},
            step_count=1,
        )
        await checkpointer.create_checkpoint(
            session_id="sess-1",
            thread_id="thread-1",
            state={"step": 2},
            step_count=2,
        )
        await checkpointer.create_checkpoint(
            session_id="sess-2",
            thread_id="thread-2",
            state={"step": 1},
        )

        checkpoints = await checkpointer.list_checkpoints("sess-1")

        assert len(checkpoints) == 2
        assert all(c.session_id == "sess-1" for c in checkpoints)

    @pytest.mark.asyncio
    async def test_list_checkpoints_excludes_terminal(self, checkpointer):
        """Should exclude terminal checkpoints when requested."""
        await checkpointer.create_checkpoint(
            session_id="sess-1",
            thread_id="thread-1",
            state={},
            is_terminal=False,
        )
        await checkpointer.create_checkpoint(
            session_id="sess-1",
            thread_id="thread-1",
            state={},
            is_terminal=True,
        )

        # Include terminal
        all_checkpoints = await checkpointer.list_checkpoints(
            "sess-1", include_terminal=True
        )
        assert len(all_checkpoints) == 2

        # Exclude terminal
        active_checkpoints = await checkpointer.list_checkpoints(
            "sess-1", include_terminal=False
        )
        assert len(active_checkpoints) == 1

    @pytest.mark.asyncio
    async def test_get_latest_checkpoint(self, checkpointer):
        """Should return most recent checkpoint."""
        await checkpointer.create_checkpoint(
            session_id="sess-1",
            thread_id="thread-1",
            state={"step": 1},
            step_count=1,
        )
        import asyncio

        await asyncio.sleep(0.01)  # Ensure different timestamps
        await checkpointer.create_checkpoint(
            session_id="sess-1",
            thread_id="thread-1",
            state={"step": 2},
            step_count=2,
        )

        latest = await checkpointer.get_latest_checkpoint("sess-1")

        assert latest is not None
        assert latest.step_count == 2

    @pytest.mark.asyncio
    async def test_get_latest_checkpoint_none(self, checkpointer):
        """Should return None when no checkpoints exist."""
        latest = await checkpointer.get_latest_checkpoint("nonexistent")
        assert latest is None

    @pytest.mark.asyncio
    async def test_cleanup_old_checkpoints(self, checkpointer):
        """Should cleanup old checkpoints keeping recent ones."""
        # Create 5 checkpoints
        for i in range(5):
            await checkpointer.create_checkpoint(
                session_id="sess-1",
                thread_id="thread-1",
                state={"step": i},
                step_count=i,
            )
            import asyncio

            await asyncio.sleep(0.01)

        # Keep only 2
        deleted = await checkpointer.cleanup_old_checkpoints(
            session_id="sess-1", keep=2
        )

        assert deleted == 3

        remaining = await checkpointer.list_checkpoints("sess-1")
        assert len(remaining) == 2

    @pytest.mark.asyncio
    async def test_delete_checkpoint(self, checkpointer):
        """Should delete specific checkpoint."""
        meta = await checkpointer.create_checkpoint(
            session_id="sess-1",
            thread_id="thread-1",
            state={},
        )

        deleted = await checkpointer.delete_checkpoint(meta.checkpoint_id)
        assert deleted is True

        remaining = await checkpointer.list_checkpoints("sess-1")
        assert len(remaining) == 0

    @pytest.mark.asyncio
    async def test_delete_nonexistent_checkpoint(self, checkpointer):
        """Should return False for nonexistent checkpoint."""
        deleted = await checkpointer.delete_checkpoint("nonexistent")
        assert deleted is False

    @pytest.mark.asyncio
    async def test_get_thread_config_new(self, checkpointer):
        """Should create new thread config for new session."""
        config = await checkpointer.get_thread_config(
            "new-session", create_if_missing=True
        )

        assert "configurable" in config
        assert "thread_id" in config["configurable"]

    @pytest.mark.asyncio
    async def test_get_thread_config_existing(self, checkpointer):
        """Should return existing thread ID from checkpoint."""
        await checkpointer.create_checkpoint(
            session_id="sess-1",
            thread_id="existing-thread-123",
            state={},
        )

        config = await checkpointer.get_thread_config("sess-1")

        assert config["configurable"]["thread_id"] == "existing-thread-123"

    @pytest.mark.asyncio
    async def test_get_thread_config_missing_raises(self, checkpointer):
        """Should raise when no checkpoint and create_if_missing=False."""
        with pytest.raises(ValueError, match="No checkpoint found"):
            await checkpointer.get_thread_config(
                "nonexistent", create_if_missing=False
            )

    @pytest.mark.asyncio
    async def test_resume_from_checkpoint_by_session(self, checkpointer):
        """resume_from_checkpoint should work with session_id only."""
        # In-memory checkpointer doesn't persist state data
        # but should not raise errors
        await checkpointer.create_checkpoint(
            session_id="sess-1",
            thread_id="thread-1",
            state={"data": "test"},
        )

        # This returns None because in-memory doesn't store state
        result = await checkpointer.resume_from_checkpoint(session_id="sess-1")
        # Expected: None for in-memory (no state persistence)
        assert result is None

    @pytest.mark.asyncio
    async def test_resume_requires_id_or_session(self, checkpointer):
        """Should raise when neither checkpoint_id nor session_id provided."""
        with pytest.raises(ValueError, match="Either checkpoint_id or session_id"):
            await checkpointer.resume_from_checkpoint()
