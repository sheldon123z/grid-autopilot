"""
向后兼容适配层

本模块提供兼容层，允许：
1. 将新的 LangGraph 图包装为旧的 Agent API (LangGraphAgentAdapter)
2. 将旧的 Agent 实现包装为 LangGraph 图 (wrap_legacy_agent)
3. Pydantic 状态与 TypedDict 状态之间的双向转换 (PydanticStateConverter)
4. 弃用警告装饰器

这使得现有使用 `Agent.run()` API 的代码可以继续工作，同时底层逐步迁移到 LangGraph。

Example:
    # 方式 1: 将新 LangGraph 图包装为旧 API
    from shared.agent.compat import LangGraphAgentAdapter

    graph = create_diagnosis_graph(llm_provider)
    adapter = LangGraphAgentAdapter(graph, name="diagnoser")

    # 使用旧 API
    state = await adapter.run(
        incident_id="INC-001",
        alarms=[AlarmInfo(...)]
    )

    # 方式 2: 将旧 Agent 包装为 LangGraph 图
    from shared.agent.compat import wrap_legacy_agent

    legacy_agent = MyLegacyAgent(...)
    graph = wrap_legacy_agent(legacy_agent)
    result = await graph.ainvoke({"goal": "..."})

Deprecation Warnings:
    This module will emit DeprecationWarning when legacy APIs are used.
    To see these warnings, run Python with -W default or set:
    warnings.filterwarnings("default", category=DeprecationWarning)
"""

from __future__ import annotations

import asyncio
import functools
import inspect
import logging
import warnings
from datetime import datetime
from enum import Enum
from typing import (
    Any,
    Callable,
    Generic,
    Optional,
    Type,
    TypeVar,
    Union,
    cast,
    get_type_hints,
    overload,
)
from uuid import uuid4

from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph
from pydantic import BaseModel
from typing_extensions import ParamSpec, TypedDict

from shared.agent.base import Agent, AgentState, AgentStatus, StepResult

logger = logging.getLogger(__name__)

# Type variables
StateT = TypeVar("StateT", bound=AgentState)
PydanticT = TypeVar("PydanticT", bound=BaseModel)
TypedDictT = TypeVar("TypedDictT", bound=TypedDict)
P = ParamSpec("P")
R = TypeVar("R")
T = TypeVar("T")


# =============================================================================
# Deprecation Decorators
# =============================================================================


def _emit_deprecation_warning(
    old_api: str,
    new_api: str,
    version: str = "2.0.0",
) -> None:
    """Emit a deprecation warning for legacy API usage.

    Args:
        old_api: Name of the deprecated API.
        new_api: Name of the replacement API.
        version: Version when the API will be removed.
    """
    warnings.warn(
        f"{old_api} is deprecated and will be removed in version {version}. "
        f"Use {new_api} instead. See migration guide at docs/migration.md",
        DeprecationWarning,
        stacklevel=3,
    )


def deprecated_agent(
    cls: Optional[Type[T]] = None,
    *,
    message: Optional[str] = None,
    replacement: Optional[str] = None,
    version: Optional[str] = None,
) -> Union[Type[T], Callable[[Type[T]], Type[T]]]:
    """
    为遗留 Agent 类添加弃用警告。

    当实例化被装饰的类时，会发出 DeprecationWarning。

    Args:
        cls: 要装饰的类（直接装饰时）
        message: 自定义弃用消息
        replacement: 推荐的替代实现
        version: 预计移除的版本

    Returns:
        装饰后的类

    Example:
        @deprecated_agent(replacement="DiagnosisGraphV2", version="2.0.0")
        class DiagnosisAgent(Agent):
            ...
    """

    def decorator(klass: Type[T]) -> Type[T]:
        original_init = klass.__init__

        @functools.wraps(original_init)
        def new_init(self: Any, *args: Any, **kwargs: Any) -> None:
            # 构建警告消息
            warning_parts = [f"Class '{klass.__name__}' is deprecated."]

            if message:
                warning_parts.append(message)
            if replacement:
                warning_parts.append(f"Use '{replacement}' instead.")
            if version:
                warning_parts.append(f"Will be removed in version {version}.")

            warning_msg = " ".join(warning_parts)

            warnings.warn(warning_msg, DeprecationWarning, stacklevel=2)
            original_init(self, *args, **kwargs)

        klass.__init__ = new_init  # type: ignore
        return klass

    if cls is not None:
        # 直接装饰: @deprecated_agent
        return decorator(cls)
    else:
        # 带参数装饰: @deprecated_agent(...)
        return decorator


