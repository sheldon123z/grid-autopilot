"""
RouterAgent Extended Tests

Tests cover:
- LLM routing mock: successful/failed LLM calls, fallback behavior
- Multimodal message extraction: text-only, image+text, empty content parts
- Confidence threshold: LLM high/low confidence, threshold boundary
- Edge cases: unicode, very long messages, conflicting keywords
- Singleton pattern: configure/get_instance lifecycle
- route_node: LangGraph integration, quick actions, planning decisions
- Entity extraction: quoted strings, equipment IDs, mixed patterns
- Context building: session, tool results, cards
"""

import json
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from chat.agent.router import (RISK_INDICATORS, ROUTING_RULES, TASK_TYPE_RULES,
                               RouterAgent, RoutingResult, route_node)
from chat.agent.state import (ExecutionStatus, ModuleType, RiskLevel, TaskType,
                              create_initial_chat_state)

# ============================================================================
# Helpers
# ============================================================================


def _make_state(content, session_id="test"):
    """Create a ChatAgentState with a human message."""
    state = create_initial_chat_state(session_id=session_id)
    state["messages"] = [MagicMock(type="human", content=content)]
    return state


def _make_dict_message(content):
    """Create a dict-based user message."""
    return {"role": "user", "content": content}


def _make_multimodal_message(text_parts, image_urls=None):
    """Create a multimodal dict message with text and image parts."""
    content = []
    for text in text_parts:
        content.append({"type": "text", "text": text})
    for url in image_urls or []:
        content.append({"type": "image_url", "image_url": {"url": url}})
    return {"role": "user", "content": content}


def _make_llm_response(
    module="gmcp",
    task_type="query",
    sub_module="data-ingestion",
    intent="test",
    risk_level="low",
    confidence=0.9,
):
    """Create a mock LLM response with JSON content."""
    data = {
        "module": module,
        "task_type": task_type,
        "sub_module": sub_module,
        "intent": intent,
        "entities": [],
        "requires_planning": True,
        "suggested_tools": [],
        "risk_level": risk_level,
    }
    return {"choices": [{"message": {"content": f"```json\n{json.dumps(data)}\n```"}}]}


# ============================================================================
# LLM Routing Mock Tests
# ============================================================================


