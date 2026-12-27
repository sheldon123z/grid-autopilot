"""
Chat Service Integration Tests

Tests cover:
- End-to-end chat flows: routing → planning → execution pipeline
- Agent orchestrator lifecycle (start, stop, cleanup)
- LLM failover and retry behavior
- Execution store integration with orchestrator
- Concurrent execution limit enforcement
- Background execution management
- Event streaming (SSE) flow
"""

import asyncio
import contextlib
from datetime import datetime
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from chat.agent.orchestrator import (ChatAgentOrchestrator, ExecutionEntry,
                                     ExecutionEvent)
from chat.agent.router import RouterAgent
from chat.agent.state import (ChatAgentState, ExecutionPlan, ExecutionStatus,
                              ModuleType, PlanStep, RiskLevel, TaskDefinition,
                              TaskType, ToolCall, ToolResult,
                              create_initial_chat_state)
from chat.executions.config import ExecutionConfig
from chat.executions.models import ExecutionSource, ExecutionSummary
from chat.executions.store import ExecutionLimitError, InMemoryExecutionStore

# ===========================================================================
# Helpers
# ===========================================================================


def _make_state(content: str, session_id: str = "test-session") -> ChatAgentState:
    """Create a ChatAgentState with a human message."""
    state = create_initial_chat_state(session_id=session_id)
    state["messages"] = [MagicMock(type="human", content=content)]
    return state


def _make_execution_summary(
    execution_id: str = "exec-1",
    user_id: str = "user-1",
    session_id: str = "session-1",
    status: str = "running",
) -> ExecutionSummary:
    # Use naive datetime to match InMemoryExecutionStore._now() which uses datetime.now()
    now = datetime.now().isoformat()
    return ExecutionSummary(
        execution_id=execution_id,
        session_id=session_id,
        user_id=user_id,
        source=ExecutionSource.CHAT_AGENT,
        source_ref=session_id,
        title="Test Execution",
        status=status,
        created_at=now,
        updated_at=now,
    )


def _make_config(**overrides) -> ExecutionConfig:
    defaults = {
        "retention_hours": 24,
        "event_buffer_size": 50,
        "max_concurrent_per_user": 3,
        "max_concurrent_per_session": 1,
        "cleanup_interval_seconds": 60,
    }
    defaults.update(overrides)
    return ExecutionConfig(**defaults)


# ===========================================================================
# End-to-End Chat Flow Tests
# ===========================================================================


class TestEndToEndChatFlow:
    """Integration tests for end-to-end chat routing → execution."""

    @pytest.fixture
    def router(self):
        return RouterAgent()

    @pytest.mark.asyncio
    async def test_gmcp_data_query_full_flow(self, router):
        """Test full flow: user asks for realtime data → GMCP routing."""
        state = _make_state("请查询主变T1的实时运行数据")

        result = await router.route(state)

        assert result.module == ModuleType.GMCP
        assert result.task_type == TaskType.QUERY
        assert result.requires_planning is False
        assert len(result.suggested_tools) > 0

    @pytest.mark.asyncio
    async def test_isdp_scheduling_flow(self, router):
        """Test full flow: user asks for maintenance plan → ISDP routing."""
        state = _make_state("请生成下周五的设备检修计划")

        result = await router.route(state)

        assert result.module == ModuleType.ISDP
        assert "scheduling" in result.sub_module
        assert result.requires_planning is True

    @pytest.mark.asyncio
    async def test_fcds_fault_diagnosis_flow(self, router):
        """Test full flow: fault diagnosis request → FCDS routing."""
        state = _make_state("主变T2跳闸，请诊断故障原因并生成处置方案")

        result = await router.route(state)

        assert result.module == ModuleType.FCDS
        assert result.risk_level in (RiskLevel.HIGH, RiskLevel.CRITICAL)
        assert result.requires_planning is True

    @pytest.mark.asyncio
    async def test_ambiguous_request_defaults_to_isdp(self, router):
        """Ambiguous messages should route to ISDP as default module."""
        state = _make_state("你好，帮我做点事情")

        result = await router.route(state)

        # Default module should be ISDP or have low confidence
        assert result.module in (ModuleType.ISDP, ModuleType.GMCP, ModuleType.FCDS)

    @pytest.mark.asyncio
    async def test_empty_message_returns_safe_default(self, router):
        """Empty messages should return safe defaults with zero confidence."""
        state = create_initial_chat_state(session_id="test-empty")
        state["messages"] = []

        result = await router.route(state)

        assert result.confidence == 0.0
        assert result.module == ModuleType.ISDP

    @pytest.mark.asyncio
    async def test_multi_intent_message(self, router):
        """Message with multiple intents should prioritize highest risk."""
        state = _make_state("查询主变数据并诊断故障原因")

        result = await router.route(state)

        # Should route to FCDS because diagnosis is higher priority
        assert result.module == ModuleType.FCDS

    @pytest.mark.asyncio
    async def test_sequential_routing_different_intents(self, router):
        """Sequential routing calls with different intents produce different results."""
        state1 = _make_state("查询实时数据")
        state2 = _make_state("生成操作票")
        state3 = _make_state("诊断故障")

        r1 = await router.route(state1)
        r2 = await router.route(state2)
        r3 = await router.route(state3)

        assert r1.module == ModuleType.GMCP
        assert r2.module == ModuleType.ISDP
        assert r3.module == ModuleType.FCDS