def deprecated_method(
    message: Optional[str] = None,
    *,
    replacement: Optional[str] = None,
    version: Optional[str] = None,
) -> Callable[[Callable[P, R]], Callable[P, R]]:
    """
    为遗留方法添加弃用警告。

    当调用被装饰的方法时，会发出 DeprecationWarning。

    Args:
        message: 自定义弃用消息
        replacement: 推荐的替代方法
        version: 预计移除的版本

    Returns:
        装饰器函数

    Example:
        class MyAgent(Agent):
            @deprecated_method(replacement="execute_v2", version="2.0.0")
            async def execute(self, ...):
                ...
    """

    def decorator(func: Callable[P, R]) -> Callable[P, R]:
        @functools.wraps(func)
        def wrapper(*args: P.args, **kwargs: P.kwargs) -> R:
            # 构建警告消息
            warning_parts = [f"Method '{func.__name__}' is deprecated."]

            if message:
                warning_parts.append(message)
            if replacement:
                warning_parts.append(f"Use '{replacement}' instead.")
            if version:
                warning_parts.append(f"Will be removed in version {version}.")

            warning_msg = " ".join(warning_parts)

            warnings.warn(warning_msg, DeprecationWarning, stacklevel=2)
            return func(*args, **kwargs)

        @functools.wraps(func)
        async def async_wrapper(*args: P.args, **kwargs: P.kwargs) -> R:
            # 构建警告消息
            warning_parts = [f"Method '{func.__name__}' is deprecated."]

            if message:
                warning_parts.append(message)
            if replacement:
                warning_parts.append(f"Use '{replacement}' instead.")
            if version:
                warning_parts.append(f"Will be removed in version {version}.")

            warning_msg = " ".join(warning_parts)

            warnings.warn(warning_msg, DeprecationWarning, stacklevel=2)
            return await func(*args, **kwargs)  # type: ignore

        if asyncio.iscoroutinefunction(func):
            return async_wrapper  # type: ignore
        return wrapper

    return decorator


# =============================================================================
# State Converters
# =============================================================================


class PydanticStateConverter(Generic[PydanticT, TypedDictT]):
    """
    Pydantic 状态与 TypedDict 状态之间的双向转换器。

    用于在旧的 Pydantic-based AgentState 和新的 TypedDict-based
    LangGraph 状态之间进行转换。

    Type Parameters:
        PydanticT: Pydantic BaseModel 子类（旧 Agent 状态）
        TypedDictT: TypedDict 子类（LangGraph 状态）

    Example:
        class LegacyState(AgentState):
            diagnosis_result: Optional[dict] = None

        class NewState(TypedDict):
            id: str
            status: str
            diagnosis_result: Optional[dict]

        converter = PydanticStateConverter(LegacyState, NewState)

        # 转换为 TypedDict
        td_state = converter.to_typeddict(legacy_state)

        # 转换回 Pydantic
        pydantic_state = converter.from_typeddict(td_state)
    """

    def __init__(
        self,
        pydantic_class: Type[PydanticT],
        typeddict_class: Optional[Type[TypedDictT]] = None,
        *,
        field_mapping: Optional[dict[str, str]] = None,
        custom_serializers: Optional[dict[str, Callable[[Any], Any]]] = None,
        custom_deserializers: Optional[dict[str, Callable[[Any], Any]]] = None,
        exclude_fields: Optional[set[str]] = None,
    ):
        """
        初始化转换器。

        Args:
            pydantic_class: Pydantic 模型类
            typeddict_class: TypedDict 类（可选，用于类型检查）
            field_mapping: 字段名映射 {pydantic_field: typeddict_field}
            custom_serializers: 自定义序列化函数 {field: serializer}
            custom_deserializers: 自定义反序列化函数 {field: deserializer}
            exclude_fields: 要排除的字段集合
        """
        self._pydantic_class = pydantic_class
        self._typeddict_class = typeddict_class
        self._field_mapping = field_mapping or {}
        self._reverse_mapping = {v: k for k, v in self._field_mapping.items()}
        self._serializers = custom_serializers or {}
        self._deserializers = custom_deserializers or {}
        self._exclude_fields = exclude_fields or set()

        # 默认序列化器
        self._default_serializers: dict[type, Callable[[Any], Any]] = {
            datetime: lambda dt: dt.isoformat() if dt else None,
            Enum: lambda e: e.value if e else None,
        }

        # 默认反序列化器
        self._default_deserializers: dict[str, Callable[[Any, Type], Any]] = {
            "datetime": lambda v, _: datetime.fromisoformat(v) if v else None,
        }

    def _get_mapped_field(self, field: str, reverse: bool = False) -> str:
        """获取映射后的字段名。"""
        if reverse:
            return self._reverse_mapping.get(field, field)
        return self._field_mapping.get(field, field)

    def _serialize_value(self, field: str, value: Any) -> Any:
        """序列化单个值。"""
        # 优先使用自定义序列化器
        if field in self._serializers:
            return self._serializers[field](value)

        # 使用默认序列化器
        if value is None:
            return None

        for type_cls, serializer in self._default_serializers.items():
            if isinstance(value, type_cls):
                return serializer(value)

        # 处理 Pydantic 模型
        if isinstance(value, BaseModel):
            return value.model_dump()

        # 处理列表
        if isinstance(value, list):
            return [self._serialize_value(field, item) for item in value]

        # 处理字典
        if isinstance(value, dict):
            return {
                k: self._serialize_value(f"{field}.{k}", v) for k, v in value.items()
            }

        return value

    def _deserialize_value(
        self,
        field: str,
        value: Any,
        target_type: Optional[Type] = None,
    ) -> Any:
        """反序列化单个值。"""
        # 优先使用自定义反序列化器
        if field in self._deserializers:
            return self._deserializers[field](value)

        if value is None:
            return None

        # 使用默认反序列化器（基于目标类型）
        if target_type:
            type_name = getattr(target_type, "__name__", str(target_type))
            if type_name in self._default_deserializers:
                return self._default_deserializers[type_name](value, target_type)

            # 处理枚举类型
            if inspect.isclass(target_type) and issubclass(target_type, Enum):
                return target_type(value)

        return value

    def to_typeddict(self, pydantic_state: PydanticT) -> TypedDictT:
        """
        将 Pydantic 状态转换为 TypedDict 状态。

        Args:
            pydantic_state: Pydantic 模型实例

        Returns:
            TypedDict 兼容的字典

        Example:
            legacy_state = LegacyState(id="123", status=AgentStatus.RUNNING)
            td_state = converter.to_typeddict(legacy_state)
            # {'id': '123', 'status': 'running', ...}
        """
        result: dict[str, Any] = {}

        # 使用 model_dump 获取所有字段
        data = pydantic_state.model_dump()

        for field, value in data.items():
            # 跳过排除的字段
            if field in self._exclude_fields:
                continue

            # 获取映射后的字段名
            target_field = self._get_mapped_field(field)

            # 序列化值
            serialized_value = self._serialize_value(field, value)

            result[target_field] = serialized_value

        return cast(TypedDictT, result)

    def from_typeddict(self, td_state: TypedDictT) -> PydanticT:
        """
        将 TypedDict 状态转换为 Pydantic 状态。

        Args:
            td_state: TypedDict 兼容的字典

        Returns:
            Pydantic 模型实例

        Example:
            td_state = {'id': '123', 'status': 'running', ...}
            legacy_state = converter.from_typeddict(td_state)
            # LegacyState(id='123', status=AgentStatus.RUNNING, ...)
        """
        data: dict[str, Any] = {}

        # 获取 Pydantic 模型的字段类型
        try:
            type_hints = get_type_hints(self._pydantic_class)
        except Exception:
            type_hints = {}

        for field, value in cast(dict, td_state).items():
            # 获取原始字段名
            original_field = self._get_mapped_field(field, reverse=True)

            # 跳过排除的字段
            if original_field in self._exclude_fields:
                continue

            # 获取目标类型
            target_type = type_hints.get(original_field)

            # 反序列化值
            deserialized_value = self._deserialize_value(
                original_field, value, target_type
            )

            data[original_field] = deserialized_value

        return self._pydantic_class(**data)

    def merge_updates(
        self,
        base_state: PydanticT,
        updates: dict[str, Any],
    ) -> PydanticT:
        """
        将更新合并到现有状态。

        Args:
            base_state: 基础状态
            updates: 要合并的更新字典

        Returns:
            更新后的 Pydantic 状态
        """
        current_data = base_state.model_dump()

        for field, value in updates.items():
            original_field = self._get_mapped_field(field, reverse=True)
            if original_field not in self._exclude_fields:
                current_data[original_field] = value

        return self._pydantic_class(**current_data)