class TestLLMRouting:
    """Tests for LLM-based routing behavior."""

    @pytest.mark.asyncio
    async def test_llm_route_success(self):
        """Successful LLM call returns high-confidence result."""
        llm_client = AsyncMock()
        llm_client.chat_completion = AsyncMock(
            return_value=_make_llm_response(
                module="fcds",
                task_type="diagnosis",
                sub_module="diagnosis",
                intent="故障诊断",
                risk_level="high",
            )
        )

        router = RouterAgent(llm_client=llm_client)
        state = _make_state("请诊断这个故障")

        result = await router.route(state)

        assert result.module == ModuleType.FCDS
        assert result.task_type == TaskType.DIAGNOSIS
        assert result.confidence == 0.9
        llm_client.chat_completion.assert_called_once()

    @pytest.mark.asyncio
    async def test_llm_route_fallback_on_exception(self):
        """LLM exception falls back to rule-based routing."""
        llm_client = AsyncMock()
        llm_client.chat_completion = AsyncMock(side_effect=ConnectionError("LLM unreachable"))

        router = RouterAgent(llm_client=llm_client)
        state = _make_state("查询实时数据")

        result = await router.route(state)

        # Rule-based should work
        assert result.module == ModuleType.GMCP
        assert result.confidence == 0.6  # Rule-based confidence

    @pytest.mark.asyncio
    async def test_llm_route_low_confidence_falls_back(self):
        """LLM result with confidence <= 0.7 triggers rule-based fallback."""
        # The LLM always returns 0.9 confidence in _parse_llm_response,
        # but if the LLM returns invalid JSON, _parse_llm_response falls back
        llm_client = AsyncMock()
        llm_client.chat_completion = AsyncMock(
            return_value={"choices": [{"message": {"content": "I'm not sure about the intent."}}]}
        )

        router = RouterAgent(llm_client=llm_client)
        state = _make_state("告警诊断")

        result = await router.route(state)

        # Should fall back to rule-based (no JSON in response)
        assert result.module == ModuleType.FCDS
        assert result.confidence == 0.6

    @pytest.mark.asyncio
    async def test_llm_route_invalid_json_response(self):
        """LLM returning non-JSON falls back to rule-based."""
        llm_client = AsyncMock()
        llm_client.chat_completion = AsyncMock(
            return_value={"choices": [{"message": {"content": "This is not JSON at all."}}]}
        )

        router = RouterAgent(llm_client=llm_client)
        state = _make_state("检修计划")

        result = await router.route(state)

        assert result.module == ModuleType.ISDP
        assert result.confidence == 0.6

    @pytest.mark.asyncio
    async def test_llm_route_partial_json(self):
        """LLM returning partial JSON uses what's available."""
        llm_client = AsyncMock()
        llm_client.chat_completion = AsyncMock(
            return_value={
                "choices": [{"message": {"content": '{"module": "gmcp", "task_type": "query"}'}}]
            }
        )

        router = RouterAgent(llm_client=llm_client)
        state = _make_state("查询数据")

        result = await router.route(state)

        # Should parse partial JSON successfully
        assert result.module == ModuleType.GMCP
        assert result.confidence == 0.9

    @pytest.mark.asyncio
    async def test_llm_route_invalid_module_value(self):
        """LLM returning invalid module value falls back to rule-based."""
        llm_client = AsyncMock()
        llm_client.chat_completion = AsyncMock(
            return_value={
                "choices": [
                    {"message": {"content": '{"module": "invalid_module", "task_type": "query"}'}}
                ]
            }
        )

        router = RouterAgent(llm_client=llm_client)
        state = _make_state("告警处理")

        result = await router.route(state)

        # ValueError on ModuleType("invalid_module") → falls back to rule-based
        assert result.module == ModuleType.FCDS
        assert result.confidence == 0.6

    @pytest.mark.asyncio
    async def test_no_llm_client_uses_rules(self):
        """Router without LLM client uses rule-based routing only."""
        router = RouterAgent(llm_client=None)
        state = _make_state("分析故障原因")

        result = await router.route(state)

        assert result.module == ModuleType.FCDS
        assert result.confidence == 0.6

    @pytest.mark.asyncio
    async def test_llm_empty_choices(self):
        """LLM returning empty choices falls back to rule-based."""
        llm_client = AsyncMock()
        llm_client.chat_completion = AsyncMock(return_value={"choices": []})

        router = RouterAgent(llm_client=llm_client)
        state = _make_state("数据趋势分析")

        result = await router.route(state)

        assert result.module == ModuleType.GMCP
        assert result.confidence == 0.6


# ============================================================================
# Multimodal Message Extraction Tests
# ============================================================================


class TestMultimodalMessageExtraction:
    """Tests for extracting text from multimodal messages."""

    def setup_method(self):
        self.router = RouterAgent()

    def test_extract_simple_text_message(self):
        """Extract text from simple HumanMessage."""
        messages = [MagicMock(type="human", content="查询数据")]
        result = self.router._extract_last_user_message(messages)
        assert result == "查询数据"

    def test_extract_dict_message(self):
        """Extract text from dict-format user message."""
        messages = [_make_dict_message("诊断故障")]
        result = self.router._extract_last_user_message(messages)
        assert result == "诊断故障"

    def test_extract_multimodal_text_only(self):
        """Extract text from multimodal message with text parts only."""
        messages = [_make_multimodal_message(["请识别这个设备", "并分析缺陷"])]
        result = self.router._extract_last_user_message(messages)
        assert "请识别这个设备" in result
        assert "并分析缺陷" in result

    def test_extract_multimodal_with_image(self):
        """Extract text from multimodal message with image."""
        messages = [
            _make_multimodal_message(
                text_parts=["识别图中的设备"],
                image_urls=["data:image/png;base64,abc123"],
            )
        ]
        result = self.router._extract_last_user_message(messages)
        assert result == "识别图中的设备"

    def test_extract_multimodal_no_text(self):
        """Multimodal message with only images returns empty string."""
        messages = [
            _make_multimodal_message(
                text_parts=[],
                image_urls=["data:image/png;base64,abc123"],
            )
        ]
        result = self.router._extract_last_user_message(messages)
        assert result == ""

    def test_extract_last_message_from_multiple(self):
        """Extracts the last user message from a sequence."""
        messages = [
            MagicMock(type="human", content="第一条消息"),
            MagicMock(type="ai", content="AI 回复"),
            MagicMock(type="human", content="最后一条消息"),
        ]
        result = self.router._extract_last_user_message(messages)
        assert result == "最后一条消息"

    def test_extract_ignores_non_user_messages(self):
        """Only human/user messages are extracted."""
        messages = [
            MagicMock(type="ai", content="这是 AI 消息"),
            MagicMock(type="system", content="系统消息"),
        ]
        result = self.router._extract_last_user_message(messages)
        assert result is None

    def test_extract_empty_messages_list(self):
        """Empty messages list returns None."""
        result = self.router._extract_last_user_message([])
        assert result is None

    @pytest.mark.asyncio
    async def test_route_multimodal_message_end_to_end(self):
        """Full routing with multimodal message extracts text for classification."""
        state = create_initial_chat_state(session_id="test")
        state["messages"] = [
            _make_multimodal_message(
                text_parts=["请识别这张图片中的设备缺陷"],
                image_urls=["data:image/png;base64,xyz"],
            )
        ]

        result = await self.router.route(state)

        assert result.module == ModuleType.GMCP
        assert result.sub_module == "vision"


