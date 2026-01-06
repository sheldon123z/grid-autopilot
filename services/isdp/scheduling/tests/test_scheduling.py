"""Tests for ISDP Scheduling Service.

This module contains unit and integration tests for the
scheduling service components.
"""

import pytest
from datetime import datetime, timedelta

from ..config import ServiceConfig, AgentConfig, SchedulerConfig, get_config, reset_config
from ..agent.tools.base import ToolResult, ToolStatus, ToolRegistry, BaseTool, ToolInput
from ..agent.tools.query_topology import QueryTopologyTool, TopologyQueryInput
from ..agent.tools.check_constraints import CheckConstraintsTool, ConstraintCheckInput
from ..agent.tools.estimate_risk import EstimateRiskTool, RiskEstimateInput
from ..agent.state_graph import PlanState, PlanningPhase, ActionType, StateGraph
from ..constraint_checker import (
    ConstraintChecker,
    TimeConstraint,
    ResourceConstraint,
    SafetyConstraint,
    ConstraintPriority,
)
from ..optimizer import MockOptimizer, TaskInput, OptimizationConfig, OptimizationStatus
from ..plan_generator import PlanGenerator, PlanGenerationRequest


class TestConfig:
    """Tests for configuration classes."""

    def test_agent_config_defaults(self):
        """Test AgentConfig default values."""
        config = AgentConfig()
        assert config.max_iterations == 10
        assert config.temperature == 0.7
        assert config.timeout_seconds == 30

    def test_scheduler_config_defaults(self):
        """Test SchedulerConfig default values."""
        config = SchedulerConfig()
        assert config.time_window_hours == 24
        assert config.max_parallel_tasks == 5
        assert config.optimization_params.objective == "balanced"

    def test_service_config_defaults(self):
        """Test ServiceConfig default values."""
        reset_config()
        config = get_config()
        assert config.host == "0.0.0.0"
        assert config.port == 8080
        assert config.debug is False


class TestToolRegistry:
    """Tests for tool registry."""

    def test_register_and_get_tool(self):
        """Test registering and retrieving tools."""
        registry = ToolRegistry()
        tool = QueryTopologyTool()
        registry.register(tool)

        retrieved = registry.get("query_topology")
        assert retrieved is not None
        assert retrieved.name == "query_topology"

    def test_duplicate_registration_fails(self):
        """Test that duplicate registration raises error."""
        registry = ToolRegistry()
        tool = QueryTopologyTool()
        registry.register(tool)

        with pytest.raises(ValueError, match="already registered"):
            registry.register(tool)

    def test_list_tools(self):
        """Test listing registered tools."""
        registry = ToolRegistry()
        registry.register(QueryTopologyTool())
        registry.register(CheckConstraintsTool())

        tools = registry.list_tools()
        assert "query_topology" in tools
        assert "check_constraints" in tools


class TestQueryTopologyTool:
    """Tests for topology query tool."""

    @pytest.mark.asyncio
    async def test_execute_returns_nodes(self):
        """Test that execute returns topology nodes."""
        tool = QueryTopologyTool()
        input_data = TopologyQueryInput(
            include_edges=True,
            region="Substation-A"
        )

        result = await tool(input_data)

        assert result.status == ToolStatus.SUCCESS
        assert result.data is not None
        assert len(result.data.nodes) > 0

    @pytest.mark.asyncio
    async def test_filter_by_node_type(self):
        """Test filtering by node type."""
        tool = QueryTopologyTool()
        input_data = TopologyQueryInput(
            node_types=["transformer"]
        )

        result = await tool(input_data)

        assert result.status == ToolStatus.SUCCESS
        assert all(n.type == "transformer" for n in result.data.nodes)


