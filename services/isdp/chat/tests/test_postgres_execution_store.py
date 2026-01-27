"""Unit tests for PostgresExecutionStore.

Tests cover:
- CRUD operations (create, read, update, list)
- Pagination and filtering
- Concurrency limit enforcement
- Service recovery for stale executions
- Event append and retrieval
"""

from datetime import datetime, timedelta, timezone
from decimal import Decimal
from typing import Any
from unittest.mock import AsyncMock, MagicMock, patch
from uuid import UUID, uuid4

import pytest

from chat.executions.config import ExecutionConfig
from chat.executions.models import (
    ExecutionProgress,
    ExecutionSource,
    ExecutionSummary,
)
from chat.executions.postgres_store import PostgresExecutionStore
from chat.executions.store import ExecutionLimitError


# ============================================================================
# Fixtures
# ============================================================================


@pytest.fixture
def execution_config() -> ExecutionConfig:
    """Default execution configuration for tests."""
    return ExecutionConfig(
        retention_hours=24,
        event_buffer_size=100,
        max_concurrent_per_user=3,
        max_concurrent_per_session=1,
        cleanup_interval_seconds=60,
    )


@pytest.fixture
def mock_pool():
    """Mock asyncpg connection pool."""
    pool = AsyncMock()
    return pool


@pytest.fixture
def mock_repo():
    """Mock ExecutionRepository."""
    repo = AsyncMock()
    return repo


def build_db_row(
    execution_id: str | None = None,
    user_id: str | None = None,
    session_id: str | None = None,
    status: str = "running",
    title: str = "Test Execution",
    source: str = "chat-agent",
    source_ref: str | None = None,
    progress_percentage: float | None = None,
    current_step: int | None = None,
    total_steps: int | None = None,
    step_title: str | None = None,
    created_at: datetime | None = None,
    updated_at: datetime | None = None,
    completed_at: datetime | None = None,
    result_cards: list | None = None,
    errors: list | None = None,
    final_response: str | None = None,
) -> dict[str, Any]:
    """Build a mock database row."""
    now = datetime.now(timezone.utc)
    return {
        "id": UUID(execution_id) if execution_id else uuid4(),
        "user_id": UUID(user_id) if user_id else uuid4(),
        "session_id": UUID(session_id) if session_id else uuid4(),
        "status": status,
        "title": title,
        "source": source,
        "source_ref": source_ref,
        "progress_percentage": Decimal(str(progress_percentage)) if progress_percentage else None,
        "current_step": current_step,
        "total_steps": total_steps,
        "step_title": step_title,
        "created_at": created_at or now,
        "updated_at": updated_at or now,
        "completed_at": completed_at,
        "result_cards": result_cards,
        "errors": errors,
        "final_response": final_response,
    }


def build_summary(
    execution_id: str | None = None,
    user_id: str | None = None,
    session_id: str | None = None,
    status: str = "running",
    title: str = "Test Execution",
    source: ExecutionSource = ExecutionSource.CHAT_AGENT,
) -> ExecutionSummary:
    """Build an ExecutionSummary for testing."""
    now = datetime.now(timezone.utc).isoformat()
    return ExecutionSummary(
        execution_id=execution_id or str(uuid4()),
        user_id=user_id or str(uuid4()),
        session_id=session_id or str(uuid4()),
        source=source,
        source_ref=session_id,
        title=title,
        status=status,
        created_at=now,
        updated_at=now,
    )


# ============================================================================
# CRUD Operations Tests
# ============================================================================


class TestPostgresExecutionStoreCreate:
    """Tests for create operations."""

    @pytest.mark.asyncio
    async def test_create_execution_success(
        self, mock_pool, execution_config
    ):
        """Test successful execution creation."""
        user_id = str(uuid4())
        session_id = str(uuid4())
        execution_id = str(uuid4())

        row = build_db_row(
            execution_id=execution_id,
            user_id=user_id,
            session_id=session_id,
            status="pending",
        )

        with patch(
            "services.isdp.chat.executions.postgres_store.ExecutionRepository"
        ) as MockRepo:
            mock_repo_instance = AsyncMock()
            mock_repo_instance.create_execution = AsyncMock(return_value=row)
            MockRepo.return_value = mock_repo_instance

            store = PostgresExecutionStore(mock_pool, execution_config)
            store._repo = mock_repo_instance

            summary = build_summary(
                execution_id=execution_id,
                user_id=user_id,
                session_id=session_id,
                status="pending",
            )

            result = await store.create_async(summary)

            assert result.execution_id == execution_id
            assert result.status == "pending"
            mock_repo_instance.create_execution.assert_called_once()

    @pytest.mark.asyncio
    async def test_create_execution_limit_exceeded(
        self, mock_pool, execution_config
    ):
        """Test creation fails when user limit exceeded."""
        user_id = str(uuid4())

        with patch(
            "services.isdp.chat.executions.postgres_store.ExecutionRepository"
        ) as MockRepo:
            mock_repo_instance = AsyncMock()
            mock_repo_instance.create_execution = AsyncMock(
                side_effect=ValueError("User concurrent execution limit exceeded")
            )
            MockRepo.return_value = mock_repo_instance

            store = PostgresExecutionStore(mock_pool, execution_config)
            store._repo = mock_repo_instance

            summary = build_summary(user_id=user_id)

            with pytest.raises(ExecutionLimitError):
                await store.create_async(summary)