class AgentStateConverter(PydanticStateConverter[AgentState, TypedDictT]):
    """
    专门用于 AgentState 的转换器。

    预配置了 AgentState 的标准字段序列化。

    Example:
        converter = AgentStateConverter(MyAgentState)
        td_state = converter.to_typeddict(agent_state)
    """

    def __init__(
        self,
        pydantic_class: Type[AgentState] = AgentState,
        typeddict_class: Optional[Type[TypedDictT]] = None,
        **kwargs: Any,
    ):
        # 预配置 AgentState 的序列化器
        default_serializers = {
            "status": lambda s: s.value if isinstance(s, AgentStatus) else s,
            "created_at": lambda dt: dt.isoformat() if dt else None,
            "updated_at": lambda dt: dt.isoformat() if dt else None,
        }

        # 预配置反序列化器
        default_deserializers = {
            "status": lambda v: AgentStatus(v) if v else AgentStatus.IDLE,
            "created_at": lambda v: datetime.fromisoformat(v)
            if v
            else datetime.now(),
            "updated_at": lambda v: datetime.fromisoformat(v)
            if v
            else datetime.now(),
        }

        # 合并用户提供的序列化器
        custom_serializers = {
            **default_serializers,
            **kwargs.pop("custom_serializers", {}),
        }
        custom_deserializers = {
            **default_deserializers,
            **kwargs.pop("custom_deserializers", {}),
        }

        super().__init__(
            pydantic_class=pydantic_class,
            typeddict_class=typeddict_class,
            custom_serializers=custom_serializers,
            custom_deserializers=custom_deserializers,
            **kwargs,
        )


# =============================================================================
# LangGraph Agent Adapter (New Version)
# =============================================================================


