# Agent Development Guide

本指南介绍如何开发和扩展多智能体系统中的 Agent。

## 概述

多智能体系统基于 LangGraph 构建，包含以下核心概念：

- **Supervisor** - 中央协调器，负责任务路由和子 Agent 编排
- **Sub-Agent** - 专业化 Agent，处理特定领域任务
- **Loop Closure** - 闭环机制，包括 TodoList、结果校验、循环检测等
- **Human Intervention** - 人机协同机制，关键操作需人工确认

## 架构概览

```
                    ┌─────────────────┐
                    │   Supervisor    │
                    │  (协调器)        │
                    └────────┬────────┘
                             │
            ┌────────────────┼────────────────┐
            │                │                │
            ▼                ▼                ▼
    ┌───────────────┐ ┌──────────────┐ ┌────────────────┐
    │ Deep Research │ │  Knowledge   │ │   Brainstorm   │
    │   (深度研究)   │ │   (知识检索)  │ │   (方案生成)    │
    └───────────────┘ └──────────────┘ └────────────────┘
```

## 目录结构

```
shared/agent/
├── supervisor/                 # Supervisor 模块
│   ├── __init__.py
│   ├── config.py              # 配置和 Prompt 生成
│   ├── factory.py             # Graph 工厂函数
│   ├── state.py               # State TypedDict 定义
│   └── intervention.py        # 人工干预决策
│
├── agents/                     # 子 Agent 模块
│   ├── __init__.py
│   ├── deep_research.py       # 深度研究 Agent
│   ├── knowledge_retrieval.py # 知识检索 Agent
│   └── brainstorm.py          # 头脑风暴 Agent
│
└── loop_closure/              # 闭环机制
    ├── __init__.py
    ├── todo_list.py           # TodoList 管理
    ├── validator.py           # 结果校验
    ├── cycle_detector.py      # 循环检测
    ├── executor.py            # 超时重试
    ├── audit_logger.py        # 审计日志
    └── checkpointer.py        # 状态检查点
```

## 创建新的子 Agent

### Step 1: 定义 Agent 文件

在 `shared/agent/agents/` 下创建新文件：

```python
# shared/agent/agents/my_agent.py

from langchain_core.tools import tool
from langgraph.prebuilt import create_react_agent
from langchain_openai import ChatOpenAI

# 默认系统提示
DEFAULT_SYSTEM_PROMPT = """你是电网{agent_name}专家。

## 角色定位
- 你的职责是{agent_responsibility}

## 工作流程
1. 分析用户请求
2. 使用可用工具收集信息
3. 生成结构化结果

## 输出格式
使用 JSON 格式输出结果：
```json
{
  "summary": "简要总结",
  "details": { ... },
  "confidence": 0.0-1.0
}
```
"""


@tool
def my_tool_1(query: str) -> dict:
    """工具1的描述。

    Args:
        query: 查询内容

    Returns:
        查询结果
    """
    # 实现逻辑
    return {"result": "..."}


@tool
def my_tool_2(params: dict) -> dict:
    """工具2的描述。

    Args:
        params: 参数字典

    Returns:
        处理结果
    """
    # 实现逻辑
    return {"result": "..."}


def create_my_agent(
    llm: ChatOpenAI | None = None,
    system_prompt: str | None = None,
    tools: list | None = None,
) -> Any:
    """创建 MyAgent 实例。

    Args:
        llm: LLM 实例，默认使用 gpt-4o-mini
        system_prompt: 系统提示，默认使用 DEFAULT_SYSTEM_PROMPT
        tools: 工具列表，默认使用内置工具

    Returns:
        编译后的 LangGraph 图
    """
    if llm is None:
        llm = ChatOpenAI(model="gpt-4o-mini", temperature=0.1)

    if system_prompt is None:
        system_prompt = DEFAULT_SYSTEM_PROMPT

    if tools is None:
        tools = [my_tool_1, my_tool_2]

    return create_react_agent(
        model=llm,
        tools=tools,
        state_modifier=system_prompt,
    )
```

### Step 2: 注册到 Supervisor

在 `shared/agent/supervisor/config.py` 中添加新 Agent：

```python
# 在 AVAILABLE_AGENTS 中添加
AVAILABLE_AGENTS = {
    "deep_research": "深度研究分析",
    "knowledge": "知识检索",
    "brainstorm": "头脑风暴",
    "my_agent": "我的新Agent描述",  # 新增
}

# 在 generate_system_prompt() 中更新 Agent 列表描述
```