# ============================================================================
# Confidence Threshold Tests
# ============================================================================


class TestConfidenceThreshold:
    """Tests for confidence scoring and threshold behavior."""

    @pytest.mark.asyncio
    async def test_rule_based_confidence_is_0_6(self):
        """Rule-based routing always has 0.6 confidence."""
        router = RouterAgent()
        state = _make_state("查询数据")

        result = await router.route(state)
        assert result.confidence == 0.6

    @pytest.mark.asyncio
    async def test_default_result_confidence_is_0(self):
        """Default result (no message) has 0.0 confidence."""
        router = RouterAgent()
        state = create_initial_chat_state(session_id="test")
        state["messages"] = []

        result = await router.route(state)
        assert result.confidence == 0.0

    @pytest.mark.asyncio
    async def test_llm_parsed_confidence_is_0_9(self):
        """Successfully parsed LLM response has 0.9 confidence."""
        llm_client = AsyncMock()
        llm_client.chat_completion = AsyncMock(return_value=_make_llm_response())

        router = RouterAgent(llm_client=llm_client)
        state = _make_state("查询数据")

        result = await router.route(state)
        assert result.confidence == 0.9

    @pytest.mark.asyncio
    async def test_confidence_threshold_boundary(self):
        """LLM routing is only used when confidence > 0.7.

        Since _parse_llm_response always returns 0.9 for valid JSON,
        we test that invalid JSON falls back (confidence 0.6, below threshold).
        """
        llm_client = AsyncMock()
        # This returns a non-JSON response, so _parse_llm_response falls back
        llm_client.chat_completion = AsyncMock(
            return_value={"choices": [{"message": {"content": "no json here"}}]}
        )

        router = RouterAgent(llm_client=llm_client)
        state = _make_state("查询告警数据")

        result = await router.route(state)
        # Falls back to rule-based (0.6 confidence)
        assert result.confidence == 0.6


# ============================================================================
# Edge Cases
# ============================================================================


