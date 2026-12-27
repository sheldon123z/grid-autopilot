"""
LangGraph 节点基类

提供用于构建 LangGraph 图的节点基类和辅助函数。
"""

import logging
from abc import ABC, abstractmethod
from collections.abc import Callable
from datetime import datetime
from typing import Any, Generic, Optional, TypeVar

from langchain_core.language_models import BaseChatModel
from langchain_core.messages import AIMessage, SystemMessage
from langchain_core.tools import BaseTool

from shared.agent.core.state import AgentStatus

logger = logging.getLogger(__name__)

StateT = TypeVar("StateT", bound=dict)


class BaseNode(ABC, Generic[StateT]):
    """
    节点基类

    所有自定义节点都应继承此类。

    Attributes:
        name: 节点名称
        description: 节点描述
    """

    def __init__(self, name: str, description: str = ""):
        self.name = name
        self.description = description

    @abstractmethod
    async def __call__(self, state: StateT) -> StateT | dict[str, Any]:
        """
        执行节点逻辑

        Args:
            state: 当前状态

        Returns:
            更新后的状态或状态更新字典
        """
        pass

    def _update_timestamp(self, updates: dict[str, Any]) -> dict[str, Any]:
        """添加时间戳到更新"""
        updates["updated_at"] = datetime.now().isoformat()
        return updates


class LLMNode(BaseNode[StateT]):
    """
    LLM 调用节点

    用于调用 LLM 进行推理的节点。

    Attributes:
        llm: LangChain 聊天模型
        system_prompt: 系统提示词
        tools: 可用工具列表
    """

    def __init__(
        self,
        name: str,
        llm: BaseChatModel,
        system_prompt: str | None = None,
        tools: list[BaseTool] | None = None,
        description: str = "",
    ):
        super().__init__(name, description)
        self.llm = llm
        self.system_prompt = system_prompt
        self.tools = tools or []

        # 绑定工具到 LLM
        if self.tools:
            self.llm = self.llm.bind_tools(self.tools)

    async def __call__(self, state: StateT) -> dict[str, Any]:
        """
        执行 LLM 调用

        Args:
            state: 当前状态

        Returns:
            包含 LLM 响应的状态更新
        """
        messages = self._build_messages(state)

        try:
            response = await self.llm.ainvoke(messages)
            return self._process_response(state, response)
        except Exception as e:
            logger.error(f"LLM call failed in node {self.name}: {e}")
            return {
                "errors": [f"LLM error in {self.name}: {str(e)}"],
                "updated_at": datetime.now().isoformat(),
            }

    def _build_messages(self, state: StateT) -> list:
        """构建消息列表"""
        messages = []

        # 添加系统提示
        if self.system_prompt:
            messages.append(SystemMessage(content=self.system_prompt))

        # 添加历史消息
        state_messages = state.get("messages", [])
        messages.extend(state_messages)

        return messages

    def _process_response(self, state: StateT, response: AIMessage) -> dict[str, Any]:
        """处理 LLM 响应"""
        updates: dict[str, Any] = {
            "messages": [response],
            "updated_at": datetime.now().isoformat(),
        }

        # 如果有工具调用，不直接更新状态
        if hasattr(response, "tool_calls") and response.tool_calls:
            updates["_pending_tool_calls"] = response.tool_calls

        return updates


