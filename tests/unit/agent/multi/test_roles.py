"""Unit tests for multi-agent roles."""

import pytest
from unittest.mock import AsyncMock, MagicMock

from shared.agent.multi.roles.base import BaseRole, RoleContext, RoleOutput, RoleType
from shared.agent.multi.roles.planner import PlannerRole, PlannerConfig
from shared.agent.multi.roles.executor import ExecutorRole, ExecutorConfig
from shared.agent.multi.roles.critic import CriticRole, CriticConfig
from shared.agent.multi.roles.reviewer import ReviewerRole, ReviewerConfig


@pytest.fixture
def role_context():
    """Create a test role context."""
    return RoleContext(
        session_id="test-session",
        task_id="test-task",
        user_intent="Diagnose fault on transformer T1",
        accumulated_context={},
    )


class TestRoleContext:
    """Tests for RoleContext."""

    def test_create_context(self, role_context):
        """Test context creation."""
        assert role_context.session_id == "test-session"
        assert role_context.task_id == "test-task"
        assert "transformer" in role_context.user_intent.lower()

    def test_add_action(self, role_context):
        """Test adding actions."""
        role_context.add_action({"type": "test", "value": 123})
        assert len(role_context.previous_actions) == 1
        assert role_context.previous_actions[0]["type"] == "test"
        assert "timestamp" in role_context.previous_actions[0]

    def test_add_result(self, role_context):
        """Test adding results."""
        role_context.add_result({"output": "test_result"})
        assert len(role_context.previous_results) == 1
        assert role_context.previous_results[0]["output"] == "test_result"

    def test_update_confidence(self, role_context):
        """Test updating confidence."""
        role_context.update_confidence("planner", 0.9)
        assert role_context.confidence_assessments["planner"] == 0.9

    def test_mark_goal_complete(self, role_context):
        """Test marking goals complete."""
        role_context.remaining_goals = ["goal1", "goal2"]
        role_context.mark_goal_complete("goal1")
        assert "goal1" not in role_context.remaining_goals
        assert "goal2" in role_context.remaining_goals


class TestRoleOutput:
    """Tests for RoleOutput."""

    def test_create_output(self):
        """Test output creation."""
        output = RoleOutput(
            role=RoleType.PLANNER,
            success=True,
            confidence=0.9,
        )
        assert output.role == RoleType.PLANNER
        assert output.success is True
        assert output.confidence == 0.9

    def test_to_context_update(self):
        """Test converting output to context update."""
        output = RoleOutput(
            role=RoleType.PLANNER,
            success=True,
            actions=[{"type": "plan"}],
            results=[{"plan_id": "p1"}],
            confidence=0.85,
            context_updates={"execution_plan": {"steps": []}},
        )
        update = output.to_context_update()
        assert update["last_role"] == "planner"
        assert update["last_confidence"] == 0.85
        assert "execution_plan" in update


class TestPlannerRole:
    """Tests for PlannerRole."""

    @pytest.fixture
    def planner(self):
        """Create a planner role."""
        return PlannerRole()

    @pytest.mark.asyncio
    async def test_validate_prerequisites_missing_intent(self, planner):
        """Test validation fails without user intent."""
        context = RoleContext(
            session_id="test",
            task_id="test",
            user_intent="",  # Empty intent
        )
        valid, missing = await planner.validate_prerequisites(context)
        assert valid is False
        assert len(missing) > 0

    @pytest.mark.asyncio
    async def test_validate_prerequisites_success(self, planner, role_context):
        """Test validation succeeds with valid context."""
        valid, missing = await planner.validate_prerequisites(role_context)
        assert valid is True
        assert len(missing) == 0

    @pytest.mark.asyncio
    async def test_execute_creates_plan(self, planner, role_context):
        """Test planner execution creates a plan."""
        output = await planner.execute(role_context)

        assert output.role == RoleType.PLANNER
        assert output.success is True
        assert output.next_role == RoleType.EXECUTOR
        assert "execution_plan" in output.context_updates