class TestPostgresExecutionStoreGet:
    """Tests for get operations."""

    @pytest.mark.asyncio
    async def test_get_execution_by_id(self, mock_pool, execution_config):
        """Test retrieving execution by ID."""
        execution_id = str(uuid4())
        row = build_db_row(
            execution_id=execution_id,
            status="running",
            progress_percentage=50.0,
        )

        with patch(
            "services.isdp.chat.executions.postgres_store.ExecutionRepository"
        ) as MockRepo:
            mock_repo_instance = AsyncMock()
            mock_repo_instance.get_execution = AsyncMock(return_value=row)
            MockRepo.return_value = mock_repo_instance

            store = PostgresExecutionStore(mock_pool, execution_config)
            store._repo = mock_repo_instance

            result = await store.get_async(execution_id)

            assert result is not None
            assert result.execution_id == execution_id
            assert result.status == "running"
            assert result.progress is not None
            assert result.progress.percentage == 50.0

    @pytest.mark.asyncio
    async def test_get_execution_not_found(self, mock_pool, execution_config):
        """Test retrieving non-existent execution."""
        execution_id = str(uuid4())

        with patch(
            "services.isdp.chat.executions.postgres_store.ExecutionRepository"
        ) as MockRepo:
            mock_repo_instance = AsyncMock()
            mock_repo_instance.get_execution = AsyncMock(return_value=None)
            MockRepo.return_value = mock_repo_instance

            store = PostgresExecutionStore(mock_pool, execution_config)
            store._repo = mock_repo_instance

            result = await store.get_async(execution_id)
            assert result is None

    @pytest.mark.asyncio
    async def test_get_detail_includes_cards_and_errors(
        self, mock_pool, execution_config
    ):
        """Test get_detail returns full execution details."""
        execution_id = str(uuid4())
        row = build_db_row(
            execution_id=execution_id,
            status="completed",
            result_cards=[{"type": "text", "content": "Result"}],
            errors=[{"message": "Warning: partial data"}],
            final_response="Task completed successfully",
        )

        with patch(
            "services.isdp.chat.executions.postgres_store.ExecutionRepository"
        ) as MockRepo:
            mock_repo_instance = AsyncMock()
            mock_repo_instance.get_execution = AsyncMock(return_value=row)
            MockRepo.return_value = mock_repo_instance

            store = PostgresExecutionStore(mock_pool, execution_config)
            store._repo = mock_repo_instance

            result = await store.get_detail_async(execution_id)

            assert result is not None
            assert result.summary.status == "completed"
            assert len(result.cards) == 1
            assert result.cards[0]["type"] == "text"
            assert len(result.errors) == 1
            assert result.final_response == "Task completed successfully"


# ============================================================================
# Pagination and Filtering Tests
# ============================================================================


