"""Unit tests for the ISDP Task Graph Service.

Tests cover:
- Task and graph models
- Task decomposition
- DAG scheduling and topological sort
- Critical path calculation
- Conflict detection
"""

import pytest
from datetime import datetime, timedelta
from typing import Any
import sys
import importlib.util

# Load modules with dynamic imports to handle relative imports
def _load_module(name: str, path: str):
    """Load module from file path."""
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module

    # Read and modify content to fix relative imports
    with open(path) as f:
        content = f.read()

    # Replace relative imports
    content = content.replace('from .models import', 'from models import')
    content = content.replace('from .config import', 'from config import')

    exec(compile(content, path, 'exec'), module.__dict__)
    return module


# Load modules
import os
_test_file_path = os.path.abspath(__file__)
_base_path = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(_test_file_path))))
_task_graph_path = os.path.join(_base_path, 'services', 'isdp', 'task-graph')

# Load models first
_models_path = os.path.join(_task_graph_path, 'models.py')
models = _load_module('models', _models_path)

# Import classes from models
TaskGraph = models.TaskGraph
TaskNode = models.TaskNode
TaskStatus = models.TaskStatus
TaskPriority = models.TaskPriority
Dependency = models.Dependency
DependencyType = models.DependencyType
Resource = models.Resource
ResourceType = models.ResourceType

# Load scheduler
_scheduler_path = os.path.join(_task_graph_path, 'scheduler.py')
scheduler_module = _load_module('scheduler', _scheduler_path)
DAGScheduler = scheduler_module.DAGScheduler
CycleDetectedError = scheduler_module.CycleDetectedError

# Load decomposer
_decomposer_path = os.path.join(_task_graph_path, 'decomposer.py')
decomposer_module = _load_module('decomposer', _decomposer_path)
TaskDecomposer = decomposer_module.TaskDecomposer
TASK_TEMPLATES = decomposer_module.TASK_TEMPLATES


# ============================================
# Model Tests
# ============================================

class TestTaskNode:
    """Tests for TaskNode model."""

    def test_create_task_node(self):
        """Test creating a basic task node."""
        task = TaskNode(
            name="Test Task",
            description="A test task",
            task_type="inspection"
        )

        assert task.name == "Test Task"
        assert task.description == "A test task"
        assert task.task_type == "inspection"
        assert task.status == TaskStatus.PENDING
        assert task.priority == TaskPriority.MEDIUM
        assert task.id is not None

    def test_task_status_transitions(self):
        """Test task status transitions."""
        task = TaskNode(name="Test")

        # Start task
        task.start()
        assert task.status == TaskStatus.RUNNING
        assert task.actual_start is not None

        # Complete task
        task.complete({"result": "success"})
        assert task.status == TaskStatus.COMPLETED
        assert task.actual_end is not None
        assert task.progress == 100
        assert task.output == {"result": "success"}

    def test_task_failure(self):
        """Test task failure handling."""
        task = TaskNode(name="Test")
        task.start()

        task.fail("Connection error")
        assert task.status == TaskStatus.FAILED
        assert task.error == "Connection error"
        assert task.actual_end is not None

    def test_task_retry(self):
        """Test task retry mechanism."""
        task = TaskNode(name="Test", max_retries=3)
        task.start()
        task.fail("Error")

        # First retry
        assert task.can_retry
        success = task.retry()
        assert success
        assert task.retry_count == 1
        assert task.status == TaskStatus.PENDING

        # Exhaust retries
        for _ in range(2):
            task.start()
            task.fail("Error")
            task.retry()

        # Fourth failure
        task.start()
        task.fail("Error")
        assert not task.can_retry

    def test_task_to_dict(self):
        """Test task serialization to dictionary."""
        task = TaskNode(
            name="Test",
            task_type="maintenance",
            priority=TaskPriority.HIGH
        )

        data = task.to_dict()
        assert data["name"] == "Test"
        assert data["task_type"] == "maintenance"
        assert data["priority"] == 2  # HIGH = 2
        assert "id" in data
        assert "created_at" in data