class LangGraphAgentAdapter(Agent[StateT], Generic[StateT]):
    """
    将 LangGraph 编译图包装为旧 Agent API。

    这允许使用新的 LangGraph 实现，同时保持与现有 Agent.run() API 的兼容性。

    Type Parameters:
        StateT: 返回的 AgentState 子类类型

    Attributes:
        graph: 编译后的 LangGraph StateGraph
        name: Agent 名称
        state_converter: 可选的状态转换器

    Example:
        from shared.agent.compat import LangGraphAgentAdapter

        # 创建 LangGraph 图
        graph = create_diagnosis_graph(llm_provider)

        # 包装为旧 API
        adapter = LangGraphAgentAdapter(
            graph=graph,
            name="diagnoser",
            state_class=DiagnosisState,  # 可选
        )

        # 使用旧 API
        state = await adapter.run(
            incident_id="INC-001",
            alarms=[...]
        )
        print(state.diagnosis_result)
    """

    @overload
    def __init__(
        self,
        graph: CompiledStateGraph,
        name: str,
        *,
        description: str = ...,
        state_class: Optional[Type[StateT]] = ...,
        state_converter: Optional[PydanticStateConverter] = ...,
        input_transformer: Optional[Callable[[dict[str, Any]], dict[str, Any]]] = ...,
        output_transformer: Optional[Callable[[dict[str, Any]], StateT]] = ...,
        config: Optional[dict[str, Any]] = ...,
        max_iterations: int = ...,
    ) -> None: ...

    @overload
    def __init__(
        self,
        agent: Any,
        state_mapping: Optional[Callable[[dict], Any]] = ...,
        result_mapping: Optional[Callable[[Any], dict]] = ...,
    ) -> None: ...

    def __init__(
        self,
        graph_or_agent: Any = None,
        name_or_state_mapping: Any = None,
        result_mapping: Optional[Callable[[Any], dict]] = None,
        *,
        # New API parameters
        graph: Optional[CompiledStateGraph] = None,
        name: Optional[str] = None,
        description: str = "",
        state_class: Optional[Type[StateT]] = None,
        state_converter: Optional[PydanticStateConverter] = None,
        input_transformer: Optional[
            Callable[[dict[str, Any]], dict[str, Any]]
        ] = None,
        output_transformer: Optional[Callable[[dict[str, Any]], StateT]] = None,
        config: Optional[dict[str, Any]] = None,
        max_iterations: int = 10,
    ):
        """
        初始化适配器。

        支持两种初始化方式:
        1. 新 API: LangGraphAgentAdapter(graph=graph, name="name", ...)
        2. 旧 API: LangGraphAgentAdapter(agent, state_mapping, result_mapping)

        Args:
            graph: 编译后的 LangGraph StateGraph
            name: Agent 名称
            description: Agent 描述
            state_class: 可选的状态类，用于输出转换
            state_converter: 可选的状态转换器
            input_transformer: 自定义输入转换函数
            output_transformer: 自定义输出转换函数
            config: LangGraph 运行配置
            max_iterations: 最大迭代次数（仅用于兼容性）
        """
        # 检测使用的是新 API 还是旧 API
        if graph is not None:
            # 新 API: 使用命名参数
            self._init_new_api(
                graph=graph,
                name=name or "langgraph_agent",
                description=description,
                state_class=state_class,
                state_converter=state_converter,
                input_transformer=input_transformer,
                output_transformer=output_transformer,
                config=config,
                max_iterations=max_iterations,
            )
        elif isinstance(graph_or_agent, CompiledStateGraph):
            # 新 API: 第一个位置参数是 graph
            self._init_new_api(
                graph=graph_or_agent,
                name=name_or_state_mapping
                if isinstance(name_or_state_mapping, str)
                else "langgraph_agent",
                description=description,
                state_class=state_class,
                state_converter=state_converter,
                input_transformer=input_transformer,
                output_transformer=output_transformer,
                config=config,
                max_iterations=max_iterations,
            )
        else:
            # 旧 API: 包装遗留 Agent
            self._init_legacy_api(
                agent=graph_or_agent,
                state_mapping=name_or_state_mapping,
                result_mapping=result_mapping,
            )

    def _init_new_api(
        self,
        graph: CompiledStateGraph,
        name: str,
        description: str,
        state_class: Optional[Type[StateT]],
        state_converter: Optional[PydanticStateConverter],
        input_transformer: Optional[Callable[[dict[str, Any]], dict[str, Any]]],
        output_transformer: Optional[Callable[[dict[str, Any]], StateT]],
        config: Optional[dict[str, Any]],
        max_iterations: int,
    ) -> None:
        """使用新 API 初始化。"""
        super().__init__(
            name=name,
            description=description,
            max_iterations=max_iterations,
        )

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
        state_mapping: Optional[Callable[[dict], Any]],
        result_mapping: Optional[Callable[[Any], dict]],
    ) -> None:
        """使用旧 API 初始化（向后兼容）。"""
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
        """Default mapping from LangGraph state to legacy AgentState."""
        return AgentState(
            messages=langgraph_state.get("messages", []),
            context=langgraph_state.get("context", {}),
            metadata=langgraph_state.get("metadata", {}),
        )

    def _default_result_mapping(self, step_result: Any) -> dict:
        """Default mapping from StepResult to LangGraph state updates."""
        updates = {
            "updated_at": datetime.now().isoformat(),
        }

        if hasattr(step_result, "messages") and step_result.messages:
            updates["messages"] = step_result.messages

        if hasattr(step_result, "output") and step_result.output:
            updates["output"] = step_result.output

        if hasattr(step_result, "error") and step_result.error:
            updates["errors"] = [step_result.error]

        if hasattr(step_result, "done"):
            if step_result.done:
                updates["status"] = AgentStatus.COMPLETED

        return updates

    @property
    def graph(self) -> Optional[CompiledStateGraph]:
        """获取底层的 LangGraph 图。"""
        return self._graph

    def _prepare_input(self, **kwargs: Any) -> dict[str, Any]:
        """
        准备 LangGraph 输入状态。

        Args:
            **kwargs: 输入参数

        Returns:
            LangGraph 初始状态字典
        """
        # 基础状态字段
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

        # 合并用户提供的参数
        initial_state.update(kwargs)

        # 应用自定义输入转换
        if self._input_transformer:
            initial_state = self._input_transformer(initial_state)

        return initial_state

    def _prepare_output(self, result: dict[str, Any]) -> StateT:
        """
        将 LangGraph 输出转换为 AgentState。

        Args:
            result: LangGraph 输出状态

        Returns:
            AgentState 实例
        """
        # 应用自定义输出转换
        if self._output_transformer:
            return self._output_transformer(result)

        # 使用状态转换器
        if self._state_converter and self._state_class:
            return self._state_converter.from_typeddict(result)

        # 使用状态类直接构造
        if self._state_class:
            try:
                return self._state_class(**result)
            except Exception as e:
                logger.warning(f"Failed to construct state class: {e}")

        # 回退：创建基础 AgentState
        return cast(StateT, self._create_default_state(result))

    def _create_default_state(self, result: dict[str, Any]) -> AgentState:
        """
        创建默认的 AgentState。

        Args:
            result: LangGraph 输出

        Returns:
            AgentState 实例
        """
        # 提取标准字段
        status_value = result.get("status", "completed")
        if isinstance(status_value, str):
            try:
                status = AgentStatus(status_value)
            except ValueError:
                status = AgentStatus.COMPLETED
        else:
            status = status_value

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

    async def run(
        self,
        initial_state: Optional[StateT] = None,
        **kwargs: Any,
    ) -> StateT:
        """
        运行 Agent（使用底层 LangGraph 实现）。

        此方法保持与旧 Agent.run() API 的兼容性，但实际使用
        LangGraph 图执行。

        Args:
            initial_state: 可选的初始状态（如果提供，将转换为 TypedDict）
            **kwargs: 传递给 LangGraph 的参数

        Returns:
            执行完成后的状态

        Example:
            result = await adapter.run(
                incident_id="INC-001",
                alarms=[...],
            )
        """
        # 如果是遗留模式，使用旧的执行路径
        if self._is_legacy_mode:
            return await self._run_legacy(initial_state, **kwargs)

        # 新模式：使用 LangGraph
        return await self._run_langgraph(initial_state, **kwargs)

    async def _run_legacy(
        self,
        initial_state: Optional[StateT] = None,
        **kwargs: Any,
    ) -> StateT:
        """使用旧 API 运行 Agent。"""
        if not hasattr(self, "_legacy_agent"):
            raise RuntimeError("Legacy agent not initialized")

        return await self._legacy_agent.run(initial_state, **kwargs)

    async def _run_langgraph(
        self,
        initial_state: Optional[StateT] = None,
        **kwargs: Any,
    ) -> StateT:
        """使用 LangGraph 运行 Agent。"""
        if self._graph is None:
            raise RuntimeError("LangGraph not initialized")

        # 准备输入
        if initial_state is not None:
            # 如果有转换器，使用它
            if self._state_converter:
                input_state = self._state_converter.to_typeddict(initial_state)
            else:
                input_state = initial_state.model_dump()
            # 合并额外参数
            input_state.update(kwargs)
        else:
            input_state = self._prepare_input(**kwargs)

        # 准备配置
        config = {**self._config}
        if "configurable" not in config:
            config["configurable"] = {}
        config["configurable"]["thread_id"] = str(uuid4())

        try:
            # 调用 LangGraph
            result = await self._graph.ainvoke(input_state, config)

            # 转换输出
            return self._prepare_output(result)

        except Exception as e:
            logger.error(f"LangGraph execution failed: {e}")
            # 创建失败状态
            error_state = self._create_default_state(
                {
                    "status": "failed",
                    "errors": [str(e)],
                    **kwargs,
                }
            )
            return cast(StateT, error_state)

    async def stream(
        self,
        **kwargs: Any,
    ):
        """
        流式运行 Agent。

        Yields:
            每个节点的状态更新

        Example:
            async for update in adapter.stream(incident_id="INC-001"):
                print(f"Node: {update.get('__node__')}")
        """
        if self._graph is None:
            raise RuntimeError("LangGraph not initialized")

        input_state = self._prepare_input(**kwargs)

        config = {**self._config}
        if "configurable" not in config:
            config["configurable"] = {}
        config["configurable"]["thread_id"] = str(uuid4())

        async for event in self._graph.astream(input_state, config):
            yield event

    async def invoke(self, state: dict) -> dict:
        """
        使用 LangGraph 状态调用适配器（旧 API 兼容）。

        Args:
            state: The LangGraph state dict.

        Returns:
            Dict of state updates for LangGraph.
        """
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
        else:
            # 新 API：直接运行图
            result = await self._graph.ainvoke(state)
            return result

    def as_node(self) -> Callable[[dict], Any]:
        """
        获取用于 LangGraph 的节点函数。

        Returns:
            An async function suitable for use as a LangGraph node.

        Example:
            graph.add_node("my_agent", adapter.as_node())
        """

        async def node(state: dict) -> dict:
            return await self.invoke(state)

        node.__name__ = f"agent_{self.name}"
        return node

    def as_runnable(self) -> Any:
        """
        获取 LangChain Runnable 包装器。

        Returns:
            A RunnableLambda wrapping the agent.

        Raises:
            ImportError: If langchain_core is not available.
        """
        try:
            from langchain_core.runnables import RunnableLambda
        except ImportError as e:
            raise ImportError(
                "langchain-core is required for as_runnable(). "
                "Install with: pip install langchain-core"
            ) from e

        return RunnableLambda(self.invoke)

    async def step(self, state: StateT) -> StepResult[StateT]:
        """
        执行单步（LangGraph 适配器不支持单步执行）。

        此方法仅为满足 Agent 抽象类要求而存在。
        LangGraph 使用节点模型，不适用传统的 step 模式。

        Args:
            state: 当前状态

        Returns:
            StepResult（标记为完成）

        Raises:
            NotImplementedError: 如果尝试使用单步模式
        """
        warnings.warn(
            "LangGraphAgentAdapter does not support step-by-step execution. "
            "Use run() or stream() instead.",
            UserWarning,
            stacklevel=2,
        )
        return StepResult(state=state, should_stop=True)

    def create_initial_state(self, **kwargs: Any) -> StateT:
        """
        创建初始状态。

        Args:
            **kwargs: 状态初始化参数

        Returns:
            初始状态实例
        """
        if self._state_class:
            return self._state_class(**kwargs)
        return cast(StateT, AgentState(**kwargs))


