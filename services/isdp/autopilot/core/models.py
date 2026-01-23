"""Autopilot core data models.

This module defines all data models used by the autopilot service including:
- TaskDefinition: Structured task definitions from natural language
- PlanStep: Individual steps in an execution plan
- ExecutionPlan: Complete plan for task execution
- ExecutionTrace: Tool execution trace records
- CardData: Structured data for UI card rendering
- Metrics: Cruise and session metrics
"""

from datetime import datetime
from enum import Enum
from typing import Any, Optional

from pydantic import BaseModel, Field


class TaskType(str, Enum):
    """Types of autonomous cruise tasks."""

    FULL_CRUISE = "full_cruise"
    TARGETED_CHECK = "targeted_check"
    ALARM_ANALYSIS = "alarm_analysis"
    FAULT_DIAGNOSIS = "fault_diagnosis"
    RISK_ASSESSMENT = "risk_assessment"
    TICKET_GENERATION = "ticket_generation"
    REPORT_GENERATION = "report_generation"
    EQUIPMENT_INSPECTION = "equipment_inspection"


class TaskPriority(str, Enum):
    """Task priority levels."""

    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


class RiskLevel(str, Enum):
    """Risk level classifications."""

    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"
    UNKNOWN = "unknown"


class FocusArea(str, Enum):
    """Areas of focus for cruise tasks."""

    ALARMS = "alarms"
    TICKETS = "tickets"
    EQUIPMENT_HEALTH = "equipment_health"
    ENERGY_MANAGEMENT = "energy_management"
    TOPOLOGY = "topology"
    TIME_SERIES = "time_series"
    LOGS = "logs"


class ExpectedOutput(str, Enum):
    """Expected output types from cruise tasks."""

    REPORT = "report"
    TICKET = "ticket"
    RECOMMENDATIONS = "recommendations"
    ALERT = "alert"
    DIAGNOSIS = "diagnosis"
    TIMELINE = "timeline"


class TaskScope(BaseModel):
    """Scope definition for a cruise task.

    Attributes:
        regions: Target regions/sites.
        device_types: Target device types.
        time_range: Time range for data analysis.
        equipment_ids: Specific equipment IDs to focus on.
    """

    regions: list[str] = Field(default_factory=list, description="Target regions")
    device_types: list[str] = Field(
        default_factory=list, description="Target device types"
    )
    time_range: Optional[dict[str, str]] = Field(
        default=None, description="Time range with start/end"
    )
    equipment_ids: list[str] = Field(
        default_factory=list, description="Specific equipment IDs"
    )


class TaskDefinition(BaseModel):
    """Structured task definition extracted from natural language.

    This is the output of intent parsing - a structured representation
    of what the user wants to accomplish.

    Attributes:
        id: Unique task identifier.
        task_type: Type of cruise task.
        title: Short task title.
        description: Detailed task description.
        scope: Task scope definition.
        priority: Task priority level.
        risk_level: Initial risk assessment.
        focus_areas: Areas to focus on during cruise.
        expected_outputs: Expected output types.
        constraints: Additional constraints or requirements.
        metadata: Additional metadata.
        created_at: Task creation timestamp.
    """

    id: str = Field(description="Task ID")
    task_type: TaskType = Field(description="Type of cruise task")
    title: str = Field(description="Short task title")
    description: str = Field(default="", description="Detailed description")
    scope: TaskScope = Field(default_factory=TaskScope, description="Task scope")
    priority: TaskPriority = Field(
        default=TaskPriority.MEDIUM, description="Priority level"
    )
    risk_level: RiskLevel = Field(
        default=RiskLevel.UNKNOWN, description="Initial risk level"
    )
    focus_areas: list[FocusArea] = Field(
        default_factory=list, description="Focus areas"
    )
    expected_outputs: list[ExpectedOutput] = Field(
        default_factory=list, description="Expected outputs"
    )
    constraints: dict[str, Any] = Field(
        default_factory=dict, description="Additional constraints"
    )
    metadata: dict[str, Any] = Field(default_factory=dict, description="Metadata")
    created_at: datetime = Field(default_factory=datetime.utcnow)