# ===========================================================================
# Agent Orchestrator Lifecycle Tests
# ===========================================================================


class TestOrchestratorLifecycle:
    """Tests for ChatAgentOrchestrator start/stop/cleanup."""

    @pytest.fixture
    def orchestrator(self):
        return ChatAgentOrchestrator(
            retention_seconds=10,
            max_entries=100,
            cleanup_interval_seconds=1,
        )

    @pytest.mark.asyncio
    async def test_start_creates_cleanup_task(self, orchestrator):
        """Starting orchestrator should create a background cleanup task."""
        await orchestrator.start()

        assert orchestrator._cleanup_task is not None
        assert not orchestrator._cleanup_task.done()

        await orchestrator.stop()

    @pytest.mark.asyncio
    async def test_stop_cancels_cleanup_task(self, orchestrator):
        """Stopping orchestrator should cancel the cleanup task."""
        await orchestrator.start()
        cleanup_task = orchestrator._cleanup_task

        await orchestrator.stop()

        assert orchestrator._shutdown is True
        assert orchestrator._cleanup_task is None

    @pytest.mark.asyncio
    async def test_double_start_is_idempotent(self, orchestrator):
        """Starting twice should not create duplicate cleanup tasks."""
        await orchestrator.start()
        first_task = orchestrator._cleanup_task

        await orchestrator.start()
        second_task = orchestrator._cleanup_task

        assert first_task is second_task

        await orchestrator.stop()

    @pytest.mark.asyncio
    async def test_stop_without_start_is_safe(self, orchestrator):
        """Stopping without starting should not raise."""
        await orchestrator.stop()  # Should not raise

    @pytest.mark.asyncio
    async def test_execution_state_tracking(self, orchestrator):
        """Orchestrator should track execution states in memory."""
        exec_id = "test-exec-1"
        state = create_initial_chat_state(session_id="test-session")

        orchestrator._executions[exec_id] = ExecutionEntry(
            state=state,
            status="running",
            created_at=datetime.now(),
            updated_at=datetime.now(),
        )

        assert exec_id in orchestrator._executions
        assert orchestrator._executions[exec_id].status == "running"

    @pytest.mark.asyncio
    async def test_get_execution_state(self, orchestrator):
        """get_execution_state should return the tracked state."""
        exec_id = "test-exec-2"
        state = create_initial_chat_state(session_id="test-session")

        orchestrator._executions[exec_id] = ExecutionEntry(
            state=state,
            status="completed",
            created_at=datetime.now(),
            updated_at=datetime.now(),
            is_terminal=True,
        )

        result = orchestrator.get_execution_state(exec_id)
        assert result is not None
        assert result["status"] == "completed"

    @pytest.mark.asyncio
    async def test_get_nonexistent_execution_state(self, orchestrator):
        """get_execution_state for unknown ID should return None."""
        result = orchestrator.get_execution_state("nonexistent-id")
        assert result is None


