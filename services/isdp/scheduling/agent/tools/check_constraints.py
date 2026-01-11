"""Check Constraints Tool.

This tool validates scheduling constraints including time windows,
resource availability, and operational requirements.
"""

from datetime import datetime
from enum import Enum
from typing import Any, Optional
from pydantic import BaseModel, Field

from agent.tools.base import BaseTool, ToolInput, ToolResult, ToolStatus


class ConstraintType(str, Enum):
    """Types of scheduling constraints."""

    TIME_WINDOW = "time_window"
    RESOURCE = "resource"
    EQUIPMENT = "equipment"
    SEQUENCE = "sequence"
    SAFETY = "safety"
    WEATHER = "weather"
    LOAD = "load"


class ConstraintSeverity(str, Enum):
    """Severity levels for constraint violations."""

    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"
    INFO = "info"


class ConstraintViolation(BaseModel):
    """Represents a constraint violation.

    Attributes:
        constraint_id: Unique identifier of the violated constraint.
        constraint_type: Type of the constraint.
        severity: Severity of the violation.
        message: Human-readable violation message.
        affected_tasks: List of task IDs affected by this violation.
        suggested_resolution: Suggested way to resolve the violation.
    """

    constraint_id: str = Field(description="Constraint identifier")
    constraint_type: ConstraintType = Field(description="Type of constraint")
    severity: ConstraintSeverity = Field(description="Violation severity")
    message: str = Field(description="Violation message")
    affected_tasks: list[str] = Field(
        default_factory=list,
        description="Affected task IDs"
    )
    suggested_resolution: Optional[str] = Field(
        default=None,
        description="Suggested resolution"
    )


class ConstraintCheckInput(ToolInput):
    """Input parameters for constraint checking.

    Attributes:
        task_ids: Task IDs to check constraints for.
        equipment_ids: Equipment IDs involved in the tasks.
        start_time: Proposed start time.
        end_time: Proposed end time.
        required_resources: List of required resources.
        predecessor_tasks: Tasks that must complete before.
        check_types: Types of constraints to check.
    """

    task_ids: list[str] = Field(
        default_factory=list,
        description="Task IDs to check"
    )
    equipment_ids: list[str] = Field(
        default_factory=list,
        description="Equipment IDs involved"
    )
    start_time: Optional[datetime] = Field(
        default=None,
        description="Proposed start time"
    )
    end_time: Optional[datetime] = Field(
        default=None,
        description="Proposed end time"
    )
    required_resources: list[str] = Field(
        default_factory=list,
        description="Required resources"
    )
    predecessor_tasks: list[str] = Field(
        default_factory=list,
        description="Predecessor task IDs"
    )
    check_types: Optional[list[ConstraintType]] = Field(
        default=None,
        description="Types of constraints to check"
    )


class ConstraintCheckResult(BaseModel):
    """Result of constraint checking.

    Attributes:
        is_valid: Whether all constraints are satisfied.
        violations: List of constraint violations.
        warnings: List of warning-level issues.
        checked_constraints: Number of constraints checked.
        passed_constraints: Number of constraints passed.
    """

    is_valid: bool = Field(description="All constraints satisfied")
    violations: list[ConstraintViolation] = Field(
        default_factory=list,
        description="List of violations"
    )
    warnings: list[ConstraintViolation] = Field(
        default_factory=list,
        description="List of warnings"
    )
    checked_constraints: int = Field(
        default=0,
        description="Number of constraints checked"
    )
    passed_constraints: int = Field(
        default=0,
        description="Number of constraints passed"
    )

    @property
    def has_critical_violations(self) -> bool:
        """Check if there are any critical violations."""
        return any(
            v.severity == ConstraintSeverity.CRITICAL
            for v in self.violations
        )


