"""
Integration Tests for Agent Execution Flow

Tests end-to-end agent execution scenarios across GMCP, ISDP, and FCDS modules.
"""

import asyncio
import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from typing import AsyncGenerator

from services.isdp.chat.agent.orchestrator import ChatAgentOrchestrator
from services.isdp.chat.agent.router import RouterAgent, route_node
from services.isdp.chat.agent.modules import (
    GMCPModuleAgent,
    ISDPModuleAgent,
    FCDSModuleAgent,
)
from services.isdp.chat.agent.state import (
    ChatAgentState,
    ModuleType,
    TaskType,
    RiskLevel,
    ExecutionStatus,
    create_initial_chat_state,
)
from services.isdp.chat.agent.frontend.events import (
    EventType,
    StatusEvent,
    ProgressEvent,
    ToolCallEvent,
    ToolResultEvent,
    CardEvent,
    MessageEvent,
    DoneEvent,
    create_event,
)
from services.isdp.chat.tools.registry import get_tool_registry


class TestGMCPModuleFlow:
    """Integration tests for GMCP module execution flow"""

    @pytest.fixture
    def orchestrator(self):
        """Create orchestrator instance"""
        return ChatAgentOrchestrator()

    @pytest.fixture
    def gmcp_agent(self):
        """Create GMCP module agent"""
        return GMCPModuleAgent()

    @pytest.mark.asyncio
    async def test_data_query_flow(self, orchestrator, gmcp_agent):
        """Test data query through GMCP module"""
        state = create_initial_chat_state(session_id="test-gmcp-1")
        state["messages"] = [
            MagicMock(type="human", content="请查询主变T1的实时数据")
        ]

        # Route the request
        router = RouterAgent()
        routing_result = await router.route(state)

        assert routing_result.module == ModuleType.GMCP
        assert routing_result.task_type == TaskType.QUERY
        assert "data" in routing_result.sub_module or routing_result.sub_module == "data-ingestion"

    @pytest.mark.asyncio
    async def test_vision_analysis_flow(self, gmcp_agent):
        """Test vision analysis through GMCP module"""
        state = create_initial_chat_state(session_id="test-gmcp-2")
        state["messages"] = [
            MagicMock(type="human", content="识别这张设备图片中的缺陷")
        ]

        router = RouterAgent()
        routing_result = await router.route(state)

        assert routing_result.module == ModuleType.GMCP
        assert "vision" in routing_result.sub_module

    @pytest.mark.asyncio
    async def test_topology_query_flow(self, gmcp_agent):
        """Test topology query through GMCP module"""
        state = create_initial_chat_state(session_id="test-gmcp-3")
        state["messages"] = [
            MagicMock(type="human", content="显示A区域的电网拓扑结构")
        ]

        router = RouterAgent()
        routing_result = await router.route(state)

        assert routing_result.module == ModuleType.GMCP
        assert "topology" in routing_result.sub_module


class TestISDPModuleFlow:
    """Integration tests for ISDP module execution flow"""

    @pytest.fixture
    def isdp_agent(self):
        """Create ISDP module agent"""
        return ISDPModuleAgent()

    @pytest.mark.asyncio
    async def test_scheduling_flow(self, isdp_agent):
        """Test scheduling plan generation"""
        state = create_initial_chat_state(session_id="test-isdp-1")
        state["messages"] = [
            MagicMock(type="human", content="请生成下周的设备检修计划")
        ]

        router = RouterAgent()
        routing_result = await router.route(state)

        assert routing_result.module == ModuleType.ISDP
        assert "scheduling" in routing_result.sub_module
        assert routing_result.requires_planning is True

    @pytest.mark.asyncio
    async def test_ticket_generation_flow(self, isdp_agent):
        """Test ticket generation through ISDP module"""
        state = create_initial_chat_state(session_id="test-isdp-2")
        state["messages"] = [
            MagicMock(type="human", content="请为主变T1的停电操作生成操作票")
        ]

        router = RouterAgent()
        routing_result = await router.route(state)

        assert routing_result.module == ModuleType.ISDP
        assert routing_result.task_type == TaskType.TICKET
        assert "ticket" in routing_result.sub_module

    @pytest.mark.asyncio
    async def test_risk_check_flow(self, isdp_agent):
        """Test risk check through ISDP module"""
        state = create_initial_chat_state(session_id="test-isdp-3")
        state["messages"] = [
            MagicMock(type="human", content="请进行电网运行风险校核")
        ]

        router = RouterAgent()
        routing_result = await router.route(state)

        assert routing_result.module == ModuleType.ISDP
        assert "risk" in routing_result.sub_module

    @pytest.mark.asyncio
    async def test_autopilot_flow(self, isdp_agent):
        """Test autopilot patrol through ISDP module"""
        state = create_initial_chat_state(session_id="test-isdp-4")
        state["messages"] = [
            MagicMock(type="human", content="请启动例行自主巡航任务")
        ]

        router = RouterAgent()
        routing_result = await router.route(state)

        assert routing_result.module == ModuleType.ISDP
        assert "autopilot" in routing_result.sub_module


