"""Plan Optimizer module.

This module provides optimization capabilities for scheduling plans,
simulating OR-Tools behavior with a mock implementation.
"""

import random
from datetime import datetime, timedelta
from enum import Enum
from typing import Any, Optional

from pydantic import BaseModel, Field


class OptimizationObjective(str, Enum):
    """Optimization objectives."""

    MINIMIZE_TIME = "minimize_time"
    MINIMIZE_RISK = "minimize_risk"
    MINIMIZE_COST = "minimize_cost"
    MAXIMIZE_EFFICIENCY = "maximize_efficiency"
    BALANCED = "balanced"


class OptimizationStatus(str, Enum):
    """Status of optimization run."""

    OPTIMAL = "optimal"
    FEASIBLE = "feasible"
    INFEASIBLE = "infeasible"
    TIMEOUT = "timeout"
    ERROR = "error"


class TaskSchedule(BaseModel):
    """Optimized schedule for a single task.

    Attributes:
        task_id: Task identifier.
        start_time: Optimized start time.
        end_time: Optimized end time.
        assigned_resources: Assigned resources.
        priority_score: Priority score (higher = more important).
        slack_time: Available slack time in minutes.
    """

    task_id: str = Field(description="Task ID")
    start_time: datetime = Field(description="Optimized start time")
    end_time: datetime = Field(description="Optimized end time")
    assigned_resources: list[str] = Field(
        default_factory=list,
        description="Assigned resources"
    )
    priority_score: float = Field(
        default=1.0,
        ge=0.0,
        le=10.0,
        description="Priority score"
    )
    slack_time: float = Field(
        default=0.0,
        ge=0.0,
        description="Slack time in minutes"
    )


class OptimizationResult(BaseModel):
    """Result of optimization run.

    Attributes:
        status: Optimization status.
        objective_value: Final objective value.
        objective_type: Type of objective optimized.
        schedules: Optimized task schedules.
        total_duration: Total schedule duration.
        resource_utilization: Resource utilization percentage.
        solver_time_ms: Time spent in solver.
        iterations: Number of solver iterations.
        improvements: List of improvements made.
        metadata: Additional result metadata.
    """

    status: OptimizationStatus = Field(description="Optimization status")
    objective_value: float = Field(description="Final objective value")
    objective_type: OptimizationObjective = Field(
        description="Objective type"
    )
    schedules: list[TaskSchedule] = Field(
        default_factory=list,
        description="Optimized schedules"
    )
    total_duration: float = Field(
        default=0.0,
        description="Total duration in hours"
    )
    resource_utilization: float = Field(
        default=0.0,
        ge=0.0,
        le=100.0,
        description="Resource utilization %"
    )
    solver_time_ms: float = Field(
        default=0.0,
        description="Solver time in ms"
    )
    iterations: int = Field(
        default=0,
        description="Solver iterations"
    )
    improvements: list[str] = Field(
        default_factory=list,
        description="Improvements made"
    )
    metadata: dict[str, Any] = Field(
        default_factory=dict,
        description="Additional metadata"
    )