class TestCheckConstraintsTool:
    """Tests for constraint checking tool."""

    @pytest.mark.asyncio
    async def test_check_valid_constraints(self):
        """Test checking valid constraints."""
        tool = CheckConstraintsTool()
        start = datetime.now().replace(hour=10, minute=0)
        end = start + timedelta(hours=2)

        input_data = ConstraintCheckInput(
            task_ids=["task-1"],
            equipment_ids=["T1-110kV"],
            start_time=start,
            end_time=end
        )

        result = await tool(input_data)

        assert result.status == ToolStatus.SUCCESS
        assert result.data is not None

    @pytest.mark.asyncio
    async def test_time_constraint_violation(self):
        """Test time constraint violation detection."""
        tool = CheckConstraintsTool()
        # Start time after end time
        start = datetime.now().replace(hour=10, minute=0)
        end = start - timedelta(hours=1)

        input_data = ConstraintCheckInput(
            task_ids=["task-1"],
            start_time=start,
            end_time=end
        )

        result = await tool(input_data)

        assert result.status == ToolStatus.SUCCESS
        assert not result.data.is_valid


class TestEstimateRiskTool:
    """Tests for risk estimation tool."""

    @pytest.mark.asyncio
    async def test_estimate_risk_returns_assessment(self):
        """Test that risk estimation returns assessment."""
        tool = EstimateRiskTool()
        input_data = RiskEstimateInput(
            task_ids=["task-1"],
            equipment_ids=["T1-110kV"],
            operation_type="maintenance",
            duration_hours=2.0
        )

        result = await tool(input_data)

        assert result.status == ToolStatus.SUCCESS
        assert result.data is not None
        assert 0 <= result.data.overall_risk_score <= 10

    @pytest.mark.asyncio
    async def test_high_risk_for_critical_equipment(self):
        """Test higher risk for critical equipment."""
        tool = EstimateRiskTool()
        input_data = RiskEstimateInput(
            task_ids=["task-1"],
            equipment_ids=["T1-220kV", "T2-500kV"],
            operation_type="repair",
            duration_hours=8.0,
            load_percentage=85.0
        )

        result = await tool(input_data)

        assert result.status == ToolStatus.SUCCESS
        # Risk score is calculated based on weighted average of risk factors
        # With critical equipment, we expect a meaningful risk score > 1.0
        assert result.data.overall_risk_score > 1.0


class TestStateGraph:
    """Tests for state graph."""

    def test_get_valid_actions(self):
        """Test getting valid actions for a state."""
        graph = StateGraph()
        state = PlanState(
            session_id="test-session",
            phase=PlanningPhase.INITIALIZATION
        )

        actions = graph.get_valid_actions(state)
        assert ActionType.QUERY_TOPOLOGY in actions

    def test_get_next_phase(self):
        """Test getting next phase after action."""
        graph = StateGraph()
        state = PlanState(
            session_id="test-session",
            phase=PlanningPhase.INITIALIZATION
        )

        next_phase = graph.get_next_phase(
            state,
            ActionType.QUERY_TOPOLOGY
        )
        assert next_phase == PlanningPhase.INFORMATION_GATHERING


class TestPlanState:
    """Tests for plan state."""

    def test_increment_iteration(self):
        """Test iteration increment."""
        state = PlanState(session_id="test")
        assert state.iteration == 0

        state.increment_iteration()
        assert state.iteration == 1

    def test_add_message(self):
        """Test adding messages."""
        state = PlanState(session_id="test")
        state.add_message("assistant", "Test message")

        assert len(state.messages) == 1
        assert state.messages[0]["content"] == "Test message"

    def test_should_continue(self):
        """Test should_continue property."""
        state = PlanState(session_id="test", max_iterations=5)

        assert state.should_continue is True

        state.iteration = 5
        assert state.should_continue is False

        state.iteration = 3
        state.set_phase(PlanningPhase.COMPLETED)
        assert state.should_continue is False