class TestEdgeCases:
    """Tests for edge cases and unusual inputs."""

    def setup_method(self):
        self.router = RouterAgent()

    @pytest.mark.asyncio
    async def test_route_only_whitespace(self):
        """Message with only whitespace returns default."""
        state = _make_state("   \n\t  ")
        result = await self.router.route(state)

        # No keywords match, defaults to ISDP
        assert result.module == ModuleType.ISDP
        assert result.confidence == 0.6

    @pytest.mark.asyncio
    async def test_route_very_long_message(self):
        """Very long message is handled without error."""
        long_msg = "数据查询" + "的详细信息" * 500
        state = _make_state(long_msg)

        result = await self.router.route(state)
        assert result.module == ModuleType.GMCP

    @pytest.mark.asyncio
    async def test_route_english_keywords(self):
        """English keywords are also recognized."""
        state = _make_state("please check the alarm status")
        result = await self.router.route(state)
        assert result.module == ModuleType.FCDS

    @pytest.mark.asyncio
    async def test_route_mixed_language(self):
        """Mixed Chinese/English message works."""
        state = _make_state("请 schedule 一个检修 plan")
        result = await self.router.route(state)
        assert result.module == ModuleType.ISDP

    @pytest.mark.asyncio
    async def test_conflicting_keywords_highest_score_wins(self):
        """When keywords from multiple modules appear, highest score wins."""
        # "数据" → GMCP, "告警" + "故障" + "诊断" → FCDS (more hits)
        state = _make_state("查看数据中的告警，诊断这个故障的原因")
        result = await self.router.route(state)
        assert result.module == ModuleType.FCDS

    @pytest.mark.asyncio
    async def test_no_keyword_match_defaults_to_isdp(self):
        """Message with no matching keywords defaults to ISDP."""
        state = _make_state("你好，请帮我做一件事")
        result = await self.router.route(state)
        assert result.module == ModuleType.ISDP

    @pytest.mark.asyncio
    async def test_multi_agent_keyword_adds_tool(self):
        """Multi-agent keywords add multi_agent_orchestrate to suggested_tools."""
        state = _make_state("使用多智能体协同完成故障诊断")
        result = await self.router.route(state)
        assert "multi_agent_orchestrate" in result.suggested_tools
        assert result.requires_planning is True

    @pytest.mark.asyncio
    async def test_special_characters_in_message(self):
        """Messages with special characters don't crash."""
        state = _make_state("查询<设备>的&数据，状态='正常'")
        result = await self.router.route(state)
        assert result.module == ModuleType.GMCP

    @pytest.mark.asyncio
    async def test_route_no_user_message_in_list(self):
        """Messages list with only AI messages returns default."""
        state = create_initial_chat_state(session_id="test")
        state["messages"] = [MagicMock(type="ai", content="你好")]

        result = await self.router.route(state)
        assert result.confidence == 0.0


# ============================================================================
# Singleton Pattern Tests
# ============================================================================


class TestSingletonPattern:
    """Tests for RouterAgent singleton lifecycle."""

    def teardown_method(self):
        """Reset singleton after each test."""
        import chat.agent.router as router_module

        router_module._router_instance = None

    def test_configure_creates_instance(self):
        """configure() creates and returns a singleton."""
        instance = RouterAgent.configure(llm_client=None)
        assert instance is not None
        assert RouterAgent.get_instance() is instance

    def test_configure_replaces_instance(self):
        """configure() with new args replaces the singleton."""
        inst1 = RouterAgent.configure(llm_client=None)
        mock_llm = AsyncMock()
        inst2 = RouterAgent.configure(llm_client=mock_llm)

        assert inst1 is not inst2
        assert RouterAgent.get_instance() is inst2

    def test_get_instance_without_configure(self):
        """get_instance() without prior configure() creates a bare instance."""
        import chat.agent.router as router_module

        router_module._router_instance = None

        instance = RouterAgent.get_instance()
        assert instance is not None
        assert instance._llm_client is None

    def test_get_instance_returns_same(self):
        """get_instance() returns the same object each time."""
        inst1 = RouterAgent.get_instance()
        inst2 = RouterAgent.get_instance()
        assert inst1 is inst2


# ============================================================================
# Entity Extraction Tests
# ============================================================================


class TestEntityExtraction:
    """Tests for entity extraction from messages."""

    def setup_method(self):
        self.router = RouterAgent()

    def test_extract_quoted_strings(self):
        """Extract entities from quoted strings."""
        entities = self.router._extract_entities('查看"主变T1"的状态')
        assert "主变T1" in entities

    def test_extract_single_quoted(self):
        """Extract entities from single-quoted strings."""
        entities = self.router._extract_entities("查看'断路器DL01'的状态")
        assert "断路器DL01" in entities

    def test_extract_equipment_ids(self):
        """Extract alphanumeric equipment IDs."""
        entities = self.router._extract_entities("设备 XF001 和 DL002 需要检修")
        assert "XF001" in entities
        assert "DL002" in entities

    def test_extract_no_entities(self):
        """Message without entities returns empty list."""
        entities = self.router._extract_entities("你好")
        assert entities == []

    def test_extract_deduplicates(self):
        """Duplicate entities are removed."""
        entities = self.router._extract_entities('"XF001" 和 XF001 重复')
        assert entities.count("XF001") == 1

    def test_extract_mixed_entities(self):
        """Mixed quoted strings and equipment IDs."""
        entities = self.router._extract_entities('请检查"主变"和设备ID: AB01')
        assert "主变" in entities
        assert "AB01" in entities


