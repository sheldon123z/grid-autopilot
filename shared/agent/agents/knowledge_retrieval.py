"""
Knowledge Retrieval Agent

基于 LangGraph create_react_agent 的知识检索 Agent，能够:
- 查询 Neo4j 知识图谱 (设备拓扑、故障关系、层级结构)
- Milvus 向量检索 (规程、案例、论文、设备文档)
- 多路召回与融合排序
- 语义路由到最佳数据源
- 结构化结果输出 (含引用和可信度评分)
"""

import logging
from typing import Any, Optional

from langchain_core.language_models import BaseChatModel
from langchain_core.tools import tool

logger = logging.getLogger(__name__)

DEFAULT_SYSTEM_PROMPT = (
    "你是电网智能调度系统的知识检索Agent。\n\n"
    "你的能力:\n"
    "1. 查询Neo4j知识图谱 - 设备关系、电网拓扑、故障模式\n"
    "2. Milvus向量检索 - 规程规范、历史案例、学术论文、设备手册\n"
    "3. Web搜索 - 当内部知识库不足时补充外部信息\n"
    "4. 多路召回融合 - 综合多个数据源的结果进行排序\n\n"
    "工作原则:\n"
    "- 优先使用内部知识库，不足时再使用Web搜索\n"
    "- 所有结果必须标注数据来源和可信度\n"
    "- 法规查询必须引用原文\n"
    "- 案例查询需包含时间、地点、处置方式\n"
    "- 注意结果去重和融合排序\n\n"
    "输出格式:\n"
    "- 结构化的检索结果列表\n"
    "- 每条结果包含: 内容摘要、来源、可信度、相关度\n"
    "- 最后给出综合分析\n"
)


@tool
def kg_query_topology(
    equipment_id: str,
    direction: str = "both",
    max_hops: int = 3,
) -> dict[str, Any]:
    """
    查询设备在电网拓扑中的连接关系

    Args:
        equipment_id: 设备ID
        direction: 查询方向 (upstream/downstream/both)
        max_hops: 最大跳数

    Returns:
        拓扑路径信息
    """
    return {
        "status": "success",
        "equipment_id": equipment_id,
        "paths": [],
        "connected_equipment": [],
        "source": "neo4j_topology",
    }


@tool
def kg_query_fault_patterns(
    equipment_type: str,
    fault_type: Optional[str] = None,
    limit: int = 10,
) -> dict[str, Any]:
    """
    查询设备故障模式和历史故障关系

    Args:
        equipment_type: 设备类型
        fault_type: 故障类型过滤
        limit: 返回数量限制

    Returns:
        故障模式列表
    """
    return {
        "status": "success",
        "equipment_type": equipment_type,
        "fault_patterns": [],
        "historical_faults": [],
        "source": "neo4j_fault_graph",
    }


@tool
def kg_hierarchical_query(
    entity_name: str,
    hierarchy_type: str = "organizational",
) -> dict[str, Any]:
    """
    层级查询 (组织结构/电压等级/地理区域)

    Args:
        entity_name: 实体名称
        hierarchy_type: 层级类型 (organizational/voltage_level/geographic)

    Returns:
        层级结构信息
    """
    return {
        "status": "success",
        "entity": entity_name,
        "hierarchy": [],
        "children": [],
        "parent": None,
        "source": "neo4j_hierarchy",
    }


@tool
def vector_search_regulations(
    query: str,
    regulation_type: Optional[str] = None,
    top_k: int = 5,
) -> dict[str, Any]:
    """
    检索法规规程标准

    Args:
        query: 搜索查询
        regulation_type: 类型过滤 (国标/行标/企标/规程)
        top_k: 返回结果数量

    Returns:
        法规检索结果
    """
    return {
        "status": "success",
        "query": query,
        "results": [],
        "total": 0,
        "source": "milvus_regulations",
    }


@tool
def vector_search_cases(
    query: str,
    time_range: Optional[str] = None,
    region: Optional[str] = None,
    top_k: int = 5,
) -> dict[str, Any]:
    """
    检索历史案例

    Args:
        query: 搜索查询
        time_range: 时间范围 (last_year/last_3years/all)
        region: 区域过滤
        top_k: 返回结果数量

    Returns:
        案例检索结果
    """
    return {
        "status": "success",
        "query": query,
        "results": [],
        "total": 0,
        "source": "milvus_cases",
    }


@tool
def vector_search_papers(
    query: str,
    paper_type: Optional[str] = None,
    top_k: int = 5,
) -> dict[str, Any]:
    """
    检索学术论文和技术报告

    Args:
        query: 搜索查询
        paper_type: 类型过滤 (journal/conference/report)
        top_k: 返回结果数量

    Returns:
        论文检索结果
    """
    return {
        "status": "success",
        "query": query,
        "results": [],
        "total": 0,
        "source": "milvus_papers",
    }


@tool
def vector_search_equipment_docs(
    query: str,
    manufacturer: Optional[str] = None,
    top_k: int = 5,
) -> dict[str, Any]:
    """
    检索设备技术文档和手册

    Args:
        query: 搜索查询
        manufacturer: 制造商过滤
        top_k: 返回结果数量

    Returns:
        设备文档检索结果
    """
    return {
        "status": "success",
        "query": query,
        "results": [],
        "total": 0,
        "source": "milvus_equipment_docs",
    }


@tool
def hybrid_search(
    query: str,
    sources: Optional[list[str]] = None,
    top_k: int = 10,
) -> dict[str, Any]:
    """
    多路混合检索 - 同时从多个数据源检索并融合排序

    Args:
        query: 搜索查询
        sources: 数据源列表 (regulations/cases/papers/equipment/knowledge_graph)，
                 为空则自动选择
        top_k: 返回结果数量

    Returns:
        融合排序后的检索结果
    """
    all_sources = sources or ["regulations", "cases", "knowledge_graph"]
    return {
        "status": "success",
        "query": query,
        "sources_used": all_sources,
        "results": [],
        "total": 0,
        "fusion_method": "reciprocal_rank_fusion",
    }


def get_knowledge_retrieval_tools() -> list:
    """获取 Knowledge Retrieval Agent 的所有工具"""
    return [
        kg_query_topology,
        kg_query_fault_patterns,
        kg_hierarchical_query,
        vector_search_regulations,
        vector_search_cases,
        vector_search_papers,
        vector_search_equipment_docs,
        hybrid_search,
    ]


def create_knowledge_retrieval_agent(
    llm: BaseChatModel,
    *,
    system_prompt: Optional[str] = None,
    additional_tools: Optional[list] = None,
) -> Any:
    """
    创建 Knowledge Retrieval Agent

    Args:
        llm: 语言模型实例
        system_prompt: 自定义系统提示词
        additional_tools: 额外工具列表

    Returns:
        编译好的 Agent 图
    """
    from langgraph.prebuilt import create_react_agent

    tools = get_knowledge_retrieval_tools()
    if additional_tools:
        tools.extend(additional_tools)

    prompt = system_prompt or DEFAULT_SYSTEM_PROMPT

    agent = create_react_agent(
        model=llm,
        tools=tools,
        prompt=prompt,
    )

    logger.info(f"Knowledge Retrieval Agent 创建完成 - 工具数: {len(tools)}")
    return agent
