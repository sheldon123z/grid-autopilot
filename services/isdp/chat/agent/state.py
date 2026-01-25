"""
Chat Agent State Definitions

LangGraph-compatible state types for the chat-driven agent system.
"""

from datetime import datetime
from enum import Enum
from typing import Annotated, Any, Literal, Optional
from uuid import uuid4

from langgraph.graph.message import AnyMessage, add_messages
from pydantic import BaseModel, Field
from typing_extensions import TypedDict


class ModuleType(str, Enum):
    """Target module for routing"""

    GMCP = "gmcp"
    ISDP = "isdp"
    FCDS = "fcds"


class TaskType(str, Enum):
    """Task classification"""

    QUERY = "query"
    DIAGNOSIS = "diagnosis"
    ACTION = "action"
    REPORT = "report"
    TICKET = "ticket"


class RiskLevel(str, Enum):
    """Risk level classification"""

    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class ExecutionStatus(str, Enum):
    """Execution status"""

    IDLE = "idle"
    ROUTING = "routing"
    PLANNING = "planning"
    EXECUTING = "executing"
    OBSERVING = "observing"
    CONFIRMING = "confirming"
    FORMATTING = "formatting"
    DELIVERING = "delivering"
    COMPLETED = "completed"
    FAILED = "failed"
    PAUSED = "paused"
    CANCELLED = "cancelled"


class TaskDefinition(BaseModel):
    """Task definition from routing"""

    module: ModuleType
    task_type: TaskType
    sub_module: str
    intent: str
    entities: list[str] = Field(default_factory=list)
    requires_planning: bool = True
    suggested_tools: list[str] = Field(default_factory=list)
    risk_level: RiskLevel = RiskLevel.LOW

    @classmethod
    def from_routing(cls, routing_result: dict[str, Any]) -> "TaskDefinition":
        """Create TaskDefinition from LLM routing result"""
        return cls(
            module=ModuleType(routing_result.get("module", "isdp").lower()),
            task_type=TaskType(routing_result.get("task_type", "query").lower()),
            sub_module=routing_result.get("sub_module", ""),
            intent=routing_result.get("intent", ""),
            entities=routing_result.get("entities", []),
            requires_planning=routing_result.get("requires_planning", True),
            suggested_tools=routing_result.get("suggested_tools", []),
            risk_level=RiskLevel(routing_result.get("risk_level", "low").lower()),
        )


class ToolCall(BaseModel):
    """Tool invocation definition"""

    id: str = Field(default_factory=lambda: str(uuid4()))
    name: str
    params: dict[str, Any] = Field(default_factory=dict)
    requires_confirmation: bool = False


class ToolResult(BaseModel):
    """Tool execution result"""

    tool_call_id: str
    tool: str
    success: bool
    data: Optional[Any] = None
    error: Optional[str] = None
    duration_ms: Optional[int] = None
    timestamp: str = Field(default_factory=lambda: datetime.now().isoformat())


class PlanStep(BaseModel):
    """Execution plan step"""

    step_id: str
    phase: str
    title: str
    description: str
    tools: list[ToolCall] = Field(default_factory=list)
    status: Literal["pending", "in_progress", "completed", "failed", "skipped"] = "pending"
    requires_confirmation: bool = False
    estimated_duration_seconds: Optional[int] = None


