"""
Chat-Driven Agent System

This module provides the LangGraph-based agent orchestration for the chat service,
enabling users to interact with GMCP, ISDP, and FCDS services through natural language.
"""

from services.isdp.chat.agent.state import (
    ChatAgentState,
    ExecutionPlan,
    PlanStep,
    ToolCall,
    ToolResult,
    CardData,
    TaskDefinition,
    ModuleType,
    TaskType,
    RiskLevel,
    ExecutionStatus,
    create_initial_chat_state,
)
from services.isdp.chat.agent.orchestrator import (
    ChatAgentOrchestrator,
    create_chat_agent_graph,
)
from services.isdp.chat.agent.router import (
    RouterAgent,
    RoutingResult,
)
from services.isdp.chat.agent.frontend import (
    QuickAction,
    QuickActionRegistry,
    get_quick_action_registry,
    CardActionHandler,
    CardActionRegistry,
    get_card_action_registry,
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
    # State
    "ChatAgentState",
    "ExecutionPlan",
    "PlanStep",
    "ToolCall",
    "ToolResult",
    "CardData",
    "TaskDefinition",
    "ModuleType",
    "TaskType",
    "RiskLevel",
    "ExecutionStatus",
    "create_initial_chat_state",
    # Orchestrator
    "ChatAgentOrchestrator",
    "create_chat_agent_graph",
    # Router
    "RouterAgent",
    "RoutingResult",
    # Frontend Interaction
    "QuickAction",
    "QuickActionRegistry",
    "get_quick_action_registry",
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
