"""Plan Generator module.

This module provides plan generation capabilities, creating
scheduling plans from high-level requests.
"""

import uuid
from datetime import datetime, timedelta
from enum import Enum
from typing import Any, Optional
from pydantic import BaseModel, Field

from .optimizer import MockOptimizer, TaskInput, OptimizationConfig
from .constraint_checker import ConstraintChecker


class TaskType(str, Enum):
    """Types of scheduling tasks."""

    PREPARATION = "preparation"
    ISOLATION = "isolation"
    EXECUTION = "execution"
    VERIFICATION = "verification"
    RESTORATION = "restoration"
    DOCUMENTATION = "documentation"


class TaskStatus(str, Enum):
    """Status of a scheduling task."""

    PENDING = "pending"
    SCHEDULED = "scheduled"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    CANCELLED = "cancelled"
    FAILED = "failed"


class SchedulingTask(BaseModel):
    """Represents a single scheduling task.

    Attributes:
        id: Unique task identifier.
        name: Task name.
        description: Task description.
        task_type: Type of task.
        status: Current status.
        equipment_ids: Equipment involved.
        start_time: Scheduled start time.
        end_time: Scheduled end time.
        duration_minutes: Expected duration.
        resources: Required resources.
        personnel: Assigned personnel.
        predecessors: Predecessor task IDs.
        successors: Successor task IDs.
        priority: Task priority (1-10).
        is_critical: On critical path.
        safety_requirements: Safety requirements.
        notes: Additional notes.
        metadata: Additional metadata.
    """

    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    name: str = Field(description="Task name")
    description: str = Field(default="", description="Task description")
    task_type: TaskType = Field(description="Task type")
    status: TaskStatus = Field(
        default=TaskStatus.PENDING,
        description="Task status"
    )
    equipment_ids: list[str] = Field(
        default_factory=list,
        description="Equipment IDs"
    )
    start_time: Optional[datetime] = Field(
        default=None,
        description="Start time"
    )
    end_time: Optional[datetime] = Field(
        default=None,
        description="End time"
    )
    duration_minutes: int = Field(
        default=60,
        ge=15,
        le=480,
        description="Duration in minutes"
    )
    resources: list[str] = Field(
        default_factory=list,
        description="Required resources"
    )
    personnel: list[str] = Field(
        default_factory=list,
        description="Assigned personnel"
    )
    predecessors: list[str] = Field(
        default_factory=list,
        description="Predecessor IDs"
    )
    successors: list[str] = Field(
        default_factory=list,
        description="Successor IDs"
    )
    priority: int = Field(
        default=5,
        ge=1,
        le=10,
        description="Priority"
    )
    is_critical: bool = Field(
        default=False,
        description="On critical path"
    )
    safety_requirements: list[str] = Field(
        default_factory=list,
        description="Safety requirements"
    )
    notes: str = Field(default="", description="Notes")
    metadata: dict[str, Any] = Field(
        default_factory=dict,
        description="Metadata"
    )


