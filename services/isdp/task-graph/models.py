"""ISDP Task Graph Service - Data Models.

Task, dependency, and resource models for the task graph.
"""

import uuid
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Optional


class TaskStatus(str, Enum):
    """Task execution status."""

    PENDING = "pending"
    READY = "ready"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"
    BLOCKED = "blocked"


class TaskPriority(int, Enum):
    """Task priority levels."""

    CRITICAL = 1
    HIGH = 2
    MEDIUM = 3
    LOW = 4
    BACKGROUND = 5


class DependencyType(str, Enum):
    """Task dependency types."""

    FINISH_TO_START = "finish_to_start"  # B starts after A finishes
    START_TO_START = "start_to_start"    # B starts when A starts
    FINISH_TO_FINISH = "finish_to_finish"  # B finishes when A finishes
    START_TO_FINISH = "start_to_finish"  # B finishes when A starts


class ResourceType(str, Enum):
    """Resource types."""

    EQUIPMENT = "equipment"
    PERSONNEL = "personnel"
    TOOL = "tool"
    MATERIAL = "material"
    TIME_SLOT = "time_slot"


@dataclass
class Resource:
    """Resource entity.

    Attributes:
        id: Unique resource identifier.
        name: Resource name.
        resource_type: Type of resource.
        capacity: Total capacity/quantity.
        available: Currently available amount.
        metadata: Additional resource metadata.
    """

    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    name: str = ""
    resource_type: ResourceType = ResourceType.EQUIPMENT
    capacity: float = 1.0
    available: float = 1.0
    metadata: dict[str, Any] = field(default_factory=dict)

    def allocate(self, amount: float = 1.0) -> bool:
        """Allocate resource.

        Args:
            amount: Amount to allocate.

        Returns:
            True if allocation successful.
        """
        if self.available >= amount:
            self.available -= amount
            return True
        return False

    def release(self, amount: float = 1.0) -> None:
        """Release allocated resource.

        Args:
            amount: Amount to release.
        """
        self.available = min(self.capacity, self.available + amount)


@dataclass
class Dependency:
    """Task dependency definition.

    Attributes:
        from_task_id: Source task ID.
        to_task_id: Target task ID.
        dependency_type: Type of dependency relationship.
        lag_seconds: Time lag between tasks (can be negative).
        condition: Optional condition for dependency.
    """

    from_task_id: str
    to_task_id: str
    dependency_type: DependencyType = DependencyType.FINISH_TO_START
    lag_seconds: int = 0
    condition: Optional[str] = None