在 `shared/agent/supervisor/factory.py` 中注册节点：

```python
from shared.agent.agents.my_agent import create_my_agent

def create_grid_supervisor(...):
    # ... existing code ...

    # 创建新 Agent 节点
    my_agent = create_my_agent(llm=llm)

    def my_agent_node(state: SupervisorState) -> dict:
        result = my_agent.invoke({"messages": state["messages"]})
        return {
            "messages": result["messages"],
            "agent_executions": {
                "my_agent": {
                    "status": "completed",
                    "started_at": datetime.now().isoformat(),
                }
            }
        }

    # 添加节点到 graph
    builder.add_node("my_agent", my_agent_node)

    # 添加边
    builder.add_edge("my_agent", "supervisor")
```

### Step 3: 更新路由规则

在 `config.py` 的 `generate_system_prompt()` 中更新路由说明：

```python
def generate_system_prompt(agents: list[str]) -> str:
    prompt = """...

## 路由规则

根据用户请求，选择最合适的 Agent：

| 意图类型 | 路由到 |
|---------|--------|
| 故障分析、原因诊断 | deep_research |
| 规程查询、知识检索 | knowledge |
| 方案生成、对比选择 | brainstorm |
| {我的Agent场景} | my_agent |  # 新增

..."""
```

## 工具开发最佳实践

### 工具定义规范

```python
from langchain_core.tools import tool
from pydantic import BaseModel, Field


class MyToolInput(BaseModel):
    """工具输入参数模型"""
    query: str = Field(description="查询内容")
    filters: dict = Field(default={}, description="过滤条件")
    limit: int = Field(default=10, ge=1, le=100, description="结果数量限制")


@tool(args_schema=MyToolInput)
def my_tool(query: str, filters: dict = None, limit: int = 10) -> dict:
    """查询电网知识库。

    这个工具用于从知识库中检索相关信息，支持按设备类型、
    时间范围等条件过滤。

    Args:
        query: 查询关键词或自然语言问题
        filters: 过滤条件，如 {"equipment_type": "transformer"}
        limit: 返回结果数量上限

    Returns:
        查询结果字典，包含：
        - items: 结果列表
        - total: 总匹配数
        - confidence: 置信度

    Example:
        >>> my_tool("主变保护动作", {"voltage_level": "220kV"}, 5)
        {"items": [...], "total": 23, "confidence": 0.85}
    """
    # 实现逻辑...
    return {"items": [], "total": 0, "confidence": 0.0}
```

### 工具分类

| 类别 | 用途 | 示例 |
|------|------|------|
| **数据查询** | 从外部系统获取数据 | query_scada, query_pms |
| **知识检索** | 搜索知识库 | vector_search, kg_query |
| **计算分析** | 执行计算或分析 | power_flow, fault_locate |
| **状态管理** | 管理 Agent 状态 | create_todo, update_todo |
| **外部服务** | 调用其他微服务 | call_diagnosis, call_scheduling |

### 错误处理

```python
from langchain_core.tools import ToolException

@tool
def risky_tool(params: dict) -> dict:
    """可能失败的工具"""
    try:
        result = external_api_call(params)
        return result
    except ConnectionError as e:
        raise ToolException(f"服务连接失败: {e}")
    except ValidationError as e:
        raise ToolException(f"参数验证失败: {e}")
    except Exception as e:
        # 返回错误信息而不是抛出异常，让 Agent 可以重试
        return {
            "error": True,
            "message": str(e),
            "suggestion": "请检查参数或稍后重试"
        }
```

## 闭环机制集成

### TodoList 工具

为 Agent 添加 TodoList 支持：

