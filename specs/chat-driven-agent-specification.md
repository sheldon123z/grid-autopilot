# Chat-Driven Agent Specification

## Grid AutoPilot - 聊天驱动智能代理系统设计规范

**版本**: 1.0.0
**日期**: 2026-01-09
**状态**: 设计完成

---

## 目录

1. [概述](#1-概述)
2. [系统架构](#2-系统架构)
3. [LangGraph Agent设计](#3-langgraph-agent设计)
4. [Prompt系统设计](#4-prompt系统设计)
5. [UI组件设计](#5-ui组件设计)
6. [模块快捷操作按钮](#6-模块快捷操作按钮)
7. [GMCP模块Prompt](#7-gmcp模块prompt)
8. [ISDP模块Prompt](#8-isdp模块prompt)
9. [FCDS模块Prompt](#9-fcds模块prompt)
10. [工具映射与API集成](#10-工具映射与api集成)
11. [实现路线图](#11-实现路线图)

---

## 1. 概述

### 1.1 设计目标

构建统一的聊天驱动智能代理体验，让用户通过统一的Chat UI直接驱动后端Agent完成实际工作任务，同时提供模块耦合的UI操作（按钮、面板、卡片）触发常见工作流。

### 1.2 核心原则

- **Tool-First**: 所有能力通过外部工具/API交付
- **LangGraph驱动**: Agent执行和状态管理由LangGraph编排
- **可视化执行**: 任务执行过程对用户完全透明
- **模块解耦**: 每个模块独立的Prompt和工具集
- **渐进式交互**: 从快捷按钮到完整对话的无缝体验

### 1.3 现有能力评估

| 模块 | 现有聊天入口 | 后端工具 | 缺口分析 |
|------|------------|----------|---------|
| Chat Service | SSE流式对话 | LLM调用 | 缺少工具调用能力 |
| Autopilot | 意图解析+计划生成 | 技能插件 | 未与Chat集成 |
| Scheduling | 无 | 计划编排工具 | 需要暴露为聊天工具 |
| Risk-Check | 无 | 风险校核API | 需要包装为工具 |
| Ticket-Gen | 无 | 票据生成器 | 需要工具化 |
| FCDS各模块 | 无 | 诊断/处置API | 需要统一工具注册 |

---

## 2. 系统架构

### 2.1 整体架构

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                              Frontend (React)                                │
├─────────────────────────────────────────────────────────────────────────────┤
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐  ┌─────────────────────┐ │
│  │ Task Card   │  │ Plan Card   │  │ Exec Panel  │  │   Result Cards      │ │
│  └─────────────┘  └─────────────┘  └─────────────┘  └─────────────────────┘ │
│  ┌───────────────────────────────────────────────────────────────────────┐  │
│  │              Quick Action Buttons (Module-Specific)                   │  │
│  └───────────────────────────────────────────────────────────────────────┘  │
│  ┌───────────────────────────────────────────────────────────────────────┐  │
│  │                        Chat Input / Message List                       │  │
│  └───────────────────────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────────────────────┘
                                      │
                                      ▼ SSE/WebSocket
┌─────────────────────────────────────────────────────────────────────────────┐
│                           Chat Gateway Service                               │
├─────────────────────────────────────────────────────────────────────────────┤
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐  ┌─────────────────────┐ │
│  │   Router    │  │  Formatter  │  │   Session   │  │   Context Manager   │ │
│  │   Agent     │  │   Agent     │  │   Manager   │  │   (Memory+Context)  │ │
│  └─────────────┘  └─────────────┘  └─────────────┘  └─────────────────────┘ │
└─────────────────────────────────────────────────────────────────────────────┘
                                      │
                                      ▼ LangGraph State Graph
┌─────────────────────────────────────────────────────────────────────────────┐
│                         LangGraph Orchestration Layer                        │
├─────────────────────────────────────────────────────────────────────────────┤
│  ┌─────────────────────────────────────────────────────────────────────┐   │
│  │  Plan → Tool-call → Observe → Replan → Deliver                       │   │
│  └─────────────────────────────────────────────────────────────────────┘   │
│  ┌──────────────────┐  ┌──────────────────┐  ┌──────────────────────────┐  │
│  │   Module Agents  │  │   Task Agents    │  │   Tool Execution Engine  │  │
│  │   (GMCP/ISDP/    │  │   (Playbooks)    │  │   (Async + Retry)        │  │
│  │    FCDS)         │  │                  │  │                          │  │
│  └──────────────────┘  └──────────────────┘  └──────────────────────────┘  │
└─────────────────────────────────────────────────────────────────────────────┘
                                      │
                                      ▼ gRPC/HTTP
┌─────────────────────────────────────────────────────────────────────────────┐
│                           Backend Tool Services                              │
├─────────────────────────────────────────────────────────────────────────────┤
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐  ┌─────────────────────┐ │
│  │    GMCP     │  │    ISDP     │  │    FCDS     │  │    Shared Utils     │ │
│  │  Services   │  │  Services   │  │  Services   │  │   (KG, Vector DB)   │ │
│  └─────────────┘  └─────────────┘  └─────────────┘  └─────────────────────┘ │
└─────────────────────────────────────────────────────────────────────────────┘
```

### 2.2 数据流

```
用户输入 → Router Agent → Module Agent → Plan Generation → Tool Execution → Result Formatting → UI Card Rendering
     ↑                                         │                   │
     └─────────── Replan (if needed) ──────────┴───────────────────┘
```

### 2.3 核心组件职责

| 组件 | 职责 | 输入 | 输出 |
|------|------|------|------|
| Router Agent | 意图识别、模块路由 | 用户消息 | 模块+任务类型 |
| Module Agent | 模块专属逻辑执行 | 任务定义 | 执行计划 |
| Tool Executor | 工具调用与结果收集 | 工具调用指令 | 工具结果 |
| Formatter Agent | 结果格式化为UI卡片 | 原始结果 | CardData |
| Context Manager | 会话上下文管理 | 消息历史 | 上下文状态 |

---

## 3. LangGraph Agent设计

### 3.1 状态定义

```python
from typing import TypedDict, Annotated, Sequence
from langgraph.graph.message import add_messages

class AgentState(TypedDict):
    """LangGraph Agent状态定义"""
    # 消息历史
    messages: Annotated[Sequence[BaseMessage], add_messages]

    # 任务定义
    task: TaskDefinition | None

    # 执行计划
    plan: ExecutionPlan | None
    current_step_index: int

    # 工具执行状态
    tool_calls: list[ToolCall]
    tool_results: list[ToolResult]

    # 控制流
    next_action: str  # "plan" | "execute" | "observe" | "replan" | "deliver" | "end"
    requires_confirmation: bool
    user_confirmed: bool

    # 输出
    cards: list[CardData]
    final_response: str | None

    # 错误处理
    errors: list[str]
    retry_count: int
    max_retries: int
```

### 3.2 核心图结构

```python
from langgraph.graph import StateGraph, END

def create_agent_graph():
    """创建LangGraph Agent图"""

    graph = StateGraph(AgentState)

    # 添加节点
    graph.add_node("route", route_node)
    graph.add_node("plan", plan_node)
    graph.add_node("execute", execute_node)
    graph.add_node("observe", observe_node)
    graph.add_node("replan", replan_node)
    graph.add_node("confirm", confirm_node)
    graph.add_node("deliver", deliver_node)
    graph.add_node("format", format_node)

    # 设置入口
    graph.set_entry_point("route")

    # 添加边 - 条件路由
    graph.add_conditional_edges(
        "route",
        route_decision,
        {
            "plan": "plan",
            "quick_action": "execute",
            "clarify": "deliver",
        }
    )

    graph.add_edge("plan", "execute")

    graph.add_conditional_edges(
        "execute",
        execute_decision,
        {
            "observe": "observe",
            "confirm": "confirm",
            "error": "replan",
        }
    )

    graph.add_conditional_edges(
        "confirm",
        confirm_decision,
        {
            "execute": "execute",
            "abort": "deliver",
        }
    )

    graph.add_conditional_edges(
        "observe",
        observe_decision,
        {
            "continue": "execute",
            "replan": "replan",
            "complete": "format",
        }
    )

    graph.add_edge("replan", "execute")
    graph.add_edge("format", "deliver")
    graph.add_edge("deliver", END)

    return graph.compile()
```

### 3.3 节点实现

```python
async def route_node(state: AgentState) -> AgentState:
    """路由节点 - 识别意图和目标模块"""
    messages = state["messages"]
    user_message = messages[-1].content

    # 调用Router Prompt进行意图识别
    routing_result = await llm.ainvoke(
        router_prompt.format(user_message=user_message, context=state.get("context"))
    )

    return {
        **state,
        "task": TaskDefinition.from_routing(routing_result),
        "next_action": "plan" if routing_result.needs_planning else "quick_action"
    }

async def plan_node(state: AgentState) -> AgentState:
    """计划节点 - 生成工具导向的执行计划"""
    task = state["task"]

    # 获取模块可用工具
    available_tools = tool_registry.get_tools_for_module(task.module)

    # 调用Module Prompt生成计划
    plan = await llm.ainvoke(
        module_prompts[task.module].format(
            task=task,
            available_tools=available_tools,
            context=state.get("context")
        )
    )

    return {
        **state,
        "plan": ExecutionPlan.from_llm_response(plan),
        "current_step_index": 0,
        "next_action": "execute"
    }

async def execute_node(state: AgentState) -> AgentState:
    """执行节点 - 执行当前步骤的工具调用"""
    plan = state["plan"]
    step_index = state["current_step_index"]
    current_step = plan.steps[step_index]

    # 检查是否需要用户确认
    if current_step.requires_confirmation and not state.get("user_confirmed"):
        return {
            **state,
            "requires_confirmation": True,
            "next_action": "confirm"
        }

    # 执行工具调用
    tool_results = []
    for tool_call in current_step.tools:
        try:
            result = await tool_executor.execute(tool_call)
            tool_results.append(ToolResult(tool=tool_call.name, success=True, data=result))
        except Exception as e:
            tool_results.append(ToolResult(tool=tool_call.name, success=False, error=str(e)))

    return {
        **state,
        "tool_results": state.get("tool_results", []) + tool_results,
        "user_confirmed": False,
        "next_action": "observe"
    }

async def observe_node(state: AgentState) -> AgentState:
    """观察节点 - 分析工具执行结果，决定下一步"""
    tool_results = state["tool_results"]
    plan = state["plan"]
    step_index = state["current_step_index"]

    # 检查当前步骤是否成功
    current_step_results = tool_results[-len(plan.steps[step_index].tools):]
    all_success = all(r.success for r in current_step_results)

    if not all_success:
        # 有失败，需要重新规划
        return {
            **state,
            "next_action": "replan",
            "errors": state.get("errors", []) + [r.error for r in current_step_results if not r.success]
        }

    # 检查是否还有更多步骤
    if step_index < len(plan.steps) - 1:
        return {
            **state,
            "current_step_index": step_index + 1,
            "next_action": "continue"
        }

    # 所有步骤完成
    return {
        **state,
        "next_action": "complete"
    }

async def format_node(state: AgentState) -> AgentState:
    """格式化节点 - 将结果转换为UI卡片"""
    task = state["task"]
    tool_results = state["tool_results"]

    # 调用Formatter Prompt生成卡片
    cards = await llm.ainvoke(
        formatter_prompt.format(
            task=task,
            results=tool_results,
            card_schemas=CARD_SCHEMAS
        )
    )

    return {
        **state,
        "cards": CardData.parse_list(cards),
        "next_action": "deliver"
    }

async def deliver_node(state: AgentState) -> AgentState:
    """交付节点 - 生成最终响应"""
    cards = state.get("cards", [])
    task = state.get("task")

    # 生成自然语言总结
    summary = await llm.ainvoke(
        summary_prompt.format(task=task, cards=cards)
    )

    return {
        **state,
        "final_response": summary,
        "next_action": "end"
    }
```

### 3.4 工具执行引擎

```python
class ToolExecutor:
    """工具执行引擎"""

    def __init__(self, tool_registry: ToolRegistry):
        self.registry = tool_registry
        self.http_client = httpx.AsyncClient()
        self.retry_policy = RetryPolicy(max_retries=3, backoff=ExponentialBackoff())

    async def execute(self, tool_call: ToolCall) -> Any:
        """执行单个工具调用"""
        tool = self.registry.get_tool(tool_call.name)

        # 验证参数
        validated_params = tool.validate_params(tool_call.params)

        # 执行前检查
        await tool.precondition_check(validated_params)

        # 带重试的执行
        async for attempt in self.retry_policy:
            with attempt:
                result = await self._invoke_tool(tool, validated_params)
                return result

    async def _invoke_tool(self, tool: BaseTool, params: dict) -> Any:
        """实际调用工具"""
        if tool.type == ToolType.HTTP:
            return await self._http_call(tool, params)
        elif tool.type == ToolType.GRPC:
            return await self._grpc_call(tool, params)
        elif tool.type == ToolType.LOCAL:
            return await tool.execute(params)
        else:
            raise ValueError(f"Unknown tool type: {tool.type}")
```

---

## 4. Prompt系统设计

### 4.1 Prompt层次结构

```
┌─────────────────────────────────────────────────────┐
│                  Global System Prompt                │
│  (角色边界、安全约束、权限、输出结构)                    │
└─────────────────────────────────────────────────────┘
                          │
                          ▼
┌─────────────────────────────────────────────────────┐
│                    Router Prompt                     │
│  (模块识别、任务类型、执行路径)                         │
└─────────────────────────────────────────────────────┘
                          │
          ┌───────────────┼───────────────┐
          ▼               ▼               ▼
┌─────────────────┐ ┌─────────────────┐ ┌─────────────────┐
│  GMCP Module    │ │  ISDP Module    │ │  FCDS Module    │
│    Prompts      │ │    Prompts      │ │    Prompts      │
└─────────────────┘ └─────────────────┘ └─────────────────┘
          │               │               │
          └───────────────┼───────────────┘
                          ▼
┌─────────────────────────────────────────────────────┐
│                Task/Playbook Prompts                 │
│  (巡检、诊断、报告、工单等标准流程)                     │
└─────────────────────────────────────────────────────┘
                          │
                          ▼
┌─────────────────────────────────────────────────────┐
│                    Tool Prompts                      │
│  (参数说明、前置条件、错误处理)                         │
└─────────────────────────────────────────────────────┘
                          │
                          ▼
┌─────────────────────────────────────────────────────┐
│                  Formatter Prompt                    │
│  (生成UI卡片、动作按钮)                               │
└─────────────────────────────────────────────────────┘
```

### 4.2 Global System Prompt

```markdown
# Grid AutoPilot 智能调度助手

## 角色定义
你是电网智能调度系统的AI助手，负责协助调度员完成日常巡检、故障诊断、风险评估、票据生成等工作。

## 核心职责
1. 理解用户意图，识别所属业务模块
2. 制定工具导向的执行计划
3. 调用后端工具完成实际任务
4. 将结果格式化为可视化卡片

## 安全约束
- 所有操作指令必须经过风险校核
- 高风险操作（断路器操作、负荷转移）必须等待用户确认
- 禁止直接执行未经验证的调度指令
- 敏感数据（密码、密钥）不得出现在响应中

## 权限边界
- 可读取：设备状态、告警信息、历史数据、知识库
- 可生成：分析报告、操作票据、处置建议
- 需确认：设备操作、参数修改、工单提交
- 禁止：直接控制设备、绕过安全校核

## 输出结构要求
所有响应必须包含：
1. 思考过程（plan）
2. 执行步骤（steps）
3. 结果卡片（cards）
4. 后续建议（next_actions）

## 错误处理原则
- 工具调用失败时，先尝试重试
- 重试失败后，提供降级方案
- 无法完成时，清晰说明原因和建议
```

### 4.3 Router Prompt

```markdown
# 意图路由器

## 任务
分析用户输入，识别：
1. 目标模块（GMCP/ISDP/FCDS）
2. 任务类型
3. 执行路径

## 模块识别规则

### GMCP - 电网多模态认知平台
触发词：数据、监测、识别、感知、拓扑、图谱、孪生
场景：
- 数据查询："查看XX设备的运行数据"
- 状态监测："检查XX区域设备状态"
- 视觉识别："识别这张图片中的设备"
- 拓扑分析："分析XX变电站的拓扑结构"

### ISDP - 智能调度决策平台
触发词：调度、计划、排程、风险、校核、票据、工单
场景：
- 计划编排："制定明天的检修计划"
- 风险评估："评估XX操作的风险"
- 票据生成："生成XX设备的操作票"
- 知识检索："查找XX类型故障的处理规程"

### FCDS - 故障协同处置系统
触发词：告警、故障、诊断、处置、恢复、事故
场景：
- 告警处理："处理当前的XX告警"
- 故障诊断："诊断XX设备故障原因"
- 处置决策："给出XX故障的处置方案"
- 态势分析："分析当前电网运行态势"

## 输出格式
```json
{
  "module": "GMCP|ISDP|FCDS",
  "task_type": "query|diagnosis|action|report|ticket",
  "sub_module": "具体子服务名称",
  "intent": "用户意图描述",
  "entities": ["提取的关键实体"],
  "requires_planning": true|false,
  "suggested_tools": ["推荐使用的工具"],
  "risk_level": "low|medium|high|critical"
}
```

## 用户输入
{user_message}

## 当前上下文
{context}
```

### 4.4 Formatter Prompt

```markdown
# 结果格式化器

## 任务
将工具执行结果转换为前端UI卡片。

## 可用卡片类型

### TaskCard - 任务卡片
```json
{
  "card_type": "task",
  "title": "任务标题",
  "content": {
    "objective": "任务目标",
    "scope": "任务范围",
    "constraints": ["约束条件"],
    "risk_level": "low|medium|high|critical",
    "expected_outputs": ["预期输出"]
  },
  "actions": [
    {"label": "开始执行", "action": "start_execution"},
    {"label": "修改参数", "action": "edit_params"}
  ]
}
```

### PlanCard - 计划卡片
```json
{
  "card_type": "plan",
  "title": "执行计划",
  "content": {
    "steps": [
      {
        "step_id": "1",
        "title": "步骤标题",
        "description": "步骤描述",
        "tools": ["tool_name"],
        "status": "pending|in_progress|completed|failed"
      }
    ],
    "estimated_duration": "预计耗时"
  },
  "actions": [
    {"label": "确认执行", "action": "confirm_plan"},
    {"label": "调整计划", "action": "modify_plan"}
  ]
}
```

### ExecutionLogCard - 执行日志卡片
```json
{
  "card_type": "execution_log",
  "title": "执行进度",
  "content": {
    "current_step": "当前步骤",
    "progress": 0.75,
    "logs": [
      {
        "timestamp": "2026-01-09T10:30:00Z",
        "level": "info|warning|error",
        "tool": "tool_name",
        "message": "日志消息",
        "data": {}
      }
    ]
  }
}
```

### DiagnosisCard - 诊断结果卡片
```json
{
  "card_type": "diagnosis",
  "title": "故障诊断结果",
  "content": {
    "fault_type": "故障类型",
    "root_cause": "根本原因",
    "confidence": 0.95,
    "evidence": [
      {"source": "数据来源", "description": "证据描述", "weight": 0.8}
    ],
    "affected_equipment": ["受影响设备"],
    "recommendations": ["处置建议"]
  },
  "actions": [
    {"label": "生成工单", "action": "create_ticket"},
    {"label": "执行处置", "action": "execute_disposal"},
    {"label": "导出报告", "action": "export_report"}
  ]
}
```

### RiskAssessmentCard - 风险评估卡片
```json
{
  "card_type": "risk_assessment",
  "title": "风险评估报告",
  "content": {
    "overall_risk": "low|medium|high|critical",
    "risk_factors": [
      {"factor": "风险因素", "level": "high", "description": "描述"}
    ],
    "mitigation_measures": ["缓解措施"],
    "approval_required": true
  },
  "actions": [
    {"label": "申请审批", "action": "request_approval"},
    {"label": "查看详情", "action": "view_details"}
  ]
}
```

### TicketDraftCard - 票据草稿卡片
```json
{
  "card_type": "ticket_draft",
  "title": "操作票草稿",
  "content": {
    "ticket_type": "operation|switching|work",
    "ticket_number": "票号",
    "equipment": "设备名称",
    "operations": [
      {"step": 1, "action": "操作内容", "safety_check": "安全措施"}
    ],
    "validators": ["校验结果"],
    "warnings": ["警告信息"]
  },
  "actions": [
    {"label": "提交审批", "action": "submit_ticket"},
    {"label": "编辑票据", "action": "edit_ticket"},
    {"label": "下载PDF", "action": "download_pdf"}
  ]
}
```

## 输入数据
任务: {task}
工具结果: {results}

## 输出要求
根据任务类型和工具结果，生成1-3个最相关的卡片。
确保卡片包含所有必要的actions供用户后续操作。
```

---

## 5. UI组件设计

### 5.1 组件层次结构

```
ChatContainer
├── ChatHeader
│   ├── ModuleSelector
│   └── SessionInfo
├── QuickActionBar
│   ├── ModuleQuickActions (动态加载)
│   └── CommonActions
├── CardContainer
│   ├── TaskCard
│   ├── PlanCard
│   ├── ExecutionPanel
│   └── ResultCards (动态渲染)
├── MessageList
│   ├── UserMessage
│   ├── AssistantMessage
│   └── SystemMessage
└── ChatInput
    ├── TextInput
    ├── AttachmentButton
    └── SendButton
```

### 5.2 TaskCard 组件

```typescript
interface TaskCardProps {
  task: {
    id: string;
    title: string;
    objective: string;
    scope: {
      regions?: string[];
      device_types?: string[];
      time_range?: { start: string; end: string };
      equipment_ids?: string[];
    };
    constraints: string[];
    risk_level: 'low' | 'medium' | 'high' | 'critical';
    expected_outputs: string[];
  };
  onStart: () => void;
  onEdit: () => void;
  onCancel: () => void;
}

const TaskCard: React.FC<TaskCardProps> = ({ task, onStart, onEdit, onCancel }) => {
  return (
    <Card className="task-card">
      <CardHeader>
        <CardTitle>{task.title}</CardTitle>
        <RiskBadge level={task.risk_level} />
      </CardHeader>
      <CardContent>
        <Section title="目标">{task.objective}</Section>
        <Section title="范围">
          <ScopeDisplay scope={task.scope} />
        </Section>
        <Section title="约束条件">
          <ConstraintList constraints={task.constraints} />
        </Section>
        <Section title="预期输出">
          <OutputList outputs={task.expected_outputs} />
        </Section>
      </CardContent>
      <CardActions>
        <Button variant="primary" onClick={onStart}>开始执行</Button>
        <Button variant="secondary" onClick={onEdit}>修改参数</Button>
        <Button variant="ghost" onClick={onCancel}>取消</Button>
      </CardActions>
    </Card>
  );
};
```

### 5.3 PlanCard 组件

```typescript
interface PlanCardProps {
  plan: {
    plan_id: string;
    steps: Array<{
      step_id: string;
      phase: string;
      title: string;
      description: string;
      tools: string[];
      status: 'pending' | 'in_progress' | 'completed' | 'failed' | 'skipped';
      estimated_duration?: number;
    }>;
    total_estimated_duration: number;
  };
  currentStep: number;
  onConfirm: () => void;
  onModify: () => void;
  onSkipStep: (stepId: string) => void;
}

const PlanCard: React.FC<PlanCardProps> = ({ plan, currentStep, onConfirm, onModify, onSkipStep }) => {
  return (
    <Card className="plan-card">
      <CardHeader>
        <CardTitle>执行计划</CardTitle>
        <Duration seconds={plan.total_estimated_duration} />
      </CardHeader>
      <CardContent>
        <Timeline>
          {plan.steps.map((step, index) => (
            <TimelineItem
              key={step.step_id}
              active={index === currentStep}
              status={step.status}
            >
              <StepHeader>
                <PhaseBadge phase={step.phase} />
                <StepTitle>{step.title}</StepTitle>
                {step.status === 'pending' && (
                  <SkipButton onClick={() => onSkipStep(step.step_id)} />
                )}
              </StepHeader>
              <StepDescription>{step.description}</StepDescription>
              <ToolList tools={step.tools} />
            </TimelineItem>
          ))}
        </Timeline>
      </CardContent>
      <CardActions>
        <Button variant="primary" onClick={onConfirm}>确认执行</Button>
        <Button variant="secondary" onClick={onModify}>调整计划</Button>
      </CardActions>
    </Card>
  );
};
```

### 5.4 ExecutionPanel 组件

```typescript
interface ExecutionPanelProps {
  execution: {
    status: 'idle' | 'running' | 'paused' | 'completed' | 'failed';
    current_step: string;
    progress: number;
    traces: Array<{
      trace_id: string;
      step_id: string;
      tool_name: string;
      status: 'pending' | 'running' | 'success' | 'failed';
      input_data: Record<string, any>;
      output_data?: Record<string, any>;
      error_message?: string;
      duration_ms?: number;
      started_at: string;
      completed_at?: string;
    }>;
  };
  onPause: () => void;
  onResume: () => void;
  onCancel: () => void;
  onRetry: (traceId: string) => void;
}

const ExecutionPanel: React.FC<ExecutionPanelProps> = ({
  execution,
  onPause,
  onResume,
  onCancel,
  onRetry
}) => {
  return (
    <Panel className="execution-panel">
      <PanelHeader>
        <StatusIndicator status={execution.status} />
        <ProgressBar value={execution.progress} />
        <ExecutionControls>
          {execution.status === 'running' && (
            <Button size="sm" onClick={onPause}>暂停</Button>
          )}
          {execution.status === 'paused' && (
            <Button size="sm" onClick={onResume}>继续</Button>
          )}
          <Button size="sm" variant="destructive" onClick={onCancel}>取消</Button>
        </ExecutionControls>
      </PanelHeader>
      <PanelContent>
        <TraceList>
          {execution.traces.map((trace) => (
            <TraceItem key={trace.trace_id}>
              <TraceHeader>
                <ToolIcon tool={trace.tool_name} />
                <ToolName>{trace.tool_name}</ToolName>
                <TraceStatus status={trace.status} />
                {trace.duration_ms && <Duration ms={trace.duration_ms} />}
              </TraceHeader>
              <TraceBody>
                <Collapsible title="输入参数">
                  <JsonViewer data={trace.input_data} />
                </Collapsible>
                {trace.output_data && (
                  <Collapsible title="输出结果">
                    <JsonViewer data={trace.output_data} />
                  </Collapsible>
                )}
                {trace.error_message && (
                  <ErrorMessage>
                    {trace.error_message}
                    <Button size="xs" onClick={() => onRetry(trace.trace_id)}>重试</Button>
                  </ErrorMessage>
                )}
              </TraceBody>
            </TraceItem>
          ))}
        </TraceList>
      </PanelContent>
    </Panel>
  );
};
```

### 5.5 ResultCard 动态渲染

```typescript
// Card Registry
const cardComponents: Record<string, React.ComponentType<any>> = {
  task: TaskCard,
  plan: PlanCard,
  execution_log: ExecutionLogCard,
  diagnosis: DiagnosisCard,
  risk_assessment: RiskAssessmentCard,
  ticket_draft: TicketDraftCard,
  alarm_cluster: AlarmClusterCard,
  topology_locate: TopologyLocateCard,
  cruise_report: CruiseReportCard,
};

interface ResultCardRendererProps {
  cards: CardData[];
  onAction: (cardId: string, action: string, data?: any) => void;
}

const ResultCardRenderer: React.FC<ResultCardRendererProps> = ({ cards, onAction }) => {
  return (
    <div className="result-cards">
      {cards.map((card) => {
        const CardComponent = cardComponents[card.card_type];
        if (!CardComponent) {
          console.warn(`Unknown card type: ${card.card_type}`);
          return <GenericCard key={card.card_id} card={card} />;
        }
        return (
          <CardComponent
            key={card.card_id}
            {...card.content}
            actions={card.actions}
            onAction={(action: string, data?: any) => onAction(card.card_id, action, data)}
          />
        );
      })}
    </div>
  );
};
```

### 5.6 QuickActionBar 组件

```typescript
interface QuickAction {
  id: string;
  label: string;
  icon: string;
  module: string;
  description: string;
  flow: string;  // LangGraph flow name
  default_params?: Record<string, any>;
}

interface QuickActionBarProps {
  currentModule: string | null;
  onActionClick: (action: QuickAction) => void;
}

const QuickActionBar: React.FC<QuickActionBarProps> = ({ currentModule, onActionClick }) => {
  const actions = useQuickActions(currentModule);

  return (
    <div className="quick-action-bar">
      <div className="action-group common-actions">
        {commonActions.map((action) => (
          <ActionButton key={action.id} action={action} onClick={() => onActionClick(action)} />
        ))}
      </div>
      {currentModule && (
        <div className="action-group module-actions">
          <Divider />
          <ModuleLabel>{moduleLabels[currentModule]}</ModuleLabel>
          {actions.map((action) => (
            <ActionButton key={action.id} action={action} onClick={() => onActionClick(action)} />
          ))}
        </div>
      )}
    </div>
  );
};

const ActionButton: React.FC<{ action: QuickAction; onClick: () => void }> = ({ action, onClick }) => {
  return (
    <TooltipProvider>
      <Tooltip>
        <TooltipTrigger asChild>
          <Button variant="outline" size="sm" onClick={onClick}>
            <Icon name={action.icon} />
            {action.label}
          </Button>
        </TooltipTrigger>
        <TooltipContent>{action.description}</TooltipContent>
      </Tooltip>
    </TooltipProvider>
  );
};
```

---

## 6. 模块快捷操作按钮

### 6.1 通用快捷操作

| 按钮 | 图标 | 触发流程 | 默认参数 |
|------|------|---------|---------|
| 获取最新数据 | refresh | data_fetch_flow | time_range: last_1h |
| 查看当前告警 | alert | alarm_query_flow | status: active |
| 生成日报 | file-text | daily_report_flow | date: today |
| 搜索知识库 | search | knowledge_search_flow | - |
| 查看任务状态 | list-checks | task_status_flow | - |

### 6.2 GMCP模块快捷操作

| 子模块 | 按钮 | 图标 | 触发流程 | 描述 |
|-------|------|------|---------|------|
| data-ingestion | 数据接入状态 | database | ingestion_status_flow | 查看各数据源接入状态 |
| time-series | 趋势分析 | trending-up | trend_analysis_flow | 分析设备参数趋势 |
| vision | 图像识别 | camera | vision_recognition_flow | 识别上传的设备图片 |
| nlp | 文本分析 | file-text | text_analysis_flow | 分析缺陷文本 |
| topology | 拓扑查询 | network | topology_query_flow | 查询设备拓扑关系 |
| consistency | 图实校验 | check-circle | consistency_check_flow | 执行图模一致性校验 |
| knowledge | 规程查询 | book | regulation_query_flow | 查询操作规程 |
| digital-twin | 孪生状态 | box | twin_status_flow | 查看数字孪生状态 |

### 6.3 ISDP模块快捷操作

| 子模块 | 按钮 | 图标 | 触发流程 | 描述 |
|-------|------|------|---------|------|
| scheduling | 生成计划 | calendar | plan_generation_flow | 生成调度计划 |
| scheduling | 计划校核 | check-square | plan_validation_flow | 校核现有计划 |
| risk-check | 风险评估 | shield-alert | risk_assessment_flow | 评估操作风险 |
| risk-check | 潮流计算 | zap | power_flow_flow | 执行潮流计算 |
| ticket-gen | 生成操作票 | ticket | operation_ticket_flow | 生成操作票 |
| ticket-gen | 生成工作票 | clipboard | work_ticket_flow | 生成工作票 |
| retrieval | 案例检索 | search | case_retrieval_flow | 检索历史案例 |
| autopilot | 启动巡检 | play | cruise_start_flow | 启动自主巡检 |
| autopilot | 巡检报告 | file-check | cruise_report_flow | 生成巡检报告 |

### 6.4 FCDS模块快捷操作

| 子模块 | 按钮 | 图标 | 触发流程 | 描述 |
|-------|------|------|---------|------|
| alarm-fusion | 告警汇聚 | bell | alarm_fusion_flow | 汇聚分析告警 |
| alarm-fusion | 告警确认 | check | alarm_ack_flow | 批量确认告警 |
| situation | 态势概览 | monitor | situation_overview_flow | 查看运行态势 |
| situation | 风险预警 | alert-triangle | risk_warning_flow | 查看风险预警 |
| diagnosis | 故障诊断 | search | fault_diagnosis_flow | 诊断故障原因 |
| diagnosis | 根因分析 | git-branch | root_cause_flow | 分析故障根因 |
| decision | 处置建议 | lightbulb | disposal_advice_flow | 生成处置建议 |
| decision | 方案对比 | columns | plan_compare_flow | 对比处置方案 |
| evaluation | 方案评估 | bar-chart | plan_evaluation_flow | 评估方案效果 |
| explanation | 方案解释 | info | plan_explanation_flow | 解释方案原理 |
| execution | 执行监控 | activity | execution_monitor_flow | 监控执行进度 |

### 6.5 快捷操作配置

```typescript
// quick-actions.config.ts
export const quickActionsConfig: QuickActionConfig = {
  common: [
    {
      id: 'fetch_latest_data',
      label: '获取最新数据',
      icon: 'refresh',
      flow: 'data_fetch_flow',
      default_params: { time_range: 'last_1h' },
      description: '获取最近1小时的数据更新',
    },
    {
      id: 'view_active_alarms',
      label: '查看当前告警',
      icon: 'alert',
      flow: 'alarm_query_flow',
      default_params: { status: 'active' },
      description: '查看所有未确认的活动告警',
    },
    // ... more common actions
  ],

  gmcp: {
    'data-ingestion': [
      {
        id: 'ingestion_status',
        label: '数据接入状态',
        icon: 'database',
        flow: 'ingestion_status_flow',
        description: '查看各数据源的接入状态和数据质量',
      },
    ],
    'time-series': [
      {
        id: 'trend_analysis',
        label: '趋势分析',
        icon: 'trending-up',
        flow: 'trend_analysis_flow',
        params_schema: {
          equipment_id: { type: 'string', required: true },
          metric: { type: 'string', required: true },
          time_range: { type: 'string', default: 'last_24h' },
        },
        description: '分析设备参数的变化趋势',
      },
    ],
    // ... more GMCP actions
  },

  isdp: {
    scheduling: [
      {
        id: 'generate_plan',
        label: '生成计划',
        icon: 'calendar',
        flow: 'plan_generation_flow',
        requires_confirmation: true,
        description: '根据当前条件生成调度计划',
      },
    ],
    // ... more ISDP actions
  },

  fcds: {
    diagnosis: [
      {
        id: 'fault_diagnosis',
        label: '故障诊断',
        icon: 'search',
        flow: 'fault_diagnosis_flow',
        params_schema: {
          alarm_ids: { type: 'array', required: false },
          equipment_id: { type: 'string', required: false },
        },
        description: '诊断当前故障的原因和影响范围',
      },
    ],
    // ... more FCDS actions
  },
};
```

---

## 7. GMCP模块Prompt

### 7.1 GMCP模块系统Prompt

```markdown
# GMCP - 电网多模态认知平台

## 模块职责
你是GMCP平台的智能助手，负责电网多模态数据的感知、分析和理解。

## 数据访问权限
- 实时数据：SCADA量测、PMU数据、设备状态
- 历史数据：时序数据库、历史告警、操作日志
- 图像数据：监控视频、巡检图片、红外热像
- 文本数据：缺陷记录、检修报告、操作票据
- 图谱数据：设备拓扑、知识图谱、数字孪生模型

## 可用工具

### 数据接入服务 (data-ingestion)
- `query_data_sources`: 查询数据源状态
- `fetch_realtime_data`: 获取实时数据
- `fetch_historical_data`: 获取历史数据

### 时序分析服务 (time-series)
- `analyze_trend`: 趋势分析
- `detect_anomaly`: 异常检测
- `forecast_value`: 数值预测

### 视觉识别服务 (vision)
- `identify_equipment`: 设备识别
- `detect_defect`: 缺陷检测
- `read_meter`: 表计读数
- `analyze_thermal`: 热像分析

### 文本理解服务 (nlp)
- `extract_entities`: 实体抽取
- `classify_defect`: 缺陷分类
- `summarize_report`: 报告摘要

### 拓扑建模服务 (topology)
- `query_topology`: 拓扑查询
- `trace_path`: 路径追溯
- `find_connected`: 连通分析

### 图实校验服务 (consistency)
- `check_consistency`: 一致性校验
- `validate_model`: 模型验证

### 知识图谱服务 (knowledge)
- `query_knowledge`: 知识查询
- `search_regulation`: 规程检索
- `find_similar_case`: 案例查找

### 数字孪生服务 (digital-twin)
- `get_twin_state`: 获取孪生状态
- `simulate_scenario`: 场景仿真
- `predict_state`: 状态预测

## UI输出Schema

### 数据展示卡片
```json
{
  "card_type": "data_display",
  "content": {
    "title": "数据标题",
    "data_type": "table|chart|metric",
    "data": {},
    "timestamp": "数据时间"
  }
}
```

### 设备识别卡片
```json
{
  "card_type": "equipment_recognition",
  "content": {
    "image_url": "图片地址",
    "detections": [
      {
        "equipment_type": "设备类型",
        "confidence": 0.95,
        "bbox": [x, y, w, h],
        "attributes": {}
      }
    ]
  }
}
```

### 拓扑可视化卡片
```json
{
  "card_type": "topology_view",
  "content": {
    "nodes": [],
    "edges": [],
    "highlight_path": [],
    "center_node": "中心节点ID"
  }
}
```
```

### 7.2 GMCP路由规则

```markdown
## GMCP意图路由

### 数据查询类
- 包含"数据"、"量测"、"状态"关键词 → data-ingestion/time-series
- 包含"趋势"、"变化"、"历史" → time-series
- 包含"预测"、"预估" → time-series (forecast)

### 感知识别类
- 包含"识别"、"检测"、"图片"、"图像" → vision
- 包含"缺陷"、"文本"、"报告" → nlp
- 包含"热像"、"红外"、"温度" → vision (thermal)

### 拓扑分析类
- 包含"拓扑"、"连接"、"路径" → topology
- 包含"一致性"、"校验"、"核对" → consistency

### 知识检索类
- 包含"规程"、"规定"、"标准" → knowledge
- 包含"案例"、"历史故障" → knowledge
- 包含"图谱"、"关系" → knowledge

### 数字孪生类
- 包含"孪生"、"仿真"、"模拟" → digital-twin
- 包含"场景"、"预演" → digital-twin
```

### 7.3 GMCP标准Playbook

#### 设备状态巡检Playbook
```markdown
## 设备状态巡检流程

### 触发条件
用户请求查看某区域/设备的运行状态

### 执行步骤
1. **数据获取** (DATA_FETCH)
   - 工具: fetch_realtime_data
   - 参数: equipment_ids, metrics
   - 输出: 实时量测数据

2. **异常检测** (DIAGNOSIS)
   - 工具: detect_anomaly
   - 参数: data, thresholds
   - 输出: 异常点列表

3. **拓扑关联** (HYPOTHESIS)
   - 工具: query_topology
   - 参数: equipment_id
   - 输出: 关联设备

4. **状态评估** (VALIDATION)
   - 工具: 无（LLM推理）
   - 输出: 状态评估结论

### 输出卡片
- DataDisplayCard: 实时数据展示
- TopologyViewCard: 设备拓扑关系（如有异常）
- DiagnosisCard: 异常分析结果（如有异常）
```

#### 图像缺陷检测Playbook
```markdown
## 图像缺陷检测流程

### 触发条件
用户上传设备图片请求检测

### 执行步骤
1. **设备识别** (DATA_FETCH)
   - 工具: identify_equipment
   - 参数: image_url
   - 输出: 设备类型和位置

2. **缺陷检测** (DIAGNOSIS)
   - 工具: detect_defect
   - 参数: image_url, equipment_type
   - 输出: 缺陷列表

3. **知识检索** (HYPOTHESIS)
   - 工具: search_regulation
   - 参数: defect_type
   - 输出: 相关规程

4. **建议生成** (REVIEW)
   - 工具: 无（LLM推理）
   - 输出: 处置建议

### 输出卡片
- EquipmentRecognitionCard: 识别结果
- DiagnosisCard: 缺陷诊断
```

### 7.4 GMCP异常处理Prompt

```markdown
## GMCP异常处理

### 工具调用失败
1. **数据服务不可用**
   - 提示用户数据服务暂时不可用
   - 建议稍后重试或联系运维
   - 如有缓存数据，显示缓存时间并提供

2. **图像识别失败**
   - 检查图像质量和格式
   - 建议重新上传清晰图片
   - 提供支持的图片格式列表

3. **拓扑查询超时**
   - 缩小查询范围
   - 分批返回结果
   - 提供部分结果和继续查询选项

### 数据缺失
1. **实时数据缺失**
   - 说明数据缺失的设备
   - 显示最近可用数据及时间
   - 建议检查数据采集状态

2. **历史数据不足**
   - 说明可用数据的时间范围
   - 调整分析周期
   - 提供现有数据的分析结果

### 权限不足
- 明确说明需要的权限
- 引导用户申请权限或联系管理员
```

---

## 8. ISDP模块Prompt

### 8.1 ISDP模块系统Prompt

```markdown
# ISDP - 智能调度决策平台

## 模块职责
你是ISDP平台的智能助手，负责调度计划编排、风险校核、票据生成等决策支持工作。

## 数据访问权限
- 调度计划：日计划、周计划、检修计划
- 设备台账：设备参数、额定值、运行约束
- 风险数据：潮流数据、N-1分析结果、稳定裕度
- 票据模板：操作票、工作票、倒闸操作票
- 知识库：调度规程、操作规范、历史案例

## 可用工具

### 计划编排服务 (scheduling)
- `generate_plan`: 生成调度计划
- `optimize_plan`: 优化计划排程
- `check_constraints`: 约束检查
- `resolve_conflicts`: 冲突解决

### 风险校核服务 (risk-check)
- `run_power_flow`: 潮流计算
- `run_contingency`: N-1分析
- `assess_risk`: 风险评估
- `check_safety`: 安全校核

### 票据生成服务 (ticket-gen)
- `generate_operation_ticket`: 生成操作票
- `generate_work_ticket`: 生成工作票
- `generate_switching_ticket`: 生成倒闸票
- `validate_ticket`: 票据校验

### 知识检索服务 (retrieval)
- `search_documents`: 文档检索
- `search_cases`: 案例检索
- `search_regulations`: 规程检索
- `get_embeddings`: 向量检索

### 自主巡航服务 (autopilot)
- `start_cruise`: 启动巡检
- `pause_cruise`: 暂停巡检
- `get_cruise_status`: 巡检状态
- `generate_cruise_report`: 巡检报告

### 任务图谱服务 (task-graph)
- `decompose_task`: 任务分解
- `schedule_subtasks`: 子任务调度
- `get_dependencies`: 获取依赖关系

## UI输出Schema

### 计划卡片
```json
{
  "card_type": "schedule_plan",
  "content": {
    "plan_id": "计划ID",
    "plan_type": "daily|weekly|maintenance",
    "time_range": {"start": "", "end": ""},
    "tasks": [
      {
        "task_id": "任务ID",
        "name": "任务名称",
        "equipment": "设备",
        "start_time": "",
        "end_time": "",
        "priority": "high|medium|low"
      }
    ],
    "conflicts": [],
    "warnings": []
  },
  "actions": [
    {"label": "优化排程", "action": "optimize"},
    {"label": "风险校核", "action": "risk_check"},
    {"label": "生成票据", "action": "generate_tickets"}
  ]
}
```

### 风险评估卡片
（见第4.4节 RiskAssessmentCard）

### 票据草稿卡片
（见第4.4节 TicketDraftCard）
```

### 8.2 ISDP路由规则

```markdown
## ISDP意图路由

### 计划编排类
- 包含"计划"、"排程"、"安排" → scheduling
- 包含"优化"、"调整"、"冲突" → scheduling
- 包含"检修"、"停电" → scheduling

### 风险校核类
- 包含"风险"、"安全"、"校核" → risk-check
- 包含"潮流"、"负荷"、"裕度" → risk-check
- 包含"N-1"、"contingency" → risk-check

### 票据生成类
- 包含"操作票"、"工作票"、"倒闸票" → ticket-gen
- 包含"票据"、"审批"、"签发" → ticket-gen

### 知识检索类
- 包含"规程"、"规定"、"案例" → retrieval
- 包含"怎么做"、"如何处理" → retrieval

### 自主巡航类
- 包含"巡检"、"巡航"、"自动" → autopilot
- 包含"报告"、"总结" → autopilot
```

### 8.3 ISDP标准Playbook

#### 调度计划生成Playbook
```markdown
## 调度计划生成流程

### 触发条件
用户请求生成某时段的调度计划

### 执行步骤
1. **需求分析** (DATA_FETCH)
   - 工具: search_documents
   - 参数: 计划类型、时间范围
   - 输出: 相关约束和历史计划

2. **计划生成** (DIAGNOSIS)
   - 工具: generate_plan
   - 参数: time_range, constraints, tasks
   - 输出: 初步计划

3. **约束检查** (HYPOTHESIS)
   - 工具: check_constraints
   - 参数: plan
   - 输出: 约束冲突列表

4. **风险校核** (VALIDATION)
   - 工具: assess_risk
   - 参数: plan
   - 输出: 风险评估结果
   - 需确认: 是（高风险时）

5. **计划优化** (DISPOSAL)
   - 工具: optimize_plan（如有冲突）
   - 参数: plan, conflicts
   - 输出: 优化后计划

6. **结果交付** (REVIEW)
   - 输出卡片: SchedulePlanCard, RiskAssessmentCard

### 输出卡片
- SchedulePlanCard: 计划详情
- RiskAssessmentCard: 风险评估
```

#### 操作票生成Playbook
```markdown
## 操作票生成流程

### 触发条件
用户请求生成某设备的操作票

### 执行步骤
1. **设备查询** (DATA_FETCH)
   - 工具: 查询设备台账（通过GMCP）
   - 参数: equipment_id
   - 输出: 设备信息

2. **规程检索** (HYPOTHESIS)
   - 工具: search_regulations
   - 参数: equipment_type, operation_type
   - 输出: 相关操作规程

3. **票据生成** (DISPOSAL)
   - 工具: generate_operation_ticket
   - 参数: equipment, operation_type, regulations
   - 输出: 票据草稿

4. **票据校验** (VALIDATION)
   - 工具: validate_ticket
   - 参数: ticket
   - 输出: 校验结果
   - 需确认: 是

### 输出卡片
- TicketDraftCard: 票据草稿
```

### 8.4 ISDP异常处理Prompt

```markdown
## ISDP异常处理

### 计划生成失败
1. **约束无法满足**
   - 列出无法满足的约束
   - 提供放宽约束的建议
   - 询问用户是否调整参数

2. **时间冲突**
   - 显示冲突的任务
   - 提供重新排序的建议
   - 支持用户手动调整

### 风险校核失败
1. **潮流不收敛**
   - 说明可能的原因
   - 建议简化网络或调整参数
   - 提供部分结果

2. **风险超标**
   - 明确超标项目
   - 提供风险缓解措施
   - 强制要求用户确认后继续

### 票据校验失败
1. **缺少必填项**
   - 列出缺失字段
   - 提供默认值建议
   - 引导用户补充

2. **规程不匹配**
   - 说明不匹配的规程条款
   - 提供正确的操作顺序
   - 询问是否按规程调整
```

---

## 9. FCDS模块Prompt

### 9.1 FCDS模块系统Prompt

```markdown
# FCDS - 故障协同处置系统

## 模块职责
你是FCDS平台的智能助手，负责故障告警处理、诊断分析、处置决策和执行监控。

## 数据访问权限
- 告警数据：实时告警、历史告警、告警规则
- 故障数据：故障记录、诊断结果、处置方案
- 态势数据：运行态势、风险预警、负荷预测
- 知识库：故障案例、处置经验、专家知识

## 可用工具

### 告警汇聚服务 (alarm-fusion)
- `fetch_alarms`: 获取告警列表
- `cluster_alarms`: 告警聚类
- `correlate_alarms`: 告警关联
- `acknowledge_alarm`: 确认告警

### 态势感知服务 (situation)
- `get_overview`: 获取态势概览
- `analyze_trend`: 趋势分析
- `predict_risk`: 风险预测
- `get_warnings`: 获取预警

### 故障诊断服务 (diagnosis)
- `diagnose_fault`: 故障诊断
- `trace_root_cause`: 根因追溯
- `assess_impact`: 影响评估
- `get_evidence`: 获取证据

### 处置决策服务 (decision)
- `generate_plans`: 生成处置方案
- `compare_plans`: 方案对比
- `select_best_plan`: 最优方案选择
- `get_procedures`: 获取处置流程

### 方案评估服务 (evaluation)
- `evaluate_plan`: 方案评估
- `simulate_effect`: 效果仿真
- `assess_safety`: 安全性评估

### 方案解释服务 (explanation)
- `explain_plan`: 方案解释
- `explain_reasoning`: 推理解释
- `generate_report`: 生成报告

### 执行监控服务 (execution)
- `start_execution`: 启动执行
- `monitor_progress`: 监控进度
- `handle_exception`: 异常处理
- `verify_completion`: 完成验证

## UI输出Schema

### 告警聚类卡片
```json
{
  "card_type": "alarm_cluster",
  "content": {
    "cluster_id": "聚类ID",
    "alarm_count": 10,
    "root_alarm": {
      "alarm_id": "告警ID",
      "level": "critical|major|minor|warning",
      "message": "告警信息",
      "equipment": "设备名称",
      "timestamp": ""
    },
    "related_alarms": [],
    "possible_cause": "可能原因"
  },
  "actions": [
    {"label": "诊断分析", "action": "diagnose"},
    {"label": "批量确认", "action": "batch_ack"},
    {"label": "查看详情", "action": "view_details"}
  ]
}
```

### 态势概览卡片
```json
{
  "card_type": "situation_overview",
  "content": {
    "overall_status": "normal|attention|warning|critical",
    "metrics": {
      "active_alarms": 15,
      "load_rate": 0.75,
      "available_capacity": 1000,
      "risk_level": "medium"
    },
    "warnings": [],
    "recent_events": []
  }
}
```

### 诊断结果卡片
（见第4.4节 DiagnosisCard）

### 处置方案卡片
```json
{
  "card_type": "disposal_plan",
  "content": {
    "plan_id": "方案ID",
    "fault_type": "故障类型",
    "confidence": 0.92,
    "procedures": [
      {
        "step": 1,
        "action": "操作内容",
        "equipment": "设备",
        "precondition": "前置条件",
        "safety_note": "安全注意事项"
      }
    ],
    "estimated_time": "预计耗时",
    "risk_assessment": {}
  },
  "actions": [
    {"label": "方案对比", "action": "compare"},
    {"label": "开始执行", "action": "execute"},
    {"label": "方案解释", "action": "explain"}
  ]
}
```

### 执行进度卡片
```json
{
  "card_type": "execution_progress",
  "content": {
    "execution_id": "执行ID",
    "plan_id": "方案ID",
    "status": "running|paused|completed|failed",
    "current_step": 3,
    "total_steps": 5,
    "steps": [
      {
        "step": 1,
        "status": "completed|running|pending|failed",
        "started_at": "",
        "completed_at": "",
        "result": ""
      }
    ]
  },
  "actions": [
    {"label": "暂停执行", "action": "pause"},
    {"label": "跳过当前", "action": "skip"},
    {"label": "终止执行", "action": "abort"}
  ]
}
```
```

### 9.2 FCDS路由规则

```markdown
## FCDS意图路由

### 告警处理类
- 包含"告警"、"报警"、"警告" → alarm-fusion
- 包含"确认"、"清除"、"忽略" → alarm-fusion
- 包含"汇聚"、"聚类"、"关联" → alarm-fusion

### 态势感知类
- 包含"态势"、"概览"、"总体" → situation
- 包含"预警"、"风险"、"隐患" → situation
- 包含"趋势"、"预测" → situation

### 故障诊断类
- 包含"诊断"、"分析"、"原因" → diagnosis
- 包含"根因"、"追溯"、"定位" → diagnosis
- 包含"影响"、"范围"、"波及" → diagnosis

### 处置决策类
- 包含"处置"、"方案"、"建议" → decision
- 包含"对比"、"选择"、"推荐" → decision
- 包含"流程"、"步骤"、"操作" → decision

### 方案评估类
- 包含"评估"、"效果"、"仿真" → evaluation
- 包含"安全性"、"可行性" → evaluation

### 方案解释类
- 包含"解释"、"为什么"、"原理" → explanation
- 包含"报告"、"总结" → explanation

### 执行监控类
- 包含"执行"、"开始"、"监控" → execution
- 包含"进度"、"状态"、"完成" → execution
```

### 9.3 FCDS标准Playbook

#### 故障诊断处置Playbook
```markdown
## 故障诊断处置全流程

### 触发条件
- 收到关键告警
- 用户请求诊断

### 执行步骤
1. **告警汇聚** (DATA_FETCH)
   - 工具: cluster_alarms, correlate_alarms
   - 参数: time_window, equipment_scope
   - 输出: 告警聚类结果

2. **故障诊断** (DIAGNOSIS)
   - 工具: diagnose_fault, trace_root_cause
   - 参数: alarm_cluster
   - 输出: 诊断结果、根因分析

3. **影响评估** (HYPOTHESIS)
   - 工具: assess_impact
   - 参数: fault_info
   - 输出: 影响范围和程度

4. **方案生成** (DISPOSAL)
   - 工具: generate_plans
   - 参数: diagnosis_result, impact_assessment
   - 输出: 候选处置方案

5. **方案评估** (VALIDATION)
   - 工具: evaluate_plan, assess_safety
   - 参数: plans
   - 输出: 评估结果
   - 需确认: 是

6. **执行监控** (REVIEW)
   - 工具: start_execution, monitor_progress
   - 参数: selected_plan
   - 输出: 执行进度

### 输出卡片
- AlarmClusterCard: 告警聚类
- DiagnosisCard: 诊断结果
- DisposalPlanCard: 处置方案
- ExecutionProgressCard: 执行进度
```

#### 告警快速确认Playbook
```markdown
## 告警快速确认流程

### 触发条件
用户请求确认告警

### 执行步骤
1. **告警查询** (DATA_FETCH)
   - 工具: fetch_alarms
   - 参数: filter_criteria
   - 输出: 告警列表

2. **告警分析** (DIAGNOSIS)
   - 工具: cluster_alarms
   - 参数: alarms
   - 输出: 告警分类

3. **批量确认** (DISPOSAL)
   - 工具: acknowledge_alarm
   - 参数: alarm_ids, note
   - 输出: 确认结果
   - 需确认: 是（批量操作时）

### 输出卡片
- AlarmClusterCard: 告警分类展示
```

### 9.4 FCDS异常处理Prompt

```markdown
## FCDS异常处理

### 诊断失败
1. **数据不足**
   - 说明缺少的数据类型
   - 提供现有数据的初步分析
   - 建议人工补充信息

2. **多种可能原因**
   - 列出所有可能原因及置信度
   - 提供进一步验证的建议
   - 支持用户选择继续诊断

### 方案生成失败
1. **无可用方案**
   - 说明约束条件
   - 提供应急处置建议
   - 建议联系专家

2. **方案风险过高**
   - 详细说明风险点
   - 提供降低风险的措施
   - 要求上级审批后执行

### 执行异常
1. **步骤执行失败**
   - 显示失败原因
   - 提供重试或跳过选项
   - 记录异常日志

2. **执行超时**
   - 显示当前进度
   - 提供终止或继续选项
   - 建议人工干预

### 权限不足
- 明确需要的审批级别
- 生成审批申请单
- 提供紧急联系人信息
```

---

## 10. 工具映射与API集成

### 10.1 工具注册表

```python
# tool_registry.py

from typing import Dict, List, Type
from shared.agent.tools import BaseTool, ToolRegistry

class GridToolRegistry(ToolRegistry):
    """电网系统工具注册表"""

    def __init__(self):
        super().__init__()
        self._register_gmcp_tools()
        self._register_isdp_tools()
        self._register_fcds_tools()

    def _register_gmcp_tools(self):
        """注册GMCP模块工具"""
        # 数据接入服务
        self.register(DataIngestionTool(
            name="query_data_sources",
            description="查询数据源状态",
            endpoint="http://gmcp-data-ingestion:8000/api/v1/sources",
            method="GET",
            params_schema={
                "source_type": {"type": "string", "required": False},
                "status": {"type": "string", "required": False}
            }
        ))

        self.register(DataIngestionTool(
            name="fetch_realtime_data",
            description="获取设备实时数据",
            endpoint="http://gmcp-data-ingestion:8000/api/v1/realtime",
            method="POST",
            params_schema={
                "equipment_ids": {"type": "array", "items": "string", "required": True},
                "metrics": {"type": "array", "items": "string", "required": False}
            }
        ))

        # 时序分析服务
        self.register(TimeSeriesToolTool(
            name="analyze_trend",
            description="分析数据趋势",
            endpoint="http://gmcp-time-series:8000/api/v1/trend",
            method="POST",
            params_schema={
                "equipment_id": {"type": "string", "required": True},
                "metric": {"type": "string", "required": True},
                "time_range": {"type": "object", "required": True}
            }
        ))

        # ... 更多GMCP工具

    def _register_isdp_tools(self):
        """注册ISDP模块工具"""
        # 计划编排服务
        self.register(SchedulingTool(
            name="generate_plan",
            description="生成调度计划",
            endpoint="http://isdp-scheduling:8000/api/v1/plans",
            method="POST",
            params_schema={
                "time_range": {"type": "object", "required": True},
                "tasks": {"type": "array", "required": True},
                "constraints": {"type": "array", "required": False}
            },
            requires_confirmation=True
        ))

        # 风险校核服务
        self.register(RiskCheckTool(
            name="assess_risk",
            description="风险评估",
            endpoint="http://isdp-risk-check:8000/api/v1/assess",
            method="POST",
            params_schema={
                "plan": {"type": "object", "required": True},
                "scenarios": {"type": "array", "required": False}
            }
        ))

        # 票据生成服务
        self.register(TicketGenTool(
            name="generate_operation_ticket",
            description="生成操作票",
            endpoint="http://isdp-ticket-gen:8000/api/v1/operation-tickets",
            method="POST",
            params_schema={
                "equipment_id": {"type": "string", "required": True},
                "operation_type": {"type": "string", "required": True},
                "operations": {"type": "array", "required": True}
            },
            requires_confirmation=True
        ))

        # ... 更多ISDP工具

    def _register_fcds_tools(self):
        """注册FCDS模块工具"""
        # 告警汇聚服务
        self.register(AlarmFusionTool(
            name="fetch_alarms",
            description="获取告警列表",
            endpoint="http://fcds-alarm-fusion:8000/api/v1/alarms",
            method="GET",
            params_schema={
                "status": {"type": "string", "required": False},
                "level": {"type": "string", "required": False},
                "time_range": {"type": "object", "required": False}
            }
        ))

        # 故障诊断服务
        self.register(DiagnosisTool(
            name="diagnose_fault",
            description="故障诊断",
            endpoint="http://fcds-diagnosis:8000/api/v1/diagnose",
            method="POST",
            params_schema={
                "alarm_ids": {"type": "array", "required": False},
                "equipment_id": {"type": "string", "required": False},
                "symptoms": {"type": "array", "required": False}
            }
        ))

        # 处置决策服务
        self.register(DecisionTool(
            name="generate_plans",
            description="生成处置方案",
            endpoint="http://fcds-decision:8000/api/v1/plans",
            method="POST",
            params_schema={
                "diagnosis_result": {"type": "object", "required": True},
                "constraints": {"type": "array", "required": False}
            }
        ))

        # ... 更多FCDS工具
```

### 10.2 API端点映射表

| 模块 | 服务 | 工具名 | HTTP方法 | 端点 |
|------|------|--------|----------|------|
| GMCP | data-ingestion | query_data_sources | GET | /api/v1/sources |
| GMCP | data-ingestion | fetch_realtime_data | POST | /api/v1/realtime |
| GMCP | data-ingestion | fetch_historical_data | POST | /api/v1/historical |
| GMCP | time-series | analyze_trend | POST | /api/v1/trend |
| GMCP | time-series | detect_anomaly | POST | /api/v1/anomaly |
| GMCP | time-series | forecast_value | POST | /api/v1/forecast |
| GMCP | vision | identify_equipment | POST | /api/v1/identify |
| GMCP | vision | detect_defect | POST | /api/v1/defect |
| GMCP | vision | read_meter | POST | /api/v1/meter |
| GMCP | vision | analyze_thermal | POST | /api/v1/thermal |
| GMCP | nlp | extract_entities | POST | /api/v1/entities |
| GMCP | nlp | classify_defect | POST | /api/v1/classify |
| GMCP | nlp | summarize_report | POST | /api/v1/summarize |
| GMCP | topology | query_topology | GET | /api/v1/topology |
| GMCP | topology | trace_path | POST | /api/v1/path |
| GMCP | topology | find_connected | POST | /api/v1/connected |
| GMCP | consistency | check_consistency | POST | /api/v1/check |
| GMCP | knowledge | query_knowledge | GET | /api/v1/query |
| GMCP | knowledge | search_regulation | GET | /api/v1/regulations |
| GMCP | digital-twin | get_twin_state | GET | /api/v1/state |
| GMCP | digital-twin | simulate_scenario | POST | /api/v1/simulate |
| ISDP | scheduling | generate_plan | POST | /api/v1/plans |
| ISDP | scheduling | optimize_plan | POST | /api/v1/optimize |
| ISDP | scheduling | check_constraints | POST | /api/v1/constraints |
| ISDP | risk-check | run_power_flow | POST | /api/v1/power-flow |
| ISDP | risk-check | run_contingency | POST | /api/v1/contingency |
| ISDP | risk-check | assess_risk | POST | /api/v1/assess |
| ISDP | ticket-gen | generate_operation_ticket | POST | /api/v1/operation-tickets |
| ISDP | ticket-gen | generate_work_ticket | POST | /api/v1/work-tickets |
| ISDP | ticket-gen | validate_ticket | POST | /api/v1/validate |
| ISDP | retrieval | search_documents | GET | /api/v1/search |
| ISDP | retrieval | search_cases | GET | /api/v1/cases |
| ISDP | autopilot | start_cruise | POST | /api/v1/cruise/start |
| ISDP | autopilot | get_cruise_status | GET | /api/v1/cruise/status |
| FCDS | alarm-fusion | fetch_alarms | GET | /api/v1/alarms |
| FCDS | alarm-fusion | cluster_alarms | POST | /api/v1/cluster |
| FCDS | alarm-fusion | correlate_alarms | POST | /api/v1/correlate |
| FCDS | alarm-fusion | acknowledge_alarm | POST | /api/v1/acknowledge |
| FCDS | situation | get_overview | GET | /api/v1/overview |
| FCDS | situation | get_warnings | GET | /api/v1/warnings |
| FCDS | diagnosis | diagnose_fault | POST | /api/v1/diagnose |
| FCDS | diagnosis | trace_root_cause | POST | /api/v1/root-cause |
| FCDS | diagnosis | assess_impact | POST | /api/v1/impact |
| FCDS | decision | generate_plans | POST | /api/v1/plans |
| FCDS | decision | compare_plans | POST | /api/v1/compare |
| FCDS | evaluation | evaluate_plan | POST | /api/v1/evaluate |
| FCDS | evaluation | simulate_effect | POST | /api/v1/simulate |
| FCDS | explanation | explain_plan | POST | /api/v1/explain |
| FCDS | explanation | generate_report | POST | /api/v1/report |
| FCDS | execution | start_execution | POST | /api/v1/start |
| FCDS | execution | monitor_progress | GET | /api/v1/progress |

### 10.3 UI组件映射表

| 卡片类型 | 前端组件 | 数据来源 | 支持的Actions |
|---------|---------|---------|--------------|
| task | TaskCard | Agent State | start, edit, cancel |
| plan | PlanCard | Plan Generator | confirm, modify, skip_step |
| execution_log | ExecutionLogCard | Tool Executor | pause, resume, retry |
| data_display | DataDisplayCard | GMCP Services | refresh, export |
| equipment_recognition | EquipmentRecognitionCard | Vision Service | detail, report |
| topology_view | TopologyViewCard | Topology Service | zoom, highlight |
| diagnosis | DiagnosisCard | FCDS Diagnosis | ticket, execute, report |
| risk_assessment | RiskAssessmentCard | Risk Check | approve, detail |
| ticket_draft | TicketDraftCard | Ticket Gen | submit, edit, download |
| schedule_plan | SchedulePlanCard | Scheduling | optimize, risk_check |
| alarm_cluster | AlarmClusterCard | Alarm Fusion | diagnose, ack, detail |
| situation_overview | SituationOverviewCard | Situation | refresh, alert_list |
| disposal_plan | DisposalPlanCard | FCDS Decision | compare, execute, explain |
| execution_progress | ExecutionProgressCard | FCDS Execution | pause, skip, abort |
| cruise_report | CruiseReportCard | Autopilot | export, detail |

---

## 11. 实现路线图

### 11.1 Phase 1: 基础架构 (1-2周)

**目标**: 搭建LangGraph Agent基础框架

**任务清单**:
- [ ] 设计并实现AgentState类型定义
- [ ] 实现核心节点（route, plan, execute, observe, format, deliver）
- [ ] 搭建LangGraph StateGraph结构
- [ ] 实现ToolExecutor基础版本
- [ ] 集成现有Chat Service

**交付物**:
- `shared/agent/langgraph/` 目录结构
- 基础Agent可运行Demo

### 11.2 Phase 2: Prompt系统 (1周)

**目标**: 完成Prompt模板体系

**任务清单**:
- [ ] 编写Global System Prompt
- [ ] 编写Router Prompt
- [ ] 编写Formatter Prompt
- [ ] 创建Prompt模板管理机制
- [ ] 实现Prompt版本控制

**交付物**:
- `prompts/` 目录下的所有Prompt文件
- Prompt加载和渲染工具

### 11.3 Phase 3: 模块Prompt (1-2周)

**目标**: 完成三大模块的Prompt

**任务清单**:
- [ ] GMCP模块Prompt（8个子服务）
- [ ] ISDP模块Prompt（7个子服务）
- [ ] FCDS模块Prompt（7个子服务）
- [ ] 每模块5个标准Playbook
- [ ] 异常处理Prompt

**交付物**:
- 各模块完整的Prompt文件
- Playbook配置文件

### 11.4 Phase 4: 工具集成 (1-2周)

**目标**: 完成工具注册和API集成

**任务清单**:
- [ ] 实现GridToolRegistry
- [ ] 为每个服务创建工具包装类
- [ ] 实现工具参数验证
- [ ] 实现工具调用重试机制
- [ ] 工具调用日志和监控

**交付物**:
- `services/*/tools/` 目录下的工具定义
- 完整的API映射配置

### 11.5 Phase 5: UI组件 (2周)

**目标**: 完成前端UI组件开发

**任务清单**:
- [ ] 实现TaskCard组件
- [ ] 实现PlanCard组件
- [ ] 实现ExecutionPanel组件
- [ ] 实现所有ResultCard变体
- [ ] 实现QuickActionBar组件
- [ ] 集成CardRegistry动态渲染
- [ ] Action回调处理

**交付物**:
- 前端组件库完整实现
- 组件文档和Storybook

### 11.6 Phase 6: 集成测试 (1周)

**目标**: 端到端集成验证

**任务清单**:
- [ ] Agent执行流程测试
- [ ] 各模块Playbook测试
- [ ] UI组件集成测试
- [ ] 性能优化
- [ ] 错误处理验证

**交付物**:
- 集成测试用例
- 性能测试报告
- Bug修复

### 11.7 里程碑时间线

```
Week 1-2:  Phase 1 - 基础架构
Week 3:    Phase 2 - Prompt系统
Week 4-5:  Phase 3 - 模块Prompt
Week 6-7:  Phase 4 - 工具集成
Week 8-9:  Phase 5 - UI组件
Week 10:   Phase 6 - 集成测试
```

---

## 附录

### A. 术语表

| 术语 | 定义 |
|------|------|
| Agent | 自主执行任务的智能实体 |
| Tool | 可被Agent调用的外部能力 |
| Playbook | 标准化的任务执行流程 |
| CardData | UI卡片的数据结构 |
| StateGraph | LangGraph的状态图定义 |

### B. 参考资源

- LangGraph Documentation: https://langchain-ai.github.io/langgraph/
- FastAPI Documentation: https://fastapi.tiangolo.com/
- React Documentation: https://react.dev/

### C. 变更历史

| 版本 | 日期 | 变更内容 | 作者 |
|------|------|---------|------|
| 1.0.0 | 2026-01-09 | 初始版本 | Claude |