class ToolNode(BaseNode[StateT]):
    """
    工具执行节点

    用于执行工具调用的节点。

    Attributes:
        tools: 可用工具字典 {name: tool}
    """

    def __init__(
        self,
        name: str,
        tools: list[BaseTool],
        description: str = "",
    ):
        super().__init__(name, description)
        self.tools = {tool.name: tool for tool in tools}

    async def __call__(self, state: StateT) -> dict[str, Any]:
        """
        执行工具调用

        Args:
            state: 当前状态

        Returns:
            包含工具执行结果的状态更新
        """
        pending_calls = state.get("_pending_tool_calls", [])
        if not pending_calls:
            return {"updated_at": datetime.now().isoformat()}

        results = []
        errors = []

        for call in pending_calls:
            tool_name = call.get("name")
            tool_args = call.get("args", {})
            call_id = call.get("id", "")

            if tool_name not in self.tools:
                errors.append(f"Unknown tool: {tool_name}")
                continue

            tool = self.tools[tool_name]
            try:
                result = await tool.ainvoke(tool_args)
                results.append(
                    {
                        "tool_call_id": call_id,
                        "name": tool_name,
                        "result": result,
                    }
                )
            except Exception as e:
                logger.error(f"Tool {tool_name} failed: {e}")
                errors.append(f"Tool {tool_name} error: {str(e)}")

        updates: dict[str, Any] = {
            "_tool_results": results,
            "_pending_tool_calls": [],
            "updated_at": datetime.now().isoformat(),
        }

        if errors:
            updates["errors"] = errors

        return updates


class PhaseNode(BaseNode[StateT]):
    """
    阶段节点基类

    用于多阶段 Agent 的节点基类。

    Attributes:
        phase_name: 阶段名称
        next_phase: 下一阶段名称
    """

    def __init__(
        self,
        name: str,
        phase_name: str,
        next_phase: str | None = None,
        description: str = "",
    ):
        super().__init__(name, description)
        self.phase_name = phase_name
        self.next_phase = next_phase

    async def __call__(self, state: StateT) -> dict[str, Any]:
        """
        执行阶段逻辑

        Args:
            state: 当前状态

        Returns:
            包含阶段执行结果的状态更新
        """
        try:
            result = await self.execute(state)

            # 添加阶段转换
            if self.next_phase and "phase" not in result:
                result["phase"] = self.next_phase

            result["updated_at"] = datetime.now().isoformat()
            return result

        except Exception as e:
            logger.error(f"Phase {self.phase_name} failed: {e}")
            return {
                "errors": [f"Phase {self.phase_name} error: {str(e)}"],
                "status": AgentStatus.FAILED,
                "updated_at": datetime.now().isoformat(),
            }

    @abstractmethod
    async def execute(self, state: StateT) -> dict[str, Any]:
        """
        执行阶段具体逻辑

        Args:
            state: 当前状态

        Returns:
            状态更新字典
        """
        pass


def create_simple_node(
    name: str,
    handler: Callable[[StateT], dict[str, Any] | StateT],
) -> Callable[[StateT], dict[str, Any]]:
    """
    创建简单节点函数

    将一个处理函数包装为 LangGraph 节点。

    Args:
        name: 节点名称
        handler: 处理函数

    Returns:
        LangGraph 兼容的节点函数

    Example:
        >>> def my_handler(state):
        ...     return {"value": state["value"] + 1}
        >>> node = create_simple_node("increment", my_handler)
    """

    async def node(state: StateT) -> dict[str, Any]:
        try:
            result = handler(state)
            if not isinstance(result, dict):
                result = dict(result)
            result["updated_at"] = datetime.now().isoformat()
            return result
        except Exception as e:
            logger.error(f"Node {name} failed: {e}")
            return {
                "errors": [f"Node {name} error: {str(e)}"],
                "updated_at": datetime.now().isoformat(),
            }

    node.__name__ = name
    return node


def create_async_node(
    name: str,
    handler: Callable[[StateT], Any],
) -> Callable[[StateT], Any]:
    """
    创建异步节点函数

    将一个异步处理函数包装为 LangGraph 节点。

    Args:
        name: 节点名称
        handler: 异步处理函数

    Returns:
        LangGraph 兼容的异步节点函数
    """

    async def node(state: StateT) -> dict[str, Any]:
        try:
            result = await handler(state)
            if not isinstance(result, dict):
                result = dict(result)
            result["updated_at"] = datetime.now().isoformat()
            return result
        except Exception as e:
            logger.error(f"Node {name} failed: {e}")
            return {
                "errors": [f"Node {name} error: {str(e)}"],
                "updated_at": datetime.now().isoformat(),
            }

    node.__name__ = name
    return node
