"""
LangGraph 核心模块

提供 LangGraph 兼容的状态定义、节点基类和 reducers。
"""

from shared.agent.core.state import (
    AgentStatus,
    BaseState,
    create_state_class,
)
from shared.agent.core.reducers import (
    add_errors,
    add_to_list,
    replace_value,
)
from shared.agent.core.nodes import (
    BaseNode,
    LLMNode,
    ToolNode,
)

__all__ = [
    # State
    "AgentStatus",
    "BaseState",
    "create_state_class",
    # Reducers
    "add_errors",
    "add_to_list",
    "replace_value",
    # Nodes
    "BaseNode",
    "LLMNode",
    "ToolNode",
]
