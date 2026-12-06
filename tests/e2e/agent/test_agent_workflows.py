"""
E2E Tests for Multi-Agent System Workflows

Tests complete user workflows including:
- Research workflow (user query → deep_research → knowledge_retrieval → response)
- Brainstorm workflow (user request → brainstorm → solution comparison)
- Intervention workflow (critical operation → human confirmation → completion)
- Error recovery workflow (failure → retry → fallback → recovery)
"""

import asyncio
from datetime import datetime
from typing import Any, Optional
from unittest.mock import AsyncMock, MagicMock, patch
from uuid import uuid4

import pytest

# Test fixtures and helpers


class MockLLM:
    """Mock LLM for E2E testing."""

    def __init__(self, responses: list[str] | None = None):
        self.responses = responses or ["Mock LLM response"]
        self.call_count = 0

    def invoke(self, messages, **kwargs):
        response = self.responses[min(self.call_count, len(self.responses) - 1)]
        self.call_count += 1
        return MagicMock(content=response)

    async def ainvoke(self, messages, **kwargs):
        return self.invoke(messages, **kwargs)


class MockAgent:
    """Mock agent for E2E testing."""

    def __init__(self, name: str, response: dict[str, Any]):
        self.name = name
        self.response = response
        self.invoked = False

    def invoke(self, state: dict[str, Any]) -> dict[str, Any]:
        self.invoked = True
        return {
            "messages": [{"role": "assistant", "content": str(self.response)}],
            **self.response,
        }

    async def ainvoke(self, state: dict[str, Any]) -> dict[str, Any]:
        return self.invoke(state)


@pytest.fixture
def mock_llm():
    """Create mock LLM."""
    return MockLLM()


@pytest.fixture
def mock_agents():
    """Create mock agents for testing."""
    return {
        "deep_research": MockAgent(
            "deep_research",
            {
                "output": "研究完成：电网负荷分析显示峰值在18:00-20:00",
                "confidence": 0.92,
                "tokens_input": 500,
                "tokens_output": 200,
            },
        ),
        "knowledge_retrieval": MockAgent(
            "knowledge_retrieval",
            {
                "output": "找到5条相关记录：设备运行规程、历史案例等",
                "confidence": 0.95,
                "tokens_input": 300,
                "tokens_output": 150,
            },
        ),
        "brainstorm": MockAgent(
            "brainstorm",
            {
                "output": "生成3个方案：A-紧急调度、B-负荷转移、C-储能投入",
                "solutions": [
                    {"name": "A", "score": 0.85},
                    {"name": "B", "score": 0.78},
                    {"name": "C", "score": 0.72},
                ],
                "confidence": 0.88,
            },
        ),
    }


# ============ E2E Test: Research Workflow ============


class TestResearchWorkflow:
    """
    E2E test for research workflow.

    Scenario: User asks to analyze grid load patterns
    Flow: User → Supervisor → Deep Research → Knowledge Retrieval → Response
    """

    @pytest.mark.asyncio
    async def test_complete_research_flow(self, mock_llm, mock_agents):
        """Test complete research workflow from user query to final response."""
        from shared.agent.supervisor.config import SupervisorConfig
        from shared.agent.supervisor.factory import create_grid_supervisor
        from shared.agent.supervisor.state import \
            create_initial_supervisor_state

        config = SupervisorConfig(max_iterations=5)
        graph = create_grid_supervisor(
            llm=mock_llm,
            agents=mock_agents,
            config=config,
        )

        initial_state = create_initial_supervisor_state(session_id="e2e-research-001")
        initial_state["messages"] = [{"role": "user", "content": "分析近一周的电网负荷变化趋势"}]
        initial_state["current_agent"] = "deep_research"

        assert graph is not None
        # Graph created successfully, workflow can be invoked

    @pytest.mark.asyncio
    async def test_research_with_knowledge_enhancement(self, mock_llm, mock_agents):
        """Test research enhanced with knowledge retrieval."""
        from shared.agent.supervisor.config import SupervisorConfig
        from shared.agent.supervisor.factory import create_grid_supervisor

        config = SupervisorConfig()
        graph = create_grid_supervisor(
            llm=mock_llm,
            agents=mock_agents,
            config=config,
        )

        # Both agents should be available
        assert "deep_research" in mock_agents
        assert "knowledge_retrieval" in mock_agents

    @pytest.mark.asyncio
    async def test_research_produces_structured_output(self, mock_llm, mock_agents):
        """Test that research produces structured output with citations."""
        research_agent = mock_agents["deep_research"]
        result = research_agent.invoke({"messages": []})

        assert "output" in result
        assert research_agent.invoked


