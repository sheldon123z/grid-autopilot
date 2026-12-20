"""
Supervisor Agent 工厂模块

使用 langgraph-supervisor 的 create_supervisor() 创建多智能体协调器。
支持:
- 直接 Handoff 模式（简单查询直接移交给对应 Agent）
- Supervisor 模式（复杂任务由 Supervisor 协调多个 Agent）
- 混合模式（根据任务复杂度自动选择调度方式）
"""

import logging
from typing import Any, Optional

from langchain_core.language_models import BaseChatModel
from langgraph.graph import StateGraph
from langgraph.types import Command, interrupt

from .config import SupervisorConfig
from .intervention import HumanInterventionDecider, InterventionDecision
from .state import (InterventionRequest, SupervisorPhase, SupervisorState,
                    create_initial_supervisor_state)

logger = logging.getLogger(__name__)


def _create_handoff_tools(config: SupervisorConfig) -> list[dict[str, Any]]:
    """创建 Handoff 工具定义，供 Supervisor 调度使用"""
    tools = []
    for agent_config in config.get_enabled_agents():
        tools.append(
            {
                "name": f"transfer_to_{agent_config.name}",
                "description": agent_config.description,
                "agent_name": agent_config.name,
            }
        )
    return tools


def _build_human_intervention_node(
    decider: HumanInterventionDecider,
):
    """构建人工干预检查节点"""

    def check_intervention(state: dict[str, Any]) -> dict[str, Any]:
        """检查是否需要人工干预"""
        messages = state.get("messages", [])
        context = state.get("context", {})

        # 获取最新的 Agent 输出
        last_message = messages[-1] if messages else None
        task_text = ""
        confidence = None
        metadata = None

        if last_message:
            if hasattr(last_message, "content"):
                task_text = str(last_message.content)
            if hasattr(last_message, "additional_kwargs"):
                metadata = last_message.additional_kwargs
                confidence = metadata.get("confidence_score") if metadata else None

        failure_count = context.get("failure_count", 0)
        user_message = context.get("original_user_message", "")

        decision = decider.should_involve_human(
            task_text=task_text,
            confidence_score=confidence,
            failure_count=failure_count,
            user_message=user_message,
            agent_metadata=metadata,
            affected_users=context.get("affected_users", 0),
            cost_cny=context.get("cost_cny", 0.0),
        )

        if decision.should_intervene:
            logger.info(f"触发人工干预: {decision.trigger_type} - {decision.reason}")
            intervention_req = decision.to_intervention_request(
                context_summary=decision.reason,
                timeout_minutes=decider.config.escalation_timeout_minutes,
            )

            # 使用 LangGraph interrupt 暂停执行
            human_response = interrupt(
                {
                    "type": "human_intervention",
                    "intervention": intervention_req,
                }
            )

            # 人工响应后继续
            intervention_req["resolved"] = True
            intervention_req["user_response"] = human_response.get("response", "")
            intervention_req["user_comment"] = human_response.get("comment", "")

            return {
                "interventions": [intervention_req],
                "pending_intervention": None,
                "phase": SupervisorPhase.EXECUTING,
                "context": {
                    **context,
                    "last_intervention_response": human_response,
                },
            }

        return {}

    return check_intervention


