"""Constraint Checker module.

This module provides constraint validation for scheduling plans,
including time, resource, safety, and sequence constraints.
"""

from abc import ABC, abstractmethod
from datetime import datetime, time, timedelta
from enum import Enum
from typing import Any, Optional
from pydantic import BaseModel, Field


class ConstraintPriority(str, Enum):
    """Priority levels for constraints."""

    MANDATORY = "mandatory"  # Must be satisfied
    HIGH = "high"           # Should be satisfied
    MEDIUM = "medium"       # Preferred to satisfy
    LOW = "low"             # Nice to have


class ConstraintResult(BaseModel):
    """Result of a single constraint check.

    Attributes:
        constraint_id: Unique identifier of the constraint.
        constraint_name: Human-readable name.
        is_satisfied: Whether the constraint is satisfied.
        priority: Constraint priority.
        message: Result message.
        details: Additional details.
    """

    constraint_id: str = Field(description="Constraint ID")
    constraint_name: str = Field(description="Constraint name")
    is_satisfied: bool = Field(description="Is satisfied")
    priority: ConstraintPriority = Field(description="Priority")
    message: str = Field(description="Result message")
    details: dict[str, Any] = Field(
        default_factory=dict,
        description="Additional details"
    )


class BaseConstraint(ABC):
    """Abstract base class for constraints.

    All constraint types must inherit from this class and
    implement the check method.
    """

    def __init__(
        self,
        constraint_id: str,
        name: str,
        priority: ConstraintPriority = ConstraintPriority.HIGH
    ):
        """Initialize the constraint.

        Args:
            constraint_id: Unique identifier.
            name: Human-readable name.
            priority: Constraint priority.
        """
        self.constraint_id = constraint_id
        self.name = name
        self.priority = priority

    @abstractmethod
    def check(self, context: dict[str, Any]) -> ConstraintResult:
        """Check if the constraint is satisfied.

        Args:
            context: Context data for validation.

        Returns:
            ConstraintResult with the check outcome.
        """
        pass


class TimeConstraint(BaseConstraint):
    """Time-based scheduling constraint.

    Validates that operations fall within allowed time windows.

    Attributes:
        allowed_start: Earliest allowed start time.
        allowed_end: Latest allowed end time.
        blocked_periods: List of blocked time periods.
        min_duration: Minimum operation duration.
        max_duration: Maximum operation duration.
    """

    def __init__(
        self,
        constraint_id: str,
        name: str,
        allowed_start: time = time(6, 0),
        allowed_end: time = time(22, 0),
        blocked_periods: Optional[list[tuple[time, time]]] = None,
        min_duration: Optional[timedelta] = None,
        max_duration: Optional[timedelta] = None,
        priority: ConstraintPriority = ConstraintPriority.MANDATORY
    ):
        """Initialize the time constraint.

        Args:
            constraint_id: Unique identifier.
            name: Human-readable name.
            allowed_start: Earliest allowed start time.
            allowed_end: Latest allowed end time.
            blocked_periods: List of blocked time periods.
            min_duration: Minimum operation duration.
            max_duration: Maximum operation duration.
            priority: Constraint priority.
        """
        super().__init__(constraint_id, name, priority)
        self.allowed_start = allowed_start
        self.allowed_end = allowed_end
        self.blocked_periods = blocked_periods or []
        self.min_duration = min_duration
        self.max_duration = max_duration

    def check(self, context: dict[str, Any]) -> ConstraintResult:
        """Check if time constraints are satisfied.

        Args:
            context: Must contain 'start_time' and 'end_time' datetime objects.

        Returns:
            ConstraintResult with the check outcome.
        """
        start_time: Optional[datetime] = context.get("start_time")
        end_time: Optional[datetime] = context.get("end_time")

        if not start_time or not end_time:
            return ConstraintResult(
                constraint_id=self.constraint_id,
                constraint_name=self.name,
                is_satisfied=False,
                priority=self.priority,
                message="Start time and end time are required",
                details={"missing": ["start_time", "end_time"]}
            )

        violations = []

        # Check start time is before end time
        if start_time >= end_time:
            violations.append("End time must be after start time")

        # Check within allowed window
        if start_time.time() < self.allowed_start:
            violations.append(
                f"Start time {start_time.time()} is before allowed "
                f"start {self.allowed_start}"
            )

        if end_time.time() > self.allowed_end:
            violations.append(
                f"End time {end_time.time()} is after allowed "
                f"end {self.allowed_end}"
            )

        # Check blocked periods
        for block_start, block_end in self.blocked_periods:
            if (start_time.time() < block_end and
                end_time.time() > block_start):
                violations.append(
                    f"Overlaps with blocked period {block_start}-{block_end}"
                )

        # Check duration constraints
        duration = end_time - start_time
        if self.min_duration and duration < self.min_duration:
            violations.append(
                f"Duration {duration} is less than minimum {self.min_duration}"
            )
        if self.max_duration and duration > self.max_duration:
            violations.append(
                f"Duration {duration} exceeds maximum {self.max_duration}"
            )

        is_satisfied = len(violations) == 0
        message = "Time constraints satisfied" if is_satisfied else \
                  "; ".join(violations)

        return ConstraintResult(
            constraint_id=self.constraint_id,
            constraint_name=self.name,
            is_satisfied=is_satisfied,
            priority=self.priority,
            message=message,
            details={
                "violations": violations,
                "allowed_window": f"{self.allowed_start}-{self.allowed_end}"
            }
        )