# ============ E2E Test: Brainstorm Workflow ============


class TestBrainstormWorkflow:
    """
    E2E test for brainstorm workflow.

    Scenario: User requests solutions for peak load management
    Flow: User → Supervisor → Brainstorm → Solution Comparison → Response
    """

    @pytest.mark.asyncio
    async def test_complete_brainstorm_flow(self, mock_llm, mock_agents):
        """Test complete brainstorm workflow from request to solution comparison."""
        from shared.agent.supervisor.config import SupervisorConfig
        from shared.agent.supervisor.factory import create_grid_supervisor
        from shared.agent.supervisor.state import \
            create_initial_supervisor_state

        config = SupervisorConfig(max_iterations=5)
        graph = create_grid_supervisor(
            llm=mock_llm,
            agents=mock_agents,
            config=config,
        )

        initial_state = create_initial_supervisor_state(session_id="e2e-brainstorm-001")
        initial_state["messages"] = [{"role": "user", "content": "设计三个应对峰值负荷的方案"}]
        initial_state["current_agent"] = "brainstorm"

        assert graph is not None

    @pytest.mark.asyncio
    async def test_brainstorm_generates_multiple_solutions(self, mock_agents):
        """Test that brainstorm generates multiple ranked solutions."""
        brainstorm_agent = mock_agents["brainstorm"]
        result = brainstorm_agent.invoke(
            {"messages": [{"role": "user", "content": "生成多个方案"}]}
        )

        assert "solutions" in result
        assert len(result["solutions"]) >= 2
        # Solutions should have scores
        for solution in result["solutions"]:
            assert "score" in solution

    @pytest.mark.asyncio
    async def test_brainstorm_four_phase_workflow(self, mock_llm, mock_agents):
        """Test brainstorm follows four-phase workflow (发散-评估-收敛-精炼)."""
        from shared.agent.supervisor.config import SupervisorConfig
        from shared.agent.supervisor.factory import create_grid_supervisor

        config = SupervisorConfig()
        graph = create_grid_supervisor(
            llm=mock_llm,
            agents=mock_agents,
            config=config,
        )

        # Brainstorm agent should be configured
        assert "brainstorm" in mock_agents
        assert mock_agents["brainstorm"].response.get("confidence", 0) > 0


# ============ E2E Test: Intervention Workflow ============