class PlanStepPhase(str, Enum):
    """Phases in the cruise execution pipeline."""

    DATA_FETCH = "data_fetch"
    DIAGNOSIS = "diagnosis"
    HYPOTHESIS = "hypothesis"
    VALIDATION = "validation"
    DISPOSAL = "disposal"
    REVIEW = "review"


class PlanStepStatus(str, Enum):
    """Status of a plan step."""

    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    SKIPPED = "skipped"
    FAILED = "failed"
    WAITING_CONFIRMATION = "waiting_confirmation"


class PlanStep(BaseModel):
    """A single step in an execution plan.

    Represents one action or phase in the cruise process.

    Attributes:
        step_id: Unique step identifier.
        phase: Phase of execution.
        title: Step title.
        description: Step description.
        tools: Tools to be invoked.
        dependencies: IDs of dependent steps.
        estimated_duration_seconds: Estimated duration.
        can_skip: Whether step can be skipped.
        requires_confirmation: Whether user confirmation is needed.
        status: Current step status.
        result: Step execution result.
        started_at: When step started.
        completed_at: When step completed.
    """

    step_id: int = Field(description="Step ID (1-indexed)")
    phase: PlanStepPhase = Field(description="Execution phase")
    title: str = Field(description="Step title")
    description: str = Field(default="", description="Step description")
    tools: list[str] = Field(default_factory=list, description="Tools to invoke")
    dependencies: list[int] = Field(
        default_factory=list, description="Dependent step IDs"
    )
    estimated_duration_seconds: int = Field(default=60, description="Estimated duration")
    can_skip: bool = Field(default=False, description="Can be skipped")
    requires_confirmation: bool = Field(default=False, description="Needs confirmation")
    status: PlanStepStatus = Field(
        default=PlanStepStatus.PENDING, description="Current status"
    )
    result: Optional[dict[str, Any]] = Field(default=None, description="Step result")
    started_at: Optional[datetime] = Field(default=None)
    completed_at: Optional[datetime] = Field(default=None)


class ExecutionPlan(BaseModel):
    """Complete execution plan for a cruise task.

    Attributes:
        plan_id: Unique plan identifier.
        task_id: Associated task ID.
        steps: List of execution steps.
        total_estimated_duration_seconds: Total estimated duration.
        current_step: Currently executing step (1-indexed).
        status: Overall plan status.
        created_at: Plan creation timestamp.
        updated_at: Last update timestamp.
        metadata: Additional metadata.
    """

    plan_id: str = Field(description="Plan ID")
    task_id: str = Field(description="Associated task ID")
    steps: list[PlanStep] = Field(default_factory=list, description="Execution steps")
    total_estimated_duration_seconds: int = Field(default=0)
    current_step: int = Field(default=0, description="Current step (0 = not started)")
    status: str = Field(default="pending", description="Plan status")
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    metadata: dict[str, Any] = Field(default_factory=dict)


class ExecutionStatus(str, Enum):
    """Status of a tool execution."""

    PENDING = "pending"
    RUNNING = "running"
    SUCCESS = "success"
    FAILURE = "failure"
    TIMEOUT = "timeout"
    CANCELLED = "cancelled"


class ExecutionTrace(BaseModel):
    """Trace record of a tool execution.

    Captures detailed information about each tool invocation
    for observability and debugging.

    Attributes:
        trace_id: Unique trace identifier.
        step_id: Associated plan step ID.
        tool_name: Name of the tool invoked.
        input_data: Input parameters to the tool.
        output_data: Output from the tool.
        status: Execution status.
        duration_ms: Execution duration in milliseconds.
        error_message: Error message if failed.
        started_at: When execution started.
        completed_at: When execution completed.
        retry_count: Number of retries attempted.
        metadata: Additional metadata.
    """

    trace_id: str = Field(description="Trace ID")
    step_id: int = Field(description="Associated plan step ID")
    tool_name: str = Field(description="Tool name")
    input_data: dict[str, Any] = Field(default_factory=dict, description="Input data")
    output_data: Optional[dict[str, Any]] = Field(default=None, description="Output data")
    status: ExecutionStatus = Field(
        default=ExecutionStatus.PENDING, description="Execution status"
    )
    duration_ms: float = Field(default=0.0, description="Duration in milliseconds")
    error_message: Optional[str] = Field(default=None, description="Error message")
    started_at: Optional[datetime] = Field(default=None)
    completed_at: Optional[datetime] = Field(default=None)
    retry_count: int = Field(default=0, description="Retry count")
    metadata: dict[str, Any] = Field(default_factory=dict)


