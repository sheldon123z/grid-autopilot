"""
向后兼容适配层

本模块提供兼容层，允许：
1. 将新的 LangGraph 图包装为旧的 Agent API (LangGraphAgentAdapter)
2. 将旧的 Agent 实现包装为 LangGraph 图 (wrap_legacy_agent)
3. Pydantic 状态与 TypedDict 状态之间的双向转换 (PydanticStateConverter)
4. 弃用警告装饰器

Example:
    # 方式 1: 将新 LangGraph 图包装为旧 API
    adapter = LangGraphAgentAdapter(graph, name="diagnoser")
    state = await adapter.run(incident_id="INC-001", alarms=[...])

    # 方式 2: 将旧 Agent 包装为 LangGraph 图
    graph = wrap_legacy_agent(legacy_agent)
    result = await graph.ainvoke({"goal": "..."})
"""

from __future__ import annotations

import asyncio
import functools
import inspect
import logging
import warnings
from collections.abc import Callable
from datetime import datetime
from enum import Enum
from typing import (Any, Generic, Optional, Type, TypeVar, Union, cast,
                    get_type_hints, overload)
from uuid import uuid4

from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph
from pydantic import BaseModel
from typing_extensions import ParamSpec, TypedDict

from shared.agent.base import Agent, AgentState, AgentStatus, StepResult

logger = logging.getLogger(__name__)

StateT = TypeVar("StateT", bound=AgentState)
PydanticT = TypeVar("PydanticT", bound=BaseModel)
TypedDictT = TypeVar("TypedDictT", bound=TypedDict)
P = ParamSpec("P")
R = TypeVar("R")
T = TypeVar("T")


# =============================================================================
# Deprecation Utilities
# =============================================================================


def _build_deprecation_message(
    name: str,
    message: str | None = None,
    replacement: str | None = None,
    version: str | None = None,
    prefix: str = "",
) -> str:
    """Build a deprecation warning message."""
    parts = [f"{prefix}'{name}' is deprecated."]
    if message:
        parts.append(message)
    if replacement:
        parts.append(f"Use '{replacement}' instead.")
    if version:
        parts.append(f"Will be removed in version {version}.")
    return " ".join(parts)


def _emit_deprecation_warning(old_api: str, new_api: str, version: str = "2.0.0") -> None:
    """Emit a deprecation warning for legacy API usage."""
    warnings.warn(
        f"{old_api} is deprecated and will be removed in version {version}. "
        f"Use {new_api} instead. See migration guide at docs/migration.md",
        DeprecationWarning,
        stacklevel=3,
    )


def deprecated_agent(
    cls: type[T] | None = None,
    *,
    message: str | None = None,
    replacement: str | None = None,
    version: str | None = None,
) -> type[T] | Callable[[type[T]], type[T]]:
    """为遗留 Agent 类添加弃用警告。"""

    def decorator(klass: type[T]) -> type[T]:
        original_init = klass.__init__

        @functools.wraps(original_init)
        def new_init(self: Any, *args: Any, **kwargs: Any) -> None:
            msg = _build_deprecation_message(
                klass.__name__, message, replacement, version, "Class "
            )
            warnings.warn(msg, DeprecationWarning, stacklevel=2)
            original_init(self, *args, **kwargs)

        klass.__init__ = new_init  # type: ignore
        return klass

    return decorator(cls) if cls is not None else decorator


def deprecated_method(
    message: str | None = None,
    *,
    replacement: str | None = None,
    version: str | None = None,
) -> Callable[[Callable[P, R]], Callable[P, R]]:
    """为遗留方法添加弃用警告。"""

    def decorator(func: Callable[P, R]) -> Callable[P, R]:
        def emit_warning():
            msg = _build_deprecation_message(
                func.__name__, message, replacement, version, "Method "
            )
            warnings.warn(msg, DeprecationWarning, stacklevel=3)

        @functools.wraps(func)
        def wrapper(*args: P.args, **kwargs: P.kwargs) -> R:
            emit_warning()
            return func(*args, **kwargs)

        @functools.wraps(func)
        async def async_wrapper(*args: P.args, **kwargs: P.kwargs) -> R:
            emit_warning()
            return await func(*args, **kwargs)  # type: ignore

        return async_wrapper if asyncio.iscoroutinefunction(func) else wrapper  # type: ignore

    return decorator