class TestExecutorRole:
    """Tests for ExecutorRole."""

    @pytest.fixture
    def executor(self):
        """Create an executor role."""
        return ExecutorRole()

    @pytest.fixture
    def context_with_plan(self, role_context):
        """Create context with execution plan."""
        role_context.accumulated_context["execution_plan"] = {
            "plan_id": "test-plan",
            "steps": [
                {
                    "step_id": "step_1",
                    "description": "Fetch alarms",
                    "tool": "fetch_alarms",
                },
                {
                    "step_id": "step_2",
                    "description": "Diagnose",
                    "tool": "diagnose_fault",
                    "dependencies": ["step_1"],
                },
            ],
        }
        return role_context

    @pytest.mark.asyncio
    async def test_validate_prerequisites_missing_plan(self, executor, role_context):
        """Test validation fails without execution plan."""
        valid, missing = await executor.validate_prerequisites(role_context)
        assert valid is False
        assert "execution_plan" in missing[0]

    @pytest.mark.asyncio
    async def test_validate_prerequisites_success(self, executor, context_with_plan):
        """Test validation succeeds with plan."""
        valid, missing = await executor.validate_prerequisites(context_with_plan)
        assert valid is True

    @pytest.mark.asyncio
    async def test_execute_simulates_tools(self, executor, context_with_plan):
        """Test executor simulates unregistered tools."""
        output = await executor.execute(context_with_plan)

        assert output.role == RoleType.EXECUTOR
        assert output.next_role == RoleType.CRITIC
        assert "execution_results" in output.context_updates

    @pytest.mark.asyncio
    async def test_execute_with_registered_tool(self, executor, context_with_plan):
        """Test executor uses registered tools."""
        # Register a mock tool
        mock_tool = AsyncMock(return_value={"alarms": []})
        executor.register_tool("fetch_alarms", mock_tool)

        output = await executor.execute(context_with_plan)

        assert output.role == RoleType.EXECUTOR
        mock_tool.assert_called()


class TestCriticRole:
    """Tests for CriticRole."""

    @pytest.fixture
    def critic(self):
        """Create a critic role."""
        return CriticRole()

    @pytest.fixture
    def context_with_results(self, role_context):
        """Create context with execution results."""
        role_context.accumulated_context["execution_plan"] = {"steps": []}
        role_context.accumulated_context["execution_results"] = [
            {"step_id": "step_1", "success": True, "result": {}},
        ]
        return role_context

    @pytest.mark.asyncio
    async def test_validate_prerequisites_missing_results(self, critic, role_context):
        """Test validation fails without execution results."""
        valid, missing = await critic.validate_prerequisites(role_context)
        assert valid is False

    @pytest.mark.asyncio
    async def test_execute_validates_results(self, critic, context_with_results):
        """Test critic validates execution results."""
        output = await critic.execute(context_with_results)

        assert output.role == RoleType.CRITIC
        assert "validation_result" in output.context_updates


class TestReviewerRole:
    """Tests for ReviewerRole."""

    @pytest.fixture
    def reviewer(self):
        """Create a reviewer role."""
        return ReviewerRole()

    @pytest.fixture
    def context_with_validation(self, role_context):
        """Create context with validation results."""
        role_context.accumulated_context["execution_plan"] = {"steps": []}
        role_context.accumulated_context["execution_results"] = []
        role_context.accumulated_context["validation_result"] = {
            "is_valid": True,
            "issues": [],
        }
        return role_context

    @pytest.mark.asyncio
    async def test_validate_prerequisites_missing_validation(self, reviewer, role_context):
        """Test validation fails without validation result."""
        valid, missing = await reviewer.validate_prerequisites(role_context)
        assert valid is False

    @pytest.mark.asyncio
    async def test_execute_generates_final_output(self, reviewer, context_with_validation):
        """Test reviewer generates final output."""
        output = await reviewer.execute(context_with_validation)

        assert output.role == RoleType.REVIEWER
        assert output.should_terminate is True
        assert "final_output" in output.context_updates