class TaskInput(BaseModel):
    """Input task for optimization.

    Attributes:
        id: Task identifier.
        name: Task name.
        duration_minutes: Expected duration in minutes.
        earliest_start: Earliest possible start time.
        latest_end: Latest possible end time.
        required_resources: Required resource types.
        predecessors: Predecessor task IDs.
        priority: Task priority (1-10).
        is_critical: Whether task is on critical path.
    """

    id: str = Field(description="Task ID")
    name: str = Field(default="", description="Task name")
    duration_minutes: int = Field(
        default=60,
        ge=15,
        le=720,
        description="Duration in minutes"
    )
    earliest_start: Optional[datetime] = Field(
        default=None,
        description="Earliest start"
    )
    latest_end: Optional[datetime] = Field(
        default=None,
        description="Latest end"
    )
    required_resources: list[str] = Field(
        default_factory=list,
        description="Required resources"
    )
    predecessors: list[str] = Field(
        default_factory=list,
        description="Predecessor IDs"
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


class OptimizationConfig(BaseModel):
    """Configuration for optimization.

    Attributes:
        objective: Optimization objective.
        max_solver_time_seconds: Maximum solver time.
        time_weight: Weight for time objective.
        risk_weight: Weight for risk objective.
        cost_weight: Weight for cost objective.
        buffer_time_minutes: Buffer between tasks.
        allow_parallel: Allow parallel task execution.
        max_parallel_tasks: Maximum parallel tasks.
    """

    objective: OptimizationObjective = Field(
        default=OptimizationObjective.BALANCED,
        description="Optimization objective"
    )
    max_solver_time_seconds: int = Field(
        default=60,
        ge=1,
        le=600,
        description="Max solver time"
    )
    time_weight: float = Field(
        default=0.4,
        ge=0.0,
        le=1.0,
        description="Time weight"
    )
    risk_weight: float = Field(
        default=0.4,
        ge=0.0,
        le=1.0,
        description="Risk weight"
    )
    cost_weight: float = Field(
        default=0.2,
        ge=0.0,
        le=1.0,
        description="Cost weight"
    )
    buffer_time_minutes: int = Field(
        default=10,
        ge=0,
        le=60,
        description="Buffer time"
    )
    allow_parallel: bool = Field(
        default=True,
        description="Allow parallel execution"
    )
    max_parallel_tasks: int = Field(
        default=3,
        ge=1,
        le=10,
        description="Max parallel tasks"
    )


class MockOptimizer:
    """Mock optimizer simulating OR-Tools behavior.

    This class provides a mock implementation of a constraint
    programming optimizer for scheduling. In production, this
    would be replaced with actual OR-Tools integration.
    """

    def __init__(self, config: Optional[OptimizationConfig] = None):
        """Initialize the optimizer.

        Args:
            config: Optimization configuration.
        """
        self.config = config or OptimizationConfig()
        self._available_resources = {
            "crew_1", "crew_2", "crew_3",
            "tools_set_1", "tools_set_2",
            "safety_kit_1", "safety_kit_2",
            "crane_1", "generator_1"
        }

    def optimize(
        self,
        tasks: list[TaskInput],
        base_time: Optional[datetime] = None
    ) -> OptimizationResult:
        """Optimize the given tasks.

        Args:
            tasks: List of tasks to optimize.
            base_time: Base time for scheduling. Uses now if not provided.

        Returns:
            OptimizationResult with optimized schedules.
        """
        start_time = datetime.now()
        base_time = base_time or datetime.now()

        if not tasks:
            return OptimizationResult(
                status=OptimizationStatus.OPTIMAL,
                objective_value=1.0,
                objective_type=self.config.objective,
                schedules=[],
                total_duration=0.0,
                resource_utilization=0.0,
                solver_time_ms=0.0,
                iterations=0
            )

        try:
            # Build dependency graph
            task_map = {t.id: t for t in tasks}
            schedules = self._schedule_tasks(tasks, task_map, base_time)

            # Calculate metrics
            total_duration = self._calculate_duration(schedules)
            resource_util = self._calculate_utilization(schedules)
            objective_value = self._calculate_objective(
                schedules, total_duration, resource_util
            )
            improvements = self._identify_improvements(tasks, schedules)

            solver_time = (datetime.now() - start_time).total_seconds() * 1000

            return OptimizationResult(
                status=OptimizationStatus.OPTIMAL,
                objective_value=objective_value,
                objective_type=self.config.objective,
                schedules=schedules,
                total_duration=total_duration,
                resource_utilization=resource_util,
                solver_time_ms=solver_time,
                iterations=len(tasks) * 2,  # Mock iteration count
                improvements=improvements,
                metadata={
                    "task_count": len(tasks),
                    "config": self.config.model_dump()
                }
            )

        except Exception as e:
            solver_time = (datetime.now() - start_time).total_seconds() * 1000
            return OptimizationResult(
                status=OptimizationStatus.ERROR,
                objective_value=0.0,
                objective_type=self.config.objective,
                solver_time_ms=solver_time,
                iterations=0,
                metadata={"error": str(e)}
            )

    def _schedule_tasks(
        self,
        tasks: list[TaskInput],
        task_map: dict[str, TaskInput],
        base_time: datetime
    ) -> list[TaskSchedule]:
        """Schedule tasks respecting dependencies.

        Args:
            tasks: List of tasks.
            task_map: Map of task IDs to tasks.
            base_time: Base scheduling time.

        Returns:
            List of scheduled tasks.
        """
        schedules: list[TaskSchedule] = []
        scheduled_ids: set[str] = set()
        end_times: dict[str, datetime] = {}

        # Sort by priority and dependencies
        sorted_tasks = sorted(
            tasks,
            key=lambda t: (-t.priority, len(t.predecessors))
        )

        current_time = base_time
        resource_pool = list(self._available_resources)

        for task in sorted_tasks:
            # Wait for predecessors
            if task.predecessors:
                pred_end_times = [
                    end_times.get(p, base_time)
                    for p in task.predecessors
                    if p in scheduled_ids
                ]
                if pred_end_times:
                    current_time = max(
                        current_time,
                        max(pred_end_times) + timedelta(
                            minutes=self.config.buffer_time_minutes
                        )
                    )

            # Apply earliest start constraint
            if task.earliest_start and current_time < task.earliest_start:
                current_time = task.earliest_start

            # Calculate times
            start = current_time
            end = start + timedelta(minutes=task.duration_minutes)

            # Check latest end constraint
            if task.latest_end and end > task.latest_end:
                # Try to compress by reducing buffer
                start = task.latest_end - timedelta(
                    minutes=task.duration_minutes
                )
                end = task.latest_end

            # Assign resources
            assigned = self._assign_resources(
                task.required_resources,
                resource_pool
            )

            # Calculate slack
            slack = 0.0
            if task.latest_end:
                slack = max(
                    0,
                    (task.latest_end - end).total_seconds() / 60
                )

            schedule = TaskSchedule(
                task_id=task.id,
                start_time=start,
                end_time=end,
                assigned_resources=assigned,
                priority_score=float(task.priority),
                slack_time=slack
            )
            schedules.append(schedule)

            scheduled_ids.add(task.id)
            end_times[task.id] = end

            # Update current time for non-parallel tasks
            if not self.config.allow_parallel or \
               len(schedules) % self.config.max_parallel_tasks == 0:
                current_time = end + timedelta(
                    minutes=self.config.buffer_time_minutes
                )

        return schedules

    def _assign_resources(
        self,
        required: list[str],
        pool: list[str]
    ) -> list[str]:
        """Assign resources from the pool.

        Args:
            required: Required resource types.
            pool: Available resource pool.

        Returns:
            List of assigned resources.
        """
        assigned = []
        for req in required:
            # Find matching resource
            for resource in pool:
                if req.lower() in resource.lower():
                    assigned.append(resource)
                    break
            else:
                # Assign generic resource
                if pool:
                    assigned.append(pool[0])
        return assigned

    def _calculate_duration(self, schedules: list[TaskSchedule]) -> float:
        """Calculate total schedule duration.

        Args:
            schedules: List of scheduled tasks.

        Returns:
            Total duration in hours.
        """
        if not schedules:
            return 0.0

        earliest = min(s.start_time for s in schedules)
        latest = max(s.end_time for s in schedules)

        return (latest - earliest).total_seconds() / 3600

    def _calculate_utilization(
        self,
        schedules: list[TaskSchedule]
    ) -> float:
        """Calculate resource utilization.

        Args:
            schedules: List of scheduled tasks.

        Returns:
            Utilization percentage.
        """
        if not schedules:
            return 0.0

        # Mock calculation
        used_resources = set()
        for s in schedules:
            used_resources.update(s.assigned_resources)

        return (len(used_resources) / len(self._available_resources)) * 100

    def _calculate_objective(
        self,
        schedules: list[TaskSchedule],
        duration: float,
        utilization: float
    ) -> float:
        """Calculate objective value.

        Args:
            schedules: List of scheduled tasks.
            duration: Total duration.
            utilization: Resource utilization.

        Returns:
            Objective value (0-1, higher is better).
        """
        if self.config.objective == OptimizationObjective.MINIMIZE_TIME:
            # Lower duration = better
            return max(0, 1 - (duration / 24))  # Normalize to 24h

        elif self.config.objective == OptimizationObjective.MAXIMIZE_EFFICIENCY:
            return utilization / 100

        elif self.config.objective == OptimizationObjective.BALANCED:
            time_score = max(0, 1 - (duration / 24))
            util_score = utilization / 100
            slack_score = sum(s.slack_time for s in schedules) / \
                         (len(schedules) * 60) if schedules else 0

            return (
                self.config.time_weight * time_score +
                self.config.cost_weight * util_score +
                (1 - self.config.time_weight - self.config.cost_weight) *
                slack_score
            )

        else:
            return 0.8 + random.uniform(0, 0.2)  # Mock

    def _identify_improvements(
        self,
        original_tasks: list[TaskInput],
        schedules: list[TaskSchedule]
    ) -> list[str]:
        """Identify improvements made during optimization.

        Args:
            original_tasks: Original task inputs.
            schedules: Optimized schedules.

        Returns:
            List of improvement descriptions.
        """
        improvements = []

        if not schedules:
            return improvements

        # Check if we reduced total duration
        original_duration = sum(
            t.duration_minutes for t in original_tasks
        ) / 60
        optimized_duration = self._calculate_duration(schedules)

        if optimized_duration < original_duration:
            reduction = (1 - optimized_duration / original_duration) * 100
            improvements.append(
                f"Reduced total duration by {reduction:.1f}% through "
                f"parallel execution"
            )

        # Check resource optimization
        util = self._calculate_utilization(schedules)
        if util > 60:
            improvements.append(
                f"Achieved {util:.1f}% resource utilization"
            )

        # Check critical path
        critical_tasks = [
            t for t in original_tasks if t.is_critical
        ]
        if critical_tasks:
            improvements.append(
                f"Prioritized {len(critical_tasks)} critical path tasks"
            )

        # Check buffer optimization
        total_slack = sum(s.slack_time for s in schedules)
        if total_slack > 30:
            improvements.append(
                f"Created {total_slack:.0f} minutes of schedule slack "
                f"for contingencies"
            )

        return improvements


class ObjectiveFunctions:
    """Collection of objective functions for optimization."""

    @staticmethod
    def minimize_makespan(schedules: list[TaskSchedule]) -> float:
        """Minimize total schedule duration.

        Args:
            schedules: List of scheduled tasks.

        Returns:
            Objective value (lower is better).
        """
        if not schedules:
            return 0.0

        earliest = min(s.start_time for s in schedules)
        latest = max(s.end_time for s in schedules)

        return (latest - earliest).total_seconds() / 3600

    @staticmethod
    def minimize_resource_conflicts(
        schedules: list[TaskSchedule]
    ) -> float:
        """Minimize resource conflicts.

        Args:
            schedules: List of scheduled tasks.

        Returns:
            Number of overlapping resource assignments.
        """
        conflicts = 0

        for i, s1 in enumerate(schedules):
            for s2 in schedules[i+1:]:
                # Check time overlap
                if s1.start_time < s2.end_time and s2.start_time < s1.end_time:
                    # Check resource overlap
                    common = set(s1.assigned_resources) & \
                             set(s2.assigned_resources)
                    conflicts += len(common)

        return float(conflicts)

    @staticmethod
    def maximize_priority_satisfaction(
        schedules: list[TaskSchedule]
    ) -> float:
        """Maximize satisfaction of high-priority tasks.

        Higher priority tasks should start earlier.

        Args:
            schedules: List of scheduled tasks.

        Returns:
            Priority satisfaction score (higher is better).
        """
        if not schedules:
            return 1.0

        # Sort by start time
        by_start = sorted(schedules, key=lambda s: s.start_time)

        # Check if priority order is maintained
        score = 0.0
        for i, s in enumerate(by_start):
            expected_position = sum(
                1 for other in schedules
                if other.priority_score > s.priority_score
            )
            if i <= expected_position:
                score += 1

        return score / len(schedules)

    @staticmethod
    def minimize_idle_time(schedules: list[TaskSchedule]) -> float:
        """Minimize idle time between tasks.

        Args:
            schedules: List of scheduled tasks.

        Returns:
            Total idle time in hours.
        """
        if len(schedules) < 2:
            return 0.0

        by_start = sorted(schedules, key=lambda s: s.start_time)
        total_idle = 0.0

        for i in range(1, len(by_start)):
            gap = (by_start[i].start_time - by_start[i-1].end_time)
            if gap.total_seconds() > 0:
                total_idle += gap.total_seconds() / 3600

        return total_idle
