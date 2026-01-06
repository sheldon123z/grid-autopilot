"""Session repository for chat service."""

from typing import Any, Optional

import asyncpg


class SessionRepository:
    """Repository for chat sessions."""

    def __init__(self, pool: asyncpg.Pool) -> None:
        self._pool = pool

    async def create_session(
        self,
        user_id: str,
        title: str,
        context_data: dict[str, Any],
    ) -> dict:
        query = """
            INSERT INTO chat_sessions (user_id, title, context_data)
            VALUES ($1, $2, $3)
            RETURNING *
        """
        async with self._pool.acquire() as conn:
            row = await conn.fetchrow(query, user_id, title, context_data)
        return dict(row)

    async def get_session(self, session_id: str) -> Optional[dict]:
        query = "SELECT * FROM chat_sessions WHERE id = $1"
        async with self._pool.acquire() as conn:
            row = await conn.fetchrow(query, session_id)
        return dict(row) if row else None

    async def list_sessions(
        self,
        user_id: str,
        page: int,
        page_size: int,
    ) -> tuple[list[dict], int]:
        offset = (page - 1) * page_size
        count_query = "SELECT COUNT(*) FROM chat_sessions WHERE user_id = $1"
        query = """
            SELECT s.*, COALESCE(m.message_count, 0) AS message_count
            FROM chat_sessions s
            LEFT JOIN (
                SELECT session_id, COUNT(*) AS message_count
                FROM chat_messages
                GROUP BY session_id
            ) m ON s.id = m.session_id
            WHERE s.user_id = $1
            ORDER BY s.updated_at DESC
            LIMIT $2 OFFSET $3
        """
        async with self._pool.acquire() as conn:
            total = await conn.fetchval(count_query, user_id)
            rows = await conn.fetch(query, user_id, page_size, offset)
        return [dict(r) for r in rows], int(total)

    async def update_session(
        self,
        session_id: str,
        title: Optional[str] = None,
        context_data: Optional[dict[str, Any]] = None,
    ) -> Optional[dict]:
        updates = []
        params = []

        if title is not None:
            params.append(title)
            updates.append(f"title = ${len(params)}")

        if context_data is not None:
            params.append(context_data)
            updates.append(f"context_data = ${len(params)}")

        if not updates:
            return await self.get_session(session_id)

        params.append(session_id)
        query = f"""
            UPDATE chat_sessions
            SET {', '.join(updates)}, updated_at = NOW()
            WHERE id = ${len(params)}
            RETURNING *
        """
        async with self._pool.acquire() as conn:
            row = await conn.fetchrow(query, *params)
        return dict(row) if row else None

    async def touch_session(self, session_id: str) -> None:
        query = "UPDATE chat_sessions SET updated_at = NOW() WHERE id = $1"
        async with self._pool.acquire() as conn:
            await conn.execute(query, session_id)

    async def delete_session(self, session_id: str) -> None:
        query = "DELETE FROM chat_sessions WHERE id = $1"
        async with self._pool.acquire() as conn:
            await conn.execute(query, session_id)
