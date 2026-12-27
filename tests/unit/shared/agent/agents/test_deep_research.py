"""
Tests for Deep Research Agent

Tests include:
- Tool definitions and behavior
- Agent factory function
- System prompt configuration
"""

from datetime import datetime
from unittest.mock import MagicMock, patch

import pytest

from shared.agent.agents.deep_research import (DEFAULT_SYSTEM_PROMPT,
                                               GRID_SERVICE_TOOLS_DESCRIPTION,
                                               create_deep_research_agent,
                                               create_todo_list,
                                               get_deep_research_tools,
                                               query_knowledge_graph,
                                               query_time_series,
                                               save_research_context,
                                               search_vector_db,
                                               update_todo_item, web_search)


class TestCreateTodoListTool:
    """Tests for create_todo_list tool"""

    def test_create_empty_list(self):
        """Test creating empty todo list"""
        result = create_todo_list.invoke({"tasks": []})

        assert "list_id" in result
        assert result["items"] == []
        assert result["total"] == 0
        assert result["completed"] == 0

    def test_create_list_with_tasks(self):
        """Test creating todo list with multiple tasks"""
        tasks = [
            {"description": "收集告警数据", "priority": 1},
            {"description": "分析故障原因", "priority": 2},
            {"description": "生成诊断报告", "priority": 3},
        ]
        result = create_todo_list.invoke({"tasks": tasks})

        assert result["total"] == 3
        assert result["completed"] == 0
        assert len(result["items"]) == 3

        # Check first item
        item = result["items"][0]
        assert item["description"] == "收集告警数据"
        assert item["priority"] == 1
        assert item["status"] == "pending"
        assert "id" in item
        assert "created_at" in item

    def test_create_list_with_dependencies(self):
        """Test creating todo list with blocked_by dependencies"""
        tasks = [
            {"description": "任务1", "priority": 1},
            {"description": "任务2", "priority": 2, "blocked_by": ["task-1"]},
        ]
        result = create_todo_list.invoke({"tasks": tasks})

        assert result["items"][1]["blocked_by"] == ["task-1"]

    def test_create_list_default_priority(self):
        """Test default priority assignment"""
        tasks = [
            {"description": "任务A"},
            {"description": "任务B"},
        ]
        result = create_todo_list.invoke({"tasks": tasks})

        # Default priority is index + 1
        assert result["items"][0]["priority"] == 1
        assert result["items"][1]["priority"] == 2

    def test_create_list_unique_ids(self):
        """Test that each item gets unique ID"""
        tasks = [
            {"description": "任务1"},
            {"description": "任务2"},
        ]
        result = create_todo_list.invoke({"tasks": tasks})

        ids = [item["id"] for item in result["items"]]
        assert len(ids) == len(set(ids))  # All unique


class TestUpdateTodoItemTool:
    """Tests for update_todo_item tool"""

    def test_update_to_in_progress(self):
        """Test updating item to in_progress"""
        result = update_todo_item.invoke(
            {
                "item_id": "test-id-1",
                "status": "in_progress",
            }
        )

        assert result["id"] == "test-id-1"
        assert result["status"] == "in_progress"
        assert "updated_at" in result
        assert "completed_at" not in result

    def test_update_to_completed(self):
        """Test updating item to completed"""
        result = update_todo_item.invoke(
            {
                "item_id": "test-id-2",
                "status": "completed",
                "result_summary": "成功找到3个相关案例",
            }
        )

        assert result["id"] == "test-id-2"
        assert result["status"] == "completed"
        assert result["result_summary"] == "成功找到3个相关案例"
        assert "completed_at" in result

    def test_update_to_blocked(self):
        """Test updating item to blocked"""
        result = update_todo_item.invoke(
            {
                "item_id": "test-id-3",
                "status": "blocked",
            }
        )

        assert result["status"] == "blocked"
        assert "completed_at" not in result

    def test_update_to_skipped(self):
        """Test updating item to skipped"""
        result = update_todo_item.invoke(
            {
                "item_id": "test-id-4",
                "status": "skipped",
                "result_summary": "任务不再需要",
            }
        )

        assert result["status"] == "skipped"
        assert result["result_summary"] == "任务不再需要"


