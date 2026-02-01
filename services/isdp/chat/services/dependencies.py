"""Dependency helpers for chat service."""

from typing import Optional, Union

from .chat_service import ChatService
from .feedback_service import FeedbackService
from .llm_client import LLMEngineClient, UnifiedLLMClient

_chat_service: ChatService | None = None
_llm_client: LLMEngineClient | UnifiedLLMClient | None = None
_feedback_service: FeedbackService | None = None


def set_chat_service(service: ChatService) -> None:
    global _chat_service
    _chat_service = service


def get_chat_service() -> ChatService:
    if _chat_service is None:
        raise RuntimeError("Chat service not initialized")
    return _chat_service


def set_llm_client(client: LLMEngineClient | UnifiedLLMClient) -> None:
    global _llm_client
    _llm_client = client


def get_llm_client() -> LLMEngineClient | UnifiedLLMClient | None:
    return _llm_client


def set_feedback_service(service: FeedbackService) -> None:
    global _feedback_service
    _feedback_service = service


def get_feedback_service() -> FeedbackService:
    if _feedback_service is None:
        raise RuntimeError("Feedback service not initialized")
    return _feedback_service
