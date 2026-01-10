"""
Tests for the Router Agent

Tests cover intent classification and module routing.
"""

import pytest
from unittest.mock import AsyncMock, MagicMock

from services.isdp.chat.agent.router import (
    RouterAgent,
    RoutingResult,
    route_node,
    ROUTING_RULES,
    TASK_TYPE_RULES,
    RISK_INDICATORS,
)
from services.isdp.chat.agent.state import (
    ChatAgentState,
    ModuleType,
    TaskType,
    RiskLevel,
    create_initial_chat_state,
)


class TestRouterAgent:
    """Tests for RouterAgent"""

    def setup_method(self):
        """Set up test fixtures"""
        self.router = RouterAgent()

    @pytest.mark.asyncio
    async def test_route_gmcp_data_query(self):
        """Test routing data query to GMCP"""
        state = create_initial_chat_state(session_id="test-session")
        state["messages"] = [
            MagicMock(type="human", content="请查询主变的实时数据")
        ]

        result = await self.router.route(state)

        assert result.module == ModuleType.GMCP
        assert result.task_type == TaskType.QUERY
        assert "data" in result.sub_module or result.sub_module == "data-ingestion"

    @pytest.mark.asyncio
    async def test_route_gmcp_vision(self):
        """Test routing vision task to GMCP"""
        state = create_initial_chat_state(session_id="test-session")
        state["messages"] = [
            MagicMock(type="human", content="识别这张图片中的设备缺陷")
        ]

        result = await self.router.route(state)

        assert result.module == ModuleType.GMCP
        assert "vision" in result.sub_module

    @pytest.mark.asyncio
    async def test_route_isdp_scheduling(self):
        """Test routing scheduling task to ISDP"""
        state = create_initial_chat_state(session_id="test-session")
        state["messages"] = [
            MagicMock(type="human", content="请生成下周的检修计划")
        ]

        result = await self.router.route(state)

        assert result.module == ModuleType.ISDP
        assert "scheduling" in result.sub_module

    @pytest.mark.asyncio
    async def test_route_isdp_ticket(self):
        """Test routing ticket generation to ISDP"""
        state = create_initial_chat_state(session_id="test-session")
        state["messages"] = [
            MagicMock(type="human", content="请生成操作票进行倒闸操作")
        ]

        result = await self.router.route(state)

        assert result.module == ModuleType.ISDP
        assert result.task_type == TaskType.TICKET
        assert "ticket" in result.sub_module

    @pytest.mark.asyncio
    async def test_route_fcds_alarm(self):
        """Test routing alarm handling to FCDS"""
        state = create_initial_chat_state(session_id="test-session")
        state["messages"] = [
            MagicMock(type="human", content="有新告警，请诊断故障原因")
        ]

        result = await self.router.route(state)

        assert result.module == ModuleType.FCDS

    @pytest.mark.asyncio
    async def test_route_fcds_diagnosis(self):
        """Test routing fault diagnosis to FCDS"""
        state = create_initial_chat_state(session_id="test-session")
        state["messages"] = [
            MagicMock(type="human", content="请诊断这个故障的根本原因")
        ]

        result = await self.router.route(state)

        assert result.module == ModuleType.FCDS
        assert result.task_type == TaskType.DIAGNOSIS

    @pytest.mark.asyncio
    async def test_route_empty_message(self):
        """Test routing with no messages"""
        state = create_initial_chat_state(session_id="test-session")
        state["messages"] = []

        result = await self.router.route(state)

        assert result.confidence == 0.0
        assert result.module == ModuleType.ISDP  # Default

    @pytest.mark.asyncio
    async def test_route_high_risk(self):
        """Test routing high-risk operations"""
        state = create_initial_chat_state(session_id="test-session")
        state["messages"] = [
            MagicMock(type="human", content="紧急处理主变故障，需要断路器跳闸")
        ]

        result = await self.router.route(state)

        assert result.risk_level in [RiskLevel.HIGH, RiskLevel.CRITICAL]

    @pytest.mark.asyncio
    async def test_route_requires_planning(self):
        """Test that complex tasks require planning"""
        state = create_initial_chat_state(session_id="test-session")
        state["messages"] = [
            MagicMock(type="human", content="请生成完整的故障处置方案并执行")
        ]

        result = await self.router.route(state)

        assert result.requires_planning is True

    @pytest.mark.asyncio
    async def test_route_simple_query_no_planning(self):
        """Test that simple queries don't require planning"""
        state = create_initial_chat_state(session_id="test-session")
        state["messages"] = [
            MagicMock(type="human", content="查看当前告警")
        ]

        result = await self.router.route(state)

        assert result.task_type == TaskType.QUERY
        assert result.requires_planning is False

    def test_detect_module_gmcp(self):
        """Test module detection for GMCP keywords"""
        messages = [
            "查询实时数据",
            "检测设备图像缺陷",
            "分析时序趋势",
            "查看电网拓扑",
        ]

        for msg in messages:
            module = self.router._detect_module(msg)
            assert module == ModuleType.GMCP, f"Failed for: {msg}"

    def test_detect_module_isdp(self):
        """Test module detection for ISDP keywords"""
        messages = [
            "生成检修计划",
            "进行风险校核",
            "生成操作票",
            "启动巡检任务",
        ]

        for msg in messages:
            module = self.router._detect_module(msg)
            assert module == ModuleType.ISDP, f"Failed for: {msg}"

    def test_detect_module_fcds(self):
        """Test module detection for FCDS keywords"""
        messages = [
            "处理告警",
            "诊断故障",
            "生成处置方案",
            "评估态势",
        ]

        for msg in messages:
            module = self.router._detect_module(msg)
            assert module == ModuleType.FCDS, f"Failed for: {msg}"

    def test_detect_task_type(self):
        """Test task type detection"""
        test_cases = [
            ("查询设备状态", TaskType.QUERY),
            ("诊断故障原因", TaskType.DIAGNOSIS),
            ("执行操作", TaskType.ACTION),
            ("生成巡检报告", TaskType.REPORT),
            ("生成操作票", TaskType.TICKET),
        ]

        for msg, expected_type in test_cases:
            detected = self.router._detect_task_type(msg)
            assert detected == expected_type, f"Failed for: {msg}"

    def test_detect_risk_level(self):
        """Test risk level detection"""
        test_cases = [
            ("紧急处理断路器故障", RiskLevel.CRITICAL),
            ("高风险停电操作", RiskLevel.HIGH),
            ("常规检修任务", RiskLevel.MEDIUM),
            ("查看数据", RiskLevel.LOW),
        ]

        for msg, expected_risk in test_cases:
            detected = self.router._detect_risk_level(msg)
            assert detected == expected_risk, f"Failed for: {msg}"

    def test_extract_entities(self):
        """Test entity extraction"""
        message = '请查询"主变T1"的实时数据，设备ID是XF001'
        entities = self.router._extract_entities(message)

        assert "主变T1" in entities
        assert "XF001" in entities or any("XF001" in e for e in entities)

    def test_suggest_tools(self):
        """Test tool suggestions"""
        tools = self.router._suggest_tools(
            ModuleType.GMCP,
            "data-ingestion",
            TaskType.QUERY,
        )

        assert len(tools) > 0
        assert any("data" in t.lower() or "fetch" in t.lower() for t in tools)