```python
from shared.agent.loop_closure.todo_list import AgentTodoList, TodoItem, TodoStatus

# 创建 TodoList 实例
todo_list = AgentTodoList()


@tool
def create_todo_list(items: list[dict]) -> dict:
    """创建任务清单。

    Args:
        items: 任务列表，每项包含 subject 和 description

    Returns:
        创建的任务清单
    """
    todo_items = []
    for i, item in enumerate(items):
        todo_items.append(TodoItem(
            id=f"task-{i+1}",
            subject=item["subject"],
            description=item.get("description", ""),
            status=TodoStatus.PENDING,
        ))
    todo_list.write_todos(todo_items)
    return {"created": len(todo_items), "items": todo_list.to_dict()}


@tool
def update_todo_status(task_id: str, status: str) -> dict:
    """更新任务状态。

    Args:
        task_id: 任务 ID
        status: 新状态 (pending/in_progress/completed/blocked)

    Returns:
        更新后的任务
    """
    todo_list.update_todo(task_id, TodoStatus(status))
    return {"task_id": task_id, "new_status": status}


@tool
def get_todo_progress() -> dict:
    """获取任务进度。

    Returns:
        进度信息，包含 completed 和 total
    """
    return todo_list.get_progress()
```

### 结果校验

```python
from shared.agent.loop_closure.validator import ResultValidator, ValidationError

validator = ResultValidator()


@tool
def validate_result(result: dict) -> dict:
    """校验分析结果。

    Args:
        result: 待校验的结果字典

    Returns:
        校验结果
    """
    try:
        # 完整性检查
        validator.check_completeness(
            result,
            required_fields=["summary", "confidence", "evidence"]
        )

        # 置信度阈值检查
        validator.check_confidence(result, threshold=0.7)

        # 一致性检查（数值合理性）
        if "measurements" in result:
            validator.check_consistency(
                result["measurements"],
                tolerance=0.1
            )

        return {"valid": True, "message": "校验通过"}

    except ValidationError as e:
        return {
            "valid": False,
            "message": str(e),
            "suggestion": "请补充缺失信息或重新分析"
        }
```

### 审计日志

```python
from shared.agent.loop_closure.audit_logger import AuditLogger

audit_logger = AuditLogger()


async def agent_with_audit(state: SupervisorState, agent_name: str):
    """带审计日志的 Agent 调用"""
    session_id = state.get("session_id", "unknown")
    trace_id = state.get("trace_id", str(uuid.uuid4()))

    start_time = time.time()
    try:
        result = await agent.ainvoke({"messages": state["messages"]})

        # 记录成功日志
        await audit_logger.log_agent_call(
            session_id=session_id,
            trace_id=trace_id,
            agent_name=agent_name,
            input_summary=audit_logger.truncate_summary(str(state["messages"][-1])),
            output_summary=audit_logger.truncate_summary(str(result)),
            duration_ms=int((time.time() - start_time) * 1000),
            status="success",
        )

        return result

    except Exception as e:
        # 记录失败日志
        await audit_logger.log_agent_call(
            session_id=session_id,
            trace_id=trace_id,
            agent_name=agent_name,
            input_summary=audit_logger.truncate_summary(str(state["messages"][-1])),
            output_summary=None,
            duration_ms=int((time.time() - start_time) * 1000),
            status="failed",
            error_message=str(e),
        )
        raise
```

## 人工干预集成

### 触发干预

```python
from shared.agent.supervisor.intervention import HumanInterventionDecider
from shared.agent.supervisor.state import InterventionRequest

decider = HumanInterventionDecider()


def check_intervention(state: SupervisorState, action: str) -> InterventionRequest | None:
    """检查是否需要人工干预"""
    decision = decider.should_involve_human(
        action=action,
        context=state.get("context", {}),
        confidence=state.get("confidence", 1.0),
        failure_count=state.get("failure_count", 0),
    )

    if decision.should_intervene:
        return InterventionRequest(
            id=f"int-{uuid.uuid4().hex[:8]}",
            reason=decision.trigger_reason,
            description=decision.description,
            options=[
                {"id": "approve", "label": "批准", "isRecommended": True},
                {"id": "modify", "label": "修改"},
                {"id": "reject", "label": "拒绝", "isDestructive": True},
            ],
            context={"action": action, **state.get("context", {})},
            timeout=300,  # 5 分钟
        )

    return None
```

### 等待干预响应

```python
async def wait_for_intervention(
    intervention: InterventionRequest,
    repository: AgentRepository,
) -> dict:
    """等待人工干预响应"""
    # 保存干预请求到数据库
    await repository.create_intervention(intervention)

    # 轮询等待响应（实际生产中应使用 pg_notify 或 WebSocket）
    timeout = intervention.timeout
    start_time = time.time()

    while time.time() - start_time < timeout:
        record = await repository.get_intervention(intervention.id)
        if record and record.get("resolved_at"):
            return {
                "selected_option": record["selected_option"],
                "comment": record.get("comment"),
                "resolved_by": record.get("resolved_by"),
            }
        await asyncio.sleep(2)

    # 超时处理
    return {"selected_option": "timeout", "comment": "干预请求超时"}
```