class CardType(str, Enum):
    """Types of UI cards for chat rendering."""

    TASK = "task"
    PLAN = "plan"
    EXECUTION_LOG = "execution_log"
    ALARM_CLUSTER = "alarm_cluster"
    TOPOLOGY_LOCATE = "topology_locate"
    TICKET_DRAFT = "ticket_draft"
    RISK_ASSESSMENT = "risk_assessment"
    CRUISE_REPORT = "cruise_report"
    CONFIRMATION = "confirmation"


class CardAction(BaseModel):
    """Action available on a card.

    Attributes:
        action_id: Unique action identifier.
        label: Display label.
        action_type: Type of action (confirm/skip/edit/cancel/etc).
        payload: Action payload data.
        primary: Whether this is the primary action.
    """

    action_id: str = Field(description="Action ID")
    label: str = Field(description="Display label")
    action_type: str = Field(description="Action type")
    payload: dict[str, Any] = Field(default_factory=dict)
    primary: bool = Field(default=False)


class CardData(BaseModel):
    """Structured data for UI card rendering.

    This is used to render structured cards in the chat interface.

    Attributes:
        card_id: Unique card identifier.
        card_type: Type of card.
        title: Card title.
        content: Card content data (type-specific).
        actions: Available actions.
        expandable: Whether card is expandable.
        expanded: Whether card is expanded by default.
        metadata: Additional metadata.
    """

    card_id: str = Field(description="Card ID")
    card_type: CardType = Field(description="Card type")
    title: str = Field(description="Card title")
    content: dict[str, Any] = Field(description="Card content")
    actions: list[CardAction] = Field(default_factory=list, description="Card actions")
    expandable: bool = Field(default=True, description="Is expandable")
    expanded: bool = Field(default=False, description="Is expanded by default")
    metadata: dict[str, Any] = Field(default_factory=dict)


class CruiseMetrics(BaseModel):
    """Metrics for cruise effectiveness.

    Attributes:
        cruise_id: Associated cruise/session ID.
        coverage_rate: Cruise coverage rate (0-1).
        alarm_noise_reduction_rate: Alarm noise reduction (0-1).
        avg_locate_time_seconds: Average fault localization time.
        suggestion_adoption_rate: Recommendation adoption rate (0-1).
        ticket_close_time_hours: Average ticket closure time.
        false_positive_rate: False positive rate (0-1).
        timestamp: Metrics timestamp.
    """

    cruise_id: str = Field(description="Cruise ID")
    coverage_rate: float = Field(default=0.0, ge=0.0, le=1.0)
    alarm_noise_reduction_rate: float = Field(default=0.0, ge=0.0, le=1.0)
    avg_locate_time_seconds: float = Field(default=0.0, ge=0.0)
    suggestion_adoption_rate: float = Field(default=0.0, ge=0.0, le=1.0)
    ticket_close_time_hours: float = Field(default=0.0, ge=0.0)
    false_positive_rate: float = Field(default=0.0, ge=0.0, le=1.0)
    timestamp: datetime = Field(default_factory=datetime.utcnow)


class SessionMetrics(BaseModel):
    """Metrics for a single cruise session.

    Attributes:
        session_id: Session identifier.
        total_steps: Total steps in plan.
        successful_steps: Successfully completed steps.
        failed_steps: Failed steps.
        skipped_steps: Skipped steps.
        tool_call_count: Total tool invocations.
        tool_error_count: Failed tool invocations.
        total_duration_seconds: Total session duration.
        timestamp: Metrics timestamp.
    """

    session_id: str = Field(description="Session ID")
    total_steps: int = Field(default=0, ge=0)
    successful_steps: int = Field(default=0, ge=0)
    failed_steps: int = Field(default=0, ge=0)
    skipped_steps: int = Field(default=0, ge=0)
    tool_call_count: int = Field(default=0, ge=0)
    tool_error_count: int = Field(default=0, ge=0)
    total_duration_seconds: float = Field(default=0.0, ge=0.0)
    timestamp: datetime = Field(default_factory=datetime.utcnow)