def create_grid_supervisor(
    llm: BaseChatModel,
    agents: dict[str, Any],
    config: SupervisorConfig | None = None,
    checkpointer: Any | None = None,
) -> StateGraph:
    """
    创建电网调度 Supervisor Agent

    使用 langgraph-supervisor 的模式构建多智能体图。
    支持三种调度模式:
    - direct_handoff: 简单查询直接路由到对应 Agent
    - supervisor: Supervisor 统一调度
    - mixed: 自动根据复杂度选择

    Args:
        llm: 语言模型实例
        agents: 子 Agent 字典 {name: agent_instance}
        config: Supervisor 配置
        checkpointer: 状态检查点存储

    Returns:
        编译好的 LangGraph StateGraph
    """
    config = config or SupervisorConfig()

    # 创建人工干预决策器
    intervention_decider = HumanInterventionDecider(config.human_intervention)

    # 构建 Supervisor 图
    builder = StateGraph(SupervisorState)

    # === 添加节点 ===

    # 1. Supervisor 路由节点
    def supervisor_router(state: dict[str, Any]) -> dict[str, Any]:
        """Supervisor 分析用户意图并路由到合适的 Agent"""
        from datetime import datetime

        return {
            "phase": SupervisorPhase.ANALYZING,
            "updated_at": datetime.now().isoformat(),
            "iteration": state.get("iteration", 0) + 1,
        }

    builder.add_node("supervisor", supervisor_router)

    # 2. 子 Agent 节点
    for agent_name, agent_instance in agents.items():
        if hasattr(agent_instance, "invoke"):
            # LangGraph Agent - 包装为节点函数
            def make_agent_node(name: str, agent: Any):
                def agent_node(state: dict[str, Any]) -> dict[str, Any]:
                    import time
                    from datetime import datetime

                    start_time = time.time()

                    try:
                        # 调用 Agent
                        result = agent.invoke(state)
                        duration_ms = int((time.time() - start_time) * 1000)

                        return {
                            "messages": result.get("messages", []),
                            "agent_executions": [
                                {
                                    "agent_name": name,
                                    "status": "completed",
                                    "started_at": datetime.now().isoformat(),
                                    "completed_at": datetime.now().isoformat(),
                                    "duration_ms": duration_ms,
                                    "tokens_input": result.get("tokens_input", 0),
                                    "tokens_output": result.get("tokens_output", 0),
                                    "result_summary": str(result.get("output", ""))[:500],
                                    "error": None,
                                    "retry_count": 0,
                                }
                            ],
                            "current_agent": None,
                            "phase": SupervisorPhase.AGGREGATING,
                        }
                    except Exception as e:
                        duration_ms = int((time.time() - start_time) * 1000)
                        logger.error(f"Agent {name} 执行失败: {e}")
                        return {
                            "agent_executions": [
                                {
                                    "agent_name": name,
                                    "status": "failed",
                                    "duration_ms": duration_ms,
                                    "error": str(e),
                                    "retry_count": 0,
                                }
                            ],
                            "current_agent": None,
                            "phase": SupervisorPhase.AGGREGATING,
                        }

                return agent_node

            builder.add_node(agent_name, make_agent_node(agent_name, agent_instance))
        else:
            logger.warning(f"Agent {agent_name} 没有 invoke 方法，跳过")

    # 3. 人工干预节点
    intervention_node = _build_human_intervention_node(intervention_decider)
    builder.add_node("human_intervention_check", intervention_node)

    # 4. 结果聚合节点
    def aggregate_results(state: dict[str, Any]) -> dict[str, Any]:
        """聚合所有 Agent 结果"""
        return {
            "phase": SupervisorPhase.COMPLETED,
        }

    builder.add_node("aggregate", aggregate_results)

    # === 定义边 ===

    # 入口
    builder.set_entry_point("supervisor")

    # Supervisor 路由到各 Agent
    def route_from_supervisor(state: dict[str, Any]) -> str:
        """根据 Supervisor 决策路由到对应 Agent"""
        current = state.get("current_agent")
        if current and current in agents:
            return current

        # 默认检查干预后聚合
        phase = state.get("phase")
        if phase == SupervisorPhase.COMPLETED:
            return "aggregate"

        return "aggregate"

    # 从 Supervisor 到各节点的条件边
    route_map = {name: name for name in agents}
    route_map["aggregate"] = "aggregate"
    builder.add_conditional_edges("supervisor", route_from_supervisor, route_map)

    # 各 Agent 完成后检查干预
    for agent_name in agents:
        builder.add_edge(agent_name, "human_intervention_check")

    # 干预检查后回到 Supervisor 或结束
    def after_intervention(state: dict[str, Any]) -> str:
        phase = state.get("phase")
        iteration = state.get("iteration", 0)
        max_iter = state.get("max_iterations", 20)

        if phase == SupervisorPhase.COMPLETED or iteration >= max_iter:
            return "aggregate"
        return "supervisor"

    builder.add_conditional_edges(
        "human_intervention_check",
        after_intervention,
        {"supervisor": "supervisor", "aggregate": "aggregate"},
    )

    # 聚合节点为终点
    builder.set_finish_point("aggregate")

    # 编译图
    compile_kwargs: dict[str, Any] = {}
    if checkpointer:
        compile_kwargs["checkpointer"] = checkpointer

    graph = builder.compile(**compile_kwargs)

    logger.info(
        f"Supervisor Agent 创建完成 - "
        f"模式: {config.dispatch_mode}, "
        f"子Agent: {list(agents.keys())}, "
        f"干预阈值: {config.human_intervention.confidence_threshold}"
    )

    return graph