# =============================================================================
# Legacy Adapters (Backward Compatibility)
# =============================================================================


class LegacyToolAdapter:
    """Adapter to use legacy Tool instances with LangGraph ToolNode.

    This adapter is a simpler alternative to the full converter in
    shared.agent.tools.converters. Use this for quick integration
    without full LangChain dependency.

    Example:
        adapter = LegacyToolAdapter(my_legacy_tool)
        result = await adapter.invoke({"query": "test"})
    """

    def __init__(self, tool: Any):
        """Initialize the adapter.

        Args:
            tool: The legacy Tool instance to wrap.
        """
        _emit_deprecation_warning(
            "LegacyToolAdapter",
            "convert_legacy_tool from shared.agent.tools.converters",
        )

        self.tool = tool
        self.name = tool.name
        self.description = tool.description

    async def invoke(self, input_args: dict) -> str:
        """Invoke the legacy tool.

        Args:
            input_args: Tool input arguments.

        Returns:
            String result of tool execution.
        """
        from shared.agent.tools.base import ToolInput

        tool_input = ToolInput(context=input_args)

        try:
            result = await self.tool(tool_input)

            if result.is_success:
                if result.data is None:
                    return "Operation completed successfully."
                return str(result.data)
            else:
                return f"Error: {result.error or 'Unknown error'}"

        except Exception as e:
            logger.error(f"Error in legacy tool {self.name}: {e}")
            return f"Error: {str(e)}"


