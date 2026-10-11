"""API routes for chat service."""

import json
import sys
from pathlib import Path
from typing import Any, Optional

# Add shared module paths
sys.path.insert(0, str((Path(__file__).parents[5] / "shared").resolve()))

from auth import TokenData, get_current_user_with_org
from fastapi import APIRouter, Depends, HTTPException, Query
from sse_starlette.sse import EventSourceResponse
from telemetry import add_span_attribute

from ...models.requests import (CreateSessionRequest, SendMessageRequest,
                                UpdateSessionRequest)
from ...models.responses import (MessageListResponse, MessageResponse,
                                 SessionListResponse, SessionResponse)
from ...services.chat_service import ChatService
from ...services.dependencies import get_chat_service

router = APIRouter(prefix="/api/v1/chat", tags=["chat"])


def _session_to_response(session: dict, message_count: int = 0) -> SessionResponse:
    return SessionResponse(
        id=str(session["id"]),
        user_id=session["user_id"],
        title=session["title"],
        context_data=session.get("context_data") or {},
        message_count=message_count,
        created_at=session["created_at"],
        updated_at=session["updated_at"],
    )


def _message_to_response(message: dict) -> MessageResponse:
    return MessageResponse(
        id=str(message["id"]),
        session_id=str(message["session_id"]),
        role=message["role"],
        content=message["content"],
        tokens_used=message.get("tokens_used"),
        latency_ms=message.get("latency_ms"),
        metadata=message.get("metadata") or {},
        created_at=message["created_at"],
    )


@router.post("/sessions", response_model=SessionResponse)
async def create_session(
    request: CreateSessionRequest,
    current_user: TokenData = Depends(get_current_user_with_org),
    service: ChatService = Depends(get_chat_service),
) -> SessionResponse:
    add_span_attribute("user_id", current_user.user_id)
    add_span_attribute("organization_id", str(current_user.organization_id))

    session = await service.create_session(
        user_id=request.user_id,
        title=request.title or "新对话",
        context=request.context or {},
    )
    return _session_to_response(session, message_count=0)


@router.get("/sessions", response_model=SessionListResponse)
async def list_sessions(
    current_user: TokenData = Depends(get_current_user_with_org),
    service: ChatService = Depends(get_chat_service),
    user_id: str = Query(..., min_length=1),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
) -> SessionListResponse:
    add_span_attribute("user_id", current_user.user_id)
    add_span_attribute("organization_id", str(current_user.organization_id))

    sessions, total = await service.list_sessions(user_id, page, page_size)
    return SessionListResponse(
        sessions=[_session_to_response(s, s.get("message_count", 0)) for s in sessions],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get("/sessions/{session_id}", response_model=SessionResponse)
async def get_session(
    session_id: str,
    current_user: TokenData = Depends(get_current_user_with_org),
    service: ChatService = Depends(get_chat_service),
) -> SessionResponse:
    add_span_attribute("user_id", current_user.user_id)
    add_span_attribute("organization_id", str(current_user.organization_id))

    session = await service.get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    return _session_to_response(session, message_count=0)


@router.patch("/sessions/{session_id}", response_model=SessionResponse)
async def update_session(
    session_id: str,
    request: UpdateSessionRequest,
    current_user: TokenData = Depends(get_current_user_with_org),
    service: ChatService = Depends(get_chat_service),
) -> SessionResponse:
    add_span_attribute("user_id", current_user.user_id)
    add_span_attribute("organization_id", str(current_user.organization_id))

    session = await service.update_session(
        session_id,
        title=request.title,
        context=request.context,
    )
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    return _session_to_response(session, message_count=0)


@router.delete("/sessions/{session_id}")
async def delete_session(
    session_id: str,
    current_user: TokenData = Depends(get_current_user_with_org),
    service: ChatService = Depends(get_chat_service),
) -> dict:
    add_span_attribute("user_id", current_user.user_id)
    add_span_attribute("organization_id", str(current_user.organization_id))

    await service.delete_session(session_id)
    return {"success": True}


@router.get("/sessions/{session_id}/messages", response_model=MessageListResponse)
async def get_messages(
    session_id: str,
    current_user: TokenData = Depends(get_current_user_with_org),
    service: ChatService = Depends(get_chat_service),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    before: str | None = Query(None, description="Cursor: return messages older than this ID"),
) -> MessageListResponse:
    """Get messages for a session with pagination.

    Supports two pagination modes:
    - Offset-based: Use `offset` parameter (default)
    - Cursor-based: Use `before` parameter (recommended for chat UIs)
    """
    add_span_attribute("user_id", current_user.user_id)
    add_span_attribute("organization_id", str(current_user.organization_id))

    messages, total = await service.get_messages(session_id, limit, offset, before_id=before)
    # For cursor-based pagination, check if there are more messages before the oldest returned
    if before:
        has_more = len(messages) == limit  # If we got full limit, likely more exist
    else:
        has_more = total > offset + limit
    return MessageListResponse(
        messages=[_message_to_response(m) for m in messages],
        total=total,
        has_more=has_more,
    )


@router.post("/sessions/{session_id}/messages")
async def send_message(
    session_id: str,
    request: SendMessageRequest,
    current_user: TokenData = Depends(get_current_user_with_org),
    service: ChatService = Depends(get_chat_service),
):
    add_span_attribute("user_id", current_user.user_id)
    add_span_attribute("organization_id", str(current_user.organization_id))

    if request.stream:

        async def event_generator() -> Any:
            try:
                async for token in service.send_message_stream(
                    session_id=session_id,
                    content=request.content,
                    context_override=request.context,
                ):
                    payload = json.dumps({"content": token}, ensure_ascii=False)
                    yield {"data": payload}
            except ValueError as exc:
                payload = json.dumps({"error": str(exc)}, ensure_ascii=False)
                yield {"data": payload}
            yield {"data": "[DONE]"}

        return EventSourceResponse(event_generator())

    message = await service.send_message(
        session_id=session_id,
        content=request.content,
        context_override=request.context,
    )
    return _message_to_response(message)