# ============================================================================
# Context Building Tests
# ============================================================================


class TestContextBuilding:
    """Tests for building context from state."""

    def setup_method(self):
        self.router = RouterAgent()

    def test_context_with_session(self):
        """Context includes session ID."""
        state = create_initial_chat_state(session_id="sess-123")
        context = self.router._build_context(state)
        assert "sess-123" in context

    def test_context_without_session(self):
        """Context without session doesn't crash."""
        state = create_initial_chat_state(session_id="")
        # Empty string session_id is falsy
        context = self.router._build_context(state)
        assert "Session" not in context

    def test_context_with_tool_results(self):
        """Context includes recent tool results."""
        state = create_initial_chat_state(session_id="test")
        mock_result = MagicMock()
        mock_result.tool = "fetch_data"
        state["tool_results"] = [mock_result]

        context = self.router._build_context(state)
        assert "fetch_data" in context

    def test_context_empty_state(self):
        """Empty state returns 'No prior context'."""
        state = create_initial_chat_state(session_id="")
        context = self.router._build_context(state)
        assert "No prior context" in context


# ============================================================================
# Sub-module Detection Tests
# ============================================================================


class TestSubModuleDetection:
    """Tests for sub-module detection."""

    def setup_method(self):
        self.router = RouterAgent()

    def test_gmcp_sub_modules(self):
        """Test various GMCP sub-module detections."""
        test_cases = [
            ("采集实时数据", "data-ingestion"),
            ("时序趋势分析", "time-series"),
            ("识别图片缺陷", "vision"),
            ("文本报告抽取", "nlp"),
            ("拓扑连接查询", "topology"),
            ("图实校验核对", "consistency"),
            ("规程知识查询", "knowledge"),
            ("孪生仿真模拟", "digital-twin"),
        ]
        for msg, expected in test_cases:
            result = self.router._detect_sub_module(ModuleType.GMCP, msg)
            assert result == expected, f"Failed for '{msg}': got {result}"

    def test_isdp_sub_modules(self):
        """Test various ISDP sub-module detections."""
        test_cases = [
            ("计划安排", "scheduling"),
            ("风险安全校核", "risk-check"),
            ("操作票生成", "ticket-gen"),
            ("检索文档", "retrieval"),
            ("巡检报告", "autopilot"),
            ("任务分解", "task-graph"),
        ]
        for msg, expected in test_cases:
            result = self.router._detect_sub_module(ModuleType.ISDP, msg)
            assert result == expected, f"Failed for '{msg}': got {result}"

    def test_fcds_sub_modules(self):
        """Test various FCDS sub-module detections."""
        test_cases = [
            ("告警聚类", "alarm-fusion"),
            ("态势预警", "situation"),
            ("根因分析", "diagnosis"),
            ("处置方案", "decision"),
            ("效果评估", "evaluation"),
            ("为什么解释", "explanation"),
            ("执行监控", "execution"),
        ]
        for msg, expected in test_cases:
            result = self.router._detect_sub_module(ModuleType.FCDS, msg)
            assert result == expected, f"Failed for '{msg}': got {result}"

    def test_default_sub_modules(self):
        """No keyword match returns default sub-module."""
        assert self.router._detect_sub_module(ModuleType.GMCP, "你好") == "data-ingestion"
        assert self.router._detect_sub_module(ModuleType.ISDP, "你好") == "scheduling"
        assert self.router._detect_sub_module(ModuleType.FCDS, "你好") == "diagnosis"


# ============================================================================
# Tool Suggestion Tests
# ============================================================================