class ResourceConstraint(BaseConstraint):
    """Resource availability constraint.

    Validates that required resources are available.

    Attributes:
        available_resources: Set of available resource types.
        resource_limits: Maximum count per resource type.
    """

    def __init__(
        self,
        constraint_id: str,
        name: str,
        available_resources: Optional[set[str]] = None,
        resource_limits: Optional[dict[str, int]] = None,
        priority: ConstraintPriority = ConstraintPriority.HIGH
    ):
        """Initialize the resource constraint.

        Args:
            constraint_id: Unique identifier.
            name: Human-readable name.
            available_resources: Set of available resource types.
            resource_limits: Maximum count per resource type.
            priority: Constraint priority.
        """
        super().__init__(constraint_id, name, priority)
        self.available_resources = available_resources or {
            "crew", "tools", "safety_equipment", "test_equipment",
            "vehicle", "crane", "generator"
        }
        self.resource_limits = resource_limits or {
            "crew": 5,
            "crane": 2,
            "generator": 3
        }

    def check(self, context: dict[str, Any]) -> ConstraintResult:
        """Check if resource constraints are satisfied.

        Args:
            context: Must contain 'required_resources' list.

        Returns:
            ConstraintResult with the check outcome.
        """
        required: list[str] = context.get("required_resources", [])
        current_usage: dict[str, int] = context.get("current_usage", {})

        violations = []
        warnings = []

        # Check resource availability
        unavailable = set(required) - self.available_resources
        if unavailable:
            violations.append(f"Resources not available: {unavailable}")

        # Check resource limits
        for resource in required:
            limit = self.resource_limits.get(resource)
            if limit:
                current = current_usage.get(resource, 0)
                if current >= limit:
                    violations.append(
                        f"Resource '{resource}' at capacity ({current}/{limit})"
                    )
                elif current >= limit * 0.8:
                    warnings.append(
                        f"Resource '{resource}' near capacity ({current}/{limit})"
                    )

        is_satisfied = len(violations) == 0
        message = "Resource constraints satisfied" if is_satisfied else \
                  "; ".join(violations)

        return ConstraintResult(
            constraint_id=self.constraint_id,
            constraint_name=self.name,
            is_satisfied=is_satisfied,
            priority=self.priority,
            message=message,
            details={
                "violations": violations,
                "warnings": warnings,
                "required": required
            }
        )