class ExecutorAdapter:
    """Adapter to use ReActExecutor with LangGraph.

    This allows existing ReActExecutor-based code to work with
    LangGraph while transitioning to native LangGraph patterns.

    Example:
        executor = ReActExecutor(agent, tools)
        adapter = ExecutorAdapter(executor)

        # Use with LangGraph
        graph = StateGraph(MyState)
        graph.add_node("executor", adapter.as_node())
    """

    def __init__(self, executor: Any):
        """Initialize the adapter.

        Args:
            executor: The ReActExecutor instance to wrap.
        """
        _emit_deprecation_warning(
            "ExecutorAdapter",
            "LangGraph StateGraph with create_react_agent",
        )

        self.executor = executor

    async def invoke(self, state: dict) -> dict:
        """Invoke the executor with LangGraph state.

        Args:
            state: The LangGraph state dict.

        Returns:
            Dict of state updates for LangGraph.
        """
        try:
            # Extract input from state
            messages = state.get("messages", [])
            if messages:
                # Get the last user message as input
                last_message = messages[-1]
                if hasattr(last_message, "content"):
                    input_text = last_message.content
                else:
                    input_text = str(last_message)
            else:
                input_text = state.get("input", "")

            # Run the executor
            result = await self.executor.run(input_text)

            # Map result to state updates
            updates = {
                "updated_at": datetime.now().isoformat(),
            }

            if hasattr(result, "output"):
                updates["output"] = result.output
                # Add as assistant message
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
        """Get a node function for use with LangGraph.

        Returns:
            An async function suitable for use as a LangGraph node.
        """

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
    # Agent 特定字段
    _agent_state: dict[str, Any]
    _step_result: dict[str, Any]


