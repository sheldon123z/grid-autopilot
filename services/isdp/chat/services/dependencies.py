"""Dependency helpers for chat service."""

from typing import Optional, Union

from fastapi import Header, Request

from .chat_service import ChatService
from .feedback_service import FeedbackService
from .llm_client import LLMEngineClient, UnifiedLLMClient

_chat_service: Optional[ChatService] = None
_llm_client: Optional[Union[LLMEngineClient, UnifiedLLMClient]] = None
_feedback_service: Optional[FeedbackService] = None


def set_chat_service(service: ChatService) -> None:
    global _chat_service
    _chat_service = service


def get_chat_service() -> ChatService:
    if _chat_service is None:
        raise RuntimeError("Chat service not initialized")
    return _chat_service


def set_llm_client(client: Union[LLMEngineClient, UnifiedLLMClient]) -> None:
    global _llm_client
    _llm_client = client


def get_llm_client() -> Optional[Union[LLMEngineClient, UnifiedLLMClient]]:
    return _llm_client


def set_feedback_service(service: FeedbackService) -> None:
    global _feedback_service
    _feedback_service = service


def get_feedback_service() -> FeedbackService:
    if _feedback_service is None:
        raise RuntimeError("Feedback service not initialized")
    return _feedback_service


async def get_current_user_id(
    request: Request,
    x_user_id: Optional[str] = Header(None, alias="X-User-ID"),
) -> Optional[str]:
    """
    Get current user ID from request context.

    Priority:
    1. X-User-ID header (for internal service calls)
    2. request.state.user (set by auth middleware)
    3. None (anonymous)

    This is an optional dependency - returns None for unauthenticated requests.
    """
    # Try header first (for metrics/telemetry that may not have full auth)
    if x_user_id:
        return x_user_id

    # Try auth middleware state
    if hasattr(request.state, "user") and request.state.user:
        user = request.state.user
        if hasattr(user, "id"):
            return str(user.id)
        if isinstance(user, dict) and "id" in user:
            return str(user["id"])

    return None