class TestRouteNode:
    """Tests for the LangGraph route_node function"""

    @pytest.mark.asyncio
    async def test_route_node_returns_task(self):
        """Test that route_node returns a TaskDefinition"""
        state = create_initial_chat_state(session_id="test-session")
        state["messages"] = [
            MagicMock(type="human", content="查询实时数据")
        ]

        result = await route_node(state)

        assert "task" in result
        assert result["task"].module == ModuleType.GMCP
        assert result["status"].value == "routing"

    @pytest.mark.asyncio
    async def test_route_node_determines_next_action(self):
        """Test that route_node determines the correct next action"""
        # Test planning required
        state = create_initial_chat_state(session_id="test-session")
        state["messages"] = [
            MagicMock(type="human", content="生成完整的检修计划")
        ]

        result = await route_node(state)
        assert result["next_action"] == "plan"

        # Test no planning for simple query
        state["messages"] = [
            MagicMock(type="human", content="查看当前告警")
        ]

        result = await route_node(state)
        assert result["next_action"] == "execute"


class TestRoutingRules:
    """Tests for routing rules configuration"""

    def test_routing_rules_have_all_modules(self):
        """Test that routing rules cover all modules"""
        assert ModuleType.GMCP in ROUTING_RULES
        assert ModuleType.ISDP in ROUTING_RULES
        assert ModuleType.FCDS in ROUTING_RULES

    def test_each_module_has_keywords(self):
        """Test that each module has keywords defined"""
        for module, config in ROUTING_RULES.items():
            assert "keywords" in config
            assert len(config["keywords"]) > 0

    def test_each_module_has_sub_modules(self):
        """Test that each module has sub-modules defined"""
        for module, config in ROUTING_RULES.items():
            assert "sub_modules" in config
            assert len(config["sub_modules"]) > 0

    def test_task_type_rules_complete(self):
        """Test that all task types have rules"""
        for task_type in TaskType:
            assert task_type in TASK_TYPE_RULES

    def test_risk_indicators_complete(self):
        """Test that all risk levels have indicators"""
        for risk_level in RiskLevel:
            assert risk_level in RISK_INDICATORS