@dataclass
class TaskNode:
    """Task node in the graph.

    Attributes:
        id: Unique task identifier.
        name: Task name.
        description: Task description.
        task_type: Type of task.
        status: Current execution status.
        priority: Task priority.
        parent_id: Parent task ID (for subtasks).
        equipment_ids: Associated equipment.
        resources: Required resources.
        predecessors: Predecessor task IDs.
        successors: Successor task IDs.
        estimated_duration_seconds: Estimated duration.
        actual_duration_seconds: Actual duration after completion.
        scheduled_start: Scheduled start time.
        scheduled_end: Scheduled end time.
        actual_start: Actual start time.
        actual_end: Actual end time.
        progress: Completion progress (0-100).
        output: Task output/result.
        error: Error message if failed.
        retry_count: Number of retries attempted.
        max_retries: Maximum retry attempts.
        metadata: Additional task metadata.
        created_at: Creation timestamp.
        updated_at: Last update timestamp.
    """

    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    name: str = ""
    description: str = ""
    task_type: str = "generic"
    status: TaskStatus = TaskStatus.PENDING
    priority: TaskPriority = TaskPriority.MEDIUM
    parent_id: Optional[str] = None
    equipment_ids: list[str] = field(default_factory=list)
    resources: list[str] = field(default_factory=list)
    predecessors: list[str] = field(default_factory=list)
    successors: list[str] = field(default_factory=list)
    estimated_duration_seconds: int = 0
    actual_duration_seconds: Optional[int] = None
    scheduled_start: Optional[datetime] = None
    scheduled_end: Optional[datetime] = None
    actual_start: Optional[datetime] = None
    actual_end: Optional[datetime] = None
    progress: int = 0
    output: Optional[dict[str, Any]] = None
    error: Optional[str] = None
    retry_count: int = 0
    max_retries: int = 3
    metadata: dict[str, Any] = field(default_factory=dict)
    created_at: datetime = field(default_factory=datetime.now)
    updated_at: datetime = field(default_factory=datetime.now)

    @property
    def is_ready(self) -> bool:
        """Check if task is ready to execute."""
        return self.status == TaskStatus.READY

    @property
    def is_complete(self) -> bool:
        """Check if task is complete."""
        return self.status in (TaskStatus.COMPLETED, TaskStatus.FAILED, TaskStatus.CANCELLED)

    @property
    def can_retry(self) -> bool:
        """Check if task can be retried."""
        return self.status == TaskStatus.FAILED and self.retry_count < self.max_retries

    def start(self) -> None:
        """Mark task as started."""
        self.status = TaskStatus.RUNNING
        self.actual_start = datetime.now()
        self.updated_at = datetime.now()

    def complete(self, output: Optional[dict[str, Any]] = None) -> None:
        """Mark task as completed.

        Args:
            output: Task output/result.
        """
        self.status = TaskStatus.COMPLETED
        self.actual_end = datetime.now()
        self.progress = 100
        self.output = output
        if self.actual_start:
            self.actual_duration_seconds = int(
                (self.actual_end - self.actual_start).total_seconds()
            )
        self.updated_at = datetime.now()

    def fail(self, error: str) -> None:
        """Mark task as failed.

        Args:
            error: Error message.
        """
        self.status = TaskStatus.FAILED
        self.actual_end = datetime.now()
        self.error = error
        if self.actual_start:
            self.actual_duration_seconds = int(
                (self.actual_end - self.actual_start).total_seconds()
            )
        self.updated_at = datetime.now()

    def cancel(self) -> None:
        """Mark task as cancelled."""
        self.status = TaskStatus.CANCELLED
        self.actual_end = datetime.now()
        self.updated_at = datetime.now()

    def retry(self) -> bool:
        """Retry failed task.

        Returns:
            True if retry initiated, False if max retries exceeded.
        """
        if not self.can_retry:
            return False
        self.retry_count += 1
        self.status = TaskStatus.PENDING
        self.error = None
        self.actual_start = None
        self.actual_end = None
        self.updated_at = datetime.now()
        return True

    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary.

        Returns:
            Dictionary representation.
        """
        return {
            "id": self.id,
            "name": self.name,
            "description": self.description,
            "task_type": self.task_type,
            "status": self.status.value,
            "priority": self.priority.value,
            "parent_id": self.parent_id,
            "equipment_ids": self.equipment_ids,
            "resources": self.resources,
            "predecessors": self.predecessors,
            "successors": self.successors,
            "estimated_duration_seconds": self.estimated_duration_seconds,
            "actual_duration_seconds": self.actual_duration_seconds,
            "scheduled_start": self.scheduled_start.isoformat() if self.scheduled_start else None,
            "scheduled_end": self.scheduled_end.isoformat() if self.scheduled_end else None,
            "actual_start": self.actual_start.isoformat() if self.actual_start else None,
            "actual_end": self.actual_end.isoformat() if self.actual_end else None,
            "progress": self.progress,
            "output": self.output,
            "error": self.error,
            "retry_count": self.retry_count,
            "max_retries": self.max_retries,
            "metadata": self.metadata,
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat(),
        }


@dataclass
class TaskGraph:
    """Task graph container.

    Attributes:
        id: Unique graph identifier.
        name: Graph name.
        description: Graph description.
        tasks: Task nodes in the graph.
        dependencies: Dependencies between tasks.
        resources: Available resources.
        status: Overall graph status.
        created_at: Creation timestamp.
        updated_at: Last update timestamp.
    """

    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    name: str = ""
    description: str = ""
    tasks: dict[str, TaskNode] = field(default_factory=dict)
    dependencies: list[Dependency] = field(default_factory=list)
    resources: dict[str, Resource] = field(default_factory=dict)
    status: str = "draft"
    created_at: datetime = field(default_factory=datetime.now)
    updated_at: datetime = field(default_factory=datetime.now)

    def add_task(self, task: TaskNode) -> None:
        """Add a task to the graph.

        Args:
            task: Task node to add.
        """
        self.tasks[task.id] = task
        self.updated_at = datetime.now()

    def remove_task(self, task_id: str) -> bool:
        """Remove a task from the graph.

        Args:
            task_id: ID of task to remove.

        Returns:
            True if task was removed.
        """
        if task_id in self.tasks:
            # Remove from dependencies
            self.dependencies = [
                d for d in self.dependencies
                if d.from_task_id != task_id and d.to_task_id != task_id
            ]
            # Remove from other tasks' predecessors/successors
            for task in self.tasks.values():
                if task_id in task.predecessors:
                    task.predecessors.remove(task_id)
                if task_id in task.successors:
                    task.successors.remove(task_id)
            # Remove task
            del self.tasks[task_id]
            self.updated_at = datetime.now()
            return True
        return False

    def add_dependency(self, dependency: Dependency) -> bool:
        """Add a dependency between tasks.

        Args:
            dependency: Dependency to add.

        Returns:
            True if dependency was added.
        """
        if (dependency.from_task_id not in self.tasks or
                dependency.to_task_id not in self.tasks):
            return False

        self.dependencies.append(dependency)

        # Update task references
        from_task = self.tasks[dependency.from_task_id]
        to_task = self.tasks[dependency.to_task_id]

        if dependency.to_task_id not in from_task.successors:
            from_task.successors.append(dependency.to_task_id)
        if dependency.from_task_id not in to_task.predecessors:
            to_task.predecessors.append(dependency.from_task_id)

        self.updated_at = datetime.now()
        return True

    def get_task(self, task_id: str) -> Optional[TaskNode]:
        """Get a task by ID.

        Args:
            task_id: Task ID.

        Returns:
            Task node if found.
        """
        return self.tasks.get(task_id)

    def get_ready_tasks(self) -> list[TaskNode]:
        """Get tasks that are ready to execute.

        Returns:
            List of ready tasks.
        """
        ready = []
        for task in self.tasks.values():
            if task.status == TaskStatus.PENDING:
                # Check if all predecessors are complete
                predecessors_complete = all(
                    self.tasks[pred_id].status == TaskStatus.COMPLETED
                    for pred_id in task.predecessors
                    if pred_id in self.tasks
                )
                if predecessors_complete:
                    task.status = TaskStatus.READY
                    ready.append(task)
            elif task.status == TaskStatus.READY:
                ready.append(task)
        return ready

    def get_blocked_tasks(self) -> list[TaskNode]:
        """Get tasks that are blocked.

        Returns:
            List of blocked tasks.
        """
        blocked = []
        for task in self.tasks.values():
            if task.status == TaskStatus.PENDING:
                for pred_id in task.predecessors:
                    pred = self.tasks.get(pred_id)
                    if pred and pred.status in (TaskStatus.FAILED, TaskStatus.CANCELLED):
                        task.status = TaskStatus.BLOCKED
                        blocked.append(task)
                        break
        return blocked

    def get_subtasks(self, parent_id: str) -> list[TaskNode]:
        """Get subtasks of a parent task.

        Args:
            parent_id: Parent task ID.

        Returns:
            List of subtasks.
        """
        return [
            task for task in self.tasks.values()
            if task.parent_id == parent_id
        ]

    def get_root_tasks(self) -> list[TaskNode]:
        """Get root tasks (no parent).

        Returns:
            List of root tasks.
        """
        return [
            task for task in self.tasks.values()
            if task.parent_id is None
        ]

    @property
    def is_complete(self) -> bool:
        """Check if all tasks are complete."""
        return all(task.is_complete for task in self.tasks.values())

    @property
    def completion_percentage(self) -> float:
        """Calculate overall completion percentage.

        Returns:
            Completion percentage (0-100).
        """
        if not self.tasks:
            return 0.0
        completed = sum(1 for t in self.tasks.values() if t.status == TaskStatus.COMPLETED)
        return (completed / len(self.tasks)) * 100

    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary.

        Returns:
            Dictionary representation.
        """
        return {
            "id": self.id,
            "name": self.name,
            "description": self.description,
            "tasks": [task.to_dict() for task in self.tasks.values()],
            "dependencies": [
                {
                    "from_task_id": d.from_task_id,
                    "to_task_id": d.to_task_id,
                    "dependency_type": d.dependency_type.value,
                    "lag_seconds": d.lag_seconds,
                    "condition": d.condition,
                }
                for d in self.dependencies
            ],
            "resources": [
                {
                    "id": r.id,
                    "name": r.name,
                    "resource_type": r.resource_type.value,
                    "capacity": r.capacity,
                    "available": r.available,
                }
                for r in self.resources.values()
            ],
            "status": self.status,
            "completion_percentage": self.completion_percentage,
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat(),
        }
