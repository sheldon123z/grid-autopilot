"""
Agent Event Stream Models

Defines event types for Server-Sent Events (SSE) streaming.
"""

import json
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Optional, Union


class EventType(str, Enum):
    """Agent event types for SSE streaming"""

    # Status events
    STATUS = "status"  # Agent status change
    PROGRESS = "progress"  # Progress update

    # Execution events
    TOOL_CALL = "tool_call"  # Tool invocation started
    TOOL_RESULT = "tool_result"  # Tool execution completed

    # Output events
    CARD = "card"  # Card generated
    MESSAGE = "message"  # Text message chunk
    THINKING = "thinking"  # Agent thinking process

    # Control events
    CONFIRMATION_REQUIRED = "confirmation_required"  # User confirmation needed
    ERROR = "error"  # Error occurred
    DONE = "done"  # Execution complete


@dataclass
class AgentEvent:
    """Base agent event"""

    event_type: EventType
    timestamp: str = field(default_factory=lambda: datetime.now().isoformat())
    execution_id: Optional[str] = None
    session_id: Optional[str] = None

    def to_dict(self) -> dict:
        """Convert to dictionary"""
        return {
            "event_type": self.event_type.value,
            "timestamp": self.timestamp,
            "execution_id": self.execution_id,
            "session_id": self.session_id,
        }

    def to_sse(self) -> str:
        """Convert to SSE format"""
        data = json.dumps(self.to_dict(), ensure_ascii=False)
        return f"event: {self.event_type.value}\ndata: {data}\n\n"


@dataclass
class StatusEvent(AgentEvent):
    """Agent status change event"""

    event_type: EventType = EventType.STATUS
    status: str = "idle"  # idle, routing, planning, executing, etc.
    message: str = ""

    def to_dict(self) -> dict:
        base = super().to_dict()
        base.update(
            {
                "status": self.status,
                "message": self.message,
            }
        )
        return base


@dataclass
class ProgressEvent(AgentEvent):
    """Execution progress event"""

    event_type: EventType = EventType.PROGRESS
    current_step: int = 0
    total_steps: int = 0
    step_title: str = ""
    percentage: float = 0.0

    def to_dict(self) -> dict:
        base = super().to_dict()
        base.update(
            {
                "current_step": self.current_step,
                "total_steps": self.total_steps,
                "step_title": self.step_title,
                "percentage": self.percentage,
            }
        )
        return base


@dataclass
class ToolCallEvent(AgentEvent):
    """Tool call started event"""

    event_type: EventType = EventType.TOOL_CALL
    tool_name: str = ""
    tool_params: dict = field(default_factory=dict)
    tool_call_id: str = ""

    def to_dict(self) -> dict:
        base = super().to_dict()
        base.update(
            {
                "tool_name": self.tool_name,
                "tool_params": self.tool_params,
                "tool_call_id": self.tool_call_id,
            }
        )
        return base


@dataclass
class ToolResultEvent(AgentEvent):
    """Tool execution result event"""

    event_type: EventType = EventType.TOOL_RESULT
    tool_call_id: str = ""
    tool_name: str = ""
    success: bool = True
    result_summary: str = ""
    duration_ms: int = 0
    data: Optional[Any] = None

    def to_dict(self) -> dict:
        base = super().to_dict()
        base.update(
            {
                "tool_call_id": self.tool_call_id,
                "tool_name": self.tool_name,
                "success": self.success,
                "result_summary": self.result_summary,
                "duration_ms": self.duration_ms,
                "data": self.data,
            }
        )
        return base


@dataclass
class CardEvent(AgentEvent):
    """Card generated event"""

    event_type: EventType = EventType.CARD
    card_id: str = ""
    card_type: str = ""
    title: str = ""
    content: dict = field(default_factory=dict)
    actions: list = field(default_factory=list)

    def to_dict(self) -> dict:
        base = super().to_dict()
        base.update(
            {
                "card_id": self.card_id,
                "card_type": self.card_type,
                "title": self.title,
                "content": self.content,
                "actions": self.actions,
            }
        )
        return base


@dataclass
class MessageEvent(AgentEvent):
    """Text message event (for streaming)"""

    event_type: EventType = EventType.MESSAGE
    content: str = ""
    role: str = "assistant"
    is_partial: bool = False  # True for streaming chunks

    def to_dict(self) -> dict:
        base = super().to_dict()
        base.update(
            {
                "content": self.content,
                "role": self.role,
                "is_partial": self.is_partial,
            }
        )
        return base


@dataclass
class ThinkingEvent(AgentEvent):
    """Agent thinking process event"""

    event_type: EventType = EventType.THINKING
    thought: str = ""
    phase: str = ""  # routing, planning, executing, observing

    def to_dict(self) -> dict:
        base = super().to_dict()
        base.update(
            {
                "thought": self.thought,
                "phase": self.phase,
            }
        )
        return base


@dataclass
class ConfirmationRequiredEvent(AgentEvent):
    """User confirmation required event"""

    event_type: EventType = EventType.CONFIRMATION_REQUIRED
    confirmation_id: str = ""
    message: str = ""
    details: dict = field(default_factory=dict)
    options: list = field(
        default_factory=lambda: [
            {"id": "confirm", "label": "确认", "style": "primary"},
            {"id": "cancel", "label": "取消", "style": "secondary"},
        ]
    )

    def to_dict(self) -> dict:
        base = super().to_dict()
        base.update(
            {
                "confirmation_id": self.confirmation_id,
                "message": self.message,
                "details": self.details,
                "options": self.options,
            }
        )
        return base


@dataclass
class ErrorEvent(AgentEvent):
    """Error event"""

    event_type: EventType = EventType.ERROR
    error_code: str = "UNKNOWN_ERROR"
    error_message: str = ""
    recoverable: bool = True
    retry_action: Optional[str] = None

    def to_dict(self) -> dict:
        base = super().to_dict()
        base.update(
            {
                "error_code": self.error_code,
                "error_message": self.error_message,
                "recoverable": self.recoverable,
                "retry_action": self.retry_action,
            }
        )
        return base


@dataclass
class DoneEvent(AgentEvent):
    """Execution complete event"""

    event_type: EventType = EventType.DONE
    success: bool = True
    summary: str = ""
    cards_count: int = 0
    execution_time_ms: int = 0

    def to_dict(self) -> dict:
        base = super().to_dict()
        base.update(
            {
                "success": self.success,
                "summary": self.summary,
                "cards_count": self.cards_count,
                "execution_time_ms": self.execution_time_ms,
            }
        )
        return base


# Type alias for all event types
AnyEvent = Union[
    StatusEvent,
    ProgressEvent,
    ToolCallEvent,
    ToolResultEvent,
    CardEvent,
    MessageEvent,
    ThinkingEvent,
    ConfirmationRequiredEvent,
    ErrorEvent,
    DoneEvent,
]


def create_event(event_type: EventType, **kwargs) -> AgentEvent:
    """Factory function to create events"""
    event_classes = {
        EventType.STATUS: StatusEvent,
        EventType.PROGRESS: ProgressEvent,
        EventType.TOOL_CALL: ToolCallEvent,
        EventType.TOOL_RESULT: ToolResultEvent,
        EventType.CARD: CardEvent,
        EventType.MESSAGE: MessageEvent,
        EventType.THINKING: ThinkingEvent,
        EventType.CONFIRMATION_REQUIRED: ConfirmationRequiredEvent,
        EventType.ERROR: ErrorEvent,
        EventType.DONE: DoneEvent,
    }

    event_class = event_classes.get(event_type, AgentEvent)
    return event_class(**kwargs)
