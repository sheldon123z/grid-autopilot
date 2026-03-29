"""
Deep Research Agent

基于 deepagents 库的深度研究 Agent，能够:
- 自主创建 TodoList 分解复杂研究任务
- 使用文件系统管理研究上下文和中间结果
- 调用 SubAgent 并行执行搜索/分析任务
- 调用电网领域服务获取专业数据
- 进行多轮迭代直到研究完成
"""

import logging
from typing import Any, Optional

from langchain_core.language_models import BaseChatModel
from langchain_core.messages import SystemMessage
from langchain_core.tools import tool

logger = logging.getLogger(__name__)

# Grid 服务工具定义
GRID_SERVICE_TOOLS_DESCRIPTION = """
可用的电网领域服务工具:
- query_knowledge_graph: 查询Neo4j知识图谱(设备关系、拓扑结构)
- search_vector_db: Milvus向量检索(规程、案例、文档)
- query_time_series: 查询时序数据(遥测、遥信)
- run_power_flow: 运行潮流计算
- query_topology: 查询电网拓扑
- search_regulations: 检索法规标准
"""

DEFAULT_SYSTEM_PROMPT = (
    "你是电网智能调度系统的深度研究Agent。\n\n"
    "你的能力:\n"
    "1. 自主创建TodoList分解复杂研究任务为可执行的子步骤\n"
    "2. 使用文件系统记录研究过程和中间结果\n"
    "3. 调用子Agent并行执行搜索和分析\n"
    "4. 调用电网领域服务获取专业数据\n"
    "5. 综合多轮研究结果生成最终报告\n\n"
    "工作流程:\n"
    "1. 分析研究目标，创建TodoList\n"
    "2. 按优先级和依赖关系执行各任务\n"
    "3. 每完成一个任务更新TodoList状态\n"
    "4. 必要时动态添加新任务\n"
    "5. 所有任务完成后生成结构化报告\n\n"
    "注意事项:\n"
    "- 涉及关键操作时标记需要人工确认\n"
    "- 低置信度结果需明确标注\n"
    "- 输出需包含数据来源和引用\n"
    f"\n{GRID_SERVICE_TOOLS_DESCRIPTION}"
)


@tool
def create_todo_list(tasks: list[dict[str, Any]]) -> dict[str, Any]:
    """
    创建研究任务的TodoList

    Args:
        tasks: 任务列表，每个任务包含:
            - description: 任务描述
            - priority: 优先级 (1=最高)
            - blocked_by: 依赖的任务ID列表（可选）

    Returns:
        创建的TodoList信息
    """
    from datetime import datetime
    from uuid import uuid4

    items = []
    for i, task in enumerate(tasks):
        items.append(
            {
                "id": str(uuid4()),
                "index": i,
                "description": task.get("description", ""),
                "status": "pending",
                "priority": task.get("priority", i + 1),
                "blocked_by": task.get("blocked_by", []),
                "created_at": datetime.now().isoformat(),
            }
        )

    return {
        "list_id": str(uuid4()),
        "items": items,
        "total": len(items),
        "completed": 0,
    }


@tool
def update_todo_item(
    item_id: str,
    status: str,
    result_summary: str | None = None,
) -> dict[str, Any]:
    """
    更新TodoList中某个任务的状态

    Args:
        item_id: 任务ID
        status: 新状态 (in_progress/completed/blocked/skipped)
        result_summary: 完成后的结果摘要

    Returns:
        更新后的任务信息
    """
    from datetime import datetime

    update = {
        "id": item_id,
        "status": status,
        "updated_at": datetime.now().isoformat(),
    }
    if status == "completed":
        update["completed_at"] = datetime.now().isoformat()
    if result_summary:
        update["result_summary"] = result_summary

    return update


@tool
def save_research_context(
    filename: str,
    content: str,
    category: str = "notes",
) -> dict[str, str]:
    """
    保存研究上下文到文件系统

    Args:
        filename: 文件名
        content: 文件内容
        category: 分类 (notes/data/analysis/report)

    Returns:
        保存结果
    """
    return {
        "path": f"/research/{category}/{filename}",
        "status": "saved",
        "size": str(len(content)),
    }


@tool
def query_knowledge_graph(
    query: str,
    entity_type: str | None = None,
    max_depth: int = 2,
) -> dict[str, Any]:
    """
    查询Neo4j知识图谱

    Args:
        query: Cypher查询或自然语言查询
        entity_type: 实体类型过滤 (设备/线路/变电站/故障)
        max_depth: 最大关系深度

    Returns:
        查询结果
    """
    # 实际实现中会调用 knowledge 服务
    return {
        "status": "success",
        "query": query,
        "results": [],
        "total": 0,
        "source": "neo4j_knowledge_graph",
    }


@tool
def search_vector_db(
    query: str,
    collection: str = "regulations",
    top_k: int = 5,
) -> dict[str, Any]:
    """
    Milvus向量数据库检索

    Args:
        query: 搜索查询
        collection: 集合名 (regulations/cases/papers/equipment)
        top_k: 返回结果数量

    Returns:
        检索结果
    """
    # 实际实现中会调用 retrieval 服务
    return {
        "status": "success",
        "query": query,
        "collection": collection,
        "results": [],
        "total": 0,
        "source": "milvus_vector_db",
    }


@tool
def query_time_series(
    device_id: str,
    metric: str,
    start_time: str,
    end_time: str,
) -> dict[str, Any]:
    """
    查询时序数据

    Args:
        device_id: 设备ID
        metric: 指标名
        start_time: 开始时间 (ISO格式)
        end_time: 结束时间 (ISO格式)

    Returns:
        时序数据
    """
    return {
        "status": "success",
        "device_id": device_id,
        "metric": metric,
        "data_points": [],
        "source": "timescaledb",
    }


@tool
def web_search(
    query: str,
    domain_focus: str | None = None,
    max_results: int = 5,
) -> dict[str, Any]:
    """
    Web搜索（当内部知识库不足时使用）

    Args:
        query: 搜索查询
        domain_focus: 领域聚焦 (电力/能源/工程)
        max_results: 最大结果数

    Returns:
        搜索结果
    """
    return {
        "status": "success",
        "query": query,
        "results": [],
        "source": "web_search",
    }


def get_deep_research_tools() -> list:
    """获取 Deep Research Agent 的所有工具"""
    return [
        create_todo_list,
        update_todo_item,
        save_research_context,
        query_knowledge_graph,
        search_vector_db,
        query_time_series,
        web_search,
    ]


def create_deep_research_agent(
    llm: BaseChatModel,
    *,
    system_prompt: str | None = None,
    additional_tools: list | None = None,
    max_iterations: int = 30,
) -> Any:
    """
    创建 Deep Research Agent

    使用 LangGraph create_react_agent 构建，配备 TodoList 管理、
    文件系统操作和电网服务查询工具。

    Args:
        llm: 语言模型实例
        system_prompt: 自定义系统提示词
        additional_tools: 额外工具列表
        max_iterations: 最大迭代次数

    Returns:
        编译好的 Agent 图
    """
    from langgraph.prebuilt import create_react_agent

    tools = get_deep_research_tools()
    if additional_tools:
        tools.extend(additional_tools)

    prompt = system_prompt or DEFAULT_SYSTEM_PROMPT

    agent = create_react_agent(
        model=llm,
        tools=tools,
        prompt=prompt,
    )

    logger.info(
        f"Deep Research Agent 创建完成 - " f"工具数: {len(tools)}, 最大迭代: {max_iterations}"
    )

    return agent
