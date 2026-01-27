"""API response models."""

from datetime import datetime
from typing import Any, Optional

from pydantic import BaseModel


class SessionResponse(BaseModel):
    """Session response."""

    id: str
    user_id: str
    title: str
    context_data: dict[str, Any]
    message_count: int
    created_at: datetime
    updated_at: datetime


class MessageResponse(BaseModel):
    """Message response."""

    id: str
    session_id: str
    role: str
    content: str
    tokens_used: Optional[int]
    latency_ms: Optional[float]
    metadata: dict[str, Any]
    created_at: datetime


class SessionListResponse(BaseModel):
    """Session list response."""

    sessions: list[SessionResponse]
    total: int
    page: int
    page_size: int


class MessageListResponse(BaseModel):
    """Message list response."""

    messages: list[MessageResponse]
    total: int
    has_more: bool


class ModelCapabilities(BaseModel):
    """Model capabilities information."""

    vision: bool = False
    streaming: bool = True
    function_calling: bool = False
    json_mode: bool = False
    max_context_length: int = 4096


class CapabilitiesResponse(BaseModel):
    """Response for model capabilities endpoint."""

    provider: str
    model: str
    capabilities: ModelCapabilities
