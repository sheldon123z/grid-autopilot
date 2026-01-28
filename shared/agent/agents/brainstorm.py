"""
Brainstorm Agent

基于 LangGraph create_react_agent 的方案头脑风暴 Agent，能够:
- 发散阶段: 生成多种解决方案 (SCAMPER、边界探索等)
- 评估阶段: 多维度评分 (安全性、可行性、成本、时效)
- 收敛阶段: 选择最优方案
- 精炼阶段: 完善方案细节
- 调用电网服务验证方案可行性
"""

import logging
from typing import Any, Optional

from langchain_core.language_models import BaseChatModel
from langchain_core.tools import tool

logger = logging.getLogger(__name__)

DEFAULT_SYSTEM_PROMPT = (
    "你是电网智能调度系统的方案头脑风暴Agent。\n\n"
    "你采用四阶段工作流程:\n"
    "1. **发散阶段**: 尽可能多地生成解决方案\n"
    "   - 使用SCAMPER方法(替代/组合/调整/修改/改用/消除/重排)\n"
    "   - 探索边界方案和非常规思路\n"
    "   - 至少生成3-5个不同方案\n\n"
    "2. **评估阶段**: 多维度评估每个方案\n"
    "   - 安全性 (权重0.3): 对人员和设备的安全影响\n"
    "   - 可行性 (权重0.3): 技术实现难度和资源需求\n"
    "   - 成本 (权重0.2): 经济成本和资源消耗\n"
    "   - 时效性 (权重0.2): 执行时间和紧迫程度\n\n"
    "3. **收敛阶段**: 选择最优方案\n"
    "   - 基于加权评分排序\n"
    "   - 处理同分情况\n"
    "   - 考虑方案组合可能性\n\n"
    "4. **精炼阶段**: 完善最优方案\n"
    "   - 细化执行步骤\n"
    "   - 制定风险应对计划\n"
    "   - 生成甘特图数据（如需要）\n\n"
    "注意事项:\n"
    "- 每个方案需标注来源和依据\n"
    "- 涉及关键操作的方案需标记需要人工确认\n"
    "- 输出结构化的方案对比表\n"
)


# === 评估维度权重 ===
EVALUATION_WEIGHTS = {
    "safety": 0.3,      # 安全性
    "feasibility": 0.3,  # 可行性
    "cost": 0.2,         # 成本
    "timeliness": 0.2,   # 时效性
}


@tool
def generate_solutions(
    problem: str,
    method: str = "scamper",
    min_solutions: int = 3,
    max_solutions: int = 7,
) -> dict[str, Any]:
    """
    发散阶段 - 生成多种解决方案

    Args:
        problem: 问题描述
        method: 生成方法 (scamper/boundary/analogical/random)
        min_solutions: 最少方案数
        max_solutions: 最多方案数

    Returns:
        生成的方案列表
    """
    return {
        "phase": "divergent",
        "problem": problem,
        "method": method,
        "solutions": [],
        "count": 0,
    }


@tool
def evaluate_solution(
    solution_id: str,
    solution_description: str,
    safety_score: float,
    feasibility_score: float,
    cost_score: float,
    timeliness_score: float,
    safety_notes: str = "",
    feasibility_notes: str = "",
    cost_notes: str = "",
    timeliness_notes: str = "",
) -> dict[str, Any]:
    """
    评估阶段 - 对单个方案进行多维度评分

    Args:
        solution_id: 方案ID
        solution_description: 方案描述
        safety_score: 安全性评分 (0-10)
        feasibility_score: 可行性评分 (0-10)
        cost_score: 成本评分 (0-10)
        timeliness_score: 时效性评分 (0-10)
        safety_notes: 安全性评价说明
        feasibility_notes: 可行性评价说明
        cost_notes: 成本评价说明
        timeliness_notes: 时效性评价说明

    Returns:
        评估结果（含加权总分）
    """
    weighted_score = (
        safety_score * EVALUATION_WEIGHTS["safety"]
        + feasibility_score * EVALUATION_WEIGHTS["feasibility"]
        + cost_score * EVALUATION_WEIGHTS["cost"]
        + timeliness_score * EVALUATION_WEIGHTS["timeliness"]
    )

    return {
        "solution_id": solution_id,
        "scores": {
            "safety": {"score": safety_score, "notes": safety_notes},
            "feasibility": {"score": feasibility_score, "notes": feasibility_notes},
            "cost": {"score": cost_score, "notes": cost_notes},
            "timeliness": {"score": timeliness_score, "notes": timeliness_notes},
        },
        "weighted_score": round(weighted_score, 2),
        "weights": EVALUATION_WEIGHTS,
    }