class TestPostgresExecutionStoreList:
    """Tests for list operations with pagination and filtering."""

    @pytest.mark.asyncio
    async def test_list_by_user_with_pagination(
        self, mock_pool, execution_config
    ):
        """Test listing executions with pagination."""
        user_id = str(uuid4())
        rows = [
            build_db_row(status="running", title=f"Task {i}")
            for i in range(5)
        ]

        with patch(
            "services.isdp.chat.executions.postgres_store.ExecutionRepository"
        ) as MockRepo:
            mock_repo_instance = AsyncMock()
            mock_repo_instance.list_executions = AsyncMock(
                return_value=(rows[:2], 5)  # Page 1, 2 items, total 5
            )
            MockRepo.return_value = mock_repo_instance

            store = PostgresExecutionStore(mock_pool, execution_config)
            store._repo = mock_repo_instance

            results, total = await store.list_by_user_async(
                user_id=user_id,
                page=1,
                page_size=2,
            )

            assert len(results) == 2
            assert total == 5
            mock_repo_instance.list_executions.assert_called_once()

    @pytest.mark.asyncio
    async def test_list_by_user_with_status_filter(
        self, mock_pool, execution_config
    ):
        """Test filtering by status."""
        user_id = str(uuid4())
        rows = [
            build_db_row(status="running", title="Running Task"),
        ]

        with patch(
            "services.isdp.chat.executions.postgres_store.ExecutionRepository"
        ) as MockRepo:
            mock_repo_instance = AsyncMock()
            mock_repo_instance.list_executions = AsyncMock(return_value=(rows, 1))
            MockRepo.return_value = mock_repo_instance

            store = PostgresExecutionStore(mock_pool, execution_config)
            store._repo = mock_repo_instance

            results, total = await store.list_by_user_async(
                user_id=user_id,
                status="running",
            )

            assert len(results) == 1
            assert results[0].status == "running"
            mock_repo_instance.list_executions.assert_called_with(
                user_id=UUID(user_id),
                page=1,
                page_size=20,
                status="running",
                statuses=None,
                start_time=None,
                end_time=None,
            )

    @pytest.mark.asyncio
    async def test_list_by_user_with_time_range(
        self, mock_pool, execution_config
    ):
        """Test filtering by time range."""
        user_id = str(uuid4())
        start_time = datetime.now(timezone.utc) - timedelta(hours=24)
        end_time = datetime.now(timezone.utc)
        rows = [build_db_row()]

        with patch(
            "services.isdp.chat.executions.postgres_store.ExecutionRepository"
        ) as MockRepo:
            mock_repo_instance = AsyncMock()
            mock_repo_instance.list_executions = AsyncMock(return_value=(rows, 1))
            MockRepo.return_value = mock_repo_instance

            store = PostgresExecutionStore(mock_pool, execution_config)
            store._repo = mock_repo_instance

            results, total = await store.list_by_user_async(
                user_id=user_id,
                start_time=start_time,
                end_time=end_time,
            )

            assert len(results) == 1
            mock_repo_instance.list_executions.assert_called_with(
                user_id=UUID(user_id),
                page=1,
                page_size=20,
                status=None,
                statuses=None,
                start_time=start_time,
                end_time=end_time,
            )


# ============================================================================
# Concurrency Limit Tests
# ============================================================================


class TestPostgresExecutionStoreConcurrency:
    """Tests for concurrency limit enforcement."""

    @pytest.mark.asyncio
    async def test_ensure_can_start_within_user_limit(
        self, mock_pool, execution_config
    ):
        """Test user can start when under limit."""
        user_id = str(uuid4())
        session_id = str(uuid4())

        # User has 2 active executions, limit is 3
        active_executions = [
            {"session_id": str(uuid4())},
            {"session_id": str(uuid4())},
        ]

        with patch(
            "services.isdp.chat.executions.postgres_store.ExecutionRepository"
        ) as MockRepo:
            mock_repo_instance = AsyncMock()
            mock_repo_instance.get_active_executions = AsyncMock(
                return_value=active_executions
            )
            MockRepo.return_value = mock_repo_instance

            store = PostgresExecutionStore(mock_pool, execution_config)
            store._repo = mock_repo_instance

            # Should not raise
            await store.ensure_can_start_async(user_id, session_id)

    @pytest.mark.asyncio
    async def test_ensure_can_start_user_limit_exceeded(
        self, mock_pool, execution_config
    ):
        """Test error when user limit exceeded."""
        user_id = str(uuid4())
        session_id = str(uuid4())

        # User has 3 active executions, limit is 3
        active_executions = [
            {"session_id": str(uuid4())},
            {"session_id": str(uuid4())},
            {"session_id": str(uuid4())},
        ]

        with patch(
            "services.isdp.chat.executions.postgres_store.ExecutionRepository"
        ) as MockRepo:
            mock_repo_instance = AsyncMock()
            mock_repo_instance.get_active_executions = AsyncMock(
                return_value=active_executions
            )
            MockRepo.return_value = mock_repo_instance

            store = PostgresExecutionStore(mock_pool, execution_config)
            store._repo = mock_repo_instance

            with pytest.raises(ExecutionLimitError) as exc_info:
                await store.ensure_can_start_async(user_id, session_id)

            assert "User execution limit exceeded" in str(exc_info.value)

    @pytest.mark.asyncio
    async def test_ensure_can_start_session_limit_exceeded(
        self, mock_pool, execution_config
    ):
        """Test error when session limit exceeded."""
        user_id = str(uuid4())
        session_id = str(uuid4())

        # Session already has an active execution, limit is 1
        active_executions = [{"session_id": session_id}]

        with patch(
            "services.isdp.chat.executions.postgres_store.ExecutionRepository"
        ) as MockRepo:
            mock_repo_instance = AsyncMock()
            mock_repo_instance.get_active_executions = AsyncMock(
                return_value=active_executions
            )
            MockRepo.return_value = mock_repo_instance

            store = PostgresExecutionStore(mock_pool, execution_config)
            store._repo = mock_repo_instance

            with pytest.raises(ExecutionLimitError) as exc_info:
                await store.ensure_can_start_async(user_id, session_id)

            assert "Session execution limit exceeded" in str(exc_info.value)