class SchedulingPlan(BaseModel):
    """Represents a complete scheduling plan.

    Attributes:
        id: Unique plan identifier.
        name: Plan name.
        description: Plan description.
        status: Plan status.
        tasks: List of tasks in the plan.
        start_time: Overall start time.
        end_time: Overall end time.
        total_duration_hours: Total duration.
        equipment_ids: All equipment involved.
        resources: All resources required.
        personnel: All personnel assigned.
        risk_level: Overall risk level.
        approval_status: Approval status.
        created_at: Creation timestamp.
        updated_at: Last update timestamp.
        created_by: Creator identifier.
        metadata: Additional metadata.
    """

    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    name: str = Field(description="Plan name")
    description: str = Field(default="", description="Plan description")
    status: str = Field(default="draft", description="Plan status")
    tasks: list[SchedulingTask] = Field(
        default_factory=list,
        description="Plan tasks"
    )
    start_time: Optional[datetime] = Field(
        default=None,
        description="Overall start"
    )
    end_time: Optional[datetime] = Field(
        default=None,
        description="Overall end"
    )
    total_duration_hours: float = Field(
        default=0.0,
        description="Total duration"
    )
    equipment_ids: list[str] = Field(
        default_factory=list,
        description="All equipment"
    )
    resources: list[str] = Field(
        default_factory=list,
        description="All resources"
    )
    personnel: list[str] = Field(
        default_factory=list,
        description="All personnel"
    )
    risk_level: str = Field(default="low", description="Risk level")
    approval_status: str = Field(
        default="pending",
        description="Approval status"
    )
    created_at: datetime = Field(
        default_factory=datetime.now,
        description="Creation time"
    )
    updated_at: datetime = Field(
        default_factory=datetime.now,
        description="Update time"
    )
    created_by: str = Field(default="system", description="Creator")
    metadata: dict[str, Any] = Field(
        default_factory=dict,
        description="Metadata"
    )

    def add_task(self, task: SchedulingTask) -> None:
        """Add a task to the plan.

        Args:
            task: Task to add.
        """
        self.tasks.append(task)
        self._update_aggregates()

    def _update_aggregates(self) -> None:
        """Update aggregate fields from tasks."""
        if not self.tasks:
            return

        # Update time range
        scheduled_tasks = [
            t for t in self.tasks
            if t.start_time and t.end_time
        ]
        if scheduled_tasks:
            self.start_time = min(t.start_time for t in scheduled_tasks)
            self.end_time = max(t.end_time for t in scheduled_tasks)
            self.total_duration_hours = (
                (self.end_time - self.start_time).total_seconds() / 3600
            )

        # Update equipment
        all_equipment = set()
        for task in self.tasks:
            all_equipment.update(task.equipment_ids)
        self.equipment_ids = list(all_equipment)

        # Update resources
        all_resources = set()
        for task in self.tasks:
            all_resources.update(task.resources)
        self.resources = list(all_resources)

        # Update personnel
        all_personnel = set()
        for task in self.tasks:
            all_personnel.update(task.personnel)
        self.personnel = list(all_personnel)

        self.updated_at = datetime.now()

    def get_critical_path(self) -> list[SchedulingTask]:
        """Get tasks on the critical path.

        Returns:
            List of critical path tasks.
        """
        return [t for t in self.tasks if t.is_critical]

    def get_task_by_id(self, task_id: str) -> Optional[SchedulingTask]:
        """Get a task by ID.

        Args:
            task_id: Task identifier.

        Returns:
            Task if found, None otherwise.
        """
        for task in self.tasks:
            if task.id == task_id:
                return task
        return None


class PlanGenerationRequest(BaseModel):
    """Request for plan generation.

    Attributes:
        operation_type: Type of operation.
        equipment_ids: Equipment to work on.
        requested_start: Requested start time.
        deadline: Deadline for completion.
        priority: Operation priority.
        resources: Available resources.
        personnel: Available personnel.
        constraints: Additional constraints.
        preferences: Scheduling preferences.
    """

    operation_type: str = Field(description="Operation type")
    equipment_ids: list[str] = Field(
        default_factory=list,
        description="Equipment IDs"
    )
    requested_start: Optional[datetime] = Field(
        default=None,
        description="Requested start"
    )
    deadline: Optional[datetime] = Field(
        default=None,
        description="Deadline"
    )
    priority: int = Field(default=5, ge=1, le=10, description="Priority")
    resources: list[str] = Field(
        default_factory=list,
        description="Available resources"
    )
    personnel: list[str] = Field(
        default_factory=list,
        description="Available personnel"
    )
    constraints: dict[str, Any] = Field(
        default_factory=dict,
        description="Additional constraints"
    )
    preferences: dict[str, Any] = Field(
        default_factory=dict,
        description="Preferences"
    )