class TestTaskGraph:
    """Tests for TaskGraph model."""

    def test_create_empty_graph(self):
        """Test creating an empty task graph."""
        graph = TaskGraph(name="Test Graph")

        assert graph.name == "Test Graph"
        assert len(graph.tasks) == 0
        assert len(graph.dependencies) == 0
        assert graph.completion_percentage == 0.0

    def test_add_tasks(self):
        """Test adding tasks to a graph."""
        graph = TaskGraph(name="Test")

        task1 = TaskNode(name="Task 1")
        task2 = TaskNode(name="Task 2")

        graph.add_task(task1)
        graph.add_task(task2)

        assert len(graph.tasks) == 2
        assert graph.get_task(task1.id) is task1
        assert graph.get_task(task2.id) is task2

    def test_add_dependency(self):
        """Test adding dependencies between tasks."""
        graph = TaskGraph(name="Test")

        task1 = TaskNode(name="Task 1")
        task2 = TaskNode(name="Task 2")

        graph.add_task(task1)
        graph.add_task(task2)

        dep = Dependency(
            from_task_id=task1.id,
            to_task_id=task2.id,
            dependency_type=DependencyType.FINISH_TO_START
        )

        success = graph.add_dependency(dep)
        assert success
        assert task2.id in task1.successors
        assert task1.id in task2.predecessors

    def test_remove_task(self):
        """Test removing a task from a graph."""
        graph = TaskGraph(name="Test")

        task1 = TaskNode(name="Task 1")
        task2 = TaskNode(name="Task 2")

        graph.add_task(task1)
        graph.add_task(task2)

        dep = Dependency(from_task_id=task1.id, to_task_id=task2.id)
        graph.add_dependency(dep)

        # Remove task1
        success = graph.remove_task(task1.id)
        assert success
        assert task1.id not in graph.tasks
        assert task1.id not in task2.predecessors
        assert len(graph.dependencies) == 0

    def test_ready_tasks(self):
        """Test getting ready tasks."""
        graph = TaskGraph(name="Test")

        task1 = TaskNode(name="Task 1")
        task2 = TaskNode(name="Task 2")
        task3 = TaskNode(name="Task 3")

        graph.add_task(task1)
        graph.add_task(task2)
        graph.add_task(task3)

        # task2 depends on task1
        graph.add_dependency(Dependency(from_task_id=task1.id, to_task_id=task2.id))
        # task3 depends on task2
        graph.add_dependency(Dependency(from_task_id=task2.id, to_task_id=task3.id))

        # Initially, only task1 should be ready
        ready = graph.get_ready_tasks()
        assert len(ready) == 1
        assert ready[0].id == task1.id

        # Complete task1, task2 should become ready
        task1.status = TaskStatus.COMPLETED
        ready = graph.get_ready_tasks()
        assert len(ready) == 1
        assert ready[0].id == task2.id

    def test_completion_percentage(self):
        """Test completion percentage calculation."""
        graph = TaskGraph(name="Test")

        for i in range(4):
            task = TaskNode(name=f"Task {i}")
            graph.add_task(task)

        assert graph.completion_percentage == 0.0

        # Complete 2 of 4 tasks
        tasks = list(graph.tasks.values())
        tasks[0].status = TaskStatus.COMPLETED
        tasks[1].status = TaskStatus.COMPLETED

        assert graph.completion_percentage == 50.0


# ============================================
# Decomposer Tests
# ============================================