class ExecutionPlan(BaseModel):
    """Complete execution plan"""

    plan_id: str = Field(default_factory=lambda: str(uuid4()))
    steps: list[PlanStep] = Field(default_factory=list)
    total_estimated_duration_seconds: Optional[int] = None
    created_at: str = Field(default_factory=lambda: datetime.now().isoformat())

    @classmethod
    def from_llm_response(cls, response: dict[str, Any]) -> "ExecutionPlan":
        """Create ExecutionPlan from LLM response"""
        steps = []
        for i, step_data in enumerate(response.get("steps", [])):
            tool_calls = [
                ToolCall(
                    name=t.get("name", ""),
                    params=t.get("params", {}),
                    requires_confirmation=t.get("requires_confirmation", False),
                )
                for t in step_data.get("tools", [])
            ]
            steps.append(
                PlanStep(
                    step_id=step_data.get("step_id", f"step_{i+1}"),
                    phase=step_data.get("phase", "EXECUTION"),
                    title=step_data.get("title", f"Step {i+1}"),
                    description=step_data.get("description", ""),
                    tools=tool_calls,
                    requires_confirmation=step_data.get("requires_confirmation", False),
                    estimated_duration_seconds=step_data.get("estimated_duration_seconds"),
                )
            )

        return cls(
            steps=steps,
            total_estimated_duration_seconds=response.get("total_estimated_duration_seconds"),
        )


class CardAction(BaseModel):
    """UI card action button"""

    label: str
    action: str
    params: dict[str, Any] = Field(default_factory=dict)


class CardData(BaseModel):
    """UI card data structure"""

    card_id: str = Field(default_factory=lambda: str(uuid4()))
    card_type: str
    title: str
    content: dict[str, Any] = Field(default_factory=dict)
    actions: list[CardAction] = Field(default_factory=list)
    timestamp: str = Field(default_factory=lambda: datetime.now().isoformat())

    @classmethod
    def parse_list(cls, data: list[dict[str, Any]]) -> list["CardData"]:
        """Parse list of card data from LLM response"""
        return [cls(**card) for card in data]


# Custom reducers for list fields
def add_tool_results(existing: list[ToolResult], new: list[ToolResult]) -> list[ToolResult]:
    """Reducer to append tool results"""
    if existing is None:
        existing = []
    if new is None:
        return existing
    return existing + new


def add_cards(existing: list[CardData], new: list[CardData]) -> list[CardData]:
    """Reducer to append cards"""
    if existing is None:
        existing = []
    if new is None:
        return existing
    return existing + new


def add_errors(existing: list[str], new: list[str]) -> list[str]:
    """Reducer to append errors"""
    if existing is None:
        existing = []
    if new is None:
        return existing
    return existing + new


class ChatAgentState(TypedDict, total=False):
    """
    LangGraph Agent State for Chat-Driven Agent

    This state flows through the agent graph:
    route → plan → execute → observe → format → deliver
    """

    # Session info
    session_id: str
    user_id: str
    execution_id: str

    # Messages (LangGraph managed)
    messages: Annotated[list[AnyMessage], add_messages]

    # Task definition (from routing)
    task: Optional[TaskDefinition]

    # Execution plan
    plan: Optional[ExecutionPlan]
    current_step_index: int

    # Tool execution
    tool_calls: list[ToolCall]
    tool_results: Annotated[list[ToolResult], add_tool_results]

    # Control flow
    status: ExecutionStatus
    next_action: (
        str  # "route" | "plan" | "execute" | "observe" | "confirm" | "format" | "deliver" | "end"
    )
    requires_confirmation: bool
    user_confirmed: bool

    # Output
    cards: Annotated[list[CardData], add_cards]
    final_response: Optional[str]

    # Error handling
    errors: Annotated[list[str], add_errors]
    retry_count: int
    max_retries: int

    # Timestamps
    created_at: str
    updated_at: str


def create_initial_chat_state(
    session_id: str,
    user_id: str = "anonymous",
    max_retries: int = 3,
) -> ChatAgentState:
    """Create initial chat agent state"""
    now = datetime.now().isoformat()
    return ChatAgentState(
        session_id=session_id,
        user_id=user_id,
        execution_id=str(uuid4()),
        messages=[],
        task=None,
        plan=None,
        current_step_index=0,
        tool_calls=[],
        tool_results=[],
        status=ExecutionStatus.IDLE,
        next_action="route",
        requires_confirmation=False,
        user_confirmed=False,
        cards=[],
        final_response=None,
        errors=[],
        retry_count=0,
        max_retries=max_retries,
        created_at=now,
        updated_at=now,
    )
