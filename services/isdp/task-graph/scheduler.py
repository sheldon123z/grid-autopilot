"""ISDP Task Graph Service - DAG Scheduler.

DAG-based task scheduler with topological sorting and conflict detection.
"""

import logging
from collections import defaultdict, deque
from datetime import datetime, timedelta
from typing import Any, Optional

from .models import (
    DependencyType,
    TaskGraph,
    TaskNode,
    TaskStatus,
)

logger = logging.getLogger(__name__)


class CycleDetectedError(Exception):
    """Raised when a cycle is detected in the task graph."""

    pass


class ConflictError(Exception):
    """Raised when a resource or schedule conflict is detected."""

    pass


class DAGScheduler:
    """DAG-based task scheduler.

    Provides topological sorting, critical path calculation,
    and schedule optimization for task graphs.
    """

    def __init__(self, max_concurrent: int = 50):
        """Initialize scheduler.

        Args:
            max_concurrent: Maximum concurrent task executions.
        """
        self.max_concurrent = max_concurrent
        self._running_tasks: set[str] = set()

    def topological_sort(self, graph: TaskGraph) -> list[str]:
        """Perform topological sort on the task graph.

        Args:
            graph: Task graph to sort.

        Returns:
            List of task IDs in topological order.

        Raises:
            CycleDetectedError: If a cycle is detected.
        """
        # Build adjacency list and in-degree count
        in_degree: dict[str, int] = defaultdict(int)
        adjacency: dict[str, list[str]] = defaultdict(list)

        for task_id in graph.tasks:
            in_degree[task_id] = 0

        for dep in graph.dependencies:
            if dep.dependency_type == DependencyType.FINISH_TO_START:
                adjacency[dep.from_task_id].append(dep.to_task_id)
                in_degree[dep.to_task_id] += 1

        # Also consider predecessors from tasks
        for task in graph.tasks.values():
            for pred_id in task.predecessors:
                if pred_id in graph.tasks:
                    if task.id not in adjacency[pred_id]:
                        adjacency[pred_id].append(task.id)
                        in_degree[task.id] += 1

        # Kahn's algorithm
        queue: deque[str] = deque()
        for task_id, degree in in_degree.items():
            if degree == 0:
                queue.append(task_id)

        result: list[str] = []
        while queue:
            task_id = queue.popleft()
            result.append(task_id)

            for successor_id in adjacency[task_id]:
                in_degree[successor_id] -= 1
                if in_degree[successor_id] == 0:
                    queue.append(successor_id)

        if len(result) != len(graph.tasks):
            raise CycleDetectedError(
                f"Cycle detected in task graph. Sorted {len(result)} of {len(graph.tasks)} tasks."
            )

        return result

    def detect_cycles(self, graph: TaskGraph) -> list[list[str]]:
        """Detect all cycles in the task graph.

        Args:
            graph: Task graph to check.

        Returns:
            List of cycles (each cycle is a list of task IDs).
        """
        cycles: list[list[str]] = []
        visited: set[str] = set()
        rec_stack: set[str] = set()
        path: list[str] = []

        def dfs(task_id: str) -> None:
            visited.add(task_id)
            rec_stack.add(task_id)
            path.append(task_id)

            task = graph.tasks.get(task_id)
            if task:
                for succ_id in task.successors:
                    if succ_id not in visited:
                        dfs(succ_id)
                    elif succ_id in rec_stack:
                        # Found cycle
                        cycle_start = path.index(succ_id)
                        cycles.append(path[cycle_start:] + [succ_id])

            path.pop()
            rec_stack.remove(task_id)

        for task_id in graph.tasks:
            if task_id not in visited:
                dfs(task_id)

        return cycles

    def calculate_critical_path(self, graph: TaskGraph) -> tuple[list[str], int]:
        """Calculate the critical path through the task graph.

        Args:
            graph: Task graph to analyze.

        Returns:
            Tuple of (critical path task IDs, total duration in seconds).
        """
        try:
            sorted_tasks = self.topological_sort(graph)
        except CycleDetectedError:
            return [], 0

        # Forward pass - earliest start/finish times
        earliest_start: dict[str, int] = {}
        earliest_finish: dict[str, int] = {}

        for task_id in sorted_tasks:
            task = graph.tasks[task_id]
            # Earliest start is max of all predecessor finish times
            es = 0
            for pred_id in task.predecessors:
                if pred_id in earliest_finish:
                    es = max(es, earliest_finish[pred_id])
            earliest_start[task_id] = es
            earliest_finish[task_id] = es + task.estimated_duration_seconds

        # Find total project duration
        project_duration = max(earliest_finish.values()) if earliest_finish else 0

        # Backward pass - latest start/finish times
        latest_finish: dict[str, int] = {}
        latest_start: dict[str, int] = {}

        for task_id in reversed(sorted_tasks):
            task = graph.tasks[task_id]
            # Latest finish is min of all successor start times
            if not task.successors:
                lf = project_duration
            else:
                lf = project_duration
                for succ_id in task.successors:
                    if succ_id in latest_start:
                        lf = min(lf, latest_start[succ_id])
            latest_finish[task_id] = lf
            latest_start[task_id] = lf - task.estimated_duration_seconds

        # Find critical path (tasks with zero slack)
        critical_path: list[str] = []
        for task_id in sorted_tasks:
            slack = latest_start[task_id] - earliest_start[task_id]
            if slack == 0:
                critical_path.append(task_id)

        return critical_path, project_duration

    def schedule(self, graph: TaskGraph, start_time: Optional[datetime] = None) -> TaskGraph:
        """Schedule tasks in the graph.

        Args:
            graph: Task graph to schedule.
            start_time: Project start time (defaults to now).

        Returns:
            Updated task graph with scheduled times.

        Raises:
            CycleDetectedError: If a cycle is detected.
        """
        if start_time is None:
            start_time = datetime.now()

        sorted_tasks = self.topological_sort(graph)

        # Calculate earliest start times
        earliest_start: dict[str, datetime] = {}
        earliest_finish: dict[str, datetime] = {}

        for task_id in sorted_tasks:
            task = graph.tasks[task_id]

            # Find earliest start based on predecessors
            es = start_time
            for pred_id in task.predecessors:
                if pred_id in earliest_finish:
                    # Find dependency lag
                    lag = 0
                    for dep in graph.dependencies:
                        if dep.from_task_id == pred_id and dep.to_task_id == task_id:
                            lag = dep.lag_seconds
                            break
                    pred_finish = earliest_finish[pred_id] + timedelta(seconds=lag)
                    if pred_finish > es:
                        es = pred_finish

            earliest_start[task_id] = es
            earliest_finish[task_id] = es + timedelta(seconds=task.estimated_duration_seconds)

            # Update task schedule
            task.scheduled_start = earliest_start[task_id]
            task.scheduled_end = earliest_finish[task_id]
            task.updated_at = datetime.now()

        graph.updated_at = datetime.now()
        return graph

    def detect_conflicts(self, graph: TaskGraph) -> list[dict[str, Any]]:
        """Detect resource and schedule conflicts.

        Args:
            graph: Task graph to check.

        Returns:
            List of conflict descriptions.
        """
        conflicts: list[dict[str, Any]] = []

        # Check resource conflicts
        resource_usage: dict[str, list[tuple[str, datetime, datetime]]] = defaultdict(list)

        for task in graph.tasks.values():
            if task.scheduled_start and task.scheduled_end:
                for resource_id in task.resources:
                    resource_usage[resource_id].append(
                        (task.id, task.scheduled_start, task.scheduled_end)
                    )

        for resource_id, usages in resource_usage.items():
            # Sort by start time
            usages.sort(key=lambda x: x[1])

            for i in range(len(usages) - 1):
                task1_id, start1, end1 = usages[i]
                task2_id, start2, end2 = usages[i + 1]

                # Check for overlap
                if start2 < end1:
                    resource = graph.resources.get(resource_id)
                    # Allow overlap if resource has capacity > 1
                    if resource is None or resource.capacity <= 1:
                        conflicts.append(
                            {
                                "type": "resource_conflict",
                                "resource_id": resource_id,
                                "task1_id": task1_id,
                                "task2_id": task2_id,
                                "overlap_start": start2.isoformat(),
                                "overlap_end": min(end1, end2).isoformat(),
                                "message": f"Resource {resource_id} is overbooked",
                            }
                        )

        # Check equipment conflicts
        equipment_usage: dict[str, list[tuple[str, datetime, datetime]]] = defaultdict(list)

        for task in graph.tasks.values():
            if task.scheduled_start and task.scheduled_end:
                for equip_id in task.equipment_ids:
                    equipment_usage[equip_id].append(
                        (task.id, task.scheduled_start, task.scheduled_end)
                    )

        for equip_id, usages in equipment_usage.items():
            usages.sort(key=lambda x: x[1])

            for i in range(len(usages) - 1):
                task1_id, start1, end1 = usages[i]
                task2_id, start2, end2 = usages[i + 1]

                if start2 < end1:
                    conflicts.append(
                        {
                            "type": "equipment_conflict",
                            "equipment_id": equip_id,
                            "task1_id": task1_id,
                            "task2_id": task2_id,
                            "overlap_start": start2.isoformat(),
                            "overlap_end": min(end1, end2).isoformat(),
                            "message": f"Equipment {equip_id} is scheduled for multiple tasks",
                        }
                    )

        return conflicts

    def get_next_tasks(self, graph: TaskGraph) -> list[TaskNode]:
        """Get the next batch of tasks to execute.

        Args:
            graph: Task graph.

        Returns:
            List of tasks ready for execution.
        """
        ready_tasks = graph.get_ready_tasks()

        # Sort by priority and scheduled start
        ready_tasks.sort(key=lambda t: (t.priority.value, t.scheduled_start or datetime.max))

        # Limit to max concurrent
        available_slots = self.max_concurrent - len(self._running_tasks)
        return ready_tasks[:available_slots]

    def start_task(self, graph: TaskGraph, task_id: str) -> bool:
        """Mark a task as started.

        Args:
            graph: Task graph.
            task_id: ID of task to start.

        Returns:
            True if task was started.
        """
        task = graph.get_task(task_id)
        if not task or task.status != TaskStatus.READY:
            return False

        if len(self._running_tasks) >= self.max_concurrent:
            logger.warning("Max concurrent tasks reached")
            return False

        task.start()
        self._running_tasks.add(task_id)
        logger.info("Started task: %s", task_id)
        return True

    def complete_task(
        self, graph: TaskGraph, task_id: str, output: Optional[dict[str, Any]] = None
    ) -> bool:
        """Mark a task as completed.

        Args:
            graph: Task graph.
            task_id: ID of task to complete.
            output: Task output/result.

        Returns:
            True if task was completed.
        """
        task = graph.get_task(task_id)
        if not task or task.status != TaskStatus.RUNNING:
            return False

        task.complete(output)
        self._running_tasks.discard(task_id)
        logger.info("Completed task: %s", task_id)

        # Update graph ready tasks
        graph.get_ready_tasks()
        return True

    def fail_task(self, graph: TaskGraph, task_id: str, error: str) -> bool:
        """Mark a task as failed.

        Args:
            graph: Task graph.
            task_id: ID of task that failed.
            error: Error message.

        Returns:
            True if task was marked as failed.
        """
        task = graph.get_task(task_id)
        if not task or task.status != TaskStatus.RUNNING:
            return False

        task.fail(error)
        self._running_tasks.discard(task_id)
        logger.error("Task failed: %s - %s", task_id, error)

        # Check for cascade failures
        graph.get_blocked_tasks()
        return True

    def get_progress(self, graph: TaskGraph) -> dict[str, Any]:
        """Get execution progress summary.

        Args:
            graph: Task graph.

        Returns:
            Progress summary.
        """
        status_counts: dict[str, int] = defaultdict(int)
        for task in graph.tasks.values():
            status_counts[task.status.value] += 1

        total = len(graph.tasks)
        completed = status_counts.get("completed", 0)
        running = status_counts.get("running", 0)
        failed = status_counts.get("failed", 0)

        return {
            "total_tasks": total,
            "completed": completed,
            "running": running,
            "failed": failed,
            "pending": status_counts.get("pending", 0),
            "ready": status_counts.get("ready", 0),
            "blocked": status_counts.get("blocked", 0),
            "cancelled": status_counts.get("cancelled", 0),
            "completion_percentage": (completed / total * 100) if total > 0 else 0,
            "is_complete": graph.is_complete,
            "has_failures": failed > 0,
        }
