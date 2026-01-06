"""Core chat data models."""

from datetime import datetime
from typing import Any, Optional
import uuid

from pydantic import BaseModel, Field


class ChatSession(BaseModel):
    """Chat session."""

    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    user_id: str
    title: str = "新对话"
    context_data: dict[str, Any] = Field(default_factory=dict)
    metadata: dict[str, Any] = Field(default_factory=dict)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)


class ChatMessage(BaseModel):
    """Chat message."""

    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    session_id: str
    role: str
    content: str
    tokens_used: Optional[int] = None
    latency_ms: Optional[float] = None
    metadata: dict[str, Any] = Field(default_factory=dict)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
