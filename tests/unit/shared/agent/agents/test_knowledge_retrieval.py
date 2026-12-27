"""
Tests for Knowledge Retrieval Agent

Tests include:
- Knowledge Graph tools (topology, fault patterns, hierarchy)
- Vector search tools (regulations, cases, papers, equipment docs)
- Hybrid search tool
- Agent factory function
- System prompt configuration
"""

import inspect
from unittest.mock import MagicMock

import pytest

from shared.agent.agents.knowledge_retrieval import (
    DEFAULT_SYSTEM_PROMPT,
    create_knowledge_retrieval_agent,
    get_knowledge_retrieval_tools,
    hybrid_search,
    kg_hierarchical_query,
    kg_query_fault_patterns,
    kg_query_topology,
    vector_search_cases,
    vector_search_equipment_docs,
    vector_search_papers,
    vector_search_regulations,
)


class TestKgQueryTopology:
    """Tests for kg_query_topology tool"""

    def test_basic_query(self):
        """Test basic topology query"""
        result = kg_query_topology.invoke(
            {
                "equipment_id": "T001",
            }
        )

        assert result["status"] == "success"
        assert result["equipment_id"] == "T001"
        assert result["source"] == "neo4j_topology"
        assert isinstance(result["paths"], list)
        assert isinstance(result["connected_equipment"], list)

    def test_query_with_direction_upstream(self):
        """Test query with upstream direction"""
        result = kg_query_topology.invoke(
            {
                "equipment_id": "CB001",
                "direction": "upstream",
            }
        )

        assert result["status"] == "success"

    def test_query_with_direction_downstream(self):
        """Test query with downstream direction"""
        result = kg_query_topology.invoke(
            {
                "equipment_id": "CB001",
                "direction": "downstream",
            }
        )

        assert result["status"] == "success"

    def test_query_with_max_hops(self):
        """Test query with custom max hops"""
        result = kg_query_topology.invoke(
            {
                "equipment_id": "T001",
                "max_hops": 5,
            }
        )

        assert result["status"] == "success"


class TestKgQueryFaultPatterns:
    """Tests for kg_query_fault_patterns tool"""

    def test_basic_query(self):
        """Test basic fault patterns query"""
        result = kg_query_fault_patterns.invoke(
            {
                "equipment_type": "变压器",
            }
        )

        assert result["status"] == "success"
        assert result["equipment_type"] == "变压器"
        assert result["source"] == "neo4j_fault_graph"
        assert isinstance(result["fault_patterns"], list)
        assert isinstance(result["historical_faults"], list)

    def test_query_with_fault_type_filter(self):
        """Test query with fault type filter"""
        result = kg_query_fault_patterns.invoke(
            {
                "equipment_type": "断路器",
                "fault_type": "拒动",
            }
        )

        assert result["status"] == "success"
        assert result["equipment_type"] == "断路器"

    def test_query_with_limit(self):
        """Test query with custom limit"""
        result = kg_query_fault_patterns.invoke(
            {
                "equipment_type": "母线",
                "limit": 20,
            }
        )

        assert result["status"] == "success"


class TestKgHierarchicalQuery:
    """Tests for kg_hierarchical_query tool"""

    def test_organizational_hierarchy(self):
        """Test organizational hierarchy query"""
        result = kg_hierarchical_query.invoke(
            {
                "entity_name": "华东分公司",
                "hierarchy_type": "organizational",
            }
        )

        assert result["status"] == "success"
        assert result["entity"] == "华东分公司"
        assert result["source"] == "neo4j_hierarchy"
        assert isinstance(result["hierarchy"], list)

    def test_voltage_level_hierarchy(self):
        """Test voltage level hierarchy query"""
        result = kg_hierarchical_query.invoke(
            {
                "entity_name": "220kV母线",
                "hierarchy_type": "voltage_level",
            }
        )

        assert result["status"] == "success"

    def test_geographic_hierarchy(self):
        """Test geographic hierarchy query"""
        result = kg_hierarchical_query.invoke(
            {
                "entity_name": "上海变电站",
                "hierarchy_type": "geographic",
            }
        )

        assert result["status"] == "success"

    def test_default_hierarchy_type(self):
        """Test default hierarchy type is organizational"""
        result = kg_hierarchical_query.invoke(
            {
                "entity_name": "某实体",
            }
        )

        assert result["status"] == "success"


class TestVectorSearchRegulations:
    """Tests for vector_search_regulations tool"""

    def test_basic_search(self):
        """Test basic regulations search"""
        result = vector_search_regulations.invoke(
            {
                "query": "变压器过负荷保护",
            }
        )

        assert result["status"] == "success"
        assert result["query"] == "变压器过负荷保护"
        assert result["source"] == "milvus_regulations"
        assert isinstance(result["results"], list)

    def test_search_with_type_filter(self):
        """Test search with regulation type filter"""
        result = vector_search_regulations.invoke(
            {
                "query": "安全规程",
                "regulation_type": "国标",
            }
        )

        assert result["status"] == "success"

    def test_search_with_top_k(self):
        """Test search with custom top_k"""
        result = vector_search_regulations.invoke(
            {
                "query": "继电保护",
                "top_k": 10,
            }
        )

        assert result["status"] == "success"