# ============================================================================
# Update and Progress Tests
# ============================================================================


class TestPostgresExecutionStoreUpdate:
    """Tests for update operations."""

    @pytest.mark.asyncio
    async def test_update_progress(self, mock_pool, execution_config):
        """Test updating execution progress."""
        execution_id = str(uuid4())
        row = build_db_row(
            execution_id=execution_id,
            status="running",
            progress_percentage=75.0,
            current_step=3,
            total_steps=4,
            step_title="Finalizing",
        )

        with patch(
            "services.isdp.chat.executions.postgres_store.ExecutionRepository"
        ) as MockRepo:
            mock_repo_instance = AsyncMock()
            mock_repo_instance.update_execution = AsyncMock(return_value=row)
            MockRepo.return_value = mock_repo_instance

            store = PostgresExecutionStore(mock_pool, execution_config)
            store._repo = mock_repo_instance

            progress = ExecutionProgress(
                percentage=75.0,
                current_step=3,
                total_steps=4,
                step_title="Finalizing",
            )

            result = await store.update_progress_async(
                execution_id=execution_id,
                progress=progress,
                status="running",
            )

            assert result is not None
            assert result.progress.percentage == 75.0
            assert result.progress.step_title == "Finalizing"

    @pytest.mark.asyncio
    async def test_update_to_terminal_status_uses_complete(
        self, mock_pool, execution_config
    ):
        """Test update to completed status uses complete_execution."""
        execution_id = str(uuid4())
        now = datetime.now(timezone.utc)
        row = build_db_row(
            execution_id=execution_id,
            status="completed",
            completed_at=now,
        )

        with patch(
            "services.isdp.chat.executions.postgres_store.ExecutionRepository"
        ) as MockRepo:
            mock_repo_instance = AsyncMock()
            mock_repo_instance.complete_execution = AsyncMock(return_value=row)
            MockRepo.return_value = mock_repo_instance

            store = PostgresExecutionStore(mock_pool, execution_config)
            store._repo = mock_repo_instance

            result = await store.update_async(
                execution_id=execution_id,
                status="completed",
                final_response="Done",
            )

            assert result is not None
            assert result.status == "completed"
            mock_repo_instance.complete_execution.assert_called_once()


# ============================================================================
# Event Stream Tests
# ============================================================================


class TestPostgresExecutionStoreEvents:
    """Tests for event stream operations."""

    @pytest.mark.asyncio
    async def test_append_event(self, mock_pool, execution_config):
        """Test appending an event to execution."""
        execution_id = str(uuid4())
        event_row = {
            "id": 1,
            "event_type": "status_change",
            "event_data": {"status": "routing"},
            "created_at": datetime.now(timezone.utc),
        }

        with patch(
            "services.isdp.chat.executions.postgres_store.ExecutionRepository"
        ) as MockRepo:
            mock_repo_instance = AsyncMock()
            mock_repo_instance.append_event = AsyncMock(return_value=event_row)
            MockRepo.return_value = mock_repo_instance

            store = PostgresExecutionStore(mock_pool, execution_config)
            store._repo = mock_repo_instance

            result = await store.append_event_async(
                execution_id=execution_id,
                event_type="status_change",
                timestamp=datetime.now(timezone.utc).isoformat(),
                data={"status": "routing"},
            )

            assert result is not None
            assert result.cursor == 1
            assert result.event_type == "status_change"

    @pytest.mark.asyncio
    async def test_get_events_with_cursor(self, mock_pool, execution_config):
        """Test getting events with cursor-based pagination."""
        execution_id = str(uuid4())
        now = datetime.now(timezone.utc)
        event_rows = [
            {
                "id": 2,
                "event_type": "status",
                "event_data": {"timestamp": now.isoformat(), "status": "planning"},
                "created_at": now,
            },
            {
                "id": 3,
                "event_type": "status",
                "event_data": {"timestamp": now.isoformat(), "status": "executing"},
                "created_at": now,
            },
        ]

        with patch(
            "services.isdp.chat.executions.postgres_store.ExecutionRepository"
        ) as MockRepo:
            mock_repo_instance = AsyncMock()
            mock_repo_instance.get_events = AsyncMock(return_value=event_rows)
            MockRepo.return_value = mock_repo_instance

            store = PostgresExecutionStore(mock_pool, execution_config)
            store._repo = mock_repo_instance

            events, cursor = await store.get_events_async(
                execution_id=execution_id,
                after_cursor=1,
            )

            assert len(events) == 2
            assert events[0].cursor == 2
            assert events[1].cursor == 3
            assert cursor == 3  # Last event cursor