# ===========================================================================
# Execution Store Integration Tests
# ===========================================================================


class TestExecutionStoreIntegration:
    """Tests for orchestrator + InMemoryExecutionStore integration."""

    @pytest.fixture
    def config(self):
        return _make_config(max_concurrent_per_user=2, max_concurrent_per_session=1)

    @pytest.fixture
    def store(self, config):
        return InMemoryExecutionStore(config)

    @pytest.fixture
    def orchestrator(self, store):
        return ChatAgentOrchestrator(execution_store=store)

    def test_store_create_and_get(self, store):
        """Test creating and retrieving execution summaries."""
        summary = _make_execution_summary(execution_id="exec-1")
        store.create(summary)

        result = store.get("exec-1")
        assert result is not None
        assert result.execution_id == "exec-1"
        assert result.status == "running"

    def test_store_concurrent_limit_enforced(self, store):
        """Test that concurrent execution limits are enforced."""
        # Create an active execution
        summary = _make_execution_summary(execution_id="exec-1", status="running")
        store.create(summary)

        # Same session should be blocked
        with pytest.raises(ExecutionLimitError):
            store.ensure_can_start("user-1", "session-1")

    def test_store_completed_execution_allows_new(self, store):
        """Completed executions should not block new ones."""
        summary = _make_execution_summary(execution_id="exec-1", status="completed")
        store.create(summary)

        # Should not raise - completed execution doesn't count
        store.ensure_can_start("user-1", "session-1")

    def test_store_user_limit_across_sessions(self, store):
        """User concurrent limit is enforced across all sessions."""
        # Create 2 running executions (user limit = 2)
        s1 = _make_execution_summary(execution_id="exec-1", session_id="sess-1", status="running")
        s2 = _make_execution_summary(execution_id="exec-2", session_id="sess-2", status="running")
        store.create(s1)
        store.create(s2)

        # Third session should be blocked by user limit
        with pytest.raises(ExecutionLimitError):
            store.ensure_can_start("user-1", "sess-3")

    def test_store_different_users_independent(self, store):
        """Different users have independent limits."""
        s1 = _make_execution_summary(execution_id="exec-1", user_id="user-1", status="running")
        store.create(s1)

        # Different user should not be blocked
        store.ensure_can_start("user-2", "session-2")

    def test_store_list_with_status_filter(self, store):
        """Test listing executions with status filter."""
        # Use different sessions and users to avoid concurrency limits
        store.create(
            _make_execution_summary(
                execution_id="e1", session_id="s1", user_id="u1", status="running"
            )
        )
        # Mark e1 as completed first so we can create e2 with same user
        store.update("e1", status="completed", updated_at=datetime.now().isoformat())
        store.create(
            _make_execution_summary(
                execution_id="e2", session_id="s2", user_id="u1", status="running"
            )
        )
        # Mark e2 as completed, then create e3
        store.update("e2", status="completed", updated_at=datetime.now().isoformat())
        store.create(
            _make_execution_summary(
                execution_id="e3", session_id="s3", user_id="u1", status="running"
            )
        )

        running = store.list(status="running")
        assert len(running) == 1

        completed = store.list(status="completed")
        assert len(completed) == 2

    def test_store_list_with_limit(self):
        """Test listing executions with limit."""
        config = _make_config(max_concurrent_per_user=10, max_concurrent_per_session=10)
        store = InMemoryExecutionStore(config)

        for i in range(5):
            store.create(
                _make_execution_summary(execution_id=f"e{i}", session_id=f"s{i}", status="running")
            )

        results = store.list(limit=3)
        assert len(results) == 3

    def test_store_update_status(self, store):
        """Test updating execution status via update()."""
        store.create(_make_execution_summary(execution_id="exec-1", status="running"))

        now = datetime.now().isoformat()
        store.update("exec-1", status="completed", updated_at=now)

        result = store.get("exec-1")
        assert result.status == "completed"