# =============================================================================
# State Converters
# =============================================================================


class PydanticStateConverter(Generic[PydanticT, TypedDictT]):
    """Pydantic 状态与 TypedDict 状态之间的双向转换器。"""

    def __init__(
        self,
        pydantic_class: type[PydanticT],
        typeddict_class: type[TypedDictT] | None = None,
        *,
        field_mapping: dict[str, str] | None = None,
        custom_serializers: dict[str, Callable[[Any], Any]] | None = None,
        custom_deserializers: dict[str, Callable[[Any], Any]] | None = None,
        exclude_fields: set[str] | None = None,
    ):
        self._pydantic_class = pydantic_class
        self._typeddict_class = typeddict_class
        self._field_mapping = field_mapping or {}
        self._reverse_mapping = {v: k for k, v in self._field_mapping.items()}
        self._serializers = custom_serializers or {}
        self._deserializers = custom_deserializers or {}
        self._exclude_fields = exclude_fields or set()

        self._default_serializers: dict[type, Callable[[Any], Any]] = {
            datetime: lambda dt: dt.isoformat() if dt else None,
            Enum: lambda e: e.value if e else None,
        }
        self._default_deserializers: dict[str, Callable[[Any, type], Any]] = {
            "datetime": lambda v, _: datetime.fromisoformat(v) if v else None,
        }

    def _get_mapped_field(self, field: str, reverse: bool = False) -> str:
        """获取映射后的字段名。"""
        mapping = self._reverse_mapping if reverse else self._field_mapping
        return mapping.get(field, field)

    def _serialize_value(self, field: str, value: Any) -> Any:
        """序列化单个值。"""
        if field in self._serializers:
            return self._serializers[field](value)
        if value is None:
            return None

        for type_cls, serializer in self._default_serializers.items():
            if isinstance(value, type_cls):
                return serializer(value)

        if isinstance(value, BaseModel):
            return value.model_dump()
        if isinstance(value, list):
            return [self._serialize_value(field, item) for item in value]
        if isinstance(value, dict):
            return {k: self._serialize_value(f"{field}.{k}", v) for k, v in value.items()}
        return value

    def _deserialize_value(self, field: str, value: Any, target_type: type | None = None) -> Any:
        """反序列化单个值。"""
        if field in self._deserializers:
            return self._deserializers[field](value)
        if value is None:
            return None

        if target_type:
            type_name = getattr(target_type, "__name__", str(target_type))
            if type_name in self._default_deserializers:
                return self._default_deserializers[type_name](value, target_type)
            if inspect.isclass(target_type) and issubclass(target_type, Enum):
                return target_type(value)
        return value

    def to_typeddict(self, pydantic_state: PydanticT) -> TypedDictT:
        """将 Pydantic 状态转换为 TypedDict 状态。"""
        result: dict[str, Any] = {}
        for field, value in pydantic_state.model_dump().items():
            if field not in self._exclude_fields:
                target_field = self._get_mapped_field(field)
                result[target_field] = self._serialize_value(field, value)
        return cast(TypedDictT, result)

    def from_typeddict(self, td_state: TypedDictT) -> PydanticT:
        """将 TypedDict 状态转换为 Pydantic 状态。"""
        try:
            type_hints = get_type_hints(self._pydantic_class)
        except Exception:
            type_hints = {}

        data: dict[str, Any] = {}
        for field, value in cast(dict, td_state).items():
            original_field = self._get_mapped_field(field, reverse=True)
            if original_field not in self._exclude_fields:
                target_type = type_hints.get(original_field)
                data[original_field] = self._deserialize_value(original_field, value, target_type)

        return self._pydantic_class(**data)

    def merge_updates(self, base_state: PydanticT, updates: dict[str, Any]) -> PydanticT:
        """将更新合并到现有状态。"""
        current_data = base_state.model_dump()
        for field, value in updates.items():
            original_field = self._get_mapped_field(field, reverse=True)
            if original_field not in self._exclude_fields:
                current_data[original_field] = value
        return self._pydantic_class(**current_data)