# ============================================================================
# Service Recovery Tests
# ============================================================================


class TestPostgresExecutionStoreRecovery:
    """Tests for service recovery operations."""

    @pytest.mark.asyncio
    async def test_recover_stale_executions(self, mock_pool, execution_config):
        """Test recovering stale executions on startup."""
        with patch(
            "services.isdp.chat.executions.postgres_store.ExecutionRepository"
        ) as MockRepo:
            mock_repo_instance = AsyncMock()
            mock_repo_instance.mark_stale_as_failed = AsyncMock(return_value=5)
            MockRepo.return_value = mock_repo_instance

            store = PostgresExecutionStore(mock_pool, execution_config)
            store._repo = mock_repo_instance

            count = await store.recover_stale_executions(stale_threshold_minutes=10)

            assert count == 5
            mock_repo_instance.mark_stale_as_failed.assert_called_once_with(10)

    @pytest.mark.asyncio
    async def test_cleanup_expired_executions(self, mock_pool, execution_config):
        """Test cleaning up expired executions."""
        with patch(
            "services.isdp.chat.executions.postgres_store.ExecutionRepository"
        ) as MockRepo:
            mock_repo_instance = AsyncMock()
            mock_repo_instance.cleanup_expired = AsyncMock(return_value=10)
            MockRepo.return_value = mock_repo_instance

            store = PostgresExecutionStore(mock_pool, execution_config)
            store._repo = mock_repo_instance

            count = await store.cleanup_expired_executions()

            assert count == 10
            mock_repo_instance.cleanup_expired.assert_called_once()


# ============================================================================
# Row Conversion Tests
# ============================================================================


class TestRowToSummaryConversion:
    """Tests for database row to ExecutionSummary conversion."""

    @pytest.mark.asyncio
    async def test_row_with_all_fields(self, mock_pool, execution_config):
        """Test conversion with all fields populated."""
        execution_id = str(uuid4())
        now = datetime.now(timezone.utc)
        row = build_db_row(
            execution_id=execution_id,
            status="running",
            title="Full Test",
            source="chat-agent",
            source_ref="ref-123",
            progress_percentage=50.0,
            current_step=2,
            total_steps=4,
            step_title="Processing",
            created_at=now,
            updated_at=now,
        )

        with patch(
            "services.isdp.chat.executions.postgres_store.ExecutionRepository"
        ) as MockRepo:
            mock_repo_instance = AsyncMock()
            mock_repo_instance.get_execution = AsyncMock(return_value=row)
            MockRepo.return_value = mock_repo_instance

            store = PostgresExecutionStore(mock_pool, execution_config)
            store._repo = mock_repo_instance

            result = await store.get_async(execution_id)

            assert result.execution_id == execution_id
            assert result.title == "Full Test"
            assert result.source == ExecutionSource.CHAT_AGENT
            assert result.source_ref == "ref-123"
            assert result.progress is not None
            assert result.progress.percentage == 50.0
            assert result.progress.current_step == 2
            assert result.progress.total_steps == 4
            assert result.progress.step_title == "Processing"

    @pytest.mark.asyncio
    async def test_row_with_unknown_source(self, mock_pool, execution_config):
        """Test conversion handles unknown source gracefully."""
        execution_id = str(uuid4())
        row = build_db_row(
            execution_id=execution_id,
            source="unknown-source",
        )

        with patch(
            "services.isdp.chat.executions.postgres_store.ExecutionRepository"
        ) as MockRepo:
            mock_repo_instance = AsyncMock()
            mock_repo_instance.get_execution = AsyncMock(return_value=row)
            MockRepo.return_value = mock_repo_instance

            store = PostgresExecutionStore(mock_pool, execution_config)
            store._repo = mock_repo_instance

            result = await store.get_async(execution_id)

            # Should default to CHAT_AGENT for unknown sources
            assert result.source == ExecutionSource.CHAT_AGENT