class SafetyConstraint(BaseConstraint):
    """Safety-related constraint.

    Validates that safety requirements are met.

    Attributes:
        required_clearances: Required safety clearances.
        restricted_equipment: Equipment with additional restrictions.
        peak_hours: Peak load hours when operations are restricted.
    """

    def __init__(
        self,
        constraint_id: str,
        name: str,
        required_clearances: Optional[list[str]] = None,
        restricted_equipment: Optional[set[str]] = None,
        peak_hours: Optional[list[tuple[int, int]]] = None,
        priority: ConstraintPriority = ConstraintPriority.MANDATORY
    ):
        """Initialize the safety constraint.

        Args:
            constraint_id: Unique identifier.
            name: Human-readable name.
            required_clearances: Required safety clearances.
            restricted_equipment: Equipment with restrictions.
            peak_hours: Peak load hours (start, end).
            priority: Constraint priority.
        """
        super().__init__(constraint_id, name, priority)
        self.required_clearances = required_clearances or [
            "electrical_isolation",
            "lockout_tagout",
            "grounding"
        ]
        self.restricted_equipment = restricted_equipment or set()
        self.peak_hours = peak_hours or [(9, 11), (17, 19)]

    def check(self, context: dict[str, Any]) -> ConstraintResult:
        """Check if safety constraints are satisfied.

        Args:
            context: Must contain 'clearances', 'equipment_ids',
                    and optionally 'start_time'.

        Returns:
            ConstraintResult with the check outcome.
        """
        clearances: list[str] = context.get("clearances", [])
        equipment_ids: list[str] = context.get("equipment_ids", [])
        start_time: Optional[datetime] = context.get("start_time")

        violations = []
        warnings = []

        # Check required clearances
        missing_clearances = set(self.required_clearances) - set(clearances)
        if missing_clearances:
            violations.append(
                f"Missing required clearances: {missing_clearances}"
            )

        # Check restricted equipment during peak hours
        if start_time:
            hour = start_time.hour
            is_peak = any(
                start <= hour < end
                for start, end in self.peak_hours
            )
            if is_peak:
                restricted = set(equipment_ids) & self.restricted_equipment
                if restricted:
                    violations.append(
                        f"Cannot work on restricted equipment during peak "
                        f"hours: {restricted}"
                    )

                # High-voltage equipment during peak hours
                high_voltage = [
                    e for e in equipment_ids
                    if "220kV" in e or "500kV" in e
                ]
                if high_voltage:
                    warnings.append(
                        f"Working on high-voltage equipment during peak hours "
                        f"requires additional approval: {high_voltage}"
                    )

        is_satisfied = len(violations) == 0
        message = "Safety constraints satisfied" if is_satisfied else \
                  "; ".join(violations)

        return ConstraintResult(
            constraint_id=self.constraint_id,
            constraint_name=self.name,
            is_satisfied=is_satisfied,
            priority=self.priority,
            message=message,
            details={
                "violations": violations,
                "warnings": warnings,
                "clearances_provided": clearances
            }
        )


class SequenceConstraint(BaseConstraint):
    """Task sequence constraint.

    Validates that task dependencies are properly ordered.

    Attributes:
        required_predecessors: Map of task types to required predecessors.
    """

    def __init__(
        self,
        constraint_id: str,
        name: str,
        required_predecessors: Optional[dict[str, list[str]]] = None,
        priority: ConstraintPriority = ConstraintPriority.HIGH
    ):
        """Initialize the sequence constraint.

        Args:
            constraint_id: Unique identifier.
            name: Human-readable name.
            required_predecessors: Map of task types to predecessors.
            priority: Constraint priority.
        """
        super().__init__(constraint_id, name, priority)
        self.required_predecessors = required_predecessors or {
            "execution": ["preparation", "isolation"],
            "restoration": ["execution", "verification"],
            "verification": ["execution"]
        }

    def check(self, context: dict[str, Any]) -> ConstraintResult:
        """Check if sequence constraints are satisfied.

        Args:
            context: Must contain 'tasks' list with task info.

        Returns:
            ConstraintResult with the check outcome.
        """
        tasks: list[dict[str, Any]] = context.get("tasks", [])
        violations = []

        # Build task map
        task_map = {t.get("id"): t for t in tasks}
        completed_types = set()

        for task in tasks:
            task_type = task.get("type", "")
            predecessors = task.get("predecessors", [])

            # Check if required predecessors are present
            required = self.required_predecessors.get(task_type, [])
            for req in required:
                if req not in completed_types:
                    # Check if predecessor is in the task list
                    has_pred = any(
                        t.get("type") == req and
                        t.get("id") in predecessors
                        for t in tasks
                    )
                    if not has_pred:
                        violations.append(
                            f"Task type '{task_type}' requires '{req}' "
                            f"as predecessor"
                        )

            completed_types.add(task_type)

        is_satisfied = len(violations) == 0
        message = "Sequence constraints satisfied" if is_satisfied else \
                  "; ".join(violations)

        return ConstraintResult(
            constraint_id=self.constraint_id,
            constraint_name=self.name,
            is_satisfied=is_satisfied,
            priority=self.priority,
            message=message,
            details={
                "violations": violations,
                "task_count": len(tasks)
            }
        )


