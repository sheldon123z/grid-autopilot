"""Execution models for background task tracking."""

from enum import Enum
from typing import Any, Optional

from pydantic import BaseModel, Field


class ExecutionSource(str, Enum):
    """Origin of an execution."""

    CHAT_AGENT = "chat-agent"
    AUTOPILOT = "autopilot"


class ExecutionProgress(BaseModel):
    """Progress information for an execution."""

    percentage: float = Field(default=0.0, ge=0.0, le=100.0)
    current_step: Optional[int] = None
    total_steps: Optional[int] = None
    step_title: Optional[str] = None


class ExecutionSummary(BaseModel):
    """Summary information for an execution."""

    execution_id: str
    session_id: str
    user_id: str
    source: ExecutionSource
    source_ref: Optional[str] = None
    title: Optional[str] = None
    status: str
    created_at: str
    updated_at: str
    completed_at: Optional[str] = None
    progress: Optional[ExecutionProgress] = None


class ExecutionDetail(BaseModel):
    """Detailed execution information."""

    summary: ExecutionSummary
    cards: list[dict] = Field(default_factory=list)
    errors: list[str] = Field(default_factory=list)
    final_response: Optional[str] = None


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