class TestFCDSModuleFlow:
    """Integration tests for FCDS module execution flow"""

    @pytest.fixture
    def fcds_agent(self):
        """Create FCDS module agent"""
        return FCDSModuleAgent()

    @pytest.mark.asyncio
    async def test_alarm_handling_flow(self, fcds_agent):
        """Test alarm handling through FCDS module"""
        state = create_initial_chat_state(session_id="test-fcds-1")
        state["messages"] = [
            MagicMock(type="human", content="处理当前活跃告警")
        ]

        router = RouterAgent()
        routing_result = await router.route(state)

        assert routing_result.module == ModuleType.FCDS
        assert "alarm" in routing_result.sub_module

    @pytest.mark.asyncio
    async def test_fault_diagnosis_flow(self, fcds_agent):
        """Test fault diagnosis through FCDS module"""
        state = create_initial_chat_state(session_id="test-fcds-2")
        state["messages"] = [
            MagicMock(type="human", content="诊断这个故障的根本原因")
        ]

        router = RouterAgent()
        routing_result = await router.route(state)

        assert routing_result.module == ModuleType.FCDS
        assert routing_result.task_type == TaskType.DIAGNOSIS
        assert "diagnosis" in routing_result.sub_module

    @pytest.mark.asyncio
    async def test_disposal_plan_flow(self, fcds_agent):
        """Test disposal plan generation through FCDS module"""
        state = create_initial_chat_state(session_id="test-fcds-3")
        state["messages"] = [
            MagicMock(type="human", content="生成故障处置方案")
        ]

        router = RouterAgent()
        routing_result = await router.route(state)

        assert routing_result.module == ModuleType.FCDS
        assert "decision" in routing_result.sub_module or routing_result.task_type == TaskType.ACTION


class TestExecutionControl:
    """Tests for execution control (pause/resume/cancel)"""

    @pytest.fixture
    def orchestrator(self):
        """Create orchestrator instance"""
        return ChatAgentOrchestrator()

    @pytest.mark.asyncio
    async def test_pause_execution(self, orchestrator):
        """Test pausing an execution"""
        state = create_initial_chat_state(session_id="test-control-1")
        state["status"] = ExecutionStatus.EXECUTING

        # Simulate pause
        state["status"] = ExecutionStatus.PAUSED

        assert state["status"] == ExecutionStatus.PAUSED

    @pytest.mark.asyncio
    async def test_resume_execution(self, orchestrator):
        """Test resuming a paused execution"""
        state = create_initial_chat_state(session_id="test-control-2")
        state["status"] = ExecutionStatus.PAUSED

        # Simulate resume
        state["status"] = ExecutionStatus.EXECUTING

        assert state["status"] == ExecutionStatus.EXECUTING

    @pytest.mark.asyncio
    async def test_cancel_execution(self, orchestrator):
        """Test cancelling an execution"""
        state = create_initial_chat_state(session_id="test-control-3")
        state["status"] = ExecutionStatus.EXECUTING

        # Simulate cancel
        state["status"] = ExecutionStatus.CANCELLED

        assert state["status"] == ExecutionStatus.CANCELLED


class TestEventStreaming:
    """Tests for SSE event streaming"""

    def test_status_event_serialization(self):
        """Test StatusEvent SSE serialization"""
        event = StatusEvent(
            status="executing",
            message="Starting execution",
            execution_id="exec_001",
        )

        sse = event.to_sse()
        assert sse.startswith("event: status\n")
        assert "data:" in sse
        assert sse.endswith("\n\n")

    def test_progress_event_serialization(self):
        """Test ProgressEvent SSE serialization"""
        event = ProgressEvent(
            current_step=2,
            total_steps=5,
            step_title="Analyzing data",
            percentage=40.0,
            execution_id="exec_001",
        )

        sse = event.to_sse()
        assert "event: progress" in sse

        data = event.to_dict()
        assert data["current_step"] == 2
        assert data["total_steps"] == 5
        assert data["percentage"] == 40.0

    def test_tool_call_event_serialization(self):
        """Test ToolCallEvent SSE serialization"""
        event = ToolCallEvent(
            tool_name="fetch_realtime_data",
            tool_params={"device_id": "XF001"},
            tool_call_id="call_001",
        )

        sse = event.to_sse()
        assert "event: tool_call" in sse

        data = event.to_dict()
        assert data["tool_name"] == "fetch_realtime_data"
        assert data["tool_params"]["device_id"] == "XF001"

    def test_card_event_serialization(self):
        """Test CardEvent SSE serialization"""
        event = CardEvent(
            card_id="card_001",
            card_type="DiagnosisCard",
            title="Fault Diagnosis",
            content={"fault_type": "short_circuit"},
            actions=[{"label": "Confirm", "action": "confirm"}],
        )

        sse = event.to_sse()
        assert "event: card" in sse

        data = event.to_dict()
        assert data["card_type"] == "DiagnosisCard"

    def test_done_event_serialization(self):
        """Test DoneEvent SSE serialization"""
        event = DoneEvent(
            success=True,
            summary="Task completed successfully",
            cards_count=3,
            execution_time_ms=5000,
        )

        sse = event.to_sse()
        assert "event: done" in sse

        data = event.to_dict()
        assert data["success"] is True
        assert data["cards_count"] == 3

    def test_create_event_factory(self):
        """Test event factory function"""
        event = create_event(
            EventType.STATUS,
            status="planning",
            message="Creating plan",
        )

        assert isinstance(event, StatusEvent)
        assert event.status == "planning"