class AgentStateConverter(PydanticStateConverter[AgentState, TypedDictT]):
    """专门用于 AgentState 的转换器。"""

    def __init__(
        self,
        pydantic_class: type[AgentState] = AgentState,
        typeddict_class: type[TypedDictT] | None = None,
        **kwargs: Any,
    ):
        default_serializers = {
            "status": lambda s: s.value if isinstance(s, AgentStatus) else s,
            "created_at": lambda dt: dt.isoformat() if dt else None,
            "updated_at": lambda dt: dt.isoformat() if dt else None,
        }
        default_deserializers = {
            "status": lambda v: AgentStatus(v) if v else AgentStatus.IDLE,
            "created_at": lambda v: datetime.fromisoformat(v) if v else datetime.now(),
            "updated_at": lambda v: datetime.fromisoformat(v) if v else datetime.now(),
        }

        custom_serializers = {**default_serializers, **kwargs.pop("custom_serializers", {})}
        custom_deserializers = {**default_deserializers, **kwargs.pop("custom_deserializers", {})}

        super().__init__(
            pydantic_class=pydantic_class,
            typeddict_class=typeddict_class,
            custom_serializers=custom_serializers,
            custom_deserializers=custom_deserializers,
            **kwargs,
        )


# =============================================================================
# LangGraph Agent Adapter
# =============================================================================