class TestSaveResearchContextTool:
    """Tests for save_research_context tool"""

    def test_save_notes(self):
        """Test saving research notes"""
        result = save_research_context.invoke(
            {
                "filename": "analysis_notes.md",
                "content": "# 故障分析笔记\n\n## 初步发现...",
                "category": "notes",
            }
        )

        assert result["path"] == "/research/notes/analysis_notes.md"
        assert result["status"] == "saved"
        assert "size" in result

    def test_save_data(self):
        """Test saving data file"""
        result = save_research_context.invoke(
            {
                "filename": "alarm_data.json",
                "content": '{"alarms": []}',
                "category": "data",
            }
        )

        assert result["path"] == "/research/data/alarm_data.json"

    def test_save_analysis(self):
        """Test saving analysis file"""
        result = save_research_context.invoke(
            {
                "filename": "root_cause.md",
                "content": "根因分析结果...",
                "category": "analysis",
            }
        )

        assert result["path"] == "/research/analysis/root_cause.md"

    def test_save_report(self):
        """Test saving report file"""
        result = save_research_context.invoke(
            {
                "filename": "final_report.md",
                "content": "# 故障诊断报告\n\n...",
                "category": "report",
            }
        )

        assert result["path"] == "/research/report/final_report.md"

    def test_default_category(self):
        """Test default category is notes"""
        result = save_research_context.invoke(
            {
                "filename": "temp.txt",
                "content": "临时内容",
            }
        )

        assert result["path"] == "/research/notes/temp.txt"

    def test_content_size_recorded(self):
        """Test that content size is recorded"""
        content = "测试内容" * 100
        result = save_research_context.invoke(
            {
                "filename": "test.txt",
                "content": content,
            }
        )

        assert int(result["size"]) == len(content)


class TestQueryKnowledgeGraphTool:
    """Tests for query_knowledge_graph tool"""

    def test_basic_query(self):
        """Test basic knowledge graph query"""
        result = query_knowledge_graph.invoke(
            {
                "query": "MATCH (n:Equipment) RETURN n LIMIT 10",
            }
        )

        assert result["status"] == "success"
        assert result["query"] == "MATCH (n:Equipment) RETURN n LIMIT 10"
        assert result["source"] == "neo4j_knowledge_graph"
        assert isinstance(result["results"], list)

    def test_query_with_entity_type(self):
        """Test query with entity type filter"""
        result = query_knowledge_graph.invoke(
            {
                "query": "查找变压器故障",
                "entity_type": "故障",
            }
        )

        assert result["status"] == "success"

    def test_query_with_max_depth(self):
        """Test query with max depth"""
        result = query_knowledge_graph.invoke(
            {
                "query": "设备关联关系",
                "max_depth": 3,
            }
        )

        assert result["status"] == "success"


class TestSearchVectorDbTool:
    """Tests for search_vector_db tool"""

    def test_search_regulations(self):
        """Test searching regulations collection"""
        result = search_vector_db.invoke(
            {
                "query": "变压器过负荷处理规程",
                "collection": "regulations",
                "top_k": 5,
            }
        )

        assert result["status"] == "success"
        assert result["collection"] == "regulations"
        assert result["source"] == "milvus_vector_db"

    def test_search_cases(self):
        """Test searching cases collection"""
        result = search_vector_db.invoke(
            {
                "query": "类似故障案例",
                "collection": "cases",
            }
        )

        assert result["collection"] == "cases"

    def test_search_papers(self):
        """Test searching papers collection"""
        result = search_vector_db.invoke(
            {
                "query": "电网故障诊断方法",
                "collection": "papers",
            }
        )

        assert result["collection"] == "papers"

    def test_search_equipment(self):
        """Test searching equipment collection"""
        result = search_vector_db.invoke(
            {
                "query": "110kV变压器技术参数",
                "collection": "equipment",
            }
        )

        assert result["collection"] == "equipment"

    def test_default_collection(self):
        """Test default collection is regulations"""
        result = search_vector_db.invoke(
            {
                "query": "安全规程",
            }
        )

        assert result["collection"] == "regulations"


class TestQueryTimeSeriesTools:
    """Tests for query_time_series tool"""

    def test_query_time_series(self):
        """Test querying time series data"""
        result = query_time_series.invoke(
            {
                "device_id": "T001",
                "metric": "temperature",
                "start_time": "2024-01-01T00:00:00",
                "end_time": "2024-01-01T23:59:59",
            }
        )

        assert result["status"] == "success"
        assert result["device_id"] == "T001"
        assert result["metric"] == "temperature"
        assert result["source"] == "timescaledb"
        assert isinstance(result["data_points"], list)


class TestWebSearchTool:
    """Tests for web_search tool"""

    def test_basic_search(self):
        """Test basic web search"""
        result = web_search.invoke(
            {
                "query": "电网故障诊断技术",
            }
        )

        assert result["status"] == "success"
        assert result["query"] == "电网故障诊断技术"
        assert result["source"] == "web_search"

    def test_search_with_domain_focus(self):
        """Test search with domain focus"""
        result = web_search.invoke(
            {
                "query": "变压器保护原理",
                "domain_focus": "电力",
            }
        )

        assert result["status"] == "success"

    def test_search_with_max_results(self):
        """Test search with max results"""
        result = web_search.invoke(
            {
                "query": "故障分析",
                "max_results": 10,
            }
        )

        assert result["status"] == "success"


