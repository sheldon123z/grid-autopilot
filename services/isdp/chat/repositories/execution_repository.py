"""Execution repository for async task persistence.

This repository handles CRUD operations for execution records and events,
supporting the async task execution system with WebSocket notifications.
"""

from datetime import datetime, timedelta, timezone
from decimal import Decimal
from typing import Any, Optional
from uuid import UUID

import asyncpg


class ExecutionRepository:
    """Repository for execution records and events.

    Provides database operations for:
    - Execution CRUD operations
    - Event append and query methods
    - Pagination and filtering support
    - Concurrency limit enforcement
    """

    DEFAULT_RETENTION_DAYS = 30
    DEFAULT_MAX_CONCURRENT_PER_USER = 5

    def __init__(
        self,
        pool: asyncpg.Pool,
        retention_days: int = DEFAULT_RETENTION_DAYS,
        max_concurrent_per_user: int = DEFAULT_MAX_CONCURRENT_PER_USER,
    ) -> None:
        self._pool = pool
        self._retention_days = retention_days
        self._max_concurrent_per_user = max_concurrent_per_user

    # =========================================================================
    # Execution CRUD Operations
    # =========================================================================

    async def create_execution(
        self,
        session_id: UUID,
        user_id: UUID,
        title: Optional[str] = None,
        source: str = "chat-agent",
        source_ref: Optional[str] = None,
        organization_id: Optional[UUID] = None,
        estimated_duration_seconds: Optional[int] = None,
    ) -> dict[str, Any]:
        """Create a new execution record.

        Args:
            session_id: The chat session ID
            user_id: The user who initiated the execution
            title: Human-readable task title
            source: Origin of the execution (chat-agent | autopilot)
            source_ref: Reference to originating session/ticket
            organization_id: Optional organization context
            estimated_duration_seconds: Estimated completion time

        Returns:
            The created execution record as a dict

        Raises:
            ValueError: If user has reached max concurrent executions
        """
        # Check concurrency limit
        active_count = await self._count_active_executions(user_id)
        if active_count >= self._max_concurrent_per_user:
            raise ValueError(
                f"User has reached maximum concurrent executions limit "
                f"({self._max_concurrent_per_user})"
            )

        # Calculate expiration date
        expires_at = datetime.now(timezone.utc) + timedelta(days=self._retention_days)

        query = """
            INSERT INTO executions (
                session_id, user_id, organization_id, title, source, source_ref,
                estimated_duration_seconds, expires_at
            )
            VALUES ($1, $2, $3, $4, $5, $6, $7, $8)
            RETURNING *
        """
        async with self._pool.acquire() as conn:
            row = await conn.fetchrow(
                query,
                session_id,
                user_id,
                organization_id,
                title,
                source,
                source_ref,
                estimated_duration_seconds,
                expires_at,
            )
        return self._row_to_dict(row)

    async def get_execution(self, execution_id: UUID) -> Optional[dict[str, Any]]:
        """Get an execution by ID.

        Args:
            execution_id: The execution UUID

        Returns:
            The execution record or None if not found
        """
        query = "SELECT * FROM executions WHERE id = $1"
        async with self._pool.acquire() as conn:
            row = await conn.fetchrow(query, execution_id)
        return self._row_to_dict(row) if row else None

    async def get_execution_by_session(
        self, session_id: UUID
    ) -> Optional[dict[str, Any]]:
        """Get the most recent execution for a session.

        Args:
            session_id: The chat session UUID

        Returns:
            The most recent execution record or None
        """
        query = """
            SELECT * FROM executions
            WHERE session_id = $1
            ORDER BY created_at DESC
            LIMIT 1
        """
        async with self._pool.acquire() as conn:
            row = await conn.fetchrow(query, session_id)
        return self._row_to_dict(row) if row else None

    async def update_execution(
        self,
        execution_id: UUID,
        status: Optional[str] = None,
        progress_percentage: Optional[Decimal] = None,
        current_step: Optional[int] = None,
        total_steps: Optional[int] = None,
        step_title: Optional[str] = None,
        final_response: Optional[str] = None,
        result_cards: Optional[list[dict]] = None,
        errors: Optional[list[dict]] = None,
        estimated_duration_seconds: Optional[int] = None,
    ) -> Optional[dict[str, Any]]:
        """Update an execution record.

        Args:
            execution_id: The execution UUID
            status: New status value
            progress_percentage: Progress (0-100)
            current_step: Current step number
            total_steps: Total number of steps
            step_title: Current step description
            final_response: Final response text
            result_cards: Result cards JSON
            errors: Errors JSON array
            estimated_duration_seconds: Updated estimate

        Returns:
            The updated execution record or None if not found
        """
        updates = []
        params = []

        field_map = {
            "status": status,
            "progress_percentage": progress_percentage,
            "current_step": current_step,
            "total_steps": total_steps,
            "step_title": step_title,
            "final_response": final_response,
            "result_cards": result_cards,
            "errors": errors,
            "estimated_duration_seconds": estimated_duration_seconds,
        }

        for field, value in field_map.items():
            if value is not None:
                params.append(value)
                updates.append(f"{field} = ${len(params)}")

        if not updates:
            return await self.get_execution(execution_id)

        params.append(execution_id)
        query = f"""
            UPDATE executions
            SET {', '.join(updates)}
            WHERE id = ${len(params)}
            RETURNING *
        """
        async with self._pool.acquire() as conn:
            row = await conn.fetchrow(query, *params)
        return self._row_to_dict(row) if row else None

    async def complete_execution(
        self,
        execution_id: UUID,
        status: str,
        final_response: Optional[str] = None,
        result_cards: Optional[list[dict]] = None,
        errors: Optional[list[dict]] = None,
    ) -> Optional[dict[str, Any]]:
        """Mark an execution as completed and calculate actual duration.

        Args:
            execution_id: The execution UUID
            status: Final status (completed | failed | cancelled)
            final_response: Final response text
            result_cards: Result cards JSON
            errors: Errors JSON array

        Returns:
            The updated execution record or None if not found
        """
        # Build dynamic update
        update_parts = [
            "status = $2",
            "completed_at = NOW()",
            "progress_percentage = CASE WHEN $2 = 'completed' THEN 100 ELSE progress_percentage END",
            "actual_duration_seconds = EXTRACT(EPOCH FROM (NOW() - created_at))::INT",
        ]
        params = [execution_id, status]

        if final_response is not None:
            params.append(final_response)
            update_parts.append(f"final_response = ${len(params)}")

        if result_cards is not None:
            params.append(result_cards)
            update_parts.append(f"result_cards = ${len(params)}")

        if errors is not None:
            params.append(errors)
            update_parts.append(f"errors = ${len(params)}")

        query = f"""
            UPDATE executions
            SET {', '.join(update_parts)}
            WHERE id = $1
            RETURNING *
        """
        async with self._pool.acquire() as conn:
            row = await conn.fetchrow(query, *params)
        return self._row_to_dict(row) if row else None

    async def delete_execution(self, execution_id: UUID) -> bool:
        """Soft delete an execution (set expires_at to now).

        Args:
            execution_id: The execution UUID

        Returns:
            True if the execution was found and deleted
        """
        query = """
            UPDATE executions
            SET expires_at = NOW()
            WHERE id = $1
            RETURNING id
        """
        async with self._pool.acquire() as conn:
            row = await conn.fetchrow(query, execution_id)
        return row is not None

    # =========================================================================
    # Query and Pagination
    # =========================================================================

    async def list_executions(
        self,
        user_id: UUID,
        page: int = 1,
        page_size: int = 20,
        status: Optional[str] = None,
        statuses: Optional[list[str]] = None,
        start_time: Optional[datetime] = None,
        end_time: Optional[datetime] = None,
        include_expired: bool = False,
    ) -> tuple[list[dict[str, Any]], int]:
        """List executions for a user with pagination and filters.

        Args:
            user_id: The user UUID
            page: Page number (1-indexed)
            page_size: Number of records per page
            status: Filter by single status
            statuses: Filter by multiple statuses
            start_time: Filter by created_at >= start_time
            end_time: Filter by created_at <= end_time
            include_expired: Include expired executions

        Returns:
            Tuple of (list of executions, total count)
        """
        offset = (page - 1) * page_size

        # Build WHERE clause
        conditions = ["user_id = $1"]
        params: list[Any] = [user_id]

        if not include_expired:
            conditions.append("(expires_at IS NULL OR expires_at > NOW())")

        if status is not None:
            params.append(status)
            conditions.append(f"status = ${len(params)}")
        elif statuses:
            params.append(statuses)
            conditions.append(f"status = ANY(${len(params)})")

        if start_time is not None:
            params.append(start_time)
            conditions.append(f"created_at >= ${len(params)}")

        if end_time is not None:
            params.append(end_time)
            conditions.append(f"created_at <= ${len(params)}")

        where_clause = " AND ".join(conditions)

        # Count query
        count_query = f"SELECT COUNT(*) FROM executions WHERE {where_clause}"

        # Data query with pagination
        params.extend([page_size, offset])
        data_query = f"""
            SELECT * FROM executions
            WHERE {where_clause}
            ORDER BY created_at DESC
            LIMIT ${len(params) - 1} OFFSET ${len(params)}
        """

        async with self._pool.acquire() as conn:
            total = await conn.fetchval(count_query, *params[:-2])
            rows = await conn.fetch(data_query, *params)

        return [self._row_to_dict(r) for r in rows], int(total or 0)

    async def get_active_executions(
        self, user_id: UUID
    ) -> list[dict[str, Any]]:
        """Get all active (running/pending) executions for a user.

        Args:
            user_id: The user UUID

        Returns:
            List of active execution records
        """
        query = """
            SELECT * FROM executions
            WHERE user_id = $1 AND status IN ('pending', 'running', 'paused')
            ORDER BY created_at DESC
        """
        async with self._pool.acquire() as conn:
            rows = await conn.fetch(query, user_id)
        return [self._row_to_dict(r) for r in rows]

    async def get_stale_running_executions(
        self, stale_threshold_minutes: int = 10
    ) -> list[dict[str, Any]]:
        """Get executions that have been running too long (for recovery).

        Args:
            stale_threshold_minutes: Minutes since last update to consider stale

        Returns:
            List of stale execution records
        """
        query = """
            SELECT * FROM executions
            WHERE status IN ('running', 'pending')
              AND updated_at < NOW() - INTERVAL '1 minute' * $1
            ORDER BY updated_at ASC
        """
        async with self._pool.acquire() as conn:
            rows = await conn.fetch(query, stale_threshold_minutes)
        return [self._row_to_dict(r) for r in rows]

    # =========================================================================
    # Event Operations
    # =========================================================================

    async def append_event(
        self,
        execution_id: UUID,
        event_type: str,
        event_data: dict[str, Any],
    ) -> dict[str, Any]:
        """Append an event to an execution's event stream.

        Args:
            execution_id: The execution UUID
            event_type: Event type (status | tool_start | tool_end | card | message | error)
            event_data: Event payload as JSON-serializable dict

        Returns:
            The created event record
        """
        query = """
            INSERT INTO execution_events (execution_id, event_type, event_data)
            VALUES ($1, $2, $3)
            RETURNING *
        """
        async with self._pool.acquire() as conn:
            row = await conn.fetchrow(query, execution_id, event_type, event_data)
        return self._row_to_dict(row)

    async def get_events(
        self,
        execution_id: UUID,
        after_cursor: Optional[int] = None,
        limit: int = 100,
    ) -> list[dict[str, Any]]:
        """Get events for an execution with cursor-based pagination.

        Args:
            execution_id: The execution UUID
            after_cursor: Return events with id > after_cursor
            limit: Maximum number of events to return

        Returns:
            List of event records ordered by id ascending
        """
        if after_cursor is not None:
            query = """
                SELECT * FROM execution_events
                WHERE execution_id = $1 AND id > $2
                ORDER BY id ASC
                LIMIT $3
            """
            params = [execution_id, after_cursor, limit]
        else:
            query = """
                SELECT * FROM execution_events
                WHERE execution_id = $1
                ORDER BY id ASC
                LIMIT $2
            """
            params = [execution_id, limit]

        async with self._pool.acquire() as conn:
            rows = await conn.fetch(query, *params)
        return [self._row_to_dict(r) for r in rows]

    async def get_latest_event_cursor(self, execution_id: UUID) -> Optional[int]:
        """Get the latest event cursor (id) for an execution.

        Args:
            execution_id: The execution UUID

        Returns:
            The latest event id or None if no events
        """
        query = """
            SELECT MAX(id) FROM execution_events WHERE execution_id = $1
        """
        async with self._pool.acquire() as conn:
            result = await conn.fetchval(query, execution_id)
        return int(result) if result else None

    # =========================================================================
    # Cleanup Operations
    # =========================================================================

    async def cleanup_expired(self) -> int:
        """Delete executions that have passed their expiration date.

        Returns:
            Number of deleted executions
        """
        query = """
            DELETE FROM executions
            WHERE expires_at IS NOT NULL AND expires_at < NOW()
            RETURNING id
        """
        async with self._pool.acquire() as conn:
            result = await conn.fetch(query)
        return len(result)

    async def mark_stale_as_failed(
        self, stale_threshold_minutes: int = 10
    ) -> int:
        """Mark stale running executions as failed (for service recovery).

        Args:
            stale_threshold_minutes: Minutes since last update to consider stale

        Returns:
            Number of executions marked as failed
        """
        query = """
            UPDATE executions
            SET status = 'failed',
                completed_at = NOW(),
                actual_duration_seconds = EXTRACT(EPOCH FROM (NOW() - created_at))::INT,
                errors = COALESCE(errors, '[]'::jsonb) || $1::jsonb
            WHERE status IN ('running', 'pending')
              AND updated_at < NOW() - INTERVAL '1 minute' * $2
            RETURNING id
        """
        error_data = [{"code": "SERVICE_RESTART", "message": "Service restarted"}]
        async with self._pool.acquire() as conn:
            result = await conn.fetch(query, error_data, stale_threshold_minutes)
        return len(result)

    # =========================================================================
    # Helper Methods
    # =========================================================================

    async def _count_active_executions(self, user_id: UUID) -> int:
        """Count active executions for a user."""
        query = """
            SELECT COUNT(*) FROM executions
            WHERE user_id = $1 AND status IN ('pending', 'running', 'paused')
        """
        async with self._pool.acquire() as conn:
            result = await conn.fetchval(query, user_id)
        return int(result or 0)

    @staticmethod
    def _row_to_dict(row: Optional[asyncpg.Record]) -> dict[str, Any]:
        """Convert asyncpg Record to dict with proper type handling."""
        if row is None:
            return {}
        result = dict(row)
        # Convert UUID to string for JSON serialization
        for key, value in result.items():
            if isinstance(value, UUID):
                result[key] = str(value)
            elif isinstance(value, Decimal):
                result[key] = float(value)
        return result
