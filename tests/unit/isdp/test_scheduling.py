"""Tests for ISDP Scheduling Service."""

from __future__ import annotations

from datetime import datetime, timedelta

import pytest

from services.isdp.scheduling.agent.state_graph import (ActionType,
                                                        PlanningPhase,
                                                        PlanState, StateGraph)
from services.isdp.scheduling.agent.tools.base import ToolRegistry, ToolStatus
from services.isdp.scheduling.agent.tools.check_constraints import (
    CheckConstraintsTool, ConstraintCheckInput)
from services.isdp.scheduling.agent.tools.estimate_risk import (
    EstimateRiskTool, RiskEstimateInput)
from services.isdp.scheduling.agent.tools.query_topology import (
    QueryTopologyTool, TopologyQueryInput)
from services.isdp.scheduling.config import (AgentConfig, SchedulerConfig,
                                             get_config, reset_config)
from services.isdp.scheduling.constraint_checker import ConstraintChecker
from services.isdp.scheduling.optimizer import (MockOptimizer,
                                                OptimizationStatus, TaskInput)
from services.isdp.scheduling.plan_generator import (PlanGenerationRequest,
                                                     PlanGenerator)


class TestConfig:
    def test_agent_config_defaults(self):
        config = AgentConfig()
        assert config.max_iterations == 10
        assert config.temperature == 0.7
        assert config.timeout_seconds == 30

    def test_scheduler_config_defaults(self):
        config = SchedulerConfig()
        assert config.time_window_hours == 24
        assert config.max_parallel_tasks == 5
        assert config.optimization_params.objective == "balanced"

    def test_service_config_defaults(self):
        reset_config()
        config = get_config()
        assert config.host == "0.0.0.0"
        assert config.port == 8080
        assert config.debug is False


class TestToolRegistry:
    def test_register_and_get_tool(self):
        registry = ToolRegistry()
        tool = QueryTopologyTool()
        registry.register(tool)

        retrieved = registry.get("query_topology")
        assert retrieved is not None
        assert retrieved.name == "query_topology"

    def test_duplicate_registration_fails(self):
        registry = ToolRegistry()
        tool = QueryTopologyTool()
        registry.register(tool)

        with pytest.raises(ValueError, match="already registered"):
            registry.register(tool)

    def test_list_tools(self):
        registry = ToolRegistry()
        registry.register(QueryTopologyTool())
        registry.register(CheckConstraintsTool())

        tools = registry.list_tools()
        assert "query_topology" in tools
        assert "check_constraints" in tools


class TestQueryTopologyTool:
    @pytest.mark.asyncio
    async def test_execute_returns_nodes(self):
        tool = QueryTopologyTool()
        input_data = TopologyQueryInput(include_edges=True, region="Substation-A")

        result = await tool(input_data)

        assert result.status == ToolStatus.SUCCESS
        assert result.data is not None
        assert len(result.data.nodes) > 0

    @pytest.mark.asyncio
    async def test_filter_by_node_type(self):
        tool = QueryTopologyTool()
        input_data = TopologyQueryInput(node_types=["transformer"])

        result = await tool(input_data)

        assert result.status == ToolStatus.SUCCESS
        assert all(n.type == "transformer" for n in result.data.nodes)


class TestCheckConstraintsTool:
    @pytest.mark.asyncio
    async def test_check_valid_constraints(self):
        tool = CheckConstraintsTool()
        start = datetime.now().replace(hour=10, minute=0)
        end = start + timedelta(hours=2)

        input_data = ConstraintCheckInput(
            task_ids=["task-1"],
            equipment_ids=["T1-110kV"],
            start_time=start,
            end_time=end,
        )

        result = await tool(input_data)

        assert result.status == ToolStatus.SUCCESS
        assert result.data is not None

    @pytest.mark.asyncio
    async def test_time_constraint_violation(self):
        tool = CheckConstraintsTool()
        start = datetime.now().replace(hour=10, minute=0)
        end = start - timedelta(hours=1)

        input_data = ConstraintCheckInput(
            task_ids=["task-1"],
            start_time=start,
            end_time=end,
        )

        result = await tool(input_data)

        assert result.status == ToolStatus.SUCCESS
        assert result.data is not None
        assert result.data.is_valid is False


class TestEstimateRiskTool:
    @pytest.mark.asyncio
    async def test_estimate_risk_returns_assessment(self):
        tool = EstimateRiskTool()
        input_data = RiskEstimateInput(
            task_ids=["task-1"],
            equipment_ids=["T1-110kV"],
            operation_type="maintenance",
            duration_hours=2.0,
        )

        result = await tool(input_data)

        assert result.status == ToolStatus.SUCCESS
        assert result.data is not None
        assert 0 <= result.data.overall_risk_score <= 10

    @pytest.mark.asyncio
    async def test_higher_risk_for_critical_equipment(self):
        tool = EstimateRiskTool()
        base = await tool(
            RiskEstimateInput(
                task_ids=["task-1"],
                equipment_ids=["T1-110kV"],
                operation_type="repair",
                duration_hours=8.0,
                load_percentage=85.0,
            )
        )
        critical = await tool(
            RiskEstimateInput(
                task_ids=["task-1"],
                equipment_ids=["T1-220kV", "T2-500kV"],
                operation_type="repair",
                duration_hours=8.0,
                load_percentage=85.0,
            )
        )

        assert base.status == ToolStatus.SUCCESS
        assert critical.status == ToolStatus.SUCCESS
        assert base.data is not None
        assert critical.data is not None
        assert critical.data.overall_risk_score > base.data.overall_risk_score