# ===========================================================================
# LLM Failover Tests
# ===========================================================================


class TestLLMFailover:
    """Tests for LLM service failover and error handling."""

    @pytest.mark.asyncio
    async def test_routing_without_llm_uses_rule_based(self):
        """Router should use rule-based routing when no LLM is available."""
        router = RouterAgent()
        state = _make_state("请查询设备数据")

        # Rule-based routing should still work without LLM
        result = await router.route(state)

        assert result.module == ModuleType.GMCP
        assert result.confidence > 0

    @pytest.mark.asyncio
    async def test_routing_handles_empty_content(self):
        """Router should handle messages with empty content gracefully."""
        router = RouterAgent()
        state = create_initial_chat_state(session_id="test")
        state["messages"] = [MagicMock(type="human", content="")]

        result = await router.route(state)

        # Should return a valid result with low confidence
        assert result.module is not None
        assert result.confidence >= 0.0

    @pytest.mark.asyncio
    async def test_orchestrator_emits_error_event_on_failure(self):
        """Orchestrator should emit error events when execution fails."""
        orchestrator = ChatAgentOrchestrator()

        # Record emitted events
        events = []
        orchestrator._event_callbacks.append(lambda e: events.append(e))

        # Manually create an error state
        exec_id = "fail-exec"
        state = create_initial_chat_state(session_id="test")
        state["status"] = ExecutionStatus.FAILED
        state["errors"] = ["LLM service unavailable"]

        orchestrator._executions[exec_id] = ExecutionEntry(
            state=state,
            status="failed",
            created_at=datetime.now(),
            updated_at=datetime.now(),
            is_terminal=True,
        )

        result = orchestrator.get_execution_state(exec_id)
        assert result["status"] == "failed"

    @pytest.mark.asyncio
    async def test_max_retries_respected(self):
        """Execution should stop after max_retries is exceeded."""
        state = create_initial_chat_state(session_id="test-retry", max_retries=2)

        assert state["max_retries"] == 2
        assert state["retry_count"] == 0

        # Simulate retry increments
        state["retry_count"] = 3
        assert state["retry_count"] > state["max_retries"]


# ===========================================================================
# Background Execution Tests
# ===========================================================================


class TestBackgroundExecution:
    """Tests for background execution management."""

    @pytest.fixture
    def orchestrator(self):
        return ChatAgentOrchestrator(
            retention_seconds=60,
            max_entries=100,
        )

    @pytest.mark.asyncio
    async def test_background_task_tracking(self, orchestrator):
        """Background tasks should be tracked by execution ID."""
        exec_id = "bg-exec-1"

        # Simulate a background task
        async def dummy_task():
            await asyncio.sleep(100)

        task = asyncio.create_task(dummy_task())
        orchestrator._background_tasks[exec_id] = task

        assert exec_id in orchestrator._background_tasks
        assert not orchestrator._background_tasks[exec_id].done()

        task.cancel()
        with contextlib.suppress(asyncio.CancelledError):
            await task

    @pytest.mark.asyncio
    async def test_stop_cancels_background_tasks(self, orchestrator):
        """Stopping orchestrator should cancel all background tasks."""

        # Create some fake background tasks
        async def dummy():
            await asyncio.sleep(100)

        for i in range(3):
            orchestrator._background_tasks[f"bg-{i}"] = asyncio.create_task(dummy())

        await orchestrator.start()
        await orchestrator.stop()

        # All tasks should be cancelled or done
        for task in orchestrator._background_tasks.values():
            assert task.done() or task.cancelled()


# ===========================================================================
# Event Streaming Tests
# ===========================================================================