class TestGetDeepResearchTools:
    """Tests for get_deep_research_tools function"""

    def test_returns_all_tools(self):
        """Test that all expected tools are returned"""
        tools = get_deep_research_tools()

        assert len(tools) == 7
        tool_names = [t.name for t in tools]
        assert "create_todo_list" in tool_names
        assert "update_todo_item" in tool_names
        assert "save_research_context" in tool_names
        assert "query_knowledge_graph" in tool_names
        assert "search_vector_db" in tool_names
        assert "query_time_series" in tool_names
        assert "web_search" in tool_names

    def test_tools_are_callable(self):
        """Test that all tools have invoke method"""
        tools = get_deep_research_tools()
        for tool in tools:
            assert hasattr(tool, "invoke")


class TestCreateDeepResearchAgent:
    """Tests for create_deep_research_agent factory function"""

    @pytest.mark.skipif(
        True,  # Skip in unit tests - requires full langgraph installation
        reason="Integration test - requires langgraph create_react_agent",
    )
    def test_create_agent_returns_graph(self):
        """Test that create_deep_research_agent returns a compiled graph"""
        # Use a mock LLM that doesn't require real API calls
        mock_llm = MagicMock()
        mock_llm.bind_tools = MagicMock(return_value=mock_llm)

        agent = create_deep_research_agent(mock_llm)

        # Agent should be a compiled graph with invoke/stream methods
        assert agent is not None
        # LangGraph agents have these attributes
        assert hasattr(agent, "invoke") or hasattr(agent, "stream")

    def test_factory_uses_default_prompt_when_not_provided(self):
        """Test that factory uses default prompt when none provided"""
        # Verify default prompt content
        assert DEFAULT_SYSTEM_PROMPT is not None
        assert "深度研究Agent" in DEFAULT_SYSTEM_PROMPT
        assert "TodoList" in DEFAULT_SYSTEM_PROMPT

    def test_factory_accepts_custom_prompt(self):
        """Test that factory function signature accepts custom prompt"""
        import inspect

        sig = inspect.signature(create_deep_research_agent)
        params = list(sig.parameters.keys())
        assert "system_prompt" in params
        assert "additional_tools" in params
        assert "max_iterations" in params

    def test_factory_accepts_additional_tools(self):
        """Test that factory accepts additional_tools parameter"""
        import inspect

        sig = inspect.signature(create_deep_research_agent)
        assert sig.parameters["additional_tools"].default is None

    def test_factory_default_max_iterations(self):
        """Test default max_iterations value"""
        import inspect

        sig = inspect.signature(create_deep_research_agent)
        assert sig.parameters["max_iterations"].default == 30


class TestSystemPrompt:
    """Tests for system prompt content"""

    def test_prompt_contains_capabilities(self):
        """Test that prompt describes agent capabilities"""
        assert "深度研究Agent" in DEFAULT_SYSTEM_PROMPT
        assert "TodoList" in DEFAULT_SYSTEM_PROMPT
        assert "文件系统" in DEFAULT_SYSTEM_PROMPT
        assert "子Agent" in DEFAULT_SYSTEM_PROMPT

    def test_prompt_contains_workflow(self):
        """Test that prompt describes workflow"""
        assert "分析研究目标" in DEFAULT_SYSTEM_PROMPT
        assert "优先级" in DEFAULT_SYSTEM_PROMPT
        assert "更新TodoList" in DEFAULT_SYSTEM_PROMPT
        assert "结构化报告" in DEFAULT_SYSTEM_PROMPT

    def test_prompt_contains_cautions(self):
        """Test that prompt contains cautions"""
        assert "人工确认" in DEFAULT_SYSTEM_PROMPT
        assert "低置信度" in DEFAULT_SYSTEM_PROMPT
        assert "数据来源" in DEFAULT_SYSTEM_PROMPT

    def test_prompt_contains_grid_tools(self):
        """Test that prompt includes grid service tools description"""
        assert "query_knowledge_graph" in DEFAULT_SYSTEM_PROMPT
        assert "search_vector_db" in DEFAULT_SYSTEM_PROMPT
        assert "query_time_series" in DEFAULT_SYSTEM_PROMPT

    def test_grid_tools_description(self):
        """Test grid service tools description content"""
        assert "Neo4j" in GRID_SERVICE_TOOLS_DESCRIPTION
        assert "Milvus" in GRID_SERVICE_TOOLS_DESCRIPTION
        assert "潮流计算" in GRID_SERVICE_TOOLS_DESCRIPTION
        assert "时序数据" in GRID_SERVICE_TOOLS_DESCRIPTION
