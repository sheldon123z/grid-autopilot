"""PostgreSQL-backed execution store for durable task persistence.

This module provides a PostgresExecutionStore that implements the same interface
as InMemoryExecutionStore, enabling drop-in replacement while adding:
- Durable persistence to PostgreSQL
- Automatic NOTIFY triggers for WebSocket broadcast
- Long-term retention (30+ days) for audit
- Service recovery after restart
"""

from __future__ import annotations

import asyncio
import logging
from datetime import datetime, timezone
from decimal import Decimal
from typing import Any, Optional
from uuid import UUID

import asyncpg

from ..repositories.execution_repository import ExecutionRepository
from .config import ExecutionConfig
from .models import (
    ExecutionDetail,
    ExecutionEventRecord,
    ExecutionProgress,
    ExecutionSource,
    ExecutionSummary,
)
from .store import TERMINAL_STATUSES, ExecutionLimitError

logger = logging.getLogger(__name__)


class PostgresExecutionStore:
    """PostgreSQL-backed execution store with same interface as InMemoryExecutionStore.

    This store delegates to ExecutionRepository for database operations and provides
    the same API as InMemoryExecutionStore for seamless integration with the
    ChatAgentOrchestrator.

    Key features:
    - Durable storage in PostgreSQL
    - Automatic NOTIFY on status/progress changes (via DB trigger)
    - Configurable retention period
    - Service recovery for stale executions
    """

    def __init__(
        self,
        pool: asyncpg.Pool,
        config: ExecutionConfig,
        retention_days: int = 30,
    ) -> None:
        """Initialize the PostgreSQL execution store.

        Args:
            pool: asyncpg connection pool
            config: Execution configuration
            retention_days: Days to retain execution records (default 30)
        """
        self.config = config
        self._pool = pool
        self._repo = ExecutionRepository(
            pool=pool,
            retention_days=retention_days,
            max_concurrent_per_user=config.max_concurrent_per_user,
        )
        self._retention_days = retention_days

    # =========================================================================
    # Synchronous Wrapper Methods (for compatibility with InMemoryExecutionStore)
    # =========================================================================

    def ensure_can_start(self, user_id: str, session_id: str) -> None:
        """Ensure execution limits allow a new execution to start.

        Note: This is a sync method for API compatibility. In async contexts,
        use ensure_can_start_async instead.
        """
        try:
            loop = asyncio.get_running_loop()
            # Already in async context, create task
            future = asyncio.ensure_future(
                self.ensure_can_start_async(user_id, session_id)
            )
            # This will raise if called from sync context with running loop
            loop.run_until_complete(future)
        except RuntimeError:
            # No running loop, run directly
            asyncio.run(self.ensure_can_start_async(user_id, session_id))

    def create(self, summary: ExecutionSummary) -> ExecutionSummary:
        """Create a new execution record.

        Note: This is a sync method for API compatibility. In async contexts,
        use create_async instead.
        """
        try:
            loop = asyncio.get_running_loop()
            future = asyncio.ensure_future(self.create_async(summary))
            return loop.run_until_complete(future)
        except RuntimeError:
            return asyncio.run(self.create_async(summary))

    def list(
        self,
        session_id: Optional[str] = None,
        status: Optional[str] = None,
        limit: int = 20,
    ) -> list[ExecutionSummary]:
        """List executions with optional filters."""
        try:
            loop = asyncio.get_running_loop()
            future = asyncio.ensure_future(
                self.list_async(session_id, status, limit)
            )
            return loop.run_until_complete(future)
        except RuntimeError:
            return asyncio.run(self.list_async(session_id, status, limit))

    def get(self, execution_id: str) -> Optional[ExecutionSummary]:
        """Get an execution summary by ID."""
        try:
            loop = asyncio.get_running_loop()
            future = asyncio.ensure_future(self.get_async(execution_id))
            return loop.run_until_complete(future)
        except RuntimeError:
            return asyncio.run(self.get_async(execution_id))

    def get_detail(self, execution_id: str) -> Optional[ExecutionDetail]:
        """Get detailed execution information."""
        try:
            loop = asyncio.get_running_loop()
            future = asyncio.ensure_future(self.get_detail_async(execution_id))
            return loop.run_until_complete(future)
        except RuntimeError:
            return asyncio.run(self.get_detail_async(execution_id))

    def update(self, execution_id: str, **updates) -> Optional[ExecutionSummary]:
        """Update an execution record."""
        try:
            loop = asyncio.get_running_loop()
            future = asyncio.ensure_future(
                self.update_async(execution_id, **updates)
            )
            return loop.run_until_complete(future)
        except RuntimeError:
            return asyncio.run(self.update_async(execution_id, **updates))

    def update_progress(
        self,
        execution_id: str,
        progress: ExecutionProgress,
        status: Optional[str] = None,
        updated_at: Optional[str] = None,
    ) -> Optional[ExecutionSummary]:
        """Update execution progress."""
        try:
            loop = asyncio.get_running_loop()
            future = asyncio.ensure_future(
                self.update_progress_async(execution_id, progress, status, updated_at)
            )
            return loop.run_until_complete(future)
        except RuntimeError:
            return asyncio.run(
                self.update_progress_async(execution_id, progress, status, updated_at)
            )

    def append_event(
        self,
        execution_id: str,
        event_type: str,
        timestamp: str,
        data: dict,
    ) -> Optional[ExecutionEventRecord]:
        """Append an event to the execution's event stream."""
        try:
            loop = asyncio.get_running_loop()
            future = asyncio.ensure_future(
                self.append_event_async(execution_id, event_type, timestamp, data)
            )
            return loop.run_until_complete(future)
        except RuntimeError:
            return asyncio.run(
                self.append_event_async(execution_id, event_type, timestamp, data)
            )

    def get_events(
        self,
        execution_id: str,
        after_cursor: int = 0,
        limit: int = 100,
    ) -> tuple[list[ExecutionEventRecord], int]:
        """Get events for an execution with cursor-based pagination."""
        try:
            loop = asyncio.get_running_loop()
            future = asyncio.ensure_future(
                self.get_events_async(execution_id, after_cursor, limit)
            )
            return loop.run_until_complete(future)
        except RuntimeError:
            return asyncio.run(
                self.get_events_async(execution_id, after_cursor, limit)
            )

    def update_result(
        self,
        execution_id: str,
        cards: Optional[list[dict]] = None,
        errors: Optional[list[str]] = None,
        final_response: Optional[str] = None,
    ) -> None:
        """Update execution results."""
        try:
            loop = asyncio.get_running_loop()
            future = asyncio.ensure_future(
                self.update_result_async(execution_id, cards, errors, final_response)
            )
            loop.run_until_complete(future)
        except RuntimeError:
            asyncio.run(
                self.update_result_async(execution_id, cards, errors, final_response)
            )

    def update_source(
        self, execution_id: str, source: ExecutionSource, source_ref: Optional[str]
    ) -> None:
        """Update execution source information."""
        self.update(execution_id, source=source.value, source_ref=source_ref)

    # =========================================================================
    # Async Methods (Primary Implementation)
    # =========================================================================

    async def ensure_can_start_async(self, user_id: str, session_id: str) -> None:
        """Async version: Ensure execution limits allow a new execution to start."""
        active = await self._repo.get_active_executions(UUID(user_id))
        if len(active) >= self.config.max_concurrent_per_user:
            raise ExecutionLimitError("User execution limit exceeded")

        # Check session limit
        session_active = [e for e in active if e.get("session_id") == session_id]
        if len(session_active) >= self.config.max_concurrent_per_session:
            raise ExecutionLimitError("Session execution limit exceeded")

    async def create_async(self, summary: ExecutionSummary) -> ExecutionSummary:
        """Async version: Create a new execution record."""
        try:
            row = await self._repo.create_execution(
                session_id=UUID(summary.session_id),
                user_id=UUID(summary.user_id),
                title=summary.title,
                source=summary.source.value if hasattr(summary.source, "value") else summary.source,
                source_ref=summary.source_ref,
            )
            return self._row_to_summary(row)
        except ValueError as e:
            raise ExecutionLimitError(str(e)) from e

    async def list_async(
        self,
        session_id: Optional[str] = None,
        status: Optional[str] = None,
        limit: int = 20,
    ) -> list[ExecutionSummary]:
        """Async version: List executions with optional filters."""
        # For session-based listing, we need a user_id
        # This is a simplified implementation - in practice, we'd need user context
        if session_id:
            row = await self._repo.get_execution_by_session(UUID(session_id))
            if row:
                return [self._row_to_summary(row)]
            return []

        # For now, return empty list if no session_id
        # Full implementation would require user context
        return []

    async def list_by_user_async(
        self,
        user_id: str,
        page: int = 1,
        page_size: int = 20,
        status: Optional[str] = None,
        statuses: Optional[list[str]] = None,
        start_time: Optional[datetime] = None,
        end_time: Optional[datetime] = None,
    ) -> tuple[list[ExecutionSummary], int]:
        """List executions for a user with full pagination support."""
        rows, total = await self._repo.list_executions(
            user_id=UUID(user_id),
            page=page,
            page_size=page_size,
            status=status,
            statuses=statuses,
            start_time=start_time,
            end_time=end_time,
        )
        return [self._row_to_summary(r) for r in rows], total

    async def get_async(self, execution_id: str) -> Optional[ExecutionSummary]:
        """Async version: Get an execution summary by ID."""
        row = await self._repo.get_execution(UUID(execution_id))
        return self._row_to_summary(row) if row else None

    async def get_detail_async(self, execution_id: str) -> Optional[ExecutionDetail]:
        """Async version: Get detailed execution information."""
        row = await self._repo.get_execution(UUID(execution_id))
        if not row:
            return None

        summary = self._row_to_summary(row)
        return ExecutionDetail(
            summary=summary,
            cards=row.get("result_cards", []) or [],
            errors=[e.get("message", str(e)) for e in (row.get("errors", []) or [])],
            final_response=row.get("final_response"),
        )

    async def update_async(
        self, execution_id: str, **updates
    ) -> Optional[ExecutionSummary]:
        """Async version: Update an execution record."""
        # Handle status enum
        status = updates.get("status")
        if hasattr(status, "value"):
            updates["status"] = status.value

        # Handle progress object
        progress = updates.pop("progress", None)
        if progress:
            if isinstance(progress, ExecutionProgress):
                updates["progress_percentage"] = Decimal(str(progress.percentage))
                updates["current_step"] = progress.current_step
                updates["total_steps"] = progress.total_steps
                updates["step_title"] = progress.step_title

        # Check for terminal status
        status_val = updates.get("status")
        if status_val and status_val in TERMINAL_STATUSES:
            # Use complete_execution for terminal states
            row = await self._repo.complete_execution(
                execution_id=UUID(execution_id),
                status=status_val,
                final_response=updates.get("final_response"),
                result_cards=updates.get("result_cards"),
                errors=self._convert_errors(updates.get("errors")),
            )
        else:
            row = await self._repo.update_execution(
                execution_id=UUID(execution_id),
                **{k: v for k, v in updates.items() if v is not None},
            )

        return self._row_to_summary(row) if row else None

    async def update_progress_async(
        self,
        execution_id: str,
        progress: ExecutionProgress,
        status: Optional[str] = None,
        updated_at: Optional[str] = None,
    ) -> Optional[ExecutionSummary]:
        """Async version: Update execution progress."""
        row = await self._repo.update_execution(
            execution_id=UUID(execution_id),
            status=status,
            progress_percentage=Decimal(str(progress.percentage)),
            current_step=progress.current_step,
            total_steps=progress.total_steps,
            step_title=progress.step_title,
        )
        return self._row_to_summary(row) if row else None

    async def append_event_async(
        self,
        execution_id: str,
        event_type: str,
        timestamp: str,
        data: dict,
    ) -> Optional[ExecutionEventRecord]:
        """Async version: Append an event to the execution's event stream."""
        try:
            row = await self._repo.append_event(
                execution_id=UUID(execution_id),
                event_type=event_type,
                event_data={"timestamp": timestamp, **data},
            )
            return ExecutionEventRecord(
                cursor=row["id"],
                event_type=row["event_type"],
                timestamp=timestamp,
                data=row.get("event_data", {}),
            )
        except Exception as e:
            logger.warning(f"Failed to append event: {e}")
            return None

    async def get_events_async(
        self,
        execution_id: str,
        after_cursor: int = 0,
        limit: int = 100,
    ) -> tuple[list[ExecutionEventRecord], int]:
        """Async version: Get events with cursor-based pagination."""
        rows = await self._repo.get_events(
            execution_id=UUID(execution_id),
            after_cursor=after_cursor if after_cursor > 0 else None,
            limit=limit,
        )

        events = []
        next_cursor = after_cursor
        for row in rows:
            event_data = row.get("event_data", {})
            timestamp = event_data.pop("timestamp", row.get("created_at", ""))
            if isinstance(timestamp, datetime):
                timestamp = timestamp.isoformat()

            events.append(
                ExecutionEventRecord(
                    cursor=row["id"],
                    event_type=row["event_type"],
                    timestamp=timestamp,
                    data=event_data,
                )
            )
            next_cursor = row["id"]

        return events, next_cursor

    async def update_result_async(
        self,
        execution_id: str,
        cards: Optional[list[dict]] = None,
        errors: Optional[list[str]] = None,
        final_response: Optional[str] = None,
    ) -> None:
        """Async version: Update execution results."""
        updates: dict[str, Any] = {}
        if cards is not None:
            updates["result_cards"] = cards
        if errors is not None:
            updates["errors"] = [{"message": e} for e in errors]
        if final_response is not None:
            updates["final_response"] = final_response

        if updates:
            await self._repo.update_execution(
                execution_id=UUID(execution_id), **updates
            )

    # =========================================================================
    # Service Recovery Methods
    # =========================================================================

    async def recover_stale_executions(
        self, stale_threshold_minutes: int = 10
    ) -> int:
        """Mark stale running executions as failed.

        This should be called on service startup to clean up orphaned executions
        from previous service instances.

        Args:
            stale_threshold_minutes: Minutes since last update to consider stale

        Returns:
            Number of executions marked as failed
        """
        count = await self._repo.mark_stale_as_failed(stale_threshold_minutes)
        if count > 0:
            logger.info(f"Recovered {count} stale executions on startup")
        return count

    async def cleanup_expired_executions(self) -> int:
        """Delete executions past their retention period.

        Returns:
            Number of deleted executions
        """
        count = await self._repo.cleanup_expired()
        if count > 0:
            logger.info(f"Cleaned up {count} expired executions")
        return count

    # =========================================================================
    # Helper Methods
    # =========================================================================

    def _row_to_summary(self, row: dict[str, Any]) -> ExecutionSummary:
        """Convert a database row to ExecutionSummary."""
        # Build progress if available
        progress = None
        if row.get("progress_percentage") is not None:
            progress = ExecutionProgress(
                percentage=float(row["progress_percentage"]),
                current_step=row.get("current_step"),
                total_steps=row.get("total_steps"),
                step_title=row.get("step_title"),
            )

        # Convert timestamps
        created_at = row.get("created_at")
        updated_at = row.get("updated_at")
        completed_at = row.get("completed_at")

        if isinstance(created_at, datetime):
            created_at = created_at.isoformat()
        if isinstance(updated_at, datetime):
            updated_at = updated_at.isoformat()
        if isinstance(completed_at, datetime):
            completed_at = completed_at.isoformat()

        # Map source string to enum
        source_str = row.get("source", "chat-agent")
        try:
            source = ExecutionSource(source_str)
        except ValueError:
            source = ExecutionSource.CHAT_AGENT

        return ExecutionSummary(
            execution_id=str(row["id"]),
            session_id=str(row["session_id"]),
            user_id=str(row["user_id"]),
            source=source,
            source_ref=row.get("source_ref"),
            title=row.get("title"),
            status=row.get("status", "pending"),
            created_at=created_at or datetime.now(timezone.utc).isoformat(),
            updated_at=updated_at or datetime.now(timezone.utc).isoformat(),
            completed_at=completed_at,
            progress=progress,
        )

    @staticmethod
    def _convert_errors(errors: Optional[list[str]]) -> Optional[list[dict]]:
        """Convert error strings to error objects."""
        if errors is None:
            return None
        return [{"message": e} for e in errors]