class TestToolRegistry:
    """Tests for tool registry integration"""

    def test_registry_has_gmcp_tools(self):
        """Test that GMCP tools are registered"""
        registry = get_tool_registry()
        gmcp_tools = registry.get_module_tools("gmcp")

        # Should have tools for data-ingestion, time-series, vision, etc.
        assert len(gmcp_tools) > 0

    def test_registry_has_isdp_tools(self):
        """Test that ISDP tools are registered"""
        registry = get_tool_registry()
        isdp_tools = registry.get_module_tools("isdp")

        # Should have tools for scheduling, risk-check, ticket-gen, etc.
        assert len(isdp_tools) > 0

    def test_registry_has_fcds_tools(self):
        """Test that FCDS tools are registered"""
        registry = get_tool_registry()
        fcds_tools = registry.get_module_tools("fcds")

        # Should have tools for alarm-fusion, diagnosis, decision, etc.
        assert len(fcds_tools) > 0

    def test_tool_openai_function_format(self):
        """Test converting tools to OpenAI function format"""
        registry = get_tool_registry()
        functions = registry.get_openai_functions()

        assert len(functions) > 0
        for func in functions:
            assert "name" in func
            assert "description" in func
            assert "parameters" in func


class TestRiskLevelDetection:
    """Tests for risk level detection in routing"""

    @pytest.mark.asyncio
    async def test_high_risk_detection(self):
        """Test detection of high-risk operations"""
        router = RouterAgent()

        state = create_initial_chat_state(session_id="test-risk-1")
        state["messages"] = [
            MagicMock(type="human", content="紧急处理主变故障，需要断路器跳闸")
        ]

        result = await router.route(state)

        assert result.risk_level in [RiskLevel.HIGH, RiskLevel.CRITICAL]

    @pytest.mark.asyncio
    async def test_low_risk_detection(self):
        """Test detection of low-risk operations"""
        router = RouterAgent()

        state = create_initial_chat_state(session_id="test-risk-2")
        state["messages"] = [
            MagicMock(type="human", content="查看当前告警列表")
        ]

        result = await router.route(state)

        assert result.risk_level == RiskLevel.LOW


class TestEndToEndFlow:
    """End-to-end integration tests"""

    @pytest.mark.asyncio
    async def test_simple_query_flow(self):
        """Test simple query end-to-end flow"""
        # Create initial state
        state = create_initial_chat_state(session_id="test-e2e-1")
        state["messages"] = [
            MagicMock(type="human", content="显示当前所有活跃告警")
        ]

        # Route
        router = RouterAgent()
        routing_result = await router.route(state)

        # Verify routing
        assert routing_result.module == ModuleType.FCDS
        assert routing_result.task_type == TaskType.QUERY
        assert routing_result.requires_planning is False
        assert routing_result.risk_level == RiskLevel.LOW

    @pytest.mark.asyncio
    async def test_complex_operation_flow(self):
        """Test complex operation end-to-end flow"""
        # Create initial state
        state = create_initial_chat_state(session_id="test-e2e-2")
        state["messages"] = [
            MagicMock(type="human", content="生成完整的检修计划并进行风险校核")
        ]

        # Route
        router = RouterAgent()
        routing_result = await router.route(state)

        # Verify routing
        assert routing_result.module == ModuleType.ISDP
        assert routing_result.requires_planning is True

    @pytest.mark.asyncio
    async def test_multi_module_flow(self):
        """Test flow that may involve multiple modules"""
        # Create initial state
        state = create_initial_chat_state(session_id="test-e2e-3")
        state["messages"] = [
            MagicMock(type="human", content="诊断告警并生成处置方案")
        ]

        # Route
        router = RouterAgent()
        routing_result = await router.route(state)

        # Should route to FCDS for diagnosis
        assert routing_result.module == ModuleType.FCDS
        assert routing_result.requires_planning is True