class ConstraintChecker:
    """Orchestrates constraint checking for scheduling plans.

    This class manages a collection of constraints and provides
    methods to check all constraints against a given context.
    """

    def __init__(self):
        """Initialize the constraint checker."""
        self._constraints: list[BaseConstraint] = []
        self._setup_default_constraints()

    def _setup_default_constraints(self) -> None:
        """Set up default constraints."""
        # Time constraint
        self.add_constraint(
            TimeConstraint(
                constraint_id="TC001",
                name="Maintenance Window",
                allowed_start=time(6, 0),
                allowed_end=time(22, 0),
                min_duration=timedelta(minutes=15),
                max_duration=timedelta(hours=12)
            )
        )

        # Resource constraint
        self.add_constraint(
            ResourceConstraint(
                constraint_id="RC001",
                name="Resource Availability"
            )
        )

        # Safety constraint
        self.add_constraint(
            SafetyConstraint(
                constraint_id="SC001",
                name="Safety Requirements",
                restricted_equipment={"transformer-critical", "main-bus"}
            )
        )

        # Sequence constraint
        self.add_constraint(
            SequenceConstraint(
                constraint_id="SQ001",
                name="Task Sequence"
            )
        )

    def add_constraint(self, constraint: BaseConstraint) -> None:
        """Add a constraint to the checker.

        Args:
            constraint: Constraint to add.
        """
        self._constraints.append(constraint)

    def remove_constraint(self, constraint_id: str) -> bool:
        """Remove a constraint by ID.

        Args:
            constraint_id: ID of constraint to remove.

        Returns:
            True if removed, False if not found.
        """
        for i, c in enumerate(self._constraints):
            if c.constraint_id == constraint_id:
                self._constraints.pop(i)
                return True
        return False

    def check_all(
        self,
        context: dict[str, Any],
        include_priorities: Optional[list[ConstraintPriority]] = None
    ) -> dict[str, Any]:
        """Check all constraints against the given context.

        Args:
            context: Context data for validation.
            include_priorities: Only check constraints with these priorities.

        Returns:
            Dictionary with overall result and individual results.
        """
        results: list[ConstraintResult] = []
        mandatory_satisfied = True
        high_satisfied = True

        for constraint in self._constraints:
            # Filter by priority if specified
            if include_priorities and \
               constraint.priority not in include_priorities:
                continue

            result = constraint.check(context)
            results.append(result)

            if not result.is_satisfied:
                if constraint.priority == ConstraintPriority.MANDATORY:
                    mandatory_satisfied = False
                elif constraint.priority == ConstraintPriority.HIGH:
                    high_satisfied = False

        # Overall satisfaction: mandatory must pass, high should pass
        is_valid = mandatory_satisfied
        has_warnings = not high_satisfied

        return {
            "is_valid": is_valid,
            "has_warnings": has_warnings,
            "mandatory_satisfied": mandatory_satisfied,
            "high_priority_satisfied": high_satisfied,
            "total_constraints": len(results),
            "satisfied_count": sum(1 for r in results if r.is_satisfied),
            "results": [r.model_dump() for r in results]
        }

    def check_single(
        self,
        constraint_id: str,
        context: dict[str, Any]
    ) -> Optional[ConstraintResult]:
        """Check a single constraint by ID.

        Args:
            constraint_id: ID of constraint to check.
            context: Context data for validation.

        Returns:
            ConstraintResult if found, None otherwise.
        """
        for constraint in self._constraints:
            if constraint.constraint_id == constraint_id:
                return constraint.check(context)
        return None

    def list_constraints(self) -> list[dict[str, Any]]:
        """List all registered constraints.

        Returns:
            List of constraint information.
        """
        return [
            {
                "id": c.constraint_id,
                "name": c.name,
                "priority": c.priority.value,
                "type": type(c).__name__
            }
            for c in self._constraints
        ]