class LangGraphAgentAdapter(Agent[StateT], Generic[StateT]):
    """将 LangGraph 编译图包装为旧 Agent API。"""

    @overload
    def __init__(
        self,
        graph: CompiledStateGraph,
        name: str,
        *,
        description: str = ...,
        state_class: type[StateT] | None = ...,
        state_converter: PydanticStateConverter | None = ...,
        input_transformer: Callable[[dict[str, Any]], dict[str, Any]] | None = ...,
        output_transformer: Callable[[dict[str, Any]], StateT] | None = ...,
        config: dict[str, Any] | None = ...,
        max_iterations: int = ...,
    ) -> None: ...

    @overload
    def __init__(
        self,
        agent: Any,
        state_mapping: Callable[[dict], Any] | None = ...,
        result_mapping: Callable[[Any], dict] | None = ...,
    ) -> None: ...

    def __init__(
        self,
        graph_or_agent: Any = None,
        name_or_state_mapping: Any = None,
        result_mapping: Callable[[Any], dict] | None = None,
        *,
        graph: CompiledStateGraph | None = None,
        name: str | None = None,
        description: str = "",
        state_class: type[StateT] | None = None,
        state_converter: PydanticStateConverter | None = None,
        input_transformer: Callable[[dict[str, Any]], dict[str, Any]] | None = None,
        output_transformer: Callable[[dict[str, Any]], StateT] | None = None,
        config: dict[str, Any] | None = None,
        max_iterations: int = 10,
    ):
        if graph is not None:
            self._init_new_api(
                graph,
                name or "langgraph_agent",
                description,
                state_class,
                state_converter,
                input_transformer,
                output_transformer,
                config,
                max_iterations,
            )
        elif isinstance(graph_or_agent, CompiledStateGraph):
            resolved_name = (
                name_or_state_mapping
                if isinstance(name_or_state_mapping, str)
                else "langgraph_agent"
            )
            self._init_new_api(
                graph_or_agent,
                resolved_name,
                description,
                state_class,
                state_converter,
                input_transformer,
                output_transformer,
                config,
                max_iterations,
            )
        else:
            self._init_legacy_api(graph_or_agent, name_or_state_mapping, result_mapping)

    def _init_new_api(
        self,
        graph: CompiledStateGraph,
        name: str,
        description: str,
        state_class: type[StateT] | None,
        state_converter: PydanticStateConverter | None,
        input_transformer: Callable[[dict[str, Any]], dict[str, Any]] | None,
        output_transformer: Callable[[dict[str, Any]], StateT] | None,
        config: dict[str, Any] | None,
        max_iterations: int,
    ) -> None:
        super().__init__(name=name, description=description, max_iterations=max_iterations)
        self._graph = graph
        self._state_class = state_class
        self._state_converter = state_converter
        self._input_transformer = input_transformer
        self._output_transformer = output_transformer
        self._config = config or {}
        self._is_legacy_mode = False

    def _init_legacy_api(
        self,
        agent: Any,
        state_mapping: Callable[[dict], Any] | None,
        result_mapping: Callable[[Any], dict] | None,
    ) -> None:
        _emit_deprecation_warning(
            "LangGraphAgentAdapter(agent, state_mapping, result_mapping)",
            "LangGraphAgentAdapter(graph=graph, name=name, ...)",
        )

        super().__init__(
            name=getattr(agent, "name", "legacy_agent"),
            description=getattr(agent, "description", ""),
            max_iterations=getattr(agent, "max_iterations", 10),
        )

        self._legacy_agent = agent
        self._state_mapping = state_mapping or self._default_state_mapping
        self._result_mapping = result_mapping or self._default_result_mapping
        self._is_legacy_mode = True
        self._graph = None
        self._state_class = None
        self._state_converter = None
        self._input_transformer = None
        self._output_transformer = None
        self._config = {}

    def _default_state_mapping(self, langgraph_state: dict) -> Any:
        return AgentState(
            messages=langgraph_state.get("messages", []),
            context=langgraph_state.get("context", {}),
            metadata=langgraph_state.get("metadata", {}),
        )

    def _default_result_mapping(self, step_result: Any) -> dict:
        updates: dict[str, Any] = {"updated_at": datetime.now().isoformat()}

        if hasattr(step_result, "messages") and step_result.messages:
            updates["messages"] = step_result.messages
        if hasattr(step_result, "output") and step_result.output:
            updates["output"] = step_result.output
        if hasattr(step_result, "error") and step_result.error:
            updates["errors"] = [step_result.error]
        if hasattr(step_result, "done") and step_result.done:
            updates["status"] = AgentStatus.COMPLETED

        return updates

    @property
    def graph(self) -> CompiledStateGraph | None:
        return self._graph

    def _prepare_input(self, **kwargs: Any) -> dict[str, Any]:
        now = datetime.now().isoformat()
        initial_state: dict[str, Any] = {
            "id": str(uuid4()),
            "messages": [],
            "status": "idle",
            "iteration": 0,
            "max_iterations": self.max_iterations,
            "errors": [],
            "context": {},
            "created_at": now,
            "updated_at": now,
        }
        initial_state.update(kwargs)

        if self._input_transformer:
            initial_state = self._input_transformer(initial_state)
        return initial_state

    def _prepare_output(self, result: dict[str, Any]) -> StateT:
        if self._output_transformer:
            return self._output_transformer(result)
        if self._state_converter and self._state_class:
            return self._state_converter.from_typeddict(result)
        if self._state_class:
            try:
                return self._state_class(**result)
            except Exception as e:
                logger.warning(f"Failed to construct state class: {e}")
        return cast(StateT, self._create_default_state(result))

    def _create_default_state(self, result: dict[str, Any]) -> AgentState:
        status_value = result.get("status", "completed")
        try:
            status = AgentStatus(status_value) if isinstance(status_value, str) else status_value
        except ValueError:
            status = AgentStatus.COMPLETED

        return AgentState(
            id=result.get("id", str(uuid4())),
            status=status,
            iteration=result.get("iteration", 0),
            max_iterations=result.get("max_iterations", self.max_iterations),
            messages=result.get("messages", []),
            context=result.get("context", {}),
            errors=result.get("errors", []),
            metadata=result.get("metadata", {}),
        )

    async def run(self, initial_state: StateT | None = None, **kwargs: Any) -> StateT:
        """运行 Agent（使用底层 LangGraph 实现）。"""
        if self._is_legacy_mode:
            if not hasattr(self, "_legacy_agent"):
                raise RuntimeError("Legacy agent not initialized")
            return await self._legacy_agent.run(initial_state, **kwargs)

        if self._graph is None:
            raise RuntimeError("LangGraph not initialized")

        if initial_state is not None:
            input_state = (
                self._state_converter.to_typeddict(initial_state)
                if self._state_converter
                else initial_state.model_dump()
            )
            input_state.update(kwargs)
        else:
            input_state = self._prepare_input(**kwargs)

        config = {**self._config}
        config.setdefault("configurable", {})["thread_id"] = str(uuid4())

        try:
            result = await self._graph.ainvoke(input_state, config)
            return self._prepare_output(result)
        except Exception as e:
            logger.error(f"LangGraph execution failed: {e}")
            error_state = self._create_default_state(
                {"status": "failed", "errors": [str(e)], **kwargs}
            )
            return cast(StateT, error_state)

    async def stream(self, **kwargs: Any):
        """流式运行 Agent。"""
        if self._graph is None:
            raise RuntimeError("LangGraph not initialized")

        input_state = self._prepare_input(**kwargs)
        config = {**self._config}
        config.setdefault("configurable", {})["thread_id"] = str(uuid4())

        async for event in self._graph.astream(input_state, config):
            yield event

    async def invoke(self, state: dict) -> dict:
        """使用 LangGraph 状态调用适配器。"""
        if self._is_legacy_mode:
            try:
                legacy_state = self._state_mapping(state)
                result = await self._legacy_agent.step(legacy_state)
                return self._result_mapping(result)
            except Exception as e:
                logger.error(f"Error in legacy agent adapter: {e}")
                return {
                    "errors": [f"Legacy agent error: {str(e)}"],
                    "updated_at": datetime.now().isoformat(),
                }
        return await self._graph.ainvoke(state)

    def as_node(self) -> Callable[[dict], Any]:
        """获取用于 LangGraph 的节点函数。"""

        async def node(state: dict) -> dict:
            return await self.invoke(state)

        node.__name__ = f"agent_{self.name}"
        return node

    def as_runnable(self) -> Any:
        """获取 LangChain Runnable 包装器。"""
        try:
            from langchain_core.runnables import RunnableLambda
        except ImportError as e:
            raise ImportError("langchain-core is required for as_runnable()") from e
        return RunnableLambda(self.invoke)

    async def step(self, state: StateT) -> StepResult[StateT]:
        """执行单步（LangGraph 适配器不支持单步执行）。"""
        warnings.warn(
            "LangGraphAgentAdapter does not support step-by-step execution. Use run() or stream() instead.",
            UserWarning,
            stacklevel=2,
        )
        return StepResult(state=state, should_stop=True)

    def create_initial_state(self, **kwargs: Any) -> StateT:
        """创建初始状态。"""
        if self._state_class:
            return self._state_class(**kwargs)
        return cast(StateT, AgentState(**kwargs))


