"""
Execution Service Data Models

Defines execution states, steps, records, and rollback actions.
"""

from datetime import datetime, timezone
from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


class ExecutionStatus(str, Enum):
    """Execution status states."""

    PENDING = "pending"  # Waiting to start
    RUNNING = "running"  # Currently executing
    PAUSED = "paused"  # Paused by operator
    COMPLETED = "completed"  # Successfully completed
    FAILED = "failed"  # Execution failed
    ROLLBACK = "rollback"  # Rolling back changes
    CANCELLED = "cancelled"  # Cancelled by operator


class StepStatus(str, Enum):
    """Individual step status."""

    PENDING = "pending"  # Not started
    RUNNING = "running"  # Currently executing
    COMPLETED = "completed"  # Successfully completed
    FAILED = "failed"  # Execution failed
    SKIPPED = "skipped"  # Skipped due to preconditions
    ROLLED_BACK = "rolled_back"  # Successfully rolled back


class ExecutionStep(BaseModel):
    """Execution step record."""

    step_id: str = Field(description="Unique step identifier")
    step_number: int = Field(ge=1, description="Step number in sequence")
    name: str = Field(description="Step name or description")
    status: StepStatus = Field(default=StepStatus.PENDING)

    # Execution metadata
    start_time: datetime | None = Field(default=None, description="Step start time")
    end_time: datetime | None = Field(default=None, description="Step end time")
    duration_seconds: float | None = Field(default=None, ge=0.0, description="Execution duration")

    # Results
    result: dict[str, Any] = Field(default_factory=dict, description="Step execution result")
    error: str | None = Field(default=None, description="Error message if failed")

    # Retry tracking
    retry_count: int = Field(default=0, ge=0, description="Number of retry attempts")
    max_retries: int = Field(default=3, ge=0, description="Maximum retry attempts")

    class Config:
        use_enum_values = True

    def mark_started(self) -> None:
        """Mark step as started."""
        self.status = StepStatus.RUNNING
        self.start_time = datetime.now(timezone.utc)

    def mark_completed(self, result: dict[str, Any] | None = None) -> None:
        """Mark step as completed."""
        self.status = StepStatus.COMPLETED
        self.end_time = datetime.now(timezone.utc)
        if result:
            self.result = result
        if self.start_time and self.end_time:
            self.duration_seconds = (self.end_time - self.start_time).total_seconds()

    def mark_failed(self, error: str) -> None:
        """Mark step as failed."""
        self.status = StepStatus.FAILED
        self.end_time = datetime.now(timezone.utc)
        self.error = error
        if self.start_time and self.end_time:
            self.duration_seconds = (self.end_time - self.start_time).total_seconds()

    def can_retry(self) -> bool:
        """Check if step can be retried."""
        return self.retry_count < self.max_retries and self.status == StepStatus.FAILED


class ExecutionRecord(BaseModel):
    """Complete execution record."""

    execution_id: str = Field(description="Unique execution identifier")
    decision_id: str = Field(description="Associated decision identifier")
    fault_id: str = Field(description="Associated fault identifier")

    # Status
    status: ExecutionStatus = Field(default=ExecutionStatus.PENDING)

    # Steps
    steps: list[ExecutionStep] = Field(default_factory=list, description="Execution steps")
    current_step_index: int = Field(default=0, ge=0, description="Current step index")

    # Timestamps
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    started_at: datetime | None = Field(default=None)
    completed_at: datetime | None = Field(default=None)
    duration_seconds: float | None = Field(default=None, ge=0.0)

    # Results
    result: dict[str, Any] = Field(default_factory=dict, description="Overall execution result")
    error: str | None = Field(default=None, description="Error message if failed")

    # Metadata
    operator_id: str | None = Field(default=None, description="Operator who initiated execution")
    organization_id: str | None = Field(default=None, description="Organization ID")

    class Config:
        use_enum_values = True

    def get_current_step(self) -> ExecutionStep | None:
        """Get current step being executed."""
        if 0 <= self.current_step_index < len(self.steps):
            return self.steps[self.current_step_index]
        return None

    def get_completed_steps(self) -> list[ExecutionStep]:
        """Get all completed steps."""
        return [s for s in self.steps if s.status == StepStatus.COMPLETED]

    def get_failed_steps(self) -> list[ExecutionStep]:
        """Get all failed steps."""
        return [s for s in self.steps if s.status == StepStatus.FAILED]

    def calculate_progress(self) -> float:
        """Calculate execution progress (0.0 to 1.0)."""
        if not self.steps:
            return 0.0
        completed = len(self.get_completed_steps())
        return completed / len(self.steps)

    def mark_started(self) -> None:
        """Mark execution as started."""
        self.status = ExecutionStatus.RUNNING
        self.started_at = datetime.now(timezone.utc)

    def mark_completed(self) -> None:
        """Mark execution as completed."""
        self.status = ExecutionStatus.COMPLETED
        self.completed_at = datetime.now(timezone.utc)
        if self.started_at and self.completed_at:
            self.duration_seconds = (self.completed_at - self.started_at).total_seconds()

    def mark_failed(self, error: str) -> None:
        """Mark execution as failed."""
        self.status = ExecutionStatus.FAILED
        self.completed_at = datetime.now(timezone.utc)
        self.error = error
        if self.started_at and self.completed_at:
            self.duration_seconds = (self.completed_at - self.started_at).total_seconds()