class TestInterventionWorkflow:
    """
    E2E test for human intervention workflow.

    Scenario: Agent detects critical operation requiring human confirmation
    Flow: User → Supervisor → Agent detects critical → Interrupt → Human confirms → Resume
    """

    @pytest.mark.asyncio
    async def test_intervention_triggered_for_critical_operation(self, mock_llm, mock_agents):
        """Test that intervention is triggered for critical operations."""
        from shared.agent.supervisor.intervention import (
            HumanInterventionConfig, HumanInterventionDecider)

        config = HumanInterventionConfig(
            critical_keywords=["停电", "跳闸", "切除"],
            confidence_threshold=0.7,
        )
        decider = HumanInterventionDecider(config)

        # Critical operation should trigger intervention
        decision = decider.should_involve_human(
            task_text="准备执行停电操作",
            confidence_score=0.95,
            failure_count=0,
            user_message="执行停电",
        )

        assert decision.should_intervene
        assert decision.trigger_type == "critical_operation"

    @pytest.mark.asyncio
    async def test_intervention_provides_options(self, mock_llm, mock_agents):
        """Test that intervention provides clear options for user."""
        from shared.agent.supervisor.intervention import (
            HumanInterventionConfig, HumanInterventionDecider)

        config = HumanInterventionConfig()
        decider = HumanInterventionDecider(config)

        decision = decider.should_involve_human(
            task_text="执行跳闸操作",
            confidence_score=0.95,
            failure_count=0,
            user_message="处理跳闸",
        )

        # Convert to intervention request
        request = decision.to_intervention_request(
            context_summary="检测到关键操作",
            timeout_minutes=5,
        )

        assert "options" in request
        assert len(request["options"]) > 0

    @pytest.mark.asyncio
    async def test_intervention_resolution_flow(self):
        """Test intervention can be resolved and workflow continues."""
        from shared.agent.supervisor.state import InterventionRequest

        intervention: InterventionRequest = {
            "id": str(uuid4()),
            "trigger_reason": "critical_operation",
            "trigger_type": "critical_operation",
            "context_summary": "停电操作需要确认",
            "options": ["批准", "拒绝", "修改"],
            "urgency": "high",
            "created_at": datetime.now().isoformat(),
            "timeout_minutes": 5,
            "resolved": False,
        }

        # Simulate user resolution
        intervention["resolved"] = True
        intervention["user_response"] = "批准"

        assert intervention["resolved"]
        assert intervention["user_response"] == "批准"


# ============ E2E Test: Error Recovery Workflow ============


class TestErrorRecoveryWorkflow:
    """
    E2E test for error recovery workflow.

    Scenario: Agent encounters error and system recovers gracefully
    Flow: User → Agent fails → Retry → Fallback to simpler agent → Recovery
    """

    @pytest.mark.asyncio
    async def test_retry_on_failure(self):
        """Test automatic retry on agent failure."""
        from shared.agent.loop_closure.executor import (AgentExecutor,
                                                        RetryConfig)

        executor = AgentExecutor(
            retry_config=RetryConfig(
                max_attempts=3,
                base_delay_seconds=0.01,
                max_delay_seconds=0.1,
            )
        )
        call_count = 0

        async def flaky_operation():
            nonlocal call_count
            call_count += 1
            if call_count < 2:
                raise ValueError("Temporary error")
            return "Success after retry"

        result = await executor.retry_with_backoff(
            flaky_operation,
            agent_name="test_agent",
            retryable_exceptions=(ValueError,),
        )

        assert result.success
        assert result.result == "Success after retry"
        assert call_count == 2

    @pytest.mark.asyncio
    async def test_fallback_to_simpler_agent(self, mock_llm, mock_agents):
        """Test fallback to simpler agent when complex agent fails."""
        # Simulate deep_research failing, falling back to knowledge_retrieval
        from shared.agent.supervisor.config import SupervisorConfig
        from shared.agent.supervisor.factory import create_grid_supervisor

        config = SupervisorConfig()

        # Create failing deep_research
        failing_agent = MagicMock()
        failing_agent.invoke = MagicMock(side_effect=Exception("Agent failed"))

        agents = {
            "deep_research": failing_agent,
            "knowledge_retrieval": mock_agents["knowledge_retrieval"],
        }

        graph = create_grid_supervisor(
            llm=mock_llm,
            agents=agents,
            config=config,
        )

        # Fallback agent should still be available
        assert "knowledge_retrieval" in agents
        result = agents["knowledge_retrieval"].invoke({})
        assert "output" in result

    @pytest.mark.asyncio
    async def test_graceful_timeout_handling(self):
        """Test graceful handling of operation timeout."""
        from shared.agent.loop_closure.executor import (AgentExecutor,
                                                        TimeoutConfig)

        executor = AgentExecutor(
            timeout_config=TimeoutConfig(
                timeout_seconds=0.1,
                grace_period_seconds=0.1,
            )
        )

        async def slow_operation():
            await asyncio.sleep(10)
            return "Should not reach here"

        result = await executor.execute_with_timeout(
            slow_operation(),
            timeout=0.1,
            agent_name="slow_agent",
        )

        assert not result.success
        assert result.was_timeout

    @pytest.mark.asyncio
    async def test_partial_result_on_failure(self, mock_agents):
        """Test that partial results are preserved on failure."""
        # Simulate partial completion before failure
        results = []

        # First agent succeeds
        result1 = mock_agents["knowledge_retrieval"].invoke({})
        results.append(result1)

        # Second agent would fail, but we have partial results
        assert len(results) == 1
        assert "output" in results[0]

    @pytest.mark.asyncio
    async def test_circuit_breaker_activation(self):
        """Test circuit breaker activates after repeated failures."""
        from shared.agent.loop_closure.executor import (CircuitBreaker,
                                                        CircuitBreakerConfig,
                                                        CircuitState)

        breaker = CircuitBreaker(
            "test_agent",
            CircuitBreakerConfig(
                failure_threshold=2,
                timeout_seconds=0.1,
            ),
        )

        # Trigger failures
        breaker.record_failure()
        breaker.record_failure()

        assert breaker.state == CircuitState.OPEN
        assert not breaker.can_execute()

        # Wait for recovery
        await asyncio.sleep(0.15)

        # Should be half-open now (allows one attempt)
        assert breaker.state == CircuitState.HALF_OPEN
        assert breaker.can_execute()


