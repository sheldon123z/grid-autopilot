"""Chat service core logic."""

from datetime import datetime
from typing import Any, AsyncGenerator, Optional, Union

from ..config import ServiceSettings
from ..repositories.message_repository import MessageRepository
from ..repositories.session_repository import SessionRepository
from .context_injector import ContextInjector
from .llm_client import LLMEngineClient, UnifiedLLMClient


class ChatService:
    """Core chat service."""

    def __init__(
        self,
        settings: ServiceSettings,
        session_repo: SessionRepository,
        message_repo: MessageRepository,
        llm_client: Union[LLMEngineClient, UnifiedLLMClient],
    ) -> None:
        self._settings = settings
        self._session_repo = session_repo
        self._message_repo = message_repo
        self._llm_client = llm_client
        self._context_injector = ContextInjector()

    async def create_session(self, user_id: str, title: str, context: dict[str, Any]) -> dict:
        return await self._session_repo.create_session(user_id, title, context)

    async def list_sessions(
        self, user_id: str, page: int, page_size: int
    ) -> tuple[list[dict], int]:
        return await self._session_repo.list_sessions(user_id, page, page_size)

    async def get_session(self, session_id: str) -> Optional[dict]:
        return await self._session_repo.get_session(session_id)

    async def update_session(
        self,
        session_id: str,
        title: Optional[str] = None,
        context: Optional[dict[str, Any]] = None,
    ) -> Optional[dict]:
        return await self._session_repo.update_session(
            session_id, title=title, context_data=context
        )

    async def delete_session(self, session_id: str) -> None:
        await self._session_repo.delete_session(session_id)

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
        return await self._message_repo.get_messages(
            session_id, limit, offset, before_id
        )

    async def send_message_stream(
        self,
        session_id: str,
        content: str,
        context_override: Optional[dict[str, Any]] = None,
    ) -> AsyncGenerator[str, None]:
        session = await self._session_repo.get_session(session_id)
        if not session:
            raise ValueError("Session not found")

        context_data = dict(session.get("context_data") or {})
        if context_override:
            context_data.update(context_override)

        history, _ = await self._message_repo.get_messages(
            session_id,
            limit=self._settings.max_history_messages,
            offset=0,
        )

        messages = self._context_injector.build_messages(
            context_data=context_data,
            history=history,
            new_message=content,
            default_prompt=self._settings.default_system_prompt,
        )

        start_time = datetime.utcnow()
        await self._message_repo.create_message(session_id, "user", content)
        await self._session_repo.touch_session(session_id)

        assistant_chunks: list[str] = []

        async for chunk in self._llm_client.chat_completion_stream(messages):
            if chunk.get("done"):
                break
            token = self._llm_client.extract_content(chunk)
            if token:
                assistant_chunks.append(token)
                yield token

        assistant_content = "".join(assistant_chunks).strip()
        latency_ms = (datetime.utcnow() - start_time).total_seconds() * 1000.0

        if assistant_content:
            await self._message_repo.create_message(
                session_id,
                "assistant",
                assistant_content,
                latency_ms=latency_ms,
            )
        await self._session_repo.touch_session(session_id)

    async def send_message(
        self,
        session_id: str,
        content: str,
        context_override: Optional[dict[str, Any]] = None,
    ) -> dict[str, Any]:
        session = await self._session_repo.get_session(session_id)
        if not session:
            raise ValueError("Session not found")

        context_data = dict(session.get("context_data") or {})
        if context_override:
            context_data.update(context_override)

        history, _ = await self._message_repo.get_messages(
            session_id,
            limit=self._settings.max_history_messages,
            offset=0,
        )

        messages = self._context_injector.build_messages(
            context_data=context_data,
            history=history,
            new_message=content,
            default_prompt=self._settings.default_system_prompt,
        )

        await self._message_repo.create_message(session_id, "user", content)
        await self._session_repo.touch_session(session_id)

        response = await self._llm_client.chat_completion(messages)
        assistant_content = self._llm_client.extract_content(response) or ""
        created = await self._message_repo.create_message(
            session_id,
            "assistant",
            assistant_content,
        )
        await self._session_repo.touch_session(session_id)

        return created