class TestTaskDecomposer:
    """Tests for TaskDecomposer."""

    def test_available_templates(self):
        """Test that all expected templates are available."""
        decomposer = TaskDecomposer()

        expected_templates = ["maintenance", "inspection", "switching", "repair", "emergency"]
        for template_name in expected_templates:
            assert template_name in decomposer.templates

    def test_decompose_maintenance(self):
        """Test decomposing a maintenance task."""
        decomposer = TaskDecomposer()

        graph = decomposer.decompose(
            task_type="maintenance",
            equipment_ids=["TR-001"],
            priority=2
        )

        assert graph is not None
        assert len(graph.tasks) > 1  # Root + subtasks

        # Check root task exists
        root_tasks = graph.get_root_tasks()
        assert len(root_tasks) == 1
        assert "maintenance" in root_tasks[0].task_type.lower() or "作业" in root_tasks[0].name

    def test_decompose_with_custom_subtasks(self):
        """Test decomposing with custom subtasks."""
        decomposer = TaskDecomposer()

        custom_subtasks = [
            {"name": "Custom Step 1", "type": "custom1", "duration": 1800},
            {"name": "Custom Step 2", "type": "custom2", "duration": 3600},
        ]

        graph = decomposer.decompose(
            task_type="custom",
            equipment_ids=["EQ-001"],
            custom_subtasks=custom_subtasks
        )

        assert graph is not None
        # Root + 2 custom subtasks
        assert len(graph.tasks) == 3

    def test_decompose_from_text_maintenance(self):
        """Test decomposing from Chinese text - maintenance."""
        decomposer = TaskDecomposer()

        graph = decomposer.decompose_from_text(
            "对主变TR-001进行检修维护作业"
        )

        assert graph is not None
        assert "maintenance" in graph.tasks[list(graph.tasks.keys())[0]].task_type or len(graph.tasks) > 1

    def test_decompose_from_text_inspection(self):
        """Test decomposing from Chinese text - inspection."""
        decomposer = TaskDecomposer()

        graph = decomposer.decompose_from_text(
            "对断路器BR-001进行巡检"
        )

        assert graph is not None
        assert len(graph.tasks) > 0

    def test_decompose_from_text_emergency(self):
        """Test decomposing from Chinese text - emergency."""
        decomposer = TaskDecomposer()

        graph = decomposer.decompose_from_text(
            "紧急处理线路L-001故障"
        )

        assert graph is not None
        # Emergency should have higher priority
        root_tasks = graph.get_root_tasks()
        assert len(root_tasks) > 0

    def test_merge_graphs(self):
        """Test merging multiple graphs."""
        decomposer = TaskDecomposer()

        graph1 = decomposer.decompose(
            task_type="inspection",
            equipment_ids=["EQ-001"]
        )
        graph2 = decomposer.decompose(
            task_type="inspection",
            equipment_ids=["EQ-002"]
        )

        merged = decomposer.merge_graphs([graph1, graph2], name="Merged")

        assert merged is not None
        assert merged.name == "Merged"
        assert len(merged.tasks) == len(graph1.tasks) + len(graph2.tasks)


# ============================================
# Scheduler Tests
# ============================================