def wrap_legacy_agent(
    agent: Agent[StateT],
    *,
    state_class: Optional[Type[TypedDict]] = None,
    checkpointer: Optional[Any] = None,
) -> CompiledStateGraph:
    """
    将遗留 Agent 包装为 LangGraph 图。

    这允许将现有的 Agent 实现集成到 LangGraph 工作流中。

    Args:
        agent: 要包装的 Agent 实例
        state_class: 可选的自定义状态类
        checkpointer: 可选的检查点存储

    Returns:
        编译后的 LangGraph StateGraph

    Example:
        legacy_agent = MyLegacyAgent(name="legacy")
        graph = wrap_legacy_agent(legacy_agent)

        result = await graph.ainvoke({
            "goal": "Complete the task",
            "context": {...}
        })
    """
    # 使用提供的状态类或默认
    state_type = state_class or LegacyAgentState

    # 创建图
    graph = StateGraph(state_type)

    async def initialize_node(state: dict[str, Any]) -> dict[str, Any]:
        """初始化节点：创建 Agent 初始状态。"""
        now = datetime.now().isoformat()

        # 提取上下文
        context = {k: v for k, v in state.items() if not k.startswith("_")}

        # 创建 Agent 初始状态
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
        """步骤节点：执行 Agent 的一个步骤。"""
        # 恢复 Agent 状态
        agent_state_data = state.get("_agent_state", {})

        # 重建状态（这里需要知道具体的状态类型）
        # 暂时使用 AgentState 作为默认
        try:
            agent_state = AgentState(**agent_state_data)
        except Exception:
            agent_state = agent.create_initial_state(**agent_state_data)

        # 增加迭代计数
        agent_state.increment_iteration()

        try:
            # 执行步骤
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
        """完成节点：清理并返回最终状态。"""
        agent_state_data = state.get("_agent_state", {})
        status = state.get("status", "completed")

        # 调用 Agent 的完成钩子
        try:
            agent_state = AgentState(**agent_state_data)
            await agent.on_run_complete(agent_state)  # type: ignore
        except Exception as e:
            logger.warning(f"on_run_complete hook failed: {e}")

        return {
            "status": status,
            "updated_at": datetime.now().isoformat(),
        }

    def should_continue(state: dict[str, Any]) -> str:
        """判断是否应该继续执行。"""
        status = state.get("status", "running")
        iteration = state.get("iteration", 0)
        max_iterations = state.get("max_iterations", 10)

        # 检查步骤结果
        step_result = state.get("_step_result", {})
        if step_result.get("should_stop", False):
            return "finalize"

        # 检查状态
        if status in ("completed", "failed"):
            return "finalize"

        # 检查迭代限制
        if iteration >= max_iterations:
            return "finalize"

        # 继续执行
        return "step"

    # 添加节点
    graph.add_node("initialize", initialize_node)
    graph.add_node("step", step_node)
    graph.add_node("finalize", finalize_node)

    # 添加边
    graph.add_edge(START, "initialize")
    graph.add_edge("initialize", "step")
    graph.add_conditional_edges(
        "step",
        should_continue,
        {
            "step": "step",
            "finalize": "finalize",
        },
    )
    graph.add_edge("finalize", END)

    # 编译
    compile_kwargs: dict[str, Any] = {}
    if checkpointer:
        compile_kwargs["checkpointer"] = checkpointer

    return graph.compile(**compile_kwargs)


# =============================================================================
# Utility Functions
# =============================================================================


def migrate_agent_state(
    legacy_state: Any,
    target_state_class: Type[TypedDictT],
) -> TypedDictT:
    """Migrate a legacy AgentState to a LangGraph-compatible state.

    Args:
        legacy_state: The legacy AgentState instance.
        target_state_class: The target TypedDict state class.

    Returns:
        A new state instance compatible with LangGraph.

    Example:
        from shared.agent.core.state import BaseState

        legacy = AgentState(messages=[...], context={...})
        new_state = migrate_agent_state(legacy, BaseState)
    """
    _emit_deprecation_warning(
        "migrate_agent_state",
        "direct LangGraph state initialization",
    )

    state_dict: dict[str, Any] = {
        "id": str(getattr(legacy_state, "id", "")),
        "updated_at": datetime.now().isoformat(),
    }

    # Map common fields
    if hasattr(legacy_state, "messages"):
        state_dict["messages"] = list(legacy_state.messages)

    if hasattr(legacy_state, "context"):
        state_dict["context"] = dict(legacy_state.context)

    if hasattr(legacy_state, "metadata"):
        state_dict["metadata"] = dict(legacy_state.metadata)

    # Check for errors
    if hasattr(legacy_state, "errors"):
        state_dict["errors"] = list(legacy_state.errors)
    elif hasattr(legacy_state, "error") and legacy_state.error:
        state_dict["errors"] = [legacy_state.error]
    else:
        state_dict["errors"] = []

    return cast(TypedDictT, state_dict)


