"""API request models."""

from typing import Any, Optional

from pydantic import BaseModel, Field


class CreateSessionRequest(BaseModel):
    """Create session request."""

    user_id: str = Field(..., min_length=1)
    title: Optional[str] = Field(default="新对话", max_length=500)
    context: Optional[dict[str, Any]] = Field(default_factory=dict)


class UpdateSessionRequest(BaseModel):
    """Update session request."""

    title: Optional[str] = Field(default=None, max_length=500)
    context: Optional[dict[str, Any]] = Field(default=None)


class SendMessageRequest(BaseModel):
    """Send message request."""

    content: str = Field(..., min_length=1, max_length=32000)
    stream: bool = Field(default=True)
    context: Optional[dict[str, Any]] = Field(default=None)
    file_ids: Optional[list[str]] = Field(
        default=None,
        description="List of uploaded file IDs to attach to the message (for multimodal support)"
    )