class TestDAGScheduler:
    """Tests for DAGScheduler."""

    def test_topological_sort_linear(self):
        """Test topological sort on a linear graph."""
        scheduler = DAGScheduler()
        graph = TaskGraph(name="Test")

        # Create linear chain: A -> B -> C
        tasks = [TaskNode(name=f"Task {i}") for i in range(3)]
        for task in tasks:
            graph.add_task(task)

        graph.add_dependency(Dependency(from_task_id=tasks[0].id, to_task_id=tasks[1].id))
        graph.add_dependency(Dependency(from_task_id=tasks[1].id, to_task_id=tasks[2].id))

        sorted_ids = scheduler.topological_sort(graph)

        assert len(sorted_ids) == 3
        # tasks[0] must come before tasks[1], tasks[1] before tasks[2]
        assert sorted_ids.index(tasks[0].id) < sorted_ids.index(tasks[1].id)
        assert sorted_ids.index(tasks[1].id) < sorted_ids.index(tasks[2].id)

    def test_topological_sort_diamond(self):
        """Test topological sort on a diamond graph."""
        scheduler = DAGScheduler()
        graph = TaskGraph(name="Test")

        # Create diamond: A -> B -> D, A -> C -> D
        tasks = [TaskNode(name=f"Task {i}") for i in range(4)]
        for task in tasks:
            graph.add_task(task)

        graph.add_dependency(Dependency(from_task_id=tasks[0].id, to_task_id=tasks[1].id))
        graph.add_dependency(Dependency(from_task_id=tasks[0].id, to_task_id=tasks[2].id))
        graph.add_dependency(Dependency(from_task_id=tasks[1].id, to_task_id=tasks[3].id))
        graph.add_dependency(Dependency(from_task_id=tasks[2].id, to_task_id=tasks[3].id))

        sorted_ids = scheduler.topological_sort(graph)

        assert len(sorted_ids) == 4
        # A must be first
        assert sorted_ids[0] == tasks[0].id
        # D must be last
        assert sorted_ids[3] == tasks[3].id

    def test_cycle_detection(self):
        """Test cycle detection in topological sort."""
        scheduler = DAGScheduler()
        graph = TaskGraph(name="Test")

        # Create cycle: A -> B -> C -> A
        tasks = [TaskNode(name=f"Task {i}") for i in range(3)]
        for task in tasks:
            graph.add_task(task)

        graph.add_dependency(Dependency(from_task_id=tasks[0].id, to_task_id=tasks[1].id))
        graph.add_dependency(Dependency(from_task_id=tasks[1].id, to_task_id=tasks[2].id))
        graph.add_dependency(Dependency(from_task_id=tasks[2].id, to_task_id=tasks[0].id))

        with pytest.raises(CycleDetectedError):
            scheduler.topological_sort(graph)

    def test_critical_path_linear(self):
        """Test critical path calculation on linear graph."""
        scheduler = DAGScheduler()
        graph = TaskGraph(name="Test")

        # Linear chain with different durations
        tasks = [
            TaskNode(name="A", estimated_duration_seconds=100),
            TaskNode(name="B", estimated_duration_seconds=200),
            TaskNode(name="C", estimated_duration_seconds=150),
        ]
        for task in tasks:
            graph.add_task(task)

        graph.add_dependency(Dependency(from_task_id=tasks[0].id, to_task_id=tasks[1].id))
        graph.add_dependency(Dependency(from_task_id=tasks[1].id, to_task_id=tasks[2].id))

        path, duration = scheduler.calculate_critical_path(graph)

        # All tasks on critical path for linear graph
        assert len(path) == 3
        assert duration == 450  # 100 + 200 + 150

    def test_critical_path_parallel(self):
        """Test critical path with parallel paths."""
        scheduler = DAGScheduler()
        graph = TaskGraph(name="Test")

        # Two parallel paths from A to D
        # Path 1: A -> B -> D (100 + 200 + 100 = 400)
        # Path 2: A -> C -> D (100 + 300 + 100 = 500)
        tasks = [
            TaskNode(name="A", estimated_duration_seconds=100),
            TaskNode(name="B", estimated_duration_seconds=200),
            TaskNode(name="C", estimated_duration_seconds=300),
            TaskNode(name="D", estimated_duration_seconds=100),
        ]
        for task in tasks:
            graph.add_task(task)

        graph.add_dependency(Dependency(from_task_id=tasks[0].id, to_task_id=tasks[1].id))
        graph.add_dependency(Dependency(from_task_id=tasks[0].id, to_task_id=tasks[2].id))
        graph.add_dependency(Dependency(from_task_id=tasks[1].id, to_task_id=tasks[3].id))
        graph.add_dependency(Dependency(from_task_id=tasks[2].id, to_task_id=tasks[3].id))

        path, duration = scheduler.calculate_critical_path(graph)

        # Critical path should be A -> C -> D
        assert tasks[0].id in path  # A
        assert tasks[2].id in path  # C (longer)
        assert tasks[3].id in path  # D
        assert duration == 500

    def test_schedule_graph(self):
        """Test scheduling a graph with start times."""
        scheduler = DAGScheduler()
        graph = TaskGraph(name="Test")

        tasks = [
            TaskNode(name="A", estimated_duration_seconds=3600),
            TaskNode(name="B", estimated_duration_seconds=1800),
        ]
        for task in tasks:
            graph.add_task(task)

        graph.add_dependency(Dependency(from_task_id=tasks[0].id, to_task_id=tasks[1].id))

        start = datetime(2024, 1, 1, 9, 0, 0)
        scheduler.schedule(graph, start)

        # Task A starts at 9:00, ends at 10:00
        assert tasks[0].scheduled_start == start
        assert tasks[0].scheduled_end == start + timedelta(hours=1)

        # Task B starts at 10:00, ends at 10:30
        assert tasks[1].scheduled_start == start + timedelta(hours=1)
        assert tasks[1].scheduled_end == start + timedelta(hours=1, minutes=30)

    def test_conflict_detection(self):
        """Test resource conflict detection."""
        scheduler = DAGScheduler()
        graph = TaskGraph(name="Test")

        # Create two tasks that use the same resource at overlapping times
        resource = Resource(name="Crew", resource_type=ResourceType.PERSONNEL, capacity=1)
        graph.resources[resource.id] = resource

        task1 = TaskNode(
            name="Task 1",
            estimated_duration_seconds=3600,
            resources=[resource.id]
        )
        task2 = TaskNode(
            name="Task 2",
            estimated_duration_seconds=3600,
            resources=[resource.id]
        )
        graph.add_task(task1)
        graph.add_task(task2)

        # Schedule both at the same time
        start = datetime(2024, 1, 1, 9, 0, 0)
        task1.scheduled_start = start
        task1.scheduled_end = start + timedelta(hours=1)
        task2.scheduled_start = start + timedelta(minutes=30)  # Overlaps
        task2.scheduled_end = start + timedelta(hours=1, minutes=30)

        conflicts = scheduler.detect_conflicts(graph)

        assert len(conflicts) > 0
        assert conflicts[0]["type"] == "resource_conflict"

    def test_task_lifecycle(self):
        """Test task start/complete/fail through scheduler."""
        scheduler = DAGScheduler()
        graph = TaskGraph(name="Test")

        task = TaskNode(name="Test Task")
        graph.add_task(task)
        task.status = TaskStatus.READY

        # Start task
        success = scheduler.start_task(graph, task.id)
        assert success
        assert task.status == TaskStatus.RUNNING

        # Complete task
        success = scheduler.complete_task(graph, task.id, {"result": "ok"})
        assert success
        assert task.status == TaskStatus.COMPLETED

    def test_progress_tracking(self):
        """Test progress tracking."""
        scheduler = DAGScheduler()
        graph = TaskGraph(name="Test")

        for i in range(5):
            task = TaskNode(name=f"Task {i}")
            graph.add_task(task)

        tasks = list(graph.tasks.values())
        tasks[0].status = TaskStatus.COMPLETED
        tasks[1].status = TaskStatus.RUNNING
        tasks[2].status = TaskStatus.READY

        progress = scheduler.get_progress(graph)

        assert progress["total_tasks"] == 5
        assert progress["completed"] == 1
        assert progress["running"] == 1
        assert progress["ready"] == 1
        assert progress["completion_percentage"] == 20.0


# ============================================
# Integration Tests
# ============================================

class TestIntegration:
    """Integration tests combining multiple components."""

    def test_full_workflow(self):
        """Test full workflow: decompose -> schedule -> execute."""
        decomposer = TaskDecomposer()
        scheduler = DAGScheduler()

        # Decompose
        graph = decomposer.decompose(
            task_type="inspection",
            equipment_ids=["EQ-001"],
            priority=3
        )

        # Schedule
        start_time = datetime.now()
        scheduler.schedule(graph, start_time)

        # Verify scheduled
        assert all(t.scheduled_start is not None for t in graph.tasks.values())

        # Execute first ready task
        ready = scheduler.get_next_tasks(graph)
        assert len(ready) > 0

        first_task = ready[0]
        scheduler.start_task(graph, first_task.id)
        assert first_task.status == TaskStatus.RUNNING

        scheduler.complete_task(graph, first_task.id)
        assert first_task.status == TaskStatus.COMPLETED

        # More tasks should be ready now
        progress = scheduler.get_progress(graph)
        assert progress["completed"] >= 1


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