class CheckConstraintsTool(BaseTool[ConstraintCheckResult]):
    """Tool for checking scheduling constraints.

    Validates proposed schedules against time, resource, equipment,
    sequence, and safety constraints.
    """

    def __init__(self):
        """Initialize the constraint checking tool."""
        super().__init__(
            name="check_constraints",
            description=(
                "Check scheduling constraints for proposed tasks. "
                "Validates time windows, resource availability, equipment "
                "status, task sequences, and safety requirements."
            ),
            version="1.0.0"
        )

    async def execute(
        self,
        input_data: ConstraintCheckInput
    ) -> ToolResult[ConstraintCheckResult]:
        """Execute constraint checking.

        Args:
            input_data: Constraint check parameters.

        Returns:
            ToolResult containing constraint check results.
        """
        try:
            result = await self._check_all_constraints(input_data)
            return ToolResult(
                status=ToolStatus.SUCCESS,
                data=result,
                metadata={
                    "task_count": len(input_data.task_ids),
                    "equipment_count": len(input_data.equipment_ids),
                    "check_types": [
                        t.value for t in (input_data.check_types or [])
                    ]
                }
            )
        except Exception as e:
            return ToolResult(
                status=ToolStatus.FAILURE,
                error=f"Constraint check failed: {str(e)}",
                metadata={"exception_type": type(e).__name__}
            )

    async def _check_all_constraints(
        self,
        input_data: ConstraintCheckInput
    ) -> ConstraintCheckResult:
        """Check all applicable constraints.

        Args:
            input_data: Check parameters.

        Returns:
            Constraint check result.
        """
        violations: list[ConstraintViolation] = []
        warnings: list[ConstraintViolation] = []
        checked = 0
        passed = 0

        check_types = input_data.check_types or list(ConstraintType)

        # Check time window constraints
        if ConstraintType.TIME_WINDOW in check_types:
            checked += 1
            time_result = await self._check_time_constraints(input_data)
            if time_result:
                violations.append(time_result)
            else:
                passed += 1

        # Check resource constraints
        if ConstraintType.RESOURCE in check_types:
            checked += 1
            resource_result = await self._check_resource_constraints(input_data)
            if resource_result:
                if resource_result.severity in [
                    ConstraintSeverity.LOW,
                    ConstraintSeverity.INFO
                ]:
                    warnings.append(resource_result)
                else:
                    violations.append(resource_result)
            else:
                passed += 1

        # Check equipment constraints
        if ConstraintType.EQUIPMENT in check_types:
            checked += 1
            equipment_result = await self._check_equipment_constraints(
                input_data
            )
            if equipment_result:
                violations.append(equipment_result)
            else:
                passed += 1

        # Check sequence constraints
        if ConstraintType.SEQUENCE in check_types:
            checked += 1
            sequence_result = await self._check_sequence_constraints(input_data)
            if sequence_result:
                violations.append(sequence_result)
            else:
                passed += 1

        # Check safety constraints
        if ConstraintType.SAFETY in check_types:
            checked += 1
            safety_result = await self._check_safety_constraints(input_data)
            if safety_result:
                violations.append(safety_result)
            else:
                passed += 1

        return ConstraintCheckResult(
            is_valid=len(violations) == 0,
            violations=violations,
            warnings=warnings,
            checked_constraints=checked,
            passed_constraints=passed
        )

    async def _check_time_constraints(
        self,
        input_data: ConstraintCheckInput
    ) -> Optional[ConstraintViolation]:
        """Check time window constraints.

        Args:
            input_data: Check parameters.

        Returns:
            Constraint violation if any, None otherwise.
        """
        if input_data.start_time and input_data.end_time:
            # Check if time window is valid
            if input_data.end_time <= input_data.start_time:
                return ConstraintViolation(
                    constraint_id="TW001",
                    constraint_type=ConstraintType.TIME_WINDOW,
                    severity=ConstraintSeverity.CRITICAL,
                    message="End time must be after start time",
                    affected_tasks=input_data.task_ids,
                    suggested_resolution="Adjust end time to be after start time"
                )

            # Check if within maintenance window (mock: 06:00-22:00)
            if input_data.start_time.hour < 6 or input_data.end_time.hour > 22:
                return ConstraintViolation(
                    constraint_id="TW002",
                    constraint_type=ConstraintType.TIME_WINDOW,
                    severity=ConstraintSeverity.HIGH,
                    message="Schedule outside maintenance window (06:00-22:00)",
                    affected_tasks=input_data.task_ids,
                    suggested_resolution=(
                        "Reschedule within allowed maintenance window"
                    )
                )
        return None

    async def _check_resource_constraints(
        self,
        input_data: ConstraintCheckInput
    ) -> Optional[ConstraintViolation]:
        """Check resource availability constraints.

        Args:
            input_data: Check parameters.

        Returns:
            Constraint violation if any, None otherwise.
        """
        # Mock: Check if required resources exceed availability
        if len(input_data.required_resources) > 5:
            return ConstraintViolation(
                constraint_id="RC001",
                constraint_type=ConstraintType.RESOURCE,
                severity=ConstraintSeverity.MEDIUM,
                message="Too many resources required simultaneously",
                affected_tasks=input_data.task_ids,
                suggested_resolution="Split tasks or stagger resource usage"
            )
        return None

    async def _check_equipment_constraints(
        self,
        input_data: ConstraintCheckInput
    ) -> Optional[ConstraintViolation]:
        """Check equipment status constraints.

        Args:
            input_data: Check parameters.

        Returns:
            Constraint violation if any, None otherwise.
        """
        # Mock: Check for equipment under maintenance
        mock_under_maintenance = {"EQ-MAINT-001", "EQ-MAINT-002"}
        conflicting = set(input_data.equipment_ids) & mock_under_maintenance
        if conflicting:
            return ConstraintViolation(
                constraint_id="EQ001",
                constraint_type=ConstraintType.EQUIPMENT,
                severity=ConstraintSeverity.CRITICAL,
                message=f"Equipment under maintenance: {conflicting}",
                affected_tasks=input_data.task_ids,
                suggested_resolution="Reschedule after maintenance completes"
            )
        return None

    async def _check_sequence_constraints(
        self,
        input_data: ConstraintCheckInput
    ) -> Optional[ConstraintViolation]:
        """Check task sequence constraints.

        Args:
            input_data: Check parameters.

        Returns:
            Constraint violation if any, None otherwise.
        """
        # Mock: Validate predecessor tasks are complete
        # In real implementation, this would check task status
        mock_incomplete = {"TASK-PENDING-001"}
        pending_predecessors = (
            set(input_data.predecessor_tasks) & mock_incomplete
        )
        if pending_predecessors:
            return ConstraintViolation(
                constraint_id="SQ001",
                constraint_type=ConstraintType.SEQUENCE,
                severity=ConstraintSeverity.HIGH,
                message=f"Predecessor tasks not complete: {pending_predecessors}",
                affected_tasks=input_data.task_ids,
                suggested_resolution="Wait for predecessor tasks to complete"
            )
        return None

    async def _check_safety_constraints(
        self,
        input_data: ConstraintCheckInput
    ) -> Optional[ConstraintViolation]:
        """Check safety constraints.

        Args:
            input_data: Check parameters.

        Returns:
            Constraint violation if any, None otherwise.
        """
        # Mock: Check for safety-critical equipment during peak hours
        if input_data.start_time:
            is_peak_hour = 9 <= input_data.start_time.hour <= 11 or \
                          17 <= input_data.start_time.hour <= 19
            critical_equipment = {
                e for e in input_data.equipment_ids
                if "220kV" in e or "500kV" in e
            }
            if is_peak_hour and critical_equipment:
                return ConstraintViolation(
                    constraint_id="SF001",
                    constraint_type=ConstraintType.SAFETY,
                    severity=ConstraintSeverity.CRITICAL,
                    message=(
                        "Cannot schedule work on critical equipment during "
                        f"peak hours: {critical_equipment}"
                    ),
                    affected_tasks=input_data.task_ids,
                    suggested_resolution="Reschedule to off-peak hours"
                )
        return None

    def _get_input_schema(self) -> dict[str, Any]:
        """Get the input parameter schema.

        Returns:
            Dictionary containing the input schema.
        """
        return {
            "type": "object",
            "properties": {
                "task_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Task IDs to check"
                },
                "equipment_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Equipment IDs involved"
                },
                "start_time": {
                    "type": "string",
                    "format": "date-time",
                    "description": "Proposed start time"
                },
                "end_time": {
                    "type": "string",
                    "format": "date-time",
                    "description": "Proposed end time"
                },
                "required_resources": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Required resources"
                },
                "predecessor_tasks": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Predecessor task IDs"
                },
                "check_types": {
                    "type": "array",
                    "items": {
                        "type": "string",
                        "enum": [t.value for t in ConstraintType]
                    },
                    "description": "Types of constraints to check"
                }
            },
            "required": ["task_ids"]
        }