class TestVectorSearchCases:
    """Tests for vector_search_cases tool"""

    def test_basic_search(self):
        """Test basic cases search"""
        result = vector_search_cases.invoke(
            {
                "query": "变压器故障案例",
            }
        )

        assert result["status"] == "success"
        assert result["source"] == "milvus_cases"

    def test_search_with_time_range(self):
        """Test search with time range filter"""
        result = vector_search_cases.invoke(
            {
                "query": "雷击故障",
                "time_range": "last_year",
            }
        )

        assert result["status"] == "success"

    def test_search_with_region(self):
        """Test search with region filter"""
        result = vector_search_cases.invoke(
            {
                "query": "台风灾害",
                "region": "华东",
            }
        )

        assert result["status"] == "success"

    def test_search_with_all_filters(self):
        """Test search with all filters"""
        result = vector_search_cases.invoke(
            {
                "query": "设备故障",
                "time_range": "last_3years",
                "region": "华南",
                "top_k": 15,
            }
        )

        assert result["status"] == "success"


class TestVectorSearchPapers:
    """Tests for vector_search_papers tool"""

    def test_basic_search(self):
        """Test basic papers search"""
        result = vector_search_papers.invoke(
            {
                "query": "故障诊断算法",
            }
        )

        assert result["status"] == "success"
        assert result["source"] == "milvus_papers"

    def test_search_journal(self):
        """Test search for journal papers"""
        result = vector_search_papers.invoke(
            {
                "query": "深度学习",
                "paper_type": "journal",
            }
        )

        assert result["status"] == "success"

    def test_search_conference(self):
        """Test search for conference papers"""
        result = vector_search_papers.invoke(
            {
                "query": "电力系统",
                "paper_type": "conference",
            }
        )

        assert result["status"] == "success"

    def test_search_report(self):
        """Test search for technical reports"""
        result = vector_search_papers.invoke(
            {
                "query": "运行分析",
                "paper_type": "report",
            }
        )

        assert result["status"] == "success"


class TestVectorSearchEquipmentDocs:
    """Tests for vector_search_equipment_docs tool"""

    def test_basic_search(self):
        """Test basic equipment docs search"""
        result = vector_search_equipment_docs.invoke(
            {
                "query": "变压器技术参数",
            }
        )

        assert result["status"] == "success"
        assert result["source"] == "milvus_equipment_docs"

    def test_search_with_manufacturer(self):
        """Test search with manufacturer filter"""
        result = vector_search_equipment_docs.invoke(
            {
                "query": "断路器操作手册",
                "manufacturer": "ABB",
            }
        )

        assert result["status"] == "success"

    def test_search_with_top_k(self):
        """Test search with custom top_k"""
        result = vector_search_equipment_docs.invoke(
            {
                "query": "保护装置",
                "top_k": 20,
            }
        )

        assert result["status"] == "success"


class TestHybridSearch:
    """Tests for hybrid_search tool"""

    def test_basic_search(self):
        """Test basic hybrid search"""
        result = hybrid_search.invoke(
            {
                "query": "变压器故障处理",
            }
        )

        assert result["status"] == "success"
        assert result["query"] == "变压器故障处理"
        assert result["fusion_method"] == "reciprocal_rank_fusion"
        assert isinstance(result["sources_used"], list)

    def test_search_with_specific_sources(self):
        """Test search with specific sources"""
        result = hybrid_search.invoke(
            {
                "query": "保护定值",
                "sources": ["regulations", "equipment"],
            }
        )

        assert result["status"] == "success"
        assert result["sources_used"] == ["regulations", "equipment"]

    def test_search_with_top_k(self):
        """Test search with custom top_k"""
        result = hybrid_search.invoke(
            {
                "query": "故障分析",
                "top_k": 20,
            }
        )

        assert result["status"] == "success"

    def test_default_sources(self):
        """Test default sources are used when not specified"""
        result = hybrid_search.invoke(
            {
                "query": "测试查询",
            }
        )

        expected_sources = ["regulations", "cases", "knowledge_graph"]
        assert result["sources_used"] == expected_sources


class TestGetKnowledgeRetrievalTools:
    """Tests for get_knowledge_retrieval_tools function"""

    def test_returns_all_tools(self):
        """Test that all expected tools are returned"""
        tools = get_knowledge_retrieval_tools()

        assert len(tools) == 8
        tool_names = [t.name for t in tools]
        assert "kg_query_topology" in tool_names
        assert "kg_query_fault_patterns" in tool_names
        assert "kg_hierarchical_query" in tool_names
        assert "vector_search_regulations" in tool_names
        assert "vector_search_cases" in tool_names
        assert "vector_search_papers" in tool_names
        assert "vector_search_equipment_docs" in tool_names
        assert "hybrid_search" in tool_names

    def test_tools_are_callable(self):
        """Test that all tools have invoke method"""
        tools = get_knowledge_retrieval_tools()
        for tool in tools:
            assert hasattr(tool, "invoke")

    def test_tool_count_matches_expected(self):
        """Test tool count matches spec (8 tools)"""
        tools = get_knowledge_retrieval_tools()
        assert len(tools) == 8


