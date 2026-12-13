"""Execution models for background task tracking."""

from enum import Enum, StrEnum
from typing import Any, Optional

from pydantic import BaseModel, Field


class ExecutionSource(StrEnum):
    """Origin of an execution."""

    CHAT_AGENT = "chat-agent"
    AUTOPILOT = "autopilot"


class ExecutionProgress(BaseModel):
    """Progress information for an execution."""

    percentage: float = Field(default=0.0, ge=0.0, le=100.0)
    current_step: int | None = None
    total_steps: int | None = None
    step_title: str | None = None


class ExecutionSummary(BaseModel):
    """Summary information for an execution."""

    execution_id: str
    session_id: str
    user_id: str
    source: ExecutionSource
    source_ref: str | None = None
    title: str | None = None
    status: str
    created_at: str
    updated_at: str
    completed_at: str | None = None
    progress: ExecutionProgress | None = None


class ExecutionDetail(BaseModel):
    """Detailed execution information."""

    summary: ExecutionSummary
    cards: list[dict] = Field(default_factory=list)
    errors: list[str] = Field(default_factory=list)
    final_response: str | None = None


class ExecutionEventRecord(BaseModel):
    """Recorded execution event."""

    cursor: int
    event_type: str
    timestamp: str
    data: dict[str, Any] = Field(default_factory=dict)


class ExecutionEventBatch(BaseModel):
    """Event batch response."""

    events: list[ExecutionEventRecord] = Field(default_factory=list)
    next_cursor: int = 0