class TestStateGraph:
    def test_get_valid_actions(self):
        graph = StateGraph()
        state = PlanState(session_id="test-session", phase=PlanningPhase.INITIALIZATION)

        actions = graph.get_valid_actions(state)
        assert ActionType.QUERY_TOPOLOGY in actions

    def test_get_next_phase(self):
        graph = StateGraph()
        state = PlanState(session_id="test-session", phase=PlanningPhase.INITIALIZATION)

        next_phase = graph.get_next_phase(state, ActionType.QUERY_TOPOLOGY)
        assert next_phase == PlanningPhase.INFORMATION_GATHERING


class TestPlanState:
    def test_increment_iteration(self):
        state = PlanState(session_id="test")
        assert state.iteration == 0

        state.increment_iteration()
        assert state.iteration == 1

    def test_add_message(self):
        state = PlanState(session_id="test")
        state.add_message("assistant", "Test message")

        assert len(state.messages) == 1
        assert state.messages[0]["content"] == "Test message"

    def test_should_continue(self):
        state = PlanState(session_id="test", max_iterations=5)

        assert state.should_continue is True

        state.iteration = 5
        assert state.should_continue is False

        state.iteration = 3
        state.set_phase(PlanningPhase.COMPLETED)
        assert state.should_continue is False


class TestConstraintChecker:
    def test_time_constraint_satisfied(self):
        checker = ConstraintChecker()
        context = {
            "start_time": datetime.now().replace(hour=10, minute=0),
            "end_time": datetime.now().replace(hour=12, minute=0),
            "required_resources": ["tools"],
            "equipment_ids": [],
            "clearances": ["electrical_isolation", "lockout_tagout", "grounding"],
            "tasks": [],
        }

        result = checker.check_all(context)
        assert "is_valid" in result

    def test_check_single_constraint(self):
        checker = ConstraintChecker()
        context = {
            "start_time": datetime.now().replace(hour=10),
            "end_time": datetime.now().replace(hour=12),
        }

        result = checker.check_single("TC001", context)
        assert result is not None
        assert result.constraint_id == "TC001"


class TestMockOptimizer:
    def test_optimize_empty_tasks(self):
        optimizer = MockOptimizer()
        result = optimizer.optimize([])

        assert result.status == OptimizationStatus.OPTIMAL
        assert len(result.schedules) == 0

    def test_optimize_single_task(self):
        optimizer = MockOptimizer()
        tasks = [TaskInput(id="task-1", name="Test Task", duration_minutes=60)]

        result = optimizer.optimize(tasks)

        assert result.status == OptimizationStatus.OPTIMAL
        assert len(result.schedules) == 1
        assert result.schedules[0].task_id == "task-1"

    def test_optimize_with_dependencies(self):
        optimizer = MockOptimizer()
        tasks = [
            TaskInput(id="task-1", name="First Task", duration_minutes=30),
            TaskInput(
                id="task-2", name="Second Task", duration_minutes=30, predecessors=["task-1"]
            ),
        ]

        result = optimizer.optimize(tasks)

        assert result.status == OptimizationStatus.OPTIMAL
        assert len(result.schedules) == 2

        task1_schedule = next(s for s in result.schedules if s.task_id == "task-1")
        task2_schedule = next(s for s in result.schedules if s.task_id == "task-2")
        assert task2_schedule.start_time >= task1_schedule.end_time


class TestPlanGenerator:
    def test_get_supported_operations(self):
        generator = PlanGenerator()
        operations = generator.get_supported_operations()

        assert "maintenance" in operations
        assert "inspection" in operations
        assert "switching" in operations
        assert "repair" in operations

    @pytest.mark.asyncio
    async def test_generate_maintenance_plan(self):
        generator = PlanGenerator()
        request = PlanGenerationRequest(
            operation_type="maintenance", equipment_ids=["T1-220kV"], priority=5
        )

        plan = await generator.generate(request)

        assert plan is not None
        assert len(plan.tasks) > 0
        assert plan.equipment_ids == ["T1-220kV"]

    @pytest.mark.asyncio
    async def test_generate_inspection_plan(self):
        generator = PlanGenerator()
        request = PlanGenerationRequest(
            operation_type="inspection", equipment_ids=["CB1-110kV"], priority=3
        )

        plan = await generator.generate(request)

        assert plan is not None
        assert len(plan.tasks) > 0

    def test_validate_plan(self):
        generator = PlanGenerator()
        from services.isdp.scheduling.plan_generator import SchedulingPlan

        plan = SchedulingPlan(
            name="Test Plan",
            start_time=datetime.now().replace(hour=10),
            end_time=datetime.now().replace(hour=12),
        )

        result = generator.validate_plan(plan)

        assert "is_valid" in result
        assert "results" in result
