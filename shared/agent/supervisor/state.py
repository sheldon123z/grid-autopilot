"""
Supervisor 状态定义

定义 Supervisor Agent 运行时的完整状态结构。
"""

from datetime import datetime
from enum import Enum
from typing import Annotated, Any, Optional
from uuid import uuid4

from langgraph.graph.message import AnyMessage, add_messages
from typing_extensions import TypedDict


class SupervisorPhase(str, Enum):
    """Supervisor 执行阶段"""

    IDLE = "idle"
    ANALYZING = "analyzing"  # 分析用户意图
    DISPATCHING = "dispatching"  # 调度 Agent
    EXECUTING = "executing"  # Agent 执行中
    WAITING_HUMAN = "waiting_human"  # 等待人工干预
    AGGREGATING = "aggregating"  # 聚合结果
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class AgentExecStatus(str, Enum):
    """单个 Agent 执行状态"""

    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class TodoItemStatus(str, Enum):
    """TodoList 任务项状态"""

    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    BLOCKED = "blocked"
    SKIPPED = "skipped"


class TodoItem(TypedDict, total=False):
    """TodoList 单个任务项"""

    id: str
    description: str
    status: TodoItemStatus
    priority: int  # 1=highest
    blocked_by: list[str]  # 依赖的 TodoItem ID 列表
    created_at: str
    updated_at: str
    completed_at: Optional[str]
    result_summary: Optional[str]


class AgentExecInfo(TypedDict, total=False):
    """单个 Agent 的执行信息"""

    agent_name: str
    status: AgentExecStatus
    started_at: Optional[str]
    completed_at: Optional[str]
    duration_ms: Optional[int]
    tokens_input: int
    tokens_output: int
    result_summary: Optional[str]
    error: Optional[str]
    retry_count: int


class InterventionRequest(TypedDict, total=False):
    """人工干预请求"""

    id: str
    trigger_reason: str  # critical_operation / low_confidence / failures / user_request / llm_suggestion
    trigger_type: str  # 具体触发类型
    context_summary: str
    options: list[str]
    recommended_option: Optional[str]
    confidence_score: Optional[float]
    urgency: str  # high / medium / low
    created_at: str
    timeout_minutes: int
    resolved: bool
    user_response: Optional[str]
    user_comment: Optional[str]
    resolved_at: Optional[str]


def _add_agent_execs(
    existing: list[AgentExecInfo], new: list[AgentExecInfo]
) -> list[AgentExecInfo]:
    """合并 Agent 执行信息列表（按 agent_name 更新或追加）"""
    result = list(existing) if existing else []
    existing_names = {a.get("agent_name"): i for i, a in enumerate(result) if a.get("agent_name") is not None}
    for item in new:
        name = item.get("agent_name")
        if name is not None and name in existing_names:
            result[existing_names[name]] = item
        else:
            result.append(item)
            if name is not None:
                existing_names[name] = len(result) - 1
    return result


def _add_todo_items(
    existing: list[TodoItem], new: list[TodoItem]
) -> list[TodoItem]:
    """合并 TodoItem 列表（按 id 更新或追加）"""
    result = list(existing) if existing else []
    existing_ids = {t.get("id"): i for i, t in enumerate(result) if t.get("id") is not None}
    for item in new:
        tid = item.get("id")
        if tid is not None and tid in existing_ids:
            result[existing_ids[tid]] = item
        else:
            result.append(item)
            if tid is not None:
                existing_ids[tid] = len(result) - 1
    return result


def _add_interventions(
    existing: list[InterventionRequest], new: list[InterventionRequest]
) -> list[InterventionRequest]:
    """合并干预请求列表（按 id 更新或追加）"""
    result = list(existing) if existing else []
    existing_ids = {i.get("id"): idx for idx, i in enumerate(result) if i.get("id") is not None}
    for item in new:
        iid = item.get("id")
        if iid is not None and iid in existing_ids:
            result[existing_ids[iid]] = item
        else:
            result.append(item)
            if iid is not None:
                existing_ids[iid] = len(result) - 1
    return result


class SupervisorState(TypedDict, total=False):
    """
    Supervisor Agent 完整状态

    继承 LangGraph 消息系统，扩展多智能体协调所需字段。
    """

    # === 基础标识 ===
    session_id: str
    thread_id: str

    # === 消息历史 (LangGraph 核心) ===
    messages: Annotated[list[AnyMessage], add_messages]

    # === 执行阶段 ===
    phase: SupervisorPhase
    iteration: int
    max_iterations: int

    # === Agent 执行跟踪 ===
    agent_executions: Annotated[list[AgentExecInfo], _add_agent_execs]
    current_agent: Optional[str]

    # === TodoList (Deep Research) ===
    todo_items: Annotated[list[TodoItem], _add_todo_items]

    # === 人工干预 ===
    interventions: Annotated[list[InterventionRequest], _add_interventions]
    pending_intervention: Optional[InterventionRequest]

    # === 上下文 ===
    user_intent: Optional[str]
    task_complexity: Optional[float]  # 0.0-1.0
    context: dict[str, Any]

    # === 结果 ===
    final_result: Optional[str]
    error: Optional[str]

    # === 时间与指标 ===
    created_at: str
    updated_at: str
    total_tokens_input: int
    total_tokens_output: int


def create_initial_supervisor_state(
    session_id: Optional[str] = None,
    thread_id: Optional[str] = None,
    max_iterations: int = 20,
    context: Optional[dict[str, Any]] = None,
) -> dict[str, Any]:
    """创建 Supervisor 初始状态"""
    now = datetime.now().isoformat()
    return {
        "session_id": session_id or str(uuid4()),
        "thread_id": thread_id or str(uuid4()),
        "messages": [],
        "phase": SupervisorPhase.IDLE,
        "iteration": 0,
        "max_iterations": max_iterations,
        "agent_executions": [],
        "current_agent": None,
        "todo_items": [],
        "interventions": [],
        "pending_intervention": None,
        "user_intent": None,
        "task_complexity": None,
        "context": context or {},
        "final_result": None,
        "error": None,
        "created_at": now,
        "updated_at": now,
        "total_tokens_input": 0,
        "total_tokens_output": 0,
    }