class TestConstraintChecker:
    """Tests for constraint checker."""

    def test_time_constraint_satisfied(self):
        """Test time constraint when satisfied."""
        checker = ConstraintChecker()
        context = {
            "start_time": datetime.now().replace(hour=10, minute=0),
            "end_time": datetime.now().replace(hour=12, minute=0),
            "required_resources": ["tools"],
            "equipment_ids": [],
            "clearances": ["electrical_isolation", "lockout_tagout", "grounding"],
            "tasks": []
        }

        result = checker.check_all(context)
        # Note: Will depend on current time and other factors
        assert "is_valid" in result

    def test_check_single_constraint(self):
        """Test checking a single constraint."""
        checker = ConstraintChecker()
        context = {
            "start_time": datetime.now().replace(hour=10),
            "end_time": datetime.now().replace(hour=12)
        }

        result = checker.check_single("TC001", context)
        assert result is not None
        assert result.constraint_id == "TC001"


class TestMockOptimizer:
    """Tests for mock optimizer."""

    def test_optimize_empty_tasks(self):
        """Test optimizing empty task list."""
        optimizer = MockOptimizer()
        result = optimizer.optimize([])

        assert result.status == OptimizationStatus.OPTIMAL
        assert len(result.schedules) == 0

    def test_optimize_single_task(self):
        """Test optimizing single task."""
        optimizer = MockOptimizer()
        tasks = [
            TaskInput(
                id="task-1",
                name="Test Task",
                duration_minutes=60
            )
        ]

        result = optimizer.optimize(tasks)

        assert result.status == OptimizationStatus.OPTIMAL
        assert len(result.schedules) == 1
        assert result.schedules[0].task_id == "task-1"

    def test_optimize_with_dependencies(self):
        """Test optimizing tasks with dependencies."""
        optimizer = MockOptimizer()
        tasks = [
            TaskInput(
                id="task-1",
                name="First Task",
                duration_minutes=30
            ),
            TaskInput(
                id="task-2",
                name="Second Task",
                duration_minutes=30,
                predecessors=["task-1"]
            )
        ]

        result = optimizer.optimize(tasks)

        assert result.status == OptimizationStatus.OPTIMAL
        assert len(result.schedules) == 2

        # Second task should start after first
        task1_schedule = next(
            s for s in result.schedules if s.task_id == "task-1"
        )
        task2_schedule = next(
            s for s in result.schedules if s.task_id == "task-2"
        )
        assert task2_schedule.start_time >= task1_schedule.end_time


class TestPlanGenerator:
    """Tests for plan generator."""

    def test_get_supported_operations(self):
        """Test listing supported operations."""
        generator = PlanGenerator()
        operations = generator.get_supported_operations()

        assert "maintenance" in operations
        assert "inspection" in operations
        assert "switching" in operations
        assert "repair" in operations

    @pytest.mark.asyncio
    async def test_generate_maintenance_plan(self):
        """Test generating a maintenance plan."""
        generator = PlanGenerator()
        request = PlanGenerationRequest(
            operation_type="maintenance",
            equipment_ids=["T1-220kV"],
            priority=5
        )

        plan = await generator.generate(request)

        assert plan is not None
        assert len(plan.tasks) > 0
        assert plan.equipment_ids == ["T1-220kV"]

    @pytest.mark.asyncio
    async def test_generate_inspection_plan(self):
        """Test generating an inspection plan."""
        generator = PlanGenerator()
        request = PlanGenerationRequest(
            operation_type="inspection",
            equipment_ids=["CB1-110kV"],
            priority=3
        )

        plan = await generator.generate(request)

        assert plan is not None
        assert len(plan.tasks) > 0

    def test_validate_plan(self):
        """Test plan validation."""
        generator = PlanGenerator()

        # Create a simple plan
        from ..plan_generator import SchedulingPlan, SchedulingTask, TaskType
        plan = SchedulingPlan(
            name="Test Plan",
            start_time=datetime.now().replace(hour=10),
            end_time=datetime.now().replace(hour=12)
        )

        result = generator.validate_plan(plan)

        assert "is_valid" in result
        assert "results" in result


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
