"""Message repository for chat service."""

from typing import Any, Optional

import asyncpg


class MessageRepository:
    """Repository for chat messages."""

    def __init__(self, pool: asyncpg.Pool) -> None:
        self._pool = pool

    async def create_message(
        self,
        session_id: str,
        role: str,
        content: str,
        tokens_used: Optional[int] = None,
        latency_ms: Optional[float] = None,
        metadata: Optional[dict[str, Any]] = None,
    ) -> dict:
        query = """
            INSERT INTO chat_messages (session_id, role, content, tokens_used, latency_ms, metadata)
            VALUES ($1, $2, $3, $4, $5, $6)
            RETURNING *
        """
        async with self._pool.acquire() as conn:
            row = await conn.fetchrow(
                query,
                session_id,
                role,
                content,
                tokens_used,
                latency_ms,
                metadata or {},
            )
        return dict(row)

    async def get_messages(
        self,
        session_id: str,
        limit: int,
        offset: int = 0,
        before_id: Optional[str] = None,
    ) -> tuple[list[dict], int]:
        """Get messages with optional cursor-based pagination.

        Args:
            session_id: The session to get messages from
            limit: Maximum number of messages to return
            offset: Offset for pagination (ignored if before_id is provided)
            before_id: Return messages older than this message ID (cursor-based)
        """
        count_query = "SELECT COUNT(*) FROM chat_messages WHERE session_id = $1"

        if before_id:
            # Cursor-based pagination: get messages older than the specified message
            query = """
                SELECT * FROM chat_messages
                WHERE session_id = $1
                  AND created_at < (SELECT created_at FROM chat_messages WHERE id = $3)
                ORDER BY created_at DESC
                LIMIT $2
            """
            async with self._pool.acquire() as conn:
                total = await conn.fetchval(count_query, session_id)
                rows = await conn.fetch(query, session_id, limit, before_id)
            # Reverse to maintain chronological order
            return [dict(r) for r in reversed(rows)], int(total)
        else:
            # Offset-based pagination
            query = """
                SELECT * FROM chat_messages
                WHERE session_id = $1
                ORDER BY created_at ASC
                LIMIT $2 OFFSET $3
            """
            async with self._pool.acquire() as conn:
                total = await conn.fetchval(count_query, session_id)
                rows = await conn.fetch(query, session_id, limit, offset)
            return [dict(r) for r in rows], int(total)