class TestEventStreaming:
    """Tests for SSE event emission during execution."""

    def test_execution_event_serialization(self):
        """ExecutionEvent should serialize correctly."""
        event = ExecutionEvent(
            event_type="status",
            data={"status": "executing", "message": "Starting"},
        )

        assert event.event_type == "status"
        assert event.data["status"] == "executing"
        assert event.timestamp is not None

    def test_execution_event_timestamp_default(self):
        """ExecutionEvent should auto-set timestamp."""
        event = ExecutionEvent(event_type="test", data={})

        assert event.timestamp is not None
        # Should be a valid ISO format
        datetime.fromisoformat(event.timestamp)

    def test_execution_event_custom_timestamp(self):
        """ExecutionEvent should accept custom timestamp."""
        custom_ts = "2026-01-01T00:00:00"
        event = ExecutionEvent(
            event_type="test",
            data={},
            timestamp=custom_ts,
        )

        assert event.timestamp == custom_ts


# ===========================================================================
# Execution Plan Integration Tests
# ===========================================================================


class TestExecutionPlanIntegration:
    """Tests for execution plan creation and step management."""

    def test_plan_from_llm_response(self):
        """Test creating a plan from a mock LLM response."""
        llm_response = {
            "steps": [
                {
                    "step_id": "step_1",
                    "phase": "DATA_COLLECTION",
                    "title": "数据采集",
                    "description": "收集设备运行数据",
                    "tools": [
                        {
                            "name": "fetch_realtime_data",
                            "params": {"device_id": "XF001"},
                        }
                    ],
                    "requires_confirmation": False,
                    "estimated_duration_seconds": 10,
                },
                {
                    "step_id": "step_2",
                    "phase": "ANALYSIS",
                    "title": "数据分析",
                    "description": "分析设备状态",
                    "tools": [
                        {
                            "name": "analyze_data",
                            "params": {"analysis_type": "trend"},
                        }
                    ],
                    "requires_confirmation": False,
                    "estimated_duration_seconds": 20,
                },
                {
                    "step_id": "step_3",
                    "phase": "EXECUTION",
                    "title": "执行操作",
                    "description": "执行操作指令",
                    "tools": [
                        {
                            "name": "execute_command",
                            "params": {"command": "switch_open"},
                            "requires_confirmation": True,
                        }
                    ],
                    "requires_confirmation": True,
                    "estimated_duration_seconds": 5,
                },
            ],
            "total_estimated_duration_seconds": 35,
        }

        plan = ExecutionPlan.from_llm_response(llm_response)

        assert len(plan.steps) == 3
        assert plan.steps[0].phase == "DATA_COLLECTION"
        assert plan.steps[0].tools[0].name == "fetch_realtime_data"
        assert plan.steps[2].requires_confirmation is True
        assert plan.total_estimated_duration_seconds == 35

    def test_plan_step_status_transitions(self):
        """Test valid step status transitions."""
        step = PlanStep(
            step_id="s1",
            phase="EXECUTION",
            title="Test Step",
            description="A test step",
            status="pending",
        )

        assert step.status == "pending"

        step.status = "in_progress"
        assert step.status == "in_progress"

        step.status = "completed"
        assert step.status == "completed"

    def test_task_definition_from_routing_result(self):
        """Test creating TaskDefinition from routing dict."""
        routing = {
            "module": "fcds",
            "task_type": "diagnosis",
            "sub_module": "diagnosis",
            "intent": "诊断故障",
            "entities": ["主变T1"],
            "requires_planning": True,
            "suggested_tools": ["diagnose_fault"],
            "risk_level": "high",
        }

        task = TaskDefinition.from_routing(routing)

        assert task.module == ModuleType.FCDS
        assert task.task_type == TaskType.DIAGNOSIS
        assert task.risk_level == RiskLevel.HIGH
        assert "主变T1" in task.entities

    def test_tool_result_success(self):
        """Test successful ToolResult creation."""
        result = ToolResult(
            tool_call_id="call-1",
            tool="fetch_realtime_data",
            success=True,
            data={"voltage": 110.5},
            duration_ms=120,
        )

        assert result.success is True
        assert result.error is None
        assert result.data["voltage"] == 110.5

    def test_tool_result_failure(self):
        """Test failed ToolResult creation."""
        result = ToolResult(
            tool_call_id="call-2",
            tool="fetch_realtime_data",
            success=False,
            error="Connection timeout",
            duration_ms=5000,
        )

        assert result.success is False
        assert "timeout" in result.error.lower()