## 测试 Agent

### 单元测试

```python
# tests/unit/agent/test_my_agent.py

import pytest
from unittest.mock import Mock, patch
from shared.agent.agents.my_agent import create_my_agent, my_tool_1


class TestMyTool1:
    def test_basic_query(self):
        """测试基本查询"""
        result = my_tool_1.invoke({"query": "测试查询"})
        assert "result" in result

    def test_empty_query(self):
        """测试空查询"""
        result = my_tool_1.invoke({"query": ""})
        assert result.get("error") or result.get("result") == ""


class TestMyAgent:
    @pytest.fixture
    def mock_llm(self):
        llm = Mock()
        llm.invoke.return_value = {"messages": []}
        return llm

    def test_agent_creation(self, mock_llm):
        """测试 Agent 创建"""
        agent = create_my_agent(llm=mock_llm)
        assert agent is not None

    def test_agent_invoke(self, mock_llm):
        """测试 Agent 调用"""
        agent = create_my_agent(llm=mock_llm)
        result = agent.invoke({
            "messages": [{"role": "user", "content": "测试"}]
        })
        assert "messages" in result
```

### 集成测试

```python
# tests/integration/agent/test_my_agent_integration.py

import pytest
from shared.agent.agents.my_agent import create_my_agent


@pytest.mark.integration
@pytest.mark.asyncio
async def test_full_workflow():
    """测试完整工作流"""
    agent = create_my_agent()

    result = await agent.ainvoke({
        "messages": [
            {"role": "user", "content": "分析主变T1的故障原因"}
        ]
    })

    assert result["messages"]
    # 检查最终消息是否包含预期内容
    final_message = result["messages"][-1].content
    assert "故障" in final_message or "分析" in final_message
```

## 调试技巧

### 启用调试日志

```python
import logging

# 设置日志级别
logging.getLogger("langchain").setLevel(logging.DEBUG)
logging.getLogger("langgraph").setLevel(logging.DEBUG)

# 或使用环境变量
# export LANGCHAIN_TRACING_V2=true
# export LANGCHAIN_PROJECT=my-project
```

### 可视化 Graph

```python
from IPython.display import Image, display

agent = create_my_agent()
display(Image(agent.get_graph().draw_mermaid_png()))
```

### 步进调试

```python
async def debug_agent(agent, messages):
    """步进执行 Agent，打印每步状态"""
    config = {"configurable": {"thread_id": "debug-session"}}

    async for event in agent.astream_events(
        {"messages": messages},
        config=config,
        version="v2",
    ):
        kind = event["event"]

        if kind == "on_chat_model_start":
            print(f"[LLM] 开始生成...")
        elif kind == "on_chat_model_end":
            print(f"[LLM] 生成完成: {event['data']['output'].content[:100]}...")
        elif kind == "on_tool_start":
            print(f"[Tool] 调用: {event['name']} with {event['data']['input']}")
        elif kind == "on_tool_end":
            print(f"[Tool] 结果: {event['data']['output']}")
```

## 性能优化

### 并行工具调用

LangGraph 默认支持并行工具调用，确保 LLM 正确配置：

```python
llm = ChatOpenAI(
    model="gpt-4o",
    temperature=0.1,
    parallel_tool_calls=True,  # 启用并行调用
)
```

### 缓存

```python
from langchain.globals import set_llm_cache
from langchain_community.cache import RedisCache
import redis

# 设置 Redis 缓存
redis_client = redis.Redis(host="localhost", port=6379)
set_llm_cache(RedisCache(redis_client))
```

### 流式输出

```python
async def stream_agent_output(agent, messages):
    """流式输出 Agent 响应"""
    async for chunk in agent.astream({"messages": messages}):
        if "messages" in chunk:
            for msg in chunk["messages"]:
                if hasattr(msg, "content") and msg.content:
                    yield msg.content
```

## 相关文档

- [API 文档](../api/agent-api.md)
- [前端集成指南](./frontend-agent-integration.md)
- [LangGraph 官方文档](https://langchain-ai.github.io/langgraph/)
- [LangChain Tools 文档](https://python.langchain.com/docs/modules/tools/)
