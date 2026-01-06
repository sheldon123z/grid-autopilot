# Agent 模块使用指南

## 概述

Grid AutoPilot 的 Agent 模块是基于 LangGraph 构建的智能代理框架，提供了声明式的状态机编排、状态持久化、工具集成和人机协同等核心能力。该模块是 ISDP（智能调度决策平台）中自主巡航服务的核心组件。

### 核心特性

- **LangGraph 集成**: 基于 LangGraph StateGraph 实现工作流编排
- **Phase 驱动**: PhaseMachineBuilder 提供声明式的阶段状态机构建
- **类型安全**: 使用 TypedDict + Annotated 实现强类型状态管理
- **状态持久化**: PostgreSQL Checkpointer 支持状态恢复和审计
- **工具系统**: 与 LangChain 工具生态无缝集成
- **人机协同**: 内置 Human-in-the-Loop 支持
- **向后兼容**: LangGraphAgentAdapter 提供 V1 API 兼容层

### 架构概览

```
shared/agent/
├── core/                    # 核心组件
│   ├── __init__.py         # 核心导出 (BaseState, AgentStatus, reducers)
│   ├── state.py            # 状态定义和 Reducer
│   └── nodes.py            # 节点基类 (BaseNode, LLMNode, ToolNode)
├── graphs/                  # 图构建器
│   └── phase_machine.py    # PhaseMachineBuilder - Phase 驱动状态机
├── tools/                   # 工具系统
│   ├── __init__.py         # 工具导出
│   └── converters.py       # LangChain 工具转换器
├── memory/                  # 状态持久化
│   ├── __init__.py
│   └── checkpointers.py    # GridPostgresCheckpointer
└── compat.py               # V1 兼容层 (LangGraphAgentAdapter)
```

---

## 快速开始

### 1. 基础依赖

```bash
# 安装核心依赖
pip install langgraph langchain-core psycopg2-binary

# 如果使用 LLM 节点
pip install langchain-openai  # 或其他 LLM provider
```

### 2. 定义状态

使用 TypedDict 和 Annotated Reducer 定义强类型状态：

```python
from typing import TypedDict, Annotated, Sequence
from langchain_core.messages import BaseMessage
from shared.agent.core import add_messages, add_errors, AgentStatus

class MyAgentState(TypedDict):
    """自定义代理状态"""
    # 消息列表 (自动合并)
    messages: Annotated[Sequence[BaseMessage], add_messages]

    # 错误列表 (自动合并)
    errors: Annotated[list[str], add_errors]

    # 代理状态
    status: AgentStatus

    # 业务字段
    task_id: str
    result: dict | None
```

**Reducer 说明**:
- `add_messages`: 合并新旧消息列表，自动去重和排序
- `add_errors`: 追加错误信息，不覆盖已有错误

### 3. 创建简单的 Agent

#### 方式 1: 使用 PhaseMachineBuilder（推荐）

```python
from langgraph.graph import StateGraph
from shared.agent.graphs import PhaseMachineBuilder
from shared.agent.core import BaseNode, AgentStatus

# 定义节点
class ProcessNode(BaseNode[MyAgentState]):
    async def execute(self, state: MyAgentState) -> MyAgentState:
        # 处理逻辑
        result = await self._process_task(state["task_id"])
        return {
            "status": AgentStatus.COMPLETED,
            "result": result
        }

# 构建 Phase 状态机
builder = PhaseMachineBuilder[MyAgentState]()
builder.add_phase(
    name="process",
    node=ProcessNode(),
    next_phase=None  # 结束阶段
)

# 设置入口和编译
builder.set_entry_point("process")
graph = builder.compile(
    checkpointer=None,  # 可选: 添加持久化
    interrupt_before=[],  # 可选: Human-in-the-Loop
)

# 运行
config = {"configurable": {"thread_id": "task-123"}}
result = await graph.ainvoke(
    {"task_id": "task-123", "status": AgentStatus.IDLE},
    config=config
)
print(result["status"])  # AgentStatus.COMPLETED
```

#### 方式 2: 直接使用 StateGraph