def create_migration_graph(
    legacy_agent: Any,
    state_class: Type[TypedDictT],
    checkpointer: Optional[Any] = None,
) -> Any:
    """Create a LangGraph that wraps a legacy agent for gradual migration.

    This function creates a simple LangGraph that:
    1. Runs the legacy agent as a single node
    2. Handles state conversion automatically
    3. Supports checkpointing for persistence

    Args:
        legacy_agent: The legacy Agent instance.
        state_class: The TypedDict state class for the graph.
        checkpointer: Optional checkpointer for state persistence.

    Returns:
        A compiled LangGraph StateGraph.

    Example:
        from shared.agent.core.state import BaseState

        legacy = MyLegacyAgent(tools=[...])
        graph = create_migration_graph(legacy, BaseState)

        result = await graph.ainvoke({"messages": [...]})
    """
    _emit_deprecation_warning(
        "create_migration_graph",
        "wrap_legacy_agent or PhaseMachineBuilder",
    )

    return wrap_legacy_agent(legacy_agent, state_class=state_class, checkpointer=checkpointer)


def create_adapter_from_graph_builder(
    graph_builder: Callable[..., CompiledStateGraph],
    name: str,
    *,
    state_class: Optional[Type[StateT]] = None,
    **adapter_kwargs: Any,
) -> Callable[..., LangGraphAgentAdapter[StateT]]:
    """
    从图构建函数创建适配器工厂。

    这是一个便捷函数，用于创建参数化的适配器。

    Args:
        graph_builder: 创建 LangGraph 图的函数
        name: Agent 名称
        state_class: 状态类
        **adapter_kwargs: 传递给 LangGraphAgentAdapter 的参数

    Returns:
        创建适配器的工厂函数

    Example:
        def create_diagnosis_graph(llm_provider) -> CompiledStateGraph:
            ...

        create_diagnosis_adapter = create_adapter_from_graph_builder(
            create_diagnosis_graph,
            name="diagnoser",
            state_class=DiagnosisState,
        )

        adapter = create_diagnosis_adapter(llm_provider=my_llm)
        result = await adapter.run(...)
    """

    def factory(*args: Any, **kwargs: Any) -> LangGraphAgentAdapter[StateT]:
        graph = graph_builder(*args, **kwargs)
        return LangGraphAgentAdapter(
            graph=graph,
            name=name,
            state_class=state_class,
            **adapter_kwargs,
        )

    return factory


def migrate_agent_to_langgraph(
    agent_class: Type[Agent[StateT]],
) -> Type[LangGraphAgentAdapter[StateT]]:
    """
    生成将遗留 Agent 类迁移到 LangGraph 的适配器类。

    这是一个类装饰器，可以帮助逐步迁移。

    Args:
        agent_class: 要迁移的 Agent 类

    Returns:
        包装后的适配器类

    Example:
        @migrate_agent_to_langgraph
        class DiagnosisAgent(Agent):
            ...

        # 现在 DiagnosisAgent 使用 LangGraph 底层
        agent = DiagnosisAgent(name="diagnoser")
        result = await agent.run(...)
    """

    class MigratedAgent(LangGraphAgentAdapter[StateT]):
        """迁移后的 Agent 包装类。"""

        def __init__(self, *args: Any, **kwargs: Any):
            # 创建原始 Agent 实例
            original_agent = agent_class(*args, **kwargs)

            # 包装为 LangGraph 图
            graph = wrap_legacy_agent(original_agent)

            # 初始化适配器
            super().__init__(
                graph=graph,
                name=original_agent.name,
                description=original_agent.description,
                max_iterations=original_agent.max_iterations,
            )

            # 保留对原始 agent 的引用（用于访问工具等）
            self._original_agent = original_agent

        @property
        def tools(self) -> list[Any]:
            """获取原始 Agent 的工具。"""
            return self._original_agent.tools

        @property
        def memory(self) -> Optional[Any]:
            """获取原始 Agent 的内存。"""
            return self._original_agent.memory

    # 保留原始类的文档和名称
    MigratedAgent.__name__ = f"Migrated{agent_class.__name__}"
    MigratedAgent.__doc__ = (
        f"LangGraph-migrated version of {agent_class.__name__}.\n\n"
        f"Original documentation:\n{agent_class.__doc__ or 'N/A'}"
    )

    return MigratedAgent


# =============================================================================
# Exports
# =============================================================================

__all__ = [
    # Deprecation decorators
    "deprecated_agent",
    "deprecated_method",
    # State converters
    "PydanticStateConverter",
    "AgentStateConverter",
    # LangGraph adapter
    "LangGraphAgentAdapter",
    # Legacy adapters
    "LegacyToolAdapter",
    "ExecutorAdapter",
    # Legacy wrapper
    "wrap_legacy_agent",
    "LegacyAgentState",
    # Migration utilities
    "migrate_agent_state",
    "create_migration_graph",
    "create_adapter_from_graph_builder",
    "migrate_agent_to_langgraph",
]
