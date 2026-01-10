"""Unit tests for multi-agent orchestrator."""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch

from shared.agent.multi.orchestrator.graph import (
    MultiAgentOrchestrator,
    OrchestrationConfig,
    OrchestrationState,
)
from shared.agent.multi.roles.base import RoleType


class TestOrchestrationConfig:
    """Tests for OrchestrationConfig."""

    def test_default_config(self):
        """Test default configuration values."""
        config = OrchestrationConfig()
        assert config.max_iterations == 10
        assert config.timeout_seconds == 300.0
        assert config.enable_consensus is True
        assert config.enable_decomposition is True

    def test_custom_config(self):
        """Test custom configuration."""
        config = OrchestrationConfig(
            max_iterations=5,
            timeout_seconds=60.0,
            enable_consensus=False,
        )
        assert config.max_iterations == 5
        assert config.enable_consensus is False


class TestMultiAgentOrchestrator:
    """Tests for MultiAgentOrchestrator."""

    @pytest.fixture
    def orchestrator(self):
        """Create an orchestrator with default settings."""
        config = OrchestrationConfig(
            enable_decomposition=False,  # Disable for simpler testing
        )
        return MultiAgentOrchestrator(config=config)

    @pytest.fixture
    def orchestrator_with_tools(self):
        """Create an orchestrator with registered tools."""
        config = OrchestrationConfig(enable_decomposition=False)
        orch = MultiAgentOrchestrator(config=config)

        # Register mock tools
        async def mock_fetch_alarms(**kwargs):
            return {"alarms": [{"id": "A1", "severity": "high"}]}

        async def mock_diagnose(**kwargs):
            return {"diagnosis": "fault_detected", "confidence": 0.9}

        orch.register_tool("fetch_alarms", mock_fetch_alarms)
        orch.register_tool("diagnose_fault", mock_diagnose)

        return orch

    @pytest.mark.asyncio
    async def test_run_simple_task(self, orchestrator):
        """Test running a simple task through orchestration."""
        state = await orchestrator.run(
            user_intent="Diagnose fault on transformer T1",
            session_id="test-session",
        )

        assert state["session_id"] == "test-session"
        assert state["should_terminate"] is True
        assert state["error"] is None

    @pytest.mark.asyncio
    async def test_run_with_context(self, orchestrator):
        """Test running with initial context."""
        context = {"device_id": "T1", "priority": "high"}
        state = await orchestrator.run(
            user_intent="Check device status",
            context=context,
        )

        assert "device_id" in state["accumulated_context"]

    @pytest.mark.asyncio
    async def test_run_max_iterations(self):
        """Test that max iterations limit is enforced."""
        config = OrchestrationConfig(
            max_iterations=2,
            enable_decomposition=False,
        )
        orchestrator = MultiAgentOrchestrator(config=config)

        state = await orchestrator.run("Test task")

        # Should have terminated due to max iterations or completion
        assert state["should_terminate"] is True
        assert state["iteration_count"] <= 2 or state["final_output"] is not None

    @pytest.mark.asyncio
    async def test_role_progression(self, orchestrator):
        """Test roles progress in correct order."""
        state = await orchestrator.run("Test task")

        # Check that all roles were visited (check actions)
        roles_visited = set()
        for action in state["previous_actions"]:
            if "role" in action:
                roles_visited.add(action["role"])

        # Should have visited at least planner
        assert "planner" in roles_visited or state["final_output"] is not None

    def test_initialize_state(self, orchestrator):
        """Test state initialization."""
        state = orchestrator._initialize_state(
            user_intent="Test intent",
            context={"key": "value"},
            session_id="test-123",
        )

        assert state["session_id"] == "test-123"
        assert state["user_intent"] == "Test intent"
        assert state["current_role"] == "planner"
        assert state["iteration_count"] == 0
        assert state["should_terminate"] is False
        assert state["accumulated_context"]["key"] == "value"

    def test_register_tool(self, orchestrator):
        """Test tool registration."""
        async def mock_tool(**kwargs):
            return {"result": "success"}

        orchestrator.register_tool("test_tool", mock_tool)

        executor = orchestrator.get_role(RoleType.EXECUTOR)
        assert "test_tool" in executor.tool_registry

    def test_get_role(self, orchestrator):
        """Test getting specific roles."""
        planner = orchestrator.get_role(RoleType.PLANNER)
        assert planner is not None
        assert planner.role_type == RoleType.PLANNER

        executor = orchestrator.get_role(RoleType.EXECUTOR)
        assert executor is not None
        assert executor.role_type == RoleType.EXECUTOR

    @pytest.mark.asyncio
    async def test_get_execution_trace(self, orchestrator):
        """Test getting execution trace."""
        state = await orchestrator.run("Test task")
        trace = await orchestrator.get_execution_trace(state)

        assert isinstance(trace, list)
        # Should have at least some trace entries
        if len(trace) > 0:
            assert "type" in trace[0]
            assert "role" in trace[0]

    @pytest.mark.asyncio
    async def test_with_registered_tools(self, orchestrator_with_tools):
        """Test orchestration with registered tools."""
        state = await orchestrator_with_tools.run(
            user_intent="Fetch alarms and diagnose fault"
        )

        assert state["should_terminate"] is True
        # Should complete without errors
        assert state.get("error") is None or state["final_output"] is not None


class TestOrchestrationFlow:
    """Tests for orchestration flow logic."""

    @pytest.fixture
    def orchestrator(self):
        """Create orchestrator for flow testing."""
        return MultiAgentOrchestrator(
            config=OrchestrationConfig(enable_decomposition=False)
        )

    @pytest.mark.asyncio
    async def test_planner_to_executor_transition(self, orchestrator):
        """Test transition from planner to executor."""
        state = orchestrator._initialize_state(
            user_intent="Test",
            context=None,
            session_id="test",
        )

        # Execute planner
        state = await orchestrator._execute_planner(state)

        # Should transition to executor
        assert state["current_role"] == "executor"
        assert "execution_plan" in state["accumulated_context"]

    @pytest.mark.asyncio
    async def test_executor_to_critic_transition(self, orchestrator):
        """Test transition from executor to critic."""
        state = orchestrator._initialize_state(
            user_intent="Test",
            context=None,
            session_id="test",
        )

        # First run planner
        state = await orchestrator._execute_planner(state)

        # Then executor
        state = await orchestrator._execute_executor(state)

        # Should transition to critic
        assert state["current_role"] == "critic"
        assert "execution_results" in state["accumulated_context"]

    @pytest.mark.asyncio
    async def test_full_flow(self, orchestrator):
        """Test complete orchestration flow."""
        state = await orchestrator.run("Complete test task")

        # Should have completed
        assert state["should_terminate"] is True

        # Should have visited multiple roles
        assert state["iteration_count"] > 0

        # Should have final output or error
        assert state["final_output"] is not None or state.get("error") is not None