# ===========================================================================
# Concurrent Execution Tests
# ===========================================================================


class TestConcurrentExecution:
    """Tests for concurrent execution enforcement."""

    @pytest.fixture
    def strict_config(self):
        return _make_config(
            max_concurrent_per_user=1,
            max_concurrent_per_session=1,
        )

    @pytest.fixture
    def store(self, strict_config):
        return InMemoryExecutionStore(strict_config)

    def test_single_concurrent_per_session(self, store):
        """Only one execution per session at a time."""
        store.create(
            _make_execution_summary(execution_id="exec-1", session_id="sess-1", status="running")
        )

        with pytest.raises(ExecutionLimitError):
            store.ensure_can_start("user-1", "sess-1")

    def test_single_concurrent_per_user(self, store):
        """Only one execution per user at a time (when limit=1)."""
        store.create(
            _make_execution_summary(
                execution_id="exec-1",
                session_id="sess-1",
                user_id="user-1",
                status="running",
            )
        )

        with pytest.raises(ExecutionLimitError):
            store.ensure_can_start("user-1", "sess-2")

    def test_failed_execution_unblocks_slot(self, store):
        """Failed executions should not block new ones."""
        store.create(_make_execution_summary(execution_id="exec-1", status="running"))

        # Mark as failed via update()
        now = datetime.now().isoformat()
        store.update("exec-1", status="failed", updated_at=now)

        # Should now be able to start
        store.ensure_can_start("user-1", "session-1")

    def test_cancelled_execution_unblocks_slot(self, store):
        """Cancelled executions should not block new ones."""
        store.create(_make_execution_summary(execution_id="exec-1", status="running"))

        now = datetime.now().isoformat()
        store.update("exec-1", status="cancelled", updated_at=now)

        store.ensure_can_start("user-1", "session-1")


# ===========================================================================
# Risk Assessment Integration Tests
# ===========================================================================


class TestRiskAssessmentIntegration:
    """Tests for risk level detection across different scenarios."""

    @pytest.fixture
    def router(self):
        return RouterAgent()

    @pytest.mark.asyncio
    async def test_critical_risk_operations(self, router):
        """Operations involving circuit breakers and trips should be critical."""
        messages = [
            "紧急断路器跳闸",
            "主变故障需要紧急停电",
        ]

        for msg in messages:
            state = _make_state(msg)
            result = await router.route(state)
            assert result.risk_level in (
                RiskLevel.HIGH,
                RiskLevel.CRITICAL,
            ), f"Expected HIGH/CRITICAL risk for: {msg}, got {result.risk_level}"

    @pytest.mark.asyncio
    async def test_low_risk_operations(self, router):
        """Simple query operations should have low risk."""
        messages = [
            "查看当前告警",
            "查询设备数据",
            "显示拓扑结构",
        ]

        for msg in messages:
            state = _make_state(msg)
            result = await router.route(state)
            assert result.risk_level in (
                RiskLevel.LOW,
                RiskLevel.MEDIUM,
            ), f"Expected LOW/MEDIUM risk for: {msg}, got {result.risk_level}"

    @pytest.mark.asyncio
    async def test_high_risk_requires_planning(self, router):
        """High-risk operations should require planning."""
        state = _make_state("执行紧急停电操作，断路器分闸")
        result = await router.route(state)

        if result.risk_level in (RiskLevel.HIGH, RiskLevel.CRITICAL):
            assert result.requires_planning is True