# =============================================================================
# Legacy Adapters
# =============================================================================


class LegacyToolAdapter:
    """Adapter to use legacy Tool instances with LangGraph ToolNode."""

    def __init__(self, tool: Any):
        _emit_deprecation_warning(
            "LegacyToolAdapter", "convert_legacy_tool from shared.agent.tools.converters"
        )
        self.tool = tool
        self.name = tool.name
        self.description = tool.description

    async def invoke(self, input_args: dict) -> str:
        from shared.agent.tools.base import ToolInput

        tool_input = ToolInput(context=input_args)

        try:
            result = await self.tool(tool_input)
            if result.is_success:
                return (
                    "Operation completed successfully." if result.data is None else str(result.data)
                )
            return f"Error: {result.error or 'Unknown error'}"
        except Exception as e:
            logger.error(f"Error in legacy tool {self.name}: {e}")
            return f"Error: {str(e)}"


class ExecutorAdapter:
    """Adapter to use ReActExecutor with LangGraph."""

    def __init__(self, executor: Any):
        _emit_deprecation_warning("ExecutorAdapter", "LangGraph StateGraph with create_react_agent")
        self.executor = executor

    async def invoke(self, state: dict) -> dict:
        try:
            messages = state.get("messages", [])
            if messages:
                last_message = messages[-1]
                input_text = (
                    last_message.content if hasattr(last_message, "content") else str(last_message)
                )
            else:
                input_text = state.get("input", "")

            result = await self.executor.run(input_text)
            updates: dict[str, Any] = {"updated_at": datetime.now().isoformat()}

            if hasattr(result, "output"):
                updates["output"] = result.output
                try:
                    from langchain_core.messages import AIMessage

                    updates["messages"] = [AIMessage(content=result.output)]
                except ImportError:
                    pass

            if hasattr(result, "success") and result.success:
                updates["status"] = AgentStatus.COMPLETED
            if hasattr(result, "error") and result.error:
                updates["errors"] = [result.error]

            return updates
        except Exception as e:
            logger.error(f"Error in executor adapter: {e}")
            return {
                "errors": [f"Executor error: {str(e)}"],
                "updated_at": datetime.now().isoformat(),
            }

    def as_node(self) -> Callable[[dict], Any]:
        async def node(state: dict) -> dict:
            return await self.invoke(state)

        node.__name__ = "legacy_executor"
        return node


