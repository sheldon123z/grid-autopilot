"""API request models."""

from typing import Any, Optional

from pydantic import BaseModel, Field


class CreateSessionRequest(BaseModel):
    """Create session request."""

    user_id: str = Field(..., min_length=1)
    title: str | None = Field(default="新对话", max_length=500)
    context: dict[str, Any] | None = Field(default_factory=dict)


class UpdateSessionRequest(BaseModel):
    """Update session request."""

    title: str | None = Field(default=None, max_length=500)
    context: dict[str, Any] | None = Field(default=None)


class SendMessageRequest(BaseModel):
    """Send message request."""

    content: str = Field(..., min_length=1, max_length=32000)
    stream: bool = Field(default=True)
    context: dict[str, Any] | None = Field(default=None)
    file_ids: list[str] | None = Field(
        default=None,
        description="List of uploaded file IDs to attach to the message (for multimodal support)",
    )
