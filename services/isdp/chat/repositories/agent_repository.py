"""Agent system repository for multi-agent data persistence.

Provides database operations for:
- Audit log recording and querying
- Human intervention CRUD and resolution
- TodoList and TodoItem management
- Agent session lifecycle
- Agent configuration versioning
- State checkpoint storage
"""

from datetime import UTC, datetime
from typing import Any
from uuid import UUID

import asyncpg


class AgentRepository:
    """Repository for multi-agent system data.

    All methods use the asyncpg connection pool pattern consistent
    with existing chat service repositories.
    """

    def __init__(self, pool: asyncpg.Pool) -> None:
        self._pool = pool

    # =========================================================================
    # Audit Logs
    # =========================================================================

    async def insert_audit_log(
        self,
        *,
        trace_id: str,
        span_id: str,
        session_id: UUID,
        caller_agent: str,
        callee_agent: str,
        parent_span_id: str | None = None,
        user_id: UUID | None = None,
        input_summary: str | None = None,
        output_summary: str | None = None,
        status: str = "started",
        error_message: str | None = None,
        duration_ms: int | None = None,
        tokens_input: int = 0,
        tokens_output: int = 0,
        metadata: dict | None = None,
    ) -> dict[str, Any]:
        """Insert an audit log entry."""
        import json

        row = await self._pool.fetchrow(
            """
            INSERT INTO agent_audit_logs (
                trace_id, span_id, parent_span_id, session_id, user_id,
                caller_agent, callee_agent,
                input_summary, output_summary,
                status, error_message, duration_ms,
                tokens_input, tokens_output, metadata
            ) VALUES (
                $1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11, $12, $13, $14, $15
            )
            RETURNING id, created_at
            """,
            trace_id,
            span_id,
            parent_span_id,
            session_id,
            user_id,
            caller_agent,
            callee_agent,
            (input_summary or "")[:500],
            (output_summary or "")[:500],
            status,
            error_message,
            duration_ms,
            tokens_input,
            tokens_output,
            json.dumps(metadata or {}),
        )
        return dict(row)

    async def update_audit_log(
        self,
        audit_id: UUID,
        *,
        status: str | None = None,
        output_summary: str | None = None,
        error_message: str | None = None,
        duration_ms: int | None = None,
        tokens_input: int | None = None,
        tokens_output: int | None = None,
    ) -> None:
        """Update an audit log entry (e.g., on completion)."""
        updates = []
        params = []
        idx = 1

        if status is not None:
            updates.append(f"status = ${idx}")
            params.append(status)
            idx += 1
        if output_summary is not None:
            updates.append(f"output_summary = ${idx}")
            params.append(output_summary[:500])
            idx += 1
        if error_message is not None:
            updates.append(f"error_message = ${idx}")
            params.append(error_message)
            idx += 1
        if duration_ms is not None:
            updates.append(f"duration_ms = ${idx}")
            params.append(duration_ms)
            idx += 1
        if tokens_input is not None:
            updates.append(f"tokens_input = ${idx}")
            params.append(tokens_input)
            idx += 1
        if tokens_output is not None:
            updates.append(f"tokens_output = ${idx}")
            params.append(tokens_output)
            idx += 1

        if not updates:
            return

        params.append(audit_id)
        query = f"""
            UPDATE agent_audit_logs
            SET {', '.join(updates)}
            WHERE id = ${idx}
        """
        await self._pool.execute(query, *params)

    async def get_audit_logs_by_session(
        self,
        session_id: UUID,
        limit: int = 100,
        offset: int = 0,
    ) -> list[dict[str, Any]]:
        """Query audit logs for a session."""
        rows = await self._pool.fetch(
            """
            SELECT * FROM agent_audit_logs
            WHERE session_id = $1
            ORDER BY created_at ASC
            LIMIT $2 OFFSET $3
            """,
            session_id,
            limit,
            offset,
        )
        return [dict(r) for r in rows]

    async def get_audit_logs_by_trace(self, trace_id: str) -> list[dict[str, Any]]:
        """Query audit logs for a trace (call chain)."""
        rows = await self._pool.fetch(
            """
            SELECT * FROM agent_audit_logs
            WHERE trace_id = $1
            ORDER BY created_at ASC
            """,
            trace_id,
        )
        return [dict(r) for r in rows]

    # =========================================================================
    # Human Interventions
    # =========================================================================

    async def create_intervention(
        self,
        *,
        session_id: UUID,
        trigger_reason: str,
        trigger_type: str,
        user_id: UUID | None = None,
        context_summary: str | None = None,
        context_snapshot: dict | None = None,
        options: list[str] | None = None,
        recommended_option: str | None = None,
        confidence_score: float | None = None,
        urgency: str = "medium",
        timeout_minutes: int = 10,
    ) -> dict[str, Any]:
        """Create a new human intervention request."""
        import json

        row = await self._pool.fetchrow(
            """
            INSERT INTO agent_interventions (
                session_id, user_id, trigger_reason, trigger_type,
                context_summary, context_snapshot, options,
                recommended_option, confidence_score, urgency,
                timeout_minutes
            ) VALUES (
                $1, $2, $3, $4, $5, $6, $7::jsonb, $8, $9, $10, $11
            )
            RETURNING *
            """,
            session_id,
            user_id,
            trigger_reason,
            trigger_type,
            context_summary,
            json.dumps(context_snapshot or {}),
            json.dumps(options or []),
            recommended_option,
            confidence_score,
            urgency,
            timeout_minutes,
        )
        return dict(row)

    async def resolve_intervention(
        self,
        intervention_id: UUID,
        *,
        selected_option: str,
        user_comment: str | None = None,
        responder_user_id: UUID | None = None,
    ) -> dict[str, Any]:
        """Resolve a pending intervention."""
        now = datetime.now(UTC)
        row = await self._pool.fetchrow(
            """
            UPDATE agent_interventions
            SET status = 'resolved',
                selected_option = $2,
                user_comment = $3,
                responder_user_id = $4,
                resolved_at = $5,
                response_time_ms = EXTRACT(EPOCH FROM ($5 - created_at))::int * 1000
            WHERE id = $1 AND status = 'pending'
            RETURNING *
            """,
            intervention_id,
            selected_option,
            user_comment,
            responder_user_id,
            now,
        )
        if not row:
            return {}
        return dict(row)

    async def get_pending_interventions(self, session_id: UUID) -> list[dict[str, Any]]:
        """Get all pending interventions for a session."""
        rows = await self._pool.fetch(
            """
            SELECT * FROM agent_interventions
            WHERE session_id = $1 AND status = 'pending'
            ORDER BY created_at ASC
            """,
            session_id,
        )
        return [dict(r) for r in rows]

    async def get_intervention_metrics(
        self,
        days: int = 30,
    ) -> dict[str, Any]:
        """Get intervention analytics metrics."""
        row = await self._pool.fetchrow(
            """
            SELECT
                COUNT(*) as total_count,
                COUNT(*) FILTER (WHERE status = 'resolved') as resolved_count,
                AVG(response_time_ms) FILTER (WHERE status = 'resolved') as avg_response_time_ms,
                COUNT(*) FILTER (WHERE status = 'resolved')::float
                    / NULLIF(COUNT(*), 0) as approval_rate,
                jsonb_object_agg(
                    COALESCE(trigger_reason, 'unknown'),
                    reason_count
                ) as count_by_reason
            FROM agent_interventions
            LEFT JOIN LATERAL (
                SELECT trigger_reason, COUNT(*) as reason_count
                FROM agent_interventions sub
                WHERE sub.created_at > NOW() - INTERVAL '1 day' * $1
                GROUP BY trigger_reason
            ) reasons ON true
            WHERE created_at > NOW() - INTERVAL '1 day' * $1
            """,
            days,
        )
        return dict(row) if row else {}

    # =========================================================================
    # TodoLists and TodoItems
    # =========================================================================

    async def create_todo_list(
        self,
        *,
        session_id: UUID,
        title: str | None = None,
        description: str | None = None,
    ) -> dict[str, Any]:
        """Create a new TodoList."""
        row = await self._pool.fetchrow(
            """
            INSERT INTO agent_todo_lists (session_id, title, description)
            VALUES ($1, $2, $3)
            RETURNING *
            """,
            session_id,
            title,
            description,
        )
        return dict(row)

    async def add_todo_item(
        self,
        *,
        list_id: UUID,
        session_id: UUID,
        description: str,
        priority: int = 5,
        blocked_by: list[UUID] | None = None,
    ) -> dict[str, Any]:
        """Add an item to a TodoList."""
        row = await self._pool.fetchrow(
            """
            INSERT INTO agent_todo_items (list_id, session_id, description, priority, blocked_by)
            VALUES ($1, $2, $3, $4, $5)
            RETURNING *
            """,
            list_id,
            session_id,
            description,
            priority,
            blocked_by or [],
        )
        # Update list count
        await self._pool.execute(
            """
            UPDATE agent_todo_lists
            SET total_items = total_items + 1
            WHERE id = $1
            """,
            list_id,
        )
        return dict(row)

    async def update_todo_item_status(
        self,
        item_id: UUID,
        status: str,
        result_summary: str | None = None,
    ) -> dict[str, Any]:
        """Update a TodoItem's status."""
        now = datetime.now(UTC)
        completed_at = now if status == "completed" else None

        row = await self._pool.fetchrow(
            """
            UPDATE agent_todo_items
            SET status = $2, result_summary = $3, completed_at = $4
            WHERE id = $1
            RETURNING *
            """,
            item_id,
            status,
            result_summary,
            completed_at,
        )

        if row and status == "completed":
            await self._pool.execute(
                """
                UPDATE agent_todo_lists
                SET completed_items = completed_items + 1
                WHERE id = $1
                """,
                row["list_id"],
            )

        return dict(row) if row else {}

    async def get_todo_list_with_items(self, list_id: UUID) -> dict[str, Any]:
        """Get a TodoList with all its items."""
        list_row = await self._pool.fetchrow(
            "SELECT * FROM agent_todo_lists WHERE id = $1", list_id
        )
        if not list_row:
            return {}

        items = await self._pool.fetch(
            """
            SELECT * FROM agent_todo_items
            WHERE list_id = $1
            ORDER BY priority ASC, created_at ASC
            """,
            list_id,
        )
        result = dict(list_row)
        result["items"] = [dict(i) for i in items]
        return result

    async def get_session_todo_lists(self, session_id: UUID) -> list[dict[str, Any]]:
        """Get all TodoLists for a session."""
        rows = await self._pool.fetch(
            """
            SELECT * FROM agent_todo_lists
            WHERE session_id = $1
            ORDER BY created_at DESC
            """,
            session_id,
        )
        return [dict(r) for r in rows]

    # =========================================================================
    # Agent Sessions
    # =========================================================================

    async def create_agent_session(
        self,
        *,
        session_id: UUID,
        user_id: UUID,
        agent_mode: bool = True,
    ) -> dict[str, Any]:
        """Create or update an agent session."""
        row = await self._pool.fetchrow(
            """
            INSERT INTO agent_sessions (session_id, user_id, agent_mode)
            VALUES ($1, $2, $3)
            ON CONFLICT (session_id) DO UPDATE
            SET agent_mode = $3, updated_at = NOW()
            RETURNING *
            """,
            session_id,
            user_id,
            agent_mode,
        )
        return dict(row)

    async def get_agent_session(self, session_id: UUID) -> dict[str, Any] | None:
        """Get an agent session by session ID."""
        row = await self._pool.fetchrow(
            "SELECT * FROM agent_sessions WHERE session_id = $1",
            session_id,
        )
        return dict(row) if row else None

    async def update_agent_session_metrics(
        self,
        session_id: UUID,
        *,
        agent_calls_delta: int = 0,
        interventions_delta: int = 0,
        tokens_input_delta: int = 0,
        tokens_output_delta: int = 0,
        duration_ms_delta: int = 0,
    ) -> None:
        """Incrementally update agent session metrics."""
        await self._pool.execute(
            """
            UPDATE agent_sessions
            SET total_agent_calls = total_agent_calls + $2,
                total_interventions = total_interventions + $3,
                total_tokens_input = total_tokens_input + $4,
                total_tokens_output = total_tokens_output + $5,
                total_duration_ms = total_duration_ms + $6,
                last_activity_at = NOW()
            WHERE session_id = $1
            """,
            session_id,
            agent_calls_delta,
            interventions_delta,
            tokens_input_delta,
            tokens_output_delta,
            duration_ms_delta,
        )

    async def expire_idle_sessions(self, idle_minutes: int = 30) -> int:
        """Mark idle sessions as expired."""
        result = await self._pool.execute(
            """
            UPDATE agent_sessions
            SET status = 'expired'
            WHERE status = 'active'
            AND last_activity_at < NOW() - INTERVAL '1 minute' * $1
            """,
            idle_minutes,
        )
        # result format: "UPDATE N"
        return int(result.split()[-1]) if result else 0

    # =========================================================================
    # Agent Configs
    # =========================================================================

    async def get_active_config(self, config_key: str) -> dict[str, Any] | None:
        """Get the active configuration for a key."""
        row = await self._pool.fetchrow(
            """
            SELECT * FROM agent_configs
            WHERE config_key = $1 AND is_active = true
            ORDER BY version DESC
            LIMIT 1
            """,
            config_key,
        )
        return dict(row) if row else None

    async def save_config(
        self,
        config_key: str,
        config_data: dict,
        *,
        description: str | None = None,
        created_by: UUID | None = None,
    ) -> dict[str, Any]:
        """Save a new config version (deactivates previous)."""
        import json

        async with self._pool.acquire() as conn:
            async with conn.transaction():
                # Get next version
                current = await conn.fetchval(
                    """
                    SELECT MAX(version) FROM agent_configs
                    WHERE config_key = $1
                    """,
                    config_key,
                )
                next_version = (current or 0) + 1

                # Deactivate previous
                await conn.execute(
                    """
                    UPDATE agent_configs
                    SET is_active = false
                    WHERE config_key = $1 AND is_active = true
                    """,
                    config_key,
                )

                # Insert new version
                row = await conn.fetchrow(
                    """
                    INSERT INTO agent_configs (
                        config_key, version, config_data, description, created_by
                    ) VALUES ($1, $2, $3::jsonb, $4, $5)
                    RETURNING *
                    """,
                    config_key,
                    next_version,
                    json.dumps(config_data),
                    description,
                    created_by,
                )
                return dict(row)

    # =========================================================================
    # Checkpoints
    # =========================================================================

    async def save_checkpoint(
        self,
        *,
        session_id: UUID,
        thread_id: str,
        checkpoint_id: str,
        state_data: dict,
        step_label: str | None = None,
        agent_name: str | None = None,
    ) -> dict[str, Any]:
        """Save a state checkpoint."""
        import json

        state_json = json.dumps(state_data)
        state_size = len(state_json.encode("utf-8"))

        row = await self._pool.fetchrow(
            """
            INSERT INTO agent_checkpoints (
                session_id, thread_id, checkpoint_id,
                state_data, state_size_bytes,
                step_label, agent_name
            ) VALUES ($1, $2, $3, $4::jsonb, $5, $6, $7)
            ON CONFLICT (session_id, checkpoint_id) DO UPDATE
            SET state_data = $4::jsonb,
                state_size_bytes = $5,
                step_label = $6,
                agent_name = $7
            RETURNING *
            """,
            session_id,
            thread_id,
            checkpoint_id,
            state_json,
            state_size,
            step_label,
            agent_name,
        )
        return dict(row)

    async def get_latest_checkpoint(self, session_id: UUID) -> dict[str, Any] | None:
        """Get the most recent checkpoint for a session."""
        row = await self._pool.fetchrow(
            """
            SELECT * FROM agent_checkpoints
            WHERE session_id = $1
            ORDER BY created_at DESC
            LIMIT 1
            """,
            session_id,
        )
        return dict(row) if row else None

    async def list_checkpoints(self, session_id: UUID) -> list[dict[str, Any]]:
        """List all checkpoints for a session."""
        rows = await self._pool.fetch(
            """
            SELECT id, session_id, thread_id, checkpoint_id,
                   state_size_bytes, step_label, agent_name, created_at
            FROM agent_checkpoints
            WHERE session_id = $1
            ORDER BY created_at ASC
            """,
            session_id,
        )
        return [dict(r) for r in rows]