# =============================================================================
# Legacy Agent to LangGraph Wrapper
# =============================================================================


class LegacyAgentState(TypedDict, total=False):
    """遗留 Agent 包装器的状态类型。"""

    id: str
    messages: list[dict[str, Any]]
    status: str
    iteration: int
    max_iterations: int
    errors: list[str]
    context: dict[str, Any]
    created_at: str
    updated_at: str
    _agent_state: dict[str, Any]
    _step_result: dict[str, Any]


def wrap_legacy_agent(
    agent: Agent[StateT],
    *,
    state_class: type[TypedDict] | None = None,
    checkpointer: Any | None = None,
) -> CompiledStateGraph:
    """将遗留 Agent 包装为 LangGraph 图。"""
    state_type = state_class or LegacyAgentState
    graph = StateGraph(state_type)

    async def initialize_node(state: dict[str, Any]) -> dict[str, Any]:
        now = datetime.now().isoformat()
        context = {k: v for k, v in state.items() if not k.startswith("_")}
        agent_state = agent.create_initial_state(**context)
        agent_state.set_status(AgentStatus.RUNNING)

        return {
            "id": state.get("id", str(uuid4())),
            "status": "running",
            "iteration": 0,
            "max_iterations": agent.max_iterations,
            "errors": [],
            "created_at": state.get("created_at", now),
            "updated_at": now,
            "_agent_state": agent_state.model_dump(),
        }

    async def step_node(state: dict[str, Any]) -> dict[str, Any]:
        agent_state_data = state.get("_agent_state", {})
        try:
            agent_state = AgentState(**agent_state_data)
        except Exception:
            agent_state = agent.create_initial_state(**agent_state_data)

        agent_state.increment_iteration()

        try:
            result = await agent.step(agent_state)
            return {
                "iteration": result.state.iteration,
                "status": result.state.status.value,
                "errors": result.state.errors,
                "updated_at": datetime.now().isoformat(),
                "_agent_state": result.state.model_dump(),
                "_step_result": {
                    "action_taken": result.action_taken,
                    "observation": result.observation,
                    "should_stop": result.should_stop,
                },
            }
        except Exception as e:
            logger.error(f"Agent step failed: {e}")
            agent_state.add_error(str(e))
            agent_state.set_status(AgentStatus.FAILED)
            return {
                "status": "failed",
                "errors": [str(e)],
                "updated_at": datetime.now().isoformat(),
                "_agent_state": agent_state.model_dump(),
            }

    async def finalize_node(state: dict[str, Any]) -> dict[str, Any]:
        agent_state_data = state.get("_agent_state", {})
        try:
            agent_state = AgentState(**agent_state_data)
            await agent.on_run_complete(agent_state)  # type: ignore
        except Exception as e:
            logger.warning(f"on_run_complete hook failed: {e}")

        return {
            "status": state.get("status", "completed"),
            "updated_at": datetime.now().isoformat(),
        }

    def should_continue(state: dict[str, Any]) -> str:
        status = state.get("status", "running")
        iteration = state.get("iteration", 0)
        max_iterations = state.get("max_iterations", 10)
        step_result = state.get("_step_result", {})

        if (
            step_result.get("should_stop", False)
            or status in ("completed", "failed")
            or iteration >= max_iterations
        ):
            return "finalize"
        return "step"

    graph.add_node("initialize", initialize_node)
    graph.add_node("step", step_node)
    graph.add_node("finalize", finalize_node)
    graph.add_edge(START, "initialize")
    graph.add_edge("initialize", "step")
    graph.add_conditional_edges("step", should_continue, {"step": "step", "finalize": "finalize"})
    graph.add_edge("finalize", END)

    compile_kwargs: dict[str, Any] = {}
    if checkpointer:
        compile_kwargs["checkpointer"] = checkpointer
    return graph.compile(**compile_kwargs)