```python
from langgraph.graph import StateGraph, END

# 创建图
workflow = StateGraph(MyAgentState)

# 添加节点
workflow.add_node("process", ProcessNode())

# 定义边
workflow.set_entry_point("process")
workflow.add_edge("process", END)

# 编译
graph = workflow.compile()
```

### 4. 集成 LLM

使用 `LLMNode` 快速集成大语言模型：

```python
from shared.agent.core import LLMNode
from langchain_openai import ChatOpenAI

class DiagnosisNode(LLMNode[MyAgentState]):
    def __init__(self):
        llm = ChatOpenAI(model="gpt-4", temperature=0)
        super().__init__(llm)

    async def prepare_messages(self, state: MyAgentState) -> list[BaseMessage]:
        """准备 LLM 输入消息"""
        return [
            SystemMessage(content="你是电网故障诊断专家"),
            HumanMessage(content=f"请诊断任务: {state['task_id']}")
        ]

    async def process_response(
        self,
        state: MyAgentState,
        response: BaseMessage
    ) -> MyAgentState:
        """处理 LLM 响应"""
        return {
            "status": AgentStatus.COMPLETED,
            "result": {"diagnosis": response.content}
        }

# 使用
builder.add_phase("diagnosis", DiagnosisNode(), next_phase=None)
```

### 5. 添加状态持久化

使用 PostgreSQL Checkpointer 实现状态恢复：

```python
from shared.agent.memory import GridPostgresCheckpointer

# 创建 Checkpointer
checkpointer = GridPostgresCheckpointer(
    connection_string="postgresql://user:pass@localhost/grid_autopilot"
)

# 编译时传入
graph = builder.compile(checkpointer=checkpointer)

# 运行 (自动保存状态)
config = {"configurable": {"thread_id": "task-123"}}
result = await graph.ainvoke(state, config)

# 恢复状态
state = await checkpointer.aget(config)
print(state["values"]["status"])  # 查看保存的状态
```

---

## API 参考

### 核心状态 (shared.agent.core.state)

#### `AgentStatus`

代理状态枚举：

```python
class AgentStatus(str, Enum):
    IDLE = "idle"           # 空闲
    RUNNING = "running"     # 运行中
    COMPLETED = "completed" # 已完成
    FAILED = "failed"       # 失败
    PAUSED = "paused"       # 暂停 (Human-in-the-Loop)
```

#### `BaseState`

基础状态定义（所有自定义状态的模板）：

```python
class BaseState(TypedDict):
    messages: Annotated[Sequence[BaseMessage], add_messages]
    errors: Annotated[list[str], add_errors]
    status: AgentStatus
```

#### Reducers

- **`add_messages(left: list, right: list) -> list`**
  - 合并消息列表，去重并按时间排序
  - 用于 `Annotated[Sequence[BaseMessage], add_messages]`

- **`add_errors(left: list, right: list) -> list`**
  - 追加错误列表（不去重）
  - 用于 `Annotated[list[str], add_errors]`

### 节点系统 (shared.agent.core.nodes)

#### `BaseNode[TState]`

所有节点的基类：

```python
class BaseNode(ABC, Generic[TState]):
    @abstractmethod
    async def execute(self, state: TState) -> TState:
        """执行节点逻辑，返回状态更新"""
        pass

    def __call__(self, state: TState) -> TState:
        """同步调用入口"""
        return asyncio.run(self.execute(state))
```

**使用示例**:

```python
class CustomNode(BaseNode[MyAgentState]):
    async def execute(self, state: MyAgentState) -> MyAgentState:
        # 你的逻辑
        return {"status": AgentStatus.RUNNING}
```

#### `LLMNode[TState]`

LLM 集成节点：

```python
class LLMNode(BaseNode[TState], ABC, Generic[TState]):
    def __init__(self, llm: BaseLanguageModel):
        self.llm = llm

    @abstractmethod
    async def prepare_messages(self, state: TState) -> list[BaseMessage]:
        """准备 LLM 输入"""
        pass

    @abstractmethod
    async def process_response(
        self, state: TState, response: BaseMessage
    ) -> TState:
        """处理 LLM 输出"""
        pass
```

