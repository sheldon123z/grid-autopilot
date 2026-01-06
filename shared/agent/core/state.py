"""
LangGraph 兼容的状态定义

提供基础状态类型和状态创建工具，用于构建 LangGraph StateGraph。
"""

from datetime import datetime
from enum import Enum
from typing import Annotated, Any, Optional, Type, TypeVar
from uuid import uuid4

from langgraph.graph.message import AnyMessage, add_messages
from pydantic import BaseModel, Field
from typing_extensions import TypedDict

from shared.agent.core.reducers import add_errors, add_to_list


class AgentStatus(str, Enum):
    """Agent 执行状态枚举"""

    IDLE = "idle"
    RUNNING = "running"
    PAUSED = "paused"
    COMPLETED = "completed"
    FAILED = "failed"
    WAITING_INPUT = "waiting_input"


class BaseState(TypedDict, total=False):
    """
    LangGraph 兼容的基础状态

    所有 Agent 状态都应继承此类型，以确保与 LangGraph StateGraph 兼容。

    Attributes:
        id: 唯一状态标识符
        messages: 消息历史（使用 add_messages reducer 自动追加）
        status: 当前 Agent 状态
        iteration: 当前迭代次数
        max_iterations: 最大迭代次数
        errors: 错误列表（使用 add_errors reducer 自动追加）
        context: 自定义上下文数据
        created_at: 创建时间
        updated_at: 更新时间
    """

    id: str
    messages: Annotated[list[AnyMessage], add_messages]
    status: AgentStatus
    iteration: int
    max_iterations: int
    errors: Annotated[list[str], add_errors]
    context: dict[str, Any]
    created_at: str
    updated_at: str


def create_initial_state(
    max_iterations: int = 10,
    context: Optional[dict[str, Any]] = None,
    **kwargs: Any,
) -> dict[str, Any]:
    """
    创建初始状态字典

    Args:
        max_iterations: 最大迭代次数
        context: 初始上下文数据
        **kwargs: 额外的状态字段

    Returns:
        初始状态字典
    """
    now = datetime.now().isoformat()
    return {
        "id": str(uuid4()),
        "messages": [],
        "status": AgentStatus.IDLE,
        "iteration": 0,
        "max_iterations": max_iterations,
        "errors": [],
        "context": context or {},
        "created_at": now,
        "updated_at": now,
        **kwargs,
    }


StateT = TypeVar("StateT", bound=TypedDict)


def create_state_class(
    name: str,
    fields: dict[str, tuple[type, Any]],
    base: Type[TypedDict] = BaseState,
) -> Type[TypedDict]:
    """
    动态创建状态类

    Args:
        name: 类名
        fields: 字段定义，格式为 {field_name: (type, default)}
        base: 基类，默认为 BaseState

    Returns:
        新的 TypedDict 类

    Example:
        >>> DiagnosisState = create_state_class(
        ...     "DiagnosisState",
        ...     {
        ...         "phase": (str, "initialization"),
        ...         "alarms": (list, []),
        ...         "diagnosis_result": (Optional[dict], None),
        ...     }
        ... )
    """
    # 合并基类字段和新字段
    annotations = {}
    if hasattr(base, "__annotations__"):
        annotations.update(base.__annotations__)

    for field_name, (field_type, _) in fields.items():
        annotations[field_name] = field_type

    # 创建新类
    new_class = TypedDict(name, annotations, total=False)  # type: ignore
    return new_class


class StateUpdate(BaseModel):
    """
    状态更新辅助类

    用于构建类型安全的状态更新。
    """

    updates: dict[str, Any] = Field(default_factory=dict)

    def set(self, key: str, value: Any) -> "StateUpdate":
        """设置字段值"""
        self.updates[key] = value
        return self

    def append_error(self, error: str) -> "StateUpdate":
        """追加错误"""
        if "errors" not in self.updates:
            self.updates["errors"] = []
        self.updates["errors"].append(error)
        return self

    def set_status(self, status: AgentStatus) -> "StateUpdate":
        """设置状态"""
        self.updates["status"] = status
        return self

    def increment_iteration(self) -> "StateUpdate":
        """增加迭代计数（需要在节点中处理）"""
        self.updates["_increment_iteration"] = True
        return self

    def to_dict(self) -> dict[str, Any]:
        """转换为字典"""
        result = dict(self.updates)
        result["updated_at"] = datetime.now().isoformat()
        return result


def should_continue(state: dict[str, Any]) -> bool:
    """
    判断 Agent 是否应该继续执行

    Args:
        state: 当前状态

    Returns:
        是否应该继续
    """
    status = state.get("status", AgentStatus.IDLE)
    if status in (AgentStatus.COMPLETED, AgentStatus.FAILED):
        return False

    iteration = state.get("iteration", 0)
    max_iterations = state.get("max_iterations", 10)
    if iteration >= max_iterations:
        return False

    return True


def is_terminal(state: dict[str, Any]) -> bool:
    """
    判断是否为终止状态

    Args:
        state: 当前状态

    Returns:
        是否为终止状态
    """
    status = state.get("status", AgentStatus.IDLE)
    return status in (AgentStatus.COMPLETED, AgentStatus.FAILED)