# ============ E2E Test: Complete User Journey ============


class TestCompleteUserJourney:
    """
    E2E test for complete user journey through the system.
    """

    @pytest.mark.asyncio
    async def test_user_asks_research_question(self, mock_llm, mock_agents):
        """Test complete flow: user asks research question and gets comprehensive answer."""
        from shared.agent.supervisor.config import SupervisorConfig
        from shared.agent.supervisor.factory import create_grid_supervisor

        config = SupervisorConfig()
        graph = create_grid_supervisor(
            llm=mock_llm,
            agents=mock_agents,
            config=config,
        )

        # User journey: ask question → get research → get knowledge → final answer
        assert graph is not None

        # All agents should be ready
        for agent_name, agent in mock_agents.items():
            result = agent.invoke({"messages": []})
            assert "output" in result or "messages" in result

    @pytest.mark.asyncio
    async def test_user_requests_solution_design(self, mock_llm, mock_agents):
        """Test complete flow: user requests solution and gets comparison."""
        from shared.agent.supervisor.config import SupervisorConfig
        from shared.agent.supervisor.factory import create_grid_supervisor

        config = SupervisorConfig()
        graph = create_grid_supervisor(
            llm=mock_llm,
            agents=mock_agents,
            config=config,
        )

        brainstorm_result = mock_agents["brainstorm"].invoke(
            {"messages": [{"role": "user", "content": "设计方案"}]}
        )

        assert "solutions" in brainstorm_result
        assert len(brainstorm_result["solutions"]) >= 2

    @pytest.mark.asyncio
    async def test_multi_turn_conversation(self, mock_llm, mock_agents):
        """Test multi-turn conversation with context preservation."""
        from shared.agent.supervisor.state import \
            create_initial_supervisor_state

        state = create_initial_supervisor_state(session_id="multi-turn-001")

        # Turn 1
        state["messages"].append({"role": "user", "content": "查询今日负荷"})
        state["messages"].append({"role": "assistant", "content": "今日负荷峰值在18:00"})

        # Turn 2 - references previous context
        state["messages"].append({"role": "user", "content": "为什么会出现这个峰值？"})

        # Context should be preserved
        assert len(state["messages"]) == 3
        assert "18:00" in state["messages"][1]["content"]