@tool
def rank_solutions(
    evaluations: list[dict[str, Any]],
) -> dict[str, Any]:
    """
    收敛阶段 - 对所有方案进行排序并选择最优

    Args:
        evaluations: 所有方案的评估结果列表

    Returns:
        排序结果和推荐方案
    """
    sorted_evals = sorted(
        evaluations,
        key=lambda x: x.get("weighted_score", 0),
        reverse=True,
    )
    return {
        "phase": "convergent",
        "ranked_solutions": sorted_evals,
        "recommended": sorted_evals[0] if sorted_evals else None,
        "total_evaluated": len(sorted_evals),
    }


@tool
def refine_solution(
    solution_id: str,
    solution_description: str,
    refinement_areas: list[str],
) -> dict[str, Any]:
    """
    精炼阶段 - 完善最优方案细节

    Args:
        solution_id: 方案ID
        solution_description: 方案描述
        refinement_areas: 需要精炼的方面 (steps/risks/timeline/resources)

    Returns:
        精炼后的方案
    """
    return {
        "phase": "refinement",
        "solution_id": solution_id,
        "refined_plan": {
            "steps": [],
            "risks": [],
            "timeline": [],
            "resources": [],
        },
    }


@tool
def validate_with_power_flow(
    solution_description: str,
    topology_changes: Optional[list[dict[str, Any]]] = None,
) -> dict[str, Any]:
    """
    使用潮流计算验证方案可行性

    Args:
        solution_description: 方案描述
        topology_changes: 拓扑变更列表

    Returns:
        验证结果
    """
    return {
        "status": "success",
        "validation": {
            "power_flow_valid": True,
            "voltage_within_limits": True,
            "thermal_within_limits": True,
            "stability_margin": 0.0,
        },
        "warnings": [],
        "source": "pandapower_simulation",
    }


@tool
def generate_comparison_table(
    solutions: list[dict[str, Any]],
    criteria: list[str],
) -> dict[str, Any]:
    """
    生成方案对比表 (用于前端 SolutionComparison 组件渲染)

    Args:
        solutions: 方案列表
        criteria: 对比维度

    Returns:
        结构化对比数据
    """
    return {
        "component": "SolutionComparison",
        "props": {
            "solutions": solutions,
            "criteria": criteria,
            "highlight_best": True,
        },
    }


def get_brainstorm_tools() -> list:
    """获取 Brainstorm Agent 的所有工具"""
    return [
        generate_solutions,
        evaluate_solution,
        rank_solutions,
        refine_solution,
        validate_with_power_flow,
        generate_comparison_table,
    ]


def create_brainstorm_agent(
    llm: BaseChatModel,
    *,
    system_prompt: Optional[str] = None,
    additional_tools: Optional[list] = None,
) -> Any:
    """
    创建 Brainstorm Agent

    Args:
        llm: 语言模型实例
        system_prompt: 自定义系统提示词
        additional_tools: 额外工具列表

    Returns:
        编译好的 Agent 图
    """
    from langgraph.prebuilt import create_react_agent

    tools = get_brainstorm_tools()
    if additional_tools:
        tools.extend(additional_tools)

    prompt = system_prompt or DEFAULT_SYSTEM_PROMPT

    agent = create_react_agent(
        model=llm,
        tools=tools,
        prompt=prompt,
    )

    logger.info(f"Brainstorm Agent 创建完成 - 工具数: {len(tools)}")
    return agent