class TestToolSuggestions:
    """Tests for tool suggestion based on routing."""

    def setup_method(self):
        self.router = RouterAgent()

    def test_gmcp_data_ingestion_tools(self):
        """GMCP data-ingestion suggests data tools."""
        tools = self.router._suggest_tools(ModuleType.GMCP, "data-ingestion", TaskType.QUERY)
        assert "fetch_realtime_data" in tools

    def test_gmcp_vision_tools(self):
        """GMCP vision suggests vision tools."""
        tools = self.router._suggest_tools(ModuleType.GMCP, "vision", TaskType.QUERY)
        assert "identify_equipment" in tools

    def test_isdp_scheduling_tools(self):
        """ISDP scheduling suggests planning tools."""
        tools = self.router._suggest_tools(ModuleType.ISDP, "scheduling", TaskType.ACTION)
        assert "generate_plan" in tools

    def test_fcds_diagnosis_tools(self):
        """FCDS diagnosis suggests diagnosis tools."""
        tools = self.router._suggest_tools(ModuleType.FCDS, "diagnosis", TaskType.DIAGNOSIS)
        assert "diagnose_fault" in tools

    def test_unknown_combination_returns_empty(self):
        """Unknown module/sub-module combination returns empty list."""
        tools = self.router._suggest_tools(ModuleType.GMCP, "nonexistent", TaskType.QUERY)
        assert tools == []


# ============================================================================
# Prompt Loading Tests
# ============================================================================


class TestPromptLoading:
    """Tests for prompt template loading."""

    def test_fallback_prompt_used_when_file_missing(self):
        """Prompt loads fallback when file doesn't exist."""
        router = RouterAgent(prompt_path="/nonexistent/path.md")
        prompt = router._load_prompt()

        assert "Intent Router" in prompt
        assert "{user_message}" in prompt

    def test_prompt_cached_after_load(self):
        """Prompt template is cached after first load."""
        router = RouterAgent(prompt_path="/nonexistent/path.md")
        prompt1 = router._load_prompt()
        prompt2 = router._load_prompt()

        assert prompt1 is prompt2  # Same object (cached)


# ============================================================================
# route_node Integration Tests
# ============================================================================


class TestRouteNodeIntegration:
    """Tests for the LangGraph route_node function."""

    def teardown_method(self):
        """Reset singleton."""
        import chat.agent.router as router_module

        router_module._router_instance = None

    @pytest.mark.asyncio
    async def test_route_node_returns_correct_shape(self):
        """route_node returns dict with task, status, next_action."""
        state = _make_state("查询实时数据")
        result = await route_node(state)

        assert "task" in result
        assert "status" in result
        assert "next_action" in result
        assert result["status"] == ExecutionStatus.ROUTING

    @pytest.mark.asyncio
    async def test_route_node_query_skips_planning(self):
        """Simple query goes to execute, not plan."""
        state = _make_state("查看当前告警列表")
        result = await route_node(state)

        assert result["task"].task_type == TaskType.QUERY
        assert result["next_action"] == "execute"

    @pytest.mark.asyncio
    async def test_route_node_action_requires_planning(self):
        """Action tasks require planning."""
        state = _make_state("执行一次完整检修操作")
        result = await route_node(state)

        assert result["task"].task_type == TaskType.ACTION
        assert result["next_action"] == "plan"

    @pytest.mark.asyncio
    async def test_route_node_task_has_correct_fields(self):
        """TaskDefinition from route_node has all expected fields."""
        state = _make_state("请查询主变的实时数据")
        result = await route_node(state)

        task = result["task"]
        assert task.module is not None
        assert task.task_type is not None
        assert task.sub_module is not None
        assert task.intent is not None
        assert isinstance(task.entities, list)
        assert isinstance(task.suggested_tools, list)

    @pytest.mark.asyncio
    async def test_route_node_uses_singleton(self):
        """route_node uses the module-level singleton."""
        # Configure with a custom LLM
        mock_llm = AsyncMock()
        mock_llm.chat_completion = AsyncMock(
            return_value=_make_llm_response(
                module="fcds",
                task_type="diagnosis",
            )
        )
        RouterAgent.configure(llm_client=mock_llm)

        state = _make_state("请诊断故障")
        result = await route_node(state)

        assert result["task"].module == ModuleType.FCDS
        mock_llm.chat_completion.assert_called_once()