**使用示例**: 见 [快速开始 - 集成 LLM](#4-集成-llm)

#### `ToolNode`

LangChain 工具节点（直接使用 LangGraph 的 `ToolNode`）：

```python
from langchain_core.tools import tool
from langgraph.prebuilt import ToolNode

@tool
def query_device_status(device_id: str) -> dict:
    """查询设备状态"""
    return {"device_id": device_id, "status": "online"}

# 创建工具节点
tool_node = ToolNode([query_device_status])

# 添加到图
workflow.add_node("tools", tool_node)
```

### 图构建器 (shared.agent.graphs.phase_machine)

#### `PhaseMachineBuilder[TState]`

声明式 Phase 状态机构建器：

```python
class PhaseMachineBuilder(Generic[TState]):
    def add_phase(
        self,
        name: str,
        node: BaseNode[TState] | Callable,
        next_phase: str | Callable[[TState], str] | None = None,
        error_phase: str | None = None,
    ) -> "PhaseMachineBuilder[TState]":
        """
        添加 Phase

        Args:
            name: Phase 名称
            node: 节点实例或可调用对象
            next_phase: 下一阶段 (字符串 | 条件函数 | None=END)
            error_phase: 错误处理阶段
        """
        pass

    def set_entry_point(self, phase_name: str) -> "PhaseMachineBuilder[TState]":
        """设置入口 Phase"""
        pass

    def compile(
        self,
        checkpointer: BaseCheckpointSaver | None = None,
        interrupt_before: list[str] | None = None,
        interrupt_after: list[str] | None = None,
    ) -> CompiledGraph:
        """编译为可执行图"""
        pass
```

**条件路由示例**:

```python
def route_by_risk(state: MyAgentState) -> str:
    """根据风险等级路由"""
    if state["result"]["risk_level"] == "high":
        return "manual_review"
    return "auto_approve"

builder.add_phase(
    "assess_risk",
    AssessRiskNode(),
    next_phase=route_by_risk  # 条件函数
)
builder.add_phase("manual_review", ManualReviewNode(), next_phase=None)
builder.add_phase("auto_approve", AutoApproveNode(), next_phase=None)
```

**循环支持**:

```python
def should_retry(state: MyAgentState) -> str:
    """检查是否重试"""
    if state["retry_count"] < 3 and state["status"] == AgentStatus.FAILED:
        return "process"  # 回到 process 阶段
    return END

builder.add_phase("process", ProcessNode(), next_phase=should_retry)
```

### 状态持久化 (shared.agent.memory.checkpointers)

#### `GridPostgresCheckpointer`

PostgreSQL 状态持久化：

```python
class GridPostgresCheckpointer(BaseCheckpointSaver):
    def __init__(self, connection_string: str):
        """
        Args:
            connection_string: PostgreSQL 连接串
                格式: postgresql://user:pass@host:port/db
        """
        pass

    async def aget(self, config: RunnableConfig) -> Checkpoint | None:
        """获取检查点"""
        pass

    async def aput(
        self,
        config: RunnableConfig,
        checkpoint: Checkpoint
    ) -> RunnableConfig:
        """保存检查点"""
        pass

    async def alist(
        self,
        config: RunnableConfig
    ) -> AsyncIterator[Checkpoint]:
        """列出检查点历史"""
        pass
```

**使用示例**:

```python
from shared.agent.memory import GridPostgresCheckpointer

checkpointer = GridPostgresCheckpointer(
    "postgresql://user:pass@localhost/grid_autopilot"
)

# 编译时传入
graph = builder.compile(checkpointer=checkpointer)

# 自动保存状态
config = {"configurable": {"thread_id": "task-123"}}
await graph.ainvoke(state, config)

# 查看历史
async for checkpoint in checkpointer.alist(config):
    print(checkpoint["values"]["status"])
```

### 工具转换 (shared.agent.tools.converters)

#### `langchain_tool_to_agent_tool`

将 LangChain 工具转换为 Agent 工具格式（如果需要）：

```python
from langchain_core.tools import tool
from shared.agent.tools import langchain_tool_to_agent_tool

@tool
def my_tool(arg: str) -> str:
    """工具描述"""
    return f"Result: {arg}"

# 大多数情况下直接使用 LangChain 工具即可
# 仅在需要特殊适配时使用转换器
agent_tool = langchain_tool_to_agent_tool(my_tool)
```

### V1 兼容层 (shared.agent.compat)

#### `LangGraphAgentAdapter`

提供 V1 API 兼容性：

```python
from shared.agent.compat import LangGraphAgentAdapter

# 创建 V2 图
graph = builder.compile()

# 包装为 V1 接口
agent = LangGraphAgentAdapter(graph)

# 使用 V1 API
result = await agent.run({"task_id": "123"})  # V1 风格调用
```

---

## 高级用法

### Human-in-the-Loop

在关键决策点暂停，等待人工确认：

```python
from langgraph.checkpoint.memory import MemorySaver

# 编译时指定中断点
graph = builder.compile(
    checkpointer=MemorySaver(),
    interrupt_before=["execute_plan"]  # 在执行前暂停
)

# 首次运行（暂停在 execute_plan）
config = {"configurable": {"thread_id": "task-123"}}
result = await graph.ainvoke(initial_state, config)
print(result["status"])  # AgentStatus.PAUSED

# 人工审核后继续
# 1. 修改状态（可选）
result["plan"]["approved"] = True

# 2. 继续执行
final_result = await graph.ainvoke(result, config)
print(final_result["status"])  # AgentStatus.COMPLETED
```

**使用 `interrupt()` 函数**:

```python
from langgraph.types import interrupt

class ReviewNode(BaseNode[MyAgentState]):
    async def execute(self, state: MyAgentState) -> MyAgentState:
        # 请求人工审核
        approved = interrupt(
            {
                "type": "approval_required",
                "plan": state["plan"],
                "risk_level": state["risk_level"]
            }
        )

        if approved:
            return {"status": AgentStatus.RUNNING}
        else:
            return {"status": AgentStatus.FAILED, "errors": ["Plan rejected"]}
```

### 多 LLM 集成

在不同阶段使用不同的 LLM：

```python
from langchain_openai import ChatOpenAI

class FastAnalysisNode(LLMNode[MyAgentState]):
    """快速分析（使用 GPT-3.5）"""
    def __init__(self):
        llm = ChatOpenAI(model="gpt-3.5-turbo", temperature=0)
        super().__init__(llm)

class DeepReasoningNode(LLMNode[MyAgentState]):
    """深度推理（使用 GPT-4）"""
    def __init__(self):
        llm = ChatOpenAI(model="gpt-4", temperature=0.3)
        super().__init__(llm)

# 构建流程
builder.add_phase("fast_analysis", FastAnalysisNode(), next_phase="deep_reasoning")
builder.add_phase("deep_reasoning", DeepReasoningNode(), next_phase=None)
```

### 错误处理和重试

```python
class RobustNode(BaseNode[MyAgentState]):
    async def execute(self, state: MyAgentState) -> MyAgentState:
        try:
            result = await self._do_work(state)
            return {"status": AgentStatus.COMPLETED, "result": result}
        except Exception as e:
            return {
                "status": AgentStatus.FAILED,
                "errors": [f"Node failed: {str(e)}"]
            }

def retry_or_fail(state: MyAgentState) -> str:
    """重试逻辑"""
    if state["status"] == AgentStatus.FAILED:
        retry_count = state.get("retry_count", 0)
        if retry_count < 3:
            return "process"  # 重试
        return "error_handler"  # 转错误处理
    return END

builder.add_phase("process", RobustNode(), next_phase=retry_or_fail)
builder.add_phase("error_handler", ErrorHandlerNode(), next_phase=None)
```

### 嵌套状态机

```python
# 子状态机
sub_builder = PhaseMachineBuilder[SubState]()
sub_builder.add_phase("step1", Step1Node(), next_phase="step2")
sub_builder.add_phase("step2", Step2Node(), next_phase=None)
sub_graph = sub_builder.compile()

# 包装为节点
class SubGraphNode(BaseNode[MyAgentState]):
    async def execute(self, state: MyAgentState) -> MyAgentState:
        sub_state = self._convert_to_sub_state(state)
        result = await sub_graph.ainvoke(sub_state)
        return self._merge_result(state, result)

# 添加到主状态机
main_builder.add_phase("sub_process", SubGraphNode(), next_phase="final")
```

---

## 迁移指南（从 V1 到 V2）

### V1 vs V2 对比

| 维度 | V1 (Custom Framework) | V2 (LangGraph) |
|------|----------------------|----------------|
| **状态管理** | 自定义 `AgentState` 类 | TypedDict + Annotated Reducer |
| **图编排** | 手动 `Executor` 调度 | LangGraph StateGraph |
| **持久化** | 自定义 `BaseMemory` | LangGraph Checkpointer |
| **工具系统** | 自定义 `BaseTool` | LangChain @tool 装饰器 |
| **HITL** | 手动实现暂停/恢复 | `interrupt()` 函数 + Checkpointer |
| **代码量** | ~3500 行 | ~1000 行（减少 70%） |
| **学习曲线** | 陡峭（自定义抽象） | 平缓（基于 LangChain 生态） |
| **可维护性** | 中等（紧耦合） | 高（声明式） |

### 迁移步骤

#### Step 1: 状态定义迁移

**V1**:
```python
class MyAgentState(AgentState):
    def __init__(self):
        super().__init__()
        self.task_id = None
        self.result = None

    def update(self, **kwargs):
        for k, v in kwargs.items():
            setattr(self, k, v)
```

**V2**:
```python
from typing import TypedDict, Annotated
from shared.agent.core import add_messages, add_errors, AgentStatus

class MyAgentState(TypedDict):
    messages: Annotated[Sequence[BaseMessage], add_messages]
    errors: Annotated[list[str], add_errors]
    status: AgentStatus
    task_id: str
    result: dict | None
```

**关键变化**:
- 从类继承改为 TypedDict
- 显式声明所有字段类型
- 使用 Annotated Reducer 处理列表合并

#### Step 2: 节点迁移

**V1**:
```python
class MyNode:
    def run(self, state: MyAgentState) -> MyAgentState:
        # 逻辑
        state.update(status="completed")
        return state
```

**V2**:
```python
from shared.agent.core import BaseNode

class MyNode(BaseNode[MyAgentState]):
    async def execute(self, state: MyAgentState) -> MyAgentState:
        # 逻辑（返回部分更新，不修改原状态）
        return {"status": AgentStatus.COMPLETED}
```

**关键变化**:
- 继承 `BaseNode[TState]`
- 实现 `execute()` 方法（异步）
- 返回字典（部分状态），不直接修改 state

#### Step 3: 图编排迁移

**V1**:
```python
executor = Executor()
executor.add_node("process", MyNode())
executor.add_edge("process", "end")
executor.set_entry("process")

# 运行
result = executor.run(initial_state)
```

**V2**:
```python
from shared.agent.graphs import PhaseMachineBuilder

builder = PhaseMachineBuilder[MyAgentState]()
builder.add_phase("process", MyNode(), next_phase=None)
builder.set_entry_point("process")

graph = builder.compile()
result = await graph.ainvoke(initial_state)
```

**关键变化**:
- 使用 `PhaseMachineBuilder` 替代 `Executor`
- `add_phase()` 替代 `add_node()` + `add_edge()`
- `compile()` 生成可执行图
- 异步调用 `ainvoke()`

#### Step 4: 持久化迁移

**V1**:
```python
memory = CustomMemory(db_config)
executor.set_memory(memory)

# 保存
memory.save(state)

# 恢复
state = memory.load(task_id)
```

**V2**:
```python
from shared.agent.memory import GridPostgresCheckpointer

checkpointer = GridPostgresCheckpointer("postgresql://...")
graph = builder.compile(checkpointer=checkpointer)

# 自动保存/恢复
config = {"configurable": {"thread_id": task_id}}
result = await graph.ainvoke(state, config)
```

**关键变化**:
- 使用标准 LangGraph Checkpointer
- 自动保存（无需手动调用）
- 通过 `config` 管理 thread_id

#### Step 5: 工具系统迁移

**V1**:
```python
class MyTool(BaseTool):
    def execute(self, **kwargs):
        return {"result": "..."}

executor.register_tool(MyTool())
```

**V2**:
```python
from langchain_core.tools import tool
from langgraph.prebuilt import ToolNode

@tool
def my_tool(arg: str) -> dict:
    """工具描述"""
    return {"result": "..."}

# 添加到图
workflow.add_node("tools", ToolNode([my_tool]))
```

**关键变化**:
- 使用 LangChain `@tool` 装饰器
- 集成 `ToolNode`（LangGraph 内置）
- 无需自定义基类

### 完整迁移示例

**V1 Agent** (~200 行):
```python
class DiagnosisAgent:
    def __init__(self):
        self.executor = Executor()
        self.memory = CustomMemory()
        self._build_graph()

    def _build_graph(self):
        self.executor.add_node("analyze", AnalyzeNode())
        self.executor.add_node("diagnose", DiagnoseNode())
        self.executor.add_edge("analyze", "diagnose")
        self.executor.set_entry("analyze")

    def run(self, task_id: str):
        state = self.memory.load(task_id) or AgentState()
        state.task_id = task_id
        result = self.executor.run(state)
        self.memory.save(result)
        return result
```

**V2 Agent** (~80 行):
```python
from shared.agent.core import BaseState, BaseNode, AgentStatus
from shared.agent.graphs import PhaseMachineBuilder
from shared.agent.memory import GridPostgresCheckpointer

class DiagnosisState(BaseState):
    task_id: str
    diagnosis: dict | None

class AnalyzeNode(BaseNode[DiagnosisState]):
    async def execute(self, state: DiagnosisState) -> DiagnosisState:
        # 分析逻辑
        return {"status": AgentStatus.RUNNING}

class DiagnoseNode(BaseNode[DiagnosisState]):
    async def execute(self, state: DiagnosisState) -> DiagnosisState:
        # 诊断逻辑
        return {"status": AgentStatus.COMPLETED, "diagnosis": {...}}

# 构建图
builder = PhaseMachineBuilder[DiagnosisState]()
builder.add_phase("analyze", AnalyzeNode(), next_phase="diagnose")
builder.add_phase("diagnose", DiagnoseNode(), next_phase=None)
builder.set_entry_point("analyze")

# 编译（带持久化）
checkpointer = GridPostgresCheckpointer("postgresql://...")
graph = builder.compile(checkpointer=checkpointer)

# 使用
async def run_diagnosis(task_id: str):
    config = {"configurable": {"thread_id": task_id}}
    result = await graph.ainvoke(
        {"task_id": task_id, "status": AgentStatus.IDLE},
        config=config
    )
    return result
```

**改进点**:
- 代码量减少 60%
- 声明式图定义（更易读）
- 自动状态持久化
- 类型安全（TypedDict）
- 异步支持（更高性能）

---

## 示例代码

### 示例 1: 线性流程 Agent

```python
from typing import TypedDict, Annotated, Sequence
from langchain_core.messages import BaseMessage
from shared.agent.core import BaseNode, AgentStatus, add_messages, add_errors
from shared.agent.graphs import PhaseMachineBuilder

# 1. 定义状态
class LinearAgentState(TypedDict):
    messages: Annotated[Sequence[BaseMessage], add_messages]
    errors: Annotated[list[str], add_errors]
    status: AgentStatus
    data: dict

# 2. 定义节点
class Step1Node(BaseNode[LinearAgentState]):
    async def execute(self, state: LinearAgentState) -> LinearAgentState:
        return {"status": AgentStatus.RUNNING, "data": {"step1": "done"}}

class Step2Node(BaseNode[LinearAgentState]):
    async def execute(self, state: LinearAgentState) -> LinearAgentState:
        return {"status": AgentStatus.RUNNING, "data": {**state["data"], "step2": "done"}}

class Step3Node(BaseNode[LinearAgentState]):
    async def execute(self, state: LinearAgentState) -> LinearAgentState:
        return {"status": AgentStatus.COMPLETED, "data": {**state["data"], "step3": "done"}}

# 3. 构建图
builder = PhaseMachineBuilder[LinearAgentState]()
builder.add_phase("step1", Step1Node(), next_phase="step2")
builder.add_phase("step2", Step2Node(), next_phase="step3")
builder.add_phase("step3", Step3Node(), next_phase=None)
builder.set_entry_point("step1")

graph = builder.compile()

# 4. 运行
async def main():
    result = await graph.ainvoke({"status": AgentStatus.IDLE, "data": {}})
    print(result["data"])  # {'step1': 'done', 'step2': 'done', 'step3': 'done'}

import asyncio
asyncio.run(main())
```

### 示例 2: 条件分支 Agent

```python
from shared.agent.core import BaseNode, AgentStatus
from shared.agent.graphs import PhaseMachineBuilder

class CheckNode(BaseNode[MyAgentState]):
    async def execute(self, state: MyAgentState) -> MyAgentState:
        # 设置条件标志
        return {"condition": "high_risk", "status": AgentStatus.RUNNING}

class HighRiskNode(BaseNode[MyAgentState]):
    async def execute(self, state: MyAgentState) -> MyAgentState:
        return {"status": AgentStatus.COMPLETED, "result": "manual review"}

class LowRiskNode(BaseNode[MyAgentState]):
    async def execute(self, state: MyAgentState) -> MyAgentState:
        return {"status": AgentStatus.COMPLETED, "result": "auto approved"}

# 条件路由函数
def route_by_risk(state: MyAgentState) -> str:
    if state.get("condition") == "high_risk":
        return "high_risk_handler"
    return "low_risk_handler"

# 构建图
builder = PhaseMachineBuilder[MyAgentState]()
builder.add_phase("check", CheckNode(), next_phase=route_by_risk)
builder.add_phase("high_risk_handler", HighRiskNode(), next_phase=None)
builder.add_phase("low_risk_handler", LowRiskNode(), next_phase=None)
builder.set_entry_point("check")

graph = builder.compile()
```

### 示例 3: Human-in-the-Loop Agent

```python
from langgraph.checkpoint.memory import MemorySaver

class PlanNode(BaseNode[MyAgentState]):
    async def execute(self, state: MyAgentState) -> MyAgentState:
        plan = {"action": "restart_device", "device_id": "DEV-001"}
        return {"status": AgentStatus.RUNNING, "plan": plan}

class ExecuteNode(BaseNode[MyAgentState]):
    async def execute(self, state: MyAgentState) -> MyAgentState:
        # 执行计划
        result = self._execute_plan(state["plan"])
        return {"status": AgentStatus.COMPLETED, "result": result}

# 构建图（在执行前中断）
builder = PhaseMachineBuilder[MyAgentState]()
builder.add_phase("plan", PlanNode(), next_phase="execute")
builder.add_phase("execute", ExecuteNode(), next_phase=None)
builder.set_entry_point("plan")

graph = builder.compile(
    checkpointer=MemorySaver(),
    interrupt_before=["execute"]  # 暂停点
)

# 运行
async def main():
    config = {"configurable": {"thread_id": "task-001"}}

    # 首次运行（暂停在 execute）
    result = await graph.ainvoke({"status": AgentStatus.IDLE}, config)
    print(result["status"])  # AgentStatus.PAUSED
    print(result["plan"])    # {'action': 'restart_device', ...}

    # 人工审核
    print("请审核计划...")
    input("按回车继续执行...")

    # 继续执行
    final_result = await graph.ainvoke(result, config)
    print(final_result["status"])  # AgentStatus.COMPLETED

asyncio.run(main())
```

---

## 常见问题

### Q1: 如何调试 Agent 执行流程？

**A**: 使用 LangSmith 或本地日志：

```python
import logging

# 启用 LangGraph 日志
logging.basicConfig(level=logging.DEBUG)
logging.getLogger("langgraph").setLevel(logging.DEBUG)

# 或使用 LangSmith
import os
os.environ["LANGCHAIN_TRACING_V2"] = "true"
os.environ["LANGCHAIN_API_KEY"] = "your-api-key"

# 运行时自动上传追踪数据
result = await graph.ainvoke(state)
```

### Q2: 如何处理长时间运行的任务？

**A**: 使用 Checkpointer + 后台任务：

```python
from shared.agent.memory import GridPostgresCheckpointer
import asyncio

checkpointer = GridPostgresCheckpointer("postgresql://...")
graph = builder.compile(checkpointer=checkpointer)

async def run_in_background(task_id: str):
    config = {"configurable": {"thread_id": task_id}}
    try:
        result = await graph.ainvoke(initial_state, config)
        # 保存结果
        await save_result(task_id, result)
    except Exception as e:
        # 错误处理
        await save_error(task_id, str(e))

# 启动后台任务
asyncio.create_task(run_in_background("task-123"))
```

### Q3: 如何在节点间共享资源（如数据库连接）？

**A**: 使用依赖注入：

```python
class DatabaseNode(BaseNode[MyAgentState]):
    def __init__(self, db_pool):
        self.db_pool = db_pool

    async def execute(self, state: MyAgentState) -> MyAgentState:
        async with self.db_pool.acquire() as conn:
            # 使用连接
            pass

# 创建共享资源
db_pool = await create_pool("postgresql://...")

# 注入到节点
builder.add_phase("db_operation", DatabaseNode(db_pool), next_phase=None)
```

### Q4: 如何实现超时控制？

**A**: 使用 `asyncio.timeout()`:

```python
import asyncio

class TimeoutNode(BaseNode[MyAgentState]):
    async def execute(self, state: MyAgentState) -> MyAgentState:
        try:
            async with asyncio.timeout(30):  # 30秒超时
                result = await self._long_running_task()
            return {"status": AgentStatus.COMPLETED, "result": result}
        except asyncio.TimeoutError:
            return {
                "status": AgentStatus.FAILED,
                "errors": ["Task timeout after 30s"]
            }
```

### Q5: 如何测试 Agent？

**A**: 使用 pytest + Mock：

```python
import pytest
from unittest.mock import AsyncMock

@pytest.mark.asyncio
async def test_my_agent():
    # 创建 Mock 节点
    mock_node = AsyncMock()
    mock_node.return_value = {"status": AgentStatus.COMPLETED}

    # 构建测试图
    builder = PhaseMachineBuilder[MyAgentState]()
    builder.add_phase("test", mock_node, next_phase=None)
    builder.set_entry_point("test")
    graph = builder.compile()

    # 测试
    result = await graph.ainvoke({"status": AgentStatus.IDLE})
    assert result["status"] == AgentStatus.COMPLETED
    mock_node.assert_called_once()
```

---

## 性能优化

### 1. 使用流式输出（Streaming）

```python
async for event in graph.astream(state, config):
    print(event)  # 实时输出中间结果
```

### 2. 并行执行节点

LangGraph 自动并行执行无依赖的节点：

```python
# 这两个节点会并行执行
builder.add_phase("task_a", TaskANode(), next_phase="merge")
builder.add_phase("task_b", TaskBNode(), next_phase="merge")
builder.add_phase("merge", MergeNode(), next_phase=None)
```

### 3. 缓存 LLM 响应

```python
from langchain.cache import SQLiteCache
from langchain.globals import set_llm_cache

set_llm_cache(SQLiteCache(database_path=".langchain.db"))

# LLMNode 会自动使用缓存
```

---

## 相关文档

- [ISDP Autopilot Agents 使用文档](../../services/isdp/autopilot/agents/README.md)
- [项目架构文档](../../docs/ARCHITECTURE.md)
- [LangGraph 官方文档](https://langchain-ai.github.io/langgraph/)
- [LangChain 工具文档](https://python.langchain.com/docs/modules/tools/)

---

## 贡献指南

欢迎贡献代码和文档！请遵循以下流程：

1. Fork 项目
2. 创建 Feature 分支 (`git checkout -b feature/amazing-feature`)
3. 提交代码 (`git commit -m 'feat: add amazing feature'`)
4. Push 到分支 (`git push origin feature/amazing-feature`)
5. 提交 Pull Request

代码风格：
- Python: Black + Ruff
- 提交信息: Conventional Commits

---

## License

本项目采用 [项目许可证] 许可。详见 LICENSE 文件。
