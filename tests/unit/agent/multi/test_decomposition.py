"""Unit tests for task decomposition."""

import pytest

from shared.agent.multi.decomposition.strategy import (DecompositionConfig,
                                                       DecompositionResult,
                                                       DecompositionStrategy,
                                                       SubTask,
                                                       SubTaskPriority,
                                                       TaskDecomposer)
from shared.agent.multi.roles.base import RoleType


class TestSubTask:
    """Tests for SubTask model."""

    def test_create_subtask(self):
        """Test subtask creation."""
        subtask = SubTask(
            task_id="task_1",
            description="Fetch alarm data",
            assigned_role=RoleType.EXECUTOR,
            priority=SubTaskPriority.HIGH,
            required_tools=["fetch_alarms"],
        )
        assert subtask.task_id == "task_1"
        assert subtask.assigned_role == RoleType.EXECUTOR
        assert subtask.priority == SubTaskPriority.HIGH

    def test_subtask_defaults(self):
        """Test subtask default values."""
        subtask = SubTask(
            task_id="task_1",
            description="Test task",
            assigned_role=RoleType.PLANNER,
        )
        assert subtask.priority == SubTaskPriority.MEDIUM
        assert subtask.can_parallelize is True
        assert subtask.dependencies == []


class TestTaskDecomposer:
    """Tests for TaskDecomposer."""

    @pytest.fixture
    def decomposer(self):
        """Create a task decomposer."""
        return TaskDecomposer()

    @pytest.mark.asyncio
    async def test_decompose_simple_task(self, decomposer):
        """Test decomposing a simple task."""
        result = await decomposer.decompose("Diagnose fault on transformer T1")

        assert isinstance(result, DecompositionResult)
        assert len(result.subtasks) > 0
        assert result.strategy_used in DecompositionStrategy

    @pytest.mark.asyncio
    async def test_decompose_with_context(self, decomposer):
        """Test decomposition with context."""
        context = {"device_id": "T1", "alarm_count": 5}
        result = await decomposer.decompose(
            "Analyze alarms for transformer",
            context=context,
        )

        assert len(result.subtasks) > 0

    @pytest.mark.asyncio
    async def test_decompose_parallel_strategy(self, decomposer):
        """Test parallel decomposition strategy."""
        result = await decomposer.decompose(
            "Process multiple transformers simultaneously",
            strategy=DecompositionStrategy.PARALLEL,
        )

        assert result.strategy_used == DecompositionStrategy.PARALLEL

    @pytest.mark.asyncio
    async def test_decompose_sequential_strategy(self, decomposer):
        """Test sequential decomposition strategy."""
        result = await decomposer.decompose(
            "First check alarms, then diagnose, then report",
            strategy=DecompositionStrategy.SEQUENTIAL,
        )

        assert result.strategy_used == DecompositionStrategy.SEQUENTIAL

    def test_determine_strategy_parallel(self, decomposer):
        """Test strategy determination for parallel tasks."""
        strategy = decomposer._determine_strategy("Process all devices simultaneously in parallel")
        assert strategy == DecompositionStrategy.PARALLEL

    def test_determine_strategy_sequential(self, decomposer):
        """Test strategy determination for sequential tasks."""
        strategy = decomposer._determine_strategy("First check the alarms, then analyze the fault")
        assert strategy == DecompositionStrategy.SEQUENTIAL

    def test_determine_strategy_hierarchical(self, decomposer):
        """Test strategy determination for complex tasks."""
        strategy = decomposer._determine_strategy("This is a very complex comprehensive task " * 10)
        assert strategy == DecompositionStrategy.HIERARCHICAL

    def test_build_execution_order(self, decomposer):
        """Test building execution order."""
        subtasks = [
            SubTask(
                task_id="task_1",
                description="First task",
                assigned_role=RoleType.PLANNER,
                dependencies=[],
            ),
            SubTask(
                task_id="task_2",
                description="Second task",
                assigned_role=RoleType.EXECUTOR,
                dependencies=["task_1"],
            ),
            SubTask(
                task_id="task_3",
                description="Third task",
                assigned_role=RoleType.CRITIC,
                dependencies=["task_2"],
            ),
        ]

        order = decomposer._build_execution_order(subtasks)

        # First task should be first
        assert "task_1" in order[0]
        # task_2 should come after task_1
        task_2_group = next(g for g in order if "task_2" in g)
        assert order.index(task_2_group) > order.index(order[0])

    def test_check_circular_dependencies(self, decomposer):
        """Test circular dependency detection."""
        subtasks = [
            SubTask(
                task_id="task_1",
                description="First",
                assigned_role=RoleType.PLANNER,
                dependencies=["task_2"],  # Circular!
            ),
            SubTask(
                task_id="task_2",
                description="Second",
                assigned_role=RoleType.EXECUTOR,
                dependencies=["task_1"],  # Circular!
            ),
        ]

        with pytest.raises(ValueError, match="Circular dependency"):
            decomposer._check_circular_dependencies(subtasks)


class TestDecompositionConfig:
    """Tests for DecompositionConfig."""

    def test_default_config(self):
        """Test default configuration."""
        config = DecompositionConfig()
        assert config.max_subtasks == 10
        assert config.default_strategy == DecompositionStrategy.ADAPTIVE
        assert config.enable_parallel is True

    def test_custom_config(self):
        """Test custom configuration."""
        config = DecompositionConfig(
            max_subtasks=5,
            default_strategy=DecompositionStrategy.SEQUENTIAL,
            enable_parallel=False,
        )
        decomposer = TaskDecomposer(config=config)
        assert decomposer.config.max_subtasks == 5
        assert decomposer.config.enable_parallel is False