class PlanGenerator:
    """Generates scheduling plans from requests.

    This class orchestrates plan generation, including task
    breakdown, constraint checking, and optimization.
    """

    def __init__(
        self,
        optimizer: Optional[MockOptimizer] = None,
        constraint_checker: Optional[ConstraintChecker] = None
    ):
        """Initialize the plan generator.

        Args:
            optimizer: Optimizer instance.
            constraint_checker: Constraint checker instance.
        """
        self.optimizer = optimizer or MockOptimizer()
        self.constraint_checker = constraint_checker or ConstraintChecker()

        # Task templates for different operation types
        self._task_templates = self._build_task_templates()

    def _build_task_templates(self) -> dict[str, list[dict[str, Any]]]:
        """Build task templates for operation types.

        Returns:
            Dictionary mapping operation types to task templates.
        """
        return {
            "maintenance": [
                {
                    "type": TaskType.PREPARATION,
                    "name": "Preparation and Safety Briefing",
                    "duration_minutes": 30,
                    "resources": ["safety_equipment"],
                    "safety_requirements": ["briefing", "ppe_check"]
                },
                {
                    "type": TaskType.ISOLATION,
                    "name": "Equipment Isolation",
                    "duration_minutes": 20,
                    "resources": ["isolation_tools"],
                    "safety_requirements": [
                        "electrical_isolation",
                        "lockout_tagout"
                    ],
                    "is_critical": True
                },
                {
                    "type": TaskType.EXECUTION,
                    "name": "Maintenance Work",
                    "duration_minutes": 120,
                    "resources": ["tools", "spare_parts"],
                    "is_critical": True
                },
                {
                    "type": TaskType.VERIFICATION,
                    "name": "Verification and Testing",
                    "duration_minutes": 45,
                    "resources": ["test_equipment"],
                    "is_critical": True
                },
                {
                    "type": TaskType.RESTORATION,
                    "name": "Equipment Restoration",
                    "duration_minutes": 20,
                    "resources": [],
                    "safety_requirements": ["clearance_removal"]
                },
                {
                    "type": TaskType.DOCUMENTATION,
                    "name": "Documentation and Reporting",
                    "duration_minutes": 15,
                    "resources": []
                }
            ],
            "inspection": [
                {
                    "type": TaskType.PREPARATION,
                    "name": "Inspection Preparation",
                    "duration_minutes": 20,
                    "resources": ["inspection_tools"]
                },
                {
                    "type": TaskType.EXECUTION,
                    "name": "Visual and Functional Inspection",
                    "duration_minutes": 60,
                    "resources": ["inspection_tools", "camera"],
                    "is_critical": True
                },
                {
                    "type": TaskType.DOCUMENTATION,
                    "name": "Inspection Report",
                    "duration_minutes": 30,
                    "resources": []
                }
            ],
            "switching": [
                {
                    "type": TaskType.PREPARATION,
                    "name": "Switching Preparation",
                    "duration_minutes": 15,
                    "resources": [],
                    "safety_requirements": ["communication_check"]
                },
                {
                    "type": TaskType.EXECUTION,
                    "name": "Switching Operations",
                    "duration_minutes": 30,
                    "resources": ["switching_keys"],
                    "is_critical": True,
                    "safety_requirements": ["switching_sequence"]
                },
                {
                    "type": TaskType.VERIFICATION,
                    "name": "State Verification",
                    "duration_minutes": 15,
                    "resources": [],
                    "is_critical": True
                },
                {
                    "type": TaskType.DOCUMENTATION,
                    "name": "Switching Record",
                    "duration_minutes": 10,
                    "resources": []
                }
            ],
            "repair": [
                {
                    "type": TaskType.PREPARATION,
                    "name": "Repair Preparation",
                    "duration_minutes": 45,
                    "resources": ["repair_tools", "spare_parts"]
                },
                {
                    "type": TaskType.ISOLATION,
                    "name": "Equipment Isolation",
                    "duration_minutes": 30,
                    "resources": [],
                    "safety_requirements": [
                        "electrical_isolation",
                        "lockout_tagout",
                        "grounding"
                    ],
                    "is_critical": True
                },
                {
                    "type": TaskType.EXECUTION,
                    "name": "Repair Work",
                    "duration_minutes": 180,
                    "resources": ["repair_tools", "spare_parts"],
                    "is_critical": True
                },
                {
                    "type": TaskType.VERIFICATION,
                    "name": "Repair Verification",
                    "duration_minutes": 60,
                    "resources": ["test_equipment"],
                    "is_critical": True
                },
                {
                    "type": TaskType.RESTORATION,
                    "name": "Service Restoration",
                    "duration_minutes": 30,
                    "resources": []
                },
                {
                    "type": TaskType.DOCUMENTATION,
                    "name": "Repair Documentation",
                    "duration_minutes": 30,
                    "resources": []
                }
            ]
        }

    async def generate(
        self,
        request: PlanGenerationRequest
    ) -> SchedulingPlan:
        """Generate a scheduling plan from the request.

        Args:
            request: Plan generation request.

        Returns:
            Generated scheduling plan.
        """
        # Create plan
        plan = SchedulingPlan(
            name=f"{request.operation_type.title()} - "
                 f"{', '.join(request.equipment_ids[:2])}",
            description=f"Scheduled {request.operation_type} for equipment: "
                       f"{', '.join(request.equipment_ids)}",
            equipment_ids=request.equipment_ids,
            created_by="plan_generator"
        )

        # Generate tasks from template
        tasks = self._generate_tasks(request)

        # Build optimization input
        optimizer_tasks = [
            TaskInput(
                id=task.id,
                name=task.name,
                duration_minutes=task.duration_minutes,
                earliest_start=request.requested_start,
                latest_end=request.deadline,
                required_resources=task.resources,
                predecessors=task.predecessors,
                priority=task.priority,
                is_critical=task.is_critical
            )
            for task in tasks
        ]

        # Optimize schedule
        result = self.optimizer.optimize(
            optimizer_tasks,
            base_time=request.requested_start or datetime.now()
        )

        # Update tasks with optimized times
        schedule_map = {s.task_id: s for s in result.schedules}
        for task in tasks:
            if task.id in schedule_map:
                schedule = schedule_map[task.id]
                task.start_time = schedule.start_time
                task.end_time = schedule.end_time
                task.status = TaskStatus.SCHEDULED

        # Add tasks to plan
        for task in tasks:
            plan.add_task(task)

        # Check constraints
        constraint_context = {
            "start_time": plan.start_time,
            "end_time": plan.end_time,
            "required_resources": plan.resources,
            "equipment_ids": plan.equipment_ids,
            "clearances": ["electrical_isolation", "lockout_tagout", "grounding"],
            "tasks": [
                {
                    "id": t.id,
                    "type": t.task_type.value,
                    "predecessors": t.predecessors
                }
                for t in tasks
            ]
        }
        constraint_result = self.constraint_checker.check_all(constraint_context)

        # Update plan status based on constraints
        if constraint_result["is_valid"]:
            plan.status = "ready"
        else:
            plan.status = "requires_review"
            plan.metadata["constraint_violations"] = [
                r for r in constraint_result["results"]
                if not r["is_satisfied"]
            ]

        # Store optimization metadata
        plan.metadata["optimization"] = {
            "status": result.status.value,
            "objective_value": result.objective_value,
            "improvements": result.improvements
        }

        return plan

    def _generate_tasks(
        self,
        request: PlanGenerationRequest
    ) -> list[SchedulingTask]:
        """Generate tasks from request using templates.

        Args:
            request: Plan generation request.

        Returns:
            List of scheduling tasks.
        """
        # Get template for operation type
        template = self._task_templates.get(
            request.operation_type.lower(),
            self._task_templates["maintenance"]  # Default
        )

        tasks: list[SchedulingTask] = []
        previous_task_id: Optional[str] = None

        for i, task_def in enumerate(template):
            task = SchedulingTask(
                name=task_def["name"],
                task_type=task_def["type"],
                equipment_ids=request.equipment_ids,
                duration_minutes=task_def.get("duration_minutes", 60),
                resources=task_def.get("resources", []),
                priority=request.priority,
                is_critical=task_def.get("is_critical", False),
                safety_requirements=task_def.get("safety_requirements", [])
            )

            # Set predecessor (sequential by default)
            if previous_task_id:
                task.predecessors = [previous_task_id]

            tasks.append(task)
            previous_task_id = task.id

        # Set successors
        for i, task in enumerate(tasks[:-1]):
            task.successors = [tasks[i + 1].id]

        return tasks

    def validate_plan(self, plan: SchedulingPlan) -> dict[str, Any]:
        """Validate a scheduling plan.

        Args:
            plan: Plan to validate.

        Returns:
            Validation result.
        """
        context = {
            "start_time": plan.start_time,
            "end_time": plan.end_time,
            "required_resources": plan.resources,
            "equipment_ids": plan.equipment_ids,
            "clearances": [],  # Would be populated from actual clearances
            "tasks": [
                {
                    "id": t.id,
                    "type": t.task_type.value,
                    "predecessors": t.predecessors
                }
                for t in plan.tasks
            ]
        }

        return self.constraint_checker.check_all(context)

    def get_supported_operations(self) -> list[str]:
        """Get list of supported operation types.

        Returns:
            List of operation type names.
        """
        return list(self._task_templates.keys())