class RollbackAction(BaseModel):
    """Rollback action for a step."""

    action_id: str = Field(description="Unique action identifier")
    step_id: str = Field(description="Associated step identifier")
    rollback_command: str = Field(description="Command to rollback this action")
    parameters: dict[str, Any] = Field(default_factory=dict, description="Rollback parameters")
    executed: bool = Field(default=False, description="Whether rollback has been executed")
    execution_time: datetime | None = Field(default=None, description="Rollback execution time")
    result: dict[str, Any] = Field(default_factory=dict, description="Rollback result")
    error: str | None = Field(default=None, description="Error if rollback failed")

    def mark_executed(self, result: dict[str, Any] | None = None, error: str | None = None) -> None:
        """Mark rollback as executed."""
        self.executed = True
        self.execution_time = datetime.now(timezone.utc)
        if result:
            self.result = result
        if error:
            self.error = error


# API Request/Response Models


class StartExecutionRequest(BaseModel):
    """Request to start execution."""

    decision_id: str = Field(description="Decision identifier to execute")
    fault_id: str = Field(description="Associated fault identifier")
    operator_id: str | None = Field(default=None, description="Operator identifier")
    auto_confirm_steps: bool = Field(
        default=False, description="Automatically confirm steps without manual approval"
    )


class ExecutionResponse(BaseModel):
    """Execution response."""

    execution_id: str
    decision_id: str
    status: ExecutionStatus
    progress: float = Field(ge=0.0, le=1.0, description="Execution progress (0-1)")
    current_step: ExecutionStep | None = Field(default=None)
    message: str = Field(default="", description="Status message")


class StepConfirmRequest(BaseModel):
    """Request to confirm step completion."""

    step_id: str = Field(description="Step identifier to confirm")
    result: dict[str, Any] = Field(default_factory=dict, description="Step execution result")
    notes: str | None = Field(default=None, description="Optional notes")


class ExecutionStatusResponse(BaseModel):
    """Detailed execution status response."""

    execution_id: str
    decision_id: str
    fault_id: str
    status: ExecutionStatus
    progress: float = Field(ge=0.0, le=1.0)

    # Step statistics
    total_steps: int
    completed_steps: int
    failed_steps: int
    current_step_number: int | None = Field(default=None)

    # Timestamps
    created_at: datetime
    started_at: datetime | None = Field(default=None)
    completed_at: datetime | None = Field(default=None)
    duration_seconds: float | None = Field(default=None)

    # Current step details
    current_step: ExecutionStep | None = Field(default=None)

    # Results
    result: dict[str, Any] = Field(default_factory=dict)
    error: str | None = Field(default=None)


class ExecutionLogEntry(BaseModel):
    """Execution log entry."""

    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    level: str = Field(description="Log level (INFO, WARNING, ERROR)")
    message: str = Field(description="Log message")
    step_id: str | None = Field(default=None, description="Associated step identifier")
    metadata: dict[str, Any] = Field(default_factory=dict, description="Additional metadata")


class ExecutionLogsResponse(BaseModel):
    """Execution logs response."""

    execution_id: str
    logs: list[ExecutionLogEntry]
    total_count: int


class RollbackRequest(BaseModel):
    """Request to rollback execution."""

    execution_id: str = Field(description="Execution identifier to rollback")
    rollback_to_step: int | None = Field(
        default=None, ge=0, description="Rollback to specific step (None = rollback all)"
    )
    reason: str = Field(description="Reason for rollback")


class RollbackResponse(BaseModel):
    """Rollback response."""

    execution_id: str
    rollback_status: str = Field(description="Rollback status (success, partial, failed)")
    steps_rolled_back: int
    message: str
    errors: list[str] = Field(default_factory=list)
