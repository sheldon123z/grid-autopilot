"""
Frontend Agent Interaction

Handles quick actions, card actions, and event streaming for the chat UI.
"""

from services.isdp.chat.agent.frontend.quick_actions import (
    QuickAction,
    QuickActionRegistry,
    get_quick_action_registry,
)
from services.isdp.chat.agent.frontend.card_actions import (
    CardActionHandler,
    CardActionRegistry,
    get_card_action_registry,
)
from services.isdp.chat.agent.frontend.events import (
    AgentEvent,
    EventType,
    StatusEvent,
    ProgressEvent,
    ToolCallEvent,
    ToolResultEvent,
    CardEvent,
    MessageEvent,
    ErrorEvent,
    DoneEvent,
)

__all__ = [
    # Quick actions
    "QuickAction",
    "QuickActionRegistry",
    "get_quick_action_registry",
    # Card actions
    "CardActionHandler",
    "CardActionRegistry",
    "get_card_action_registry",
    # Events
    "AgentEvent",
    "EventType",
    "StatusEvent",
    "ProgressEvent",
    "ToolCallEvent",
    "ToolResultEvent",
    "CardEvent",
    "MessageEvent",
    "ErrorEvent",
    "DoneEvent",
]