# =============================================================================
# Migration Utilities
# =============================================================================


def migrate_agent_state(legacy_state: Any, target_state_class: type[TypedDictT]) -> TypedDictT:
    """Migrate a legacy AgentState to a LangGraph-compatible state."""
    _emit_deprecation_warning("migrate_agent_state", "direct LangGraph state initialization")

    state_dict: dict[str, Any] = {
        "id": str(getattr(legacy_state, "id", "")),
        "updated_at": datetime.now().isoformat(),
    }

    for attr in ["messages", "context", "metadata"]:
        if hasattr(legacy_state, attr):
            state_dict[attr] = (
                list(getattr(legacy_state, attr))
                if attr == "messages"
                else dict(getattr(legacy_state, attr))
            )

    if hasattr(legacy_state, "errors"):
        state_dict["errors"] = list(legacy_state.errors)
    elif hasattr(legacy_state, "error") and legacy_state.error:
        state_dict["errors"] = [legacy_state.error]
    else:
        state_dict["errors"] = []

    return cast(TypedDictT, state_dict)


def create_migration_graph(
    legacy_agent: Any,
    state_class: type[TypedDictT],
    checkpointer: Any | None = None,
) -> Any:
    """Create a LangGraph that wraps a legacy agent for gradual migration."""
    _emit_deprecation_warning("create_migration_graph", "wrap_legacy_agent or PhaseMachineBuilder")
    return wrap_legacy_agent(legacy_agent, state_class=state_class, checkpointer=checkpointer)


def create_adapter_from_graph_builder(
    graph_builder: Callable[..., CompiledStateGraph],
    name: str,
    *,
    state_class: type[StateT] | None = None,
    **adapter_kwargs: Any,
) -> Callable[..., LangGraphAgentAdapter[StateT]]:
    """从图构建函数创建适配器工厂。"""

    def factory(*args: Any, **kwargs: Any) -> LangGraphAgentAdapter[StateT]:
        graph = graph_builder(*args, **kwargs)
        return LangGraphAgentAdapter(
            graph=graph, name=name, state_class=state_class, **adapter_kwargs
        )

    return factory


def migrate_agent_to_langgraph(
    agent_class: type[Agent[StateT]],
) -> type[LangGraphAgentAdapter[StateT]]:
    """生成将遗留 Agent 类迁移到 LangGraph 的适配器类。"""

    class MigratedAgent(LangGraphAgentAdapter[StateT]):
        def __init__(self, *args: Any, **kwargs: Any):
            original_agent = agent_class(*args, **kwargs)
            graph = wrap_legacy_agent(original_agent)
            super().__init__(
                graph=graph,
                name=original_agent.name,
                description=original_agent.description,
                max_iterations=original_agent.max_iterations,
            )
            self._original_agent = original_agent

        @property
        def tools(self) -> list[Any]:
            return self._original_agent.tools

        @property
        def memory(self) -> Any | None:
            return self._original_agent.memory

    MigratedAgent.__name__ = f"Migrated{agent_class.__name__}"
    MigratedAgent.__doc__ = f"LangGraph-migrated version of {agent_class.__name__}.\n\nOriginal: {agent_class.__doc__ or 'N/A'}"
    return MigratedAgent


# =============================================================================
# Exports
# =============================================================================

__all__ = [
    "deprecated_agent",
    "deprecated_method",
    "PydanticStateConverter",
    "AgentStateConverter",
    "LangGraphAgentAdapter",
    "LegacyToolAdapter",
    "ExecutorAdapter",
    "wrap_legacy_agent",
    "LegacyAgentState",
    "migrate_agent_state",
    "create_migration_graph",
    "create_adapter_from_graph_builder",
    "migrate_agent_to_langgraph",
]