class TestCreateKnowledgeRetrievalAgent:
    """Tests for create_knowledge_retrieval_agent factory function"""

    def test_factory_signature(self):
        """Test factory function signature"""
        sig = inspect.signature(create_knowledge_retrieval_agent)
        params = list(sig.parameters.keys())

        assert "llm" in params
        assert "system_prompt" in params
        assert "additional_tools" in params

    def test_factory_default_values(self):
        """Test factory function default values"""
        sig = inspect.signature(create_knowledge_retrieval_agent)

        assert sig.parameters["system_prompt"].default is None
        assert sig.parameters["additional_tools"].default is None

    def test_default_prompt_is_defined(self):
        """Test that default system prompt is defined"""
        assert DEFAULT_SYSTEM_PROMPT is not None
        assert len(DEFAULT_SYSTEM_PROMPT) > 100

    @pytest.mark.skipif(
        True,  # Skip in unit tests - requires full langgraph installation
        reason="Integration test - requires langgraph create_react_agent",
    )
    def test_create_agent_returns_graph(self):
        """Test that create_knowledge_retrieval_agent returns a compiled graph"""
        mock_llm = MagicMock()
        mock_llm.bind_tools = MagicMock(return_value=mock_llm)

        agent = create_knowledge_retrieval_agent(mock_llm)

        assert agent is not None
        assert hasattr(agent, "invoke") or hasattr(agent, "stream")


class TestSystemPrompt:
    """Tests for system prompt content"""

    def test_prompt_contains_capabilities(self):
        """Test that prompt describes agent capabilities"""
        assert "知识检索Agent" in DEFAULT_SYSTEM_PROMPT
        assert "Neo4j" in DEFAULT_SYSTEM_PROMPT
        assert "Milvus" in DEFAULT_SYSTEM_PROMPT

    def test_prompt_contains_knowledge_graph(self):
        """Test that prompt mentions knowledge graph capabilities"""
        assert "知识图谱" in DEFAULT_SYSTEM_PROMPT
        assert "设备关系" in DEFAULT_SYSTEM_PROMPT
        assert "电网拓扑" in DEFAULT_SYSTEM_PROMPT
        assert "故障模式" in DEFAULT_SYSTEM_PROMPT

    def test_prompt_contains_vector_search(self):
        """Test that prompt mentions vector search capabilities"""
        assert "向量检索" in DEFAULT_SYSTEM_PROMPT
        assert "规程规范" in DEFAULT_SYSTEM_PROMPT
        assert "历史案例" in DEFAULT_SYSTEM_PROMPT
        assert "学术论文" in DEFAULT_SYSTEM_PROMPT

    def test_prompt_contains_work_principles(self):
        """Test that prompt contains work principles"""
        assert "内部知识库" in DEFAULT_SYSTEM_PROMPT
        assert "数据来源" in DEFAULT_SYSTEM_PROMPT
        assert "可信度" in DEFAULT_SYSTEM_PROMPT

    def test_prompt_contains_output_format(self):
        """Test that prompt describes output format"""
        assert "结构化" in DEFAULT_SYSTEM_PROMPT
        assert "内容摘要" in DEFAULT_SYSTEM_PROMPT
        assert "来源" in DEFAULT_SYSTEM_PROMPT
        assert "相关度" in DEFAULT_SYSTEM_PROMPT


class TestToolDescriptions:
    """Tests for tool descriptions (ensures API clarity)"""

    def test_kg_tools_have_descriptions(self):
        """Test knowledge graph tools have proper descriptions"""
        # LangChain tools use .description attribute for the docstring content
        assert kg_query_topology.description is not None
        assert "equipment_id" in kg_query_topology.description
        assert "拓扑" in kg_query_topology.description

        assert kg_query_fault_patterns.description is not None
        assert "故障" in kg_query_fault_patterns.description

        assert kg_hierarchical_query.description is not None
        assert "层级" in kg_hierarchical_query.description

    def test_vector_tools_have_descriptions(self):
        """Test vector search tools have proper descriptions"""
        assert vector_search_regulations.description is not None
        assert "法规" in vector_search_regulations.description

        assert vector_search_cases.description is not None
        assert "案例" in vector_search_cases.description

        assert vector_search_papers.description is not None
        assert "论文" in vector_search_papers.description

        assert vector_search_equipment_docs.description is not None
        assert "设备" in vector_search_equipment_docs.description

    def test_hybrid_search_has_description(self):
        """Test hybrid search tool has proper description"""
        assert hybrid_search.description is not None
        assert "混合检索" in hybrid_search.description
        assert "融合排序" in hybrid_search.description
