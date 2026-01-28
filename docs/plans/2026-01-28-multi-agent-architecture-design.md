# Multi-Agent Architecture Design

> **Version**: 1.0.0
> **Date**: 2026-01-28
> **Status**: Draft - Pending Approval
> **Author**: AI Architect

## 1. Executive Summary

本文档定义了 Grid AutoPilot 项目的新一代多 Agent 架构，基于 LangGraph 2025 最新生态系统，构建支持深度研究、知识检索、头脑风暴等能力的智能 Agent 系统。

### 1.1 核心目标

1. **深度探索能力** - 支持电网故障深度分析 + 通用知识调研
2. **知识检索能力** - 整合内部知识库（规程、案例）+ 外部资料（论文、标准）
3. **创意生成能力** - 调度方案生成 + 故障处置策略 + 通用创意思考
4. **可扩展架构** - 便于后续添加更多专业 Agent

### 1.2 技术选型

| 组件 | 技术选择 | 版本 |
|------|---------|------|
| Agent 框架 | LangGraph + langgraph-supervisor | 0.3+ / 0.0.31 |
| 深度 Agent | deepagents (LangChain) | latest |
| 前端集成 | @langchain/langgraph-sdk + CopilotKit | latest |
| 通信协议 | AG-UI Protocol | 1.x |
| 状态管理 | LangGraph Checkpointer + PostgreSQL | - |

---

## 2. System Architecture

### 2.1 Overall Architecture

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                              Frontend Layer                                  │
│  ┌─────────────────────────────────────────────────────────────────────┐   │
│  │  React 18 + Vite + TailwindCSS                                       │   │
│  │  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐              │   │
│  │  │ useStream()  │  │ useAgent()   │  │ Generative   │              │   │
│  │  │ (LangGraph)  │  │ (CopilotKit) │  │ UI Components│              │   │
│  │  └──────────────┘  └──────────────┘  └──────────────┘              │   │
│  │                         ↓ AG-UI Protocol ↓                          │   │
│  └─────────────────────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────────────────────┘
                                      │
                                      ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                           Agent Orchestration Layer                          │
│  ┌─────────────────────────────────────────────────────────────────────┐   │
│  │                    Supervisor Agent (主控调度器)                      │   │
│  │    • 任务路由和分发                                                   │   │
│  │    • 复杂多 Agent 协作编排                                            │   │
│  │    • 全局状态管理                                                     │   │
│  │    • 人工介入决策                                                     │   │
│  └──────────────────────────────┬──────────────────────────────────────┘   │
│                                 │                                           │
│         ┌───────────────────────┼───────────────────────┐                  │
│         │                       │                       │                  │
│         ▼                       ▼                       ▼                  │
│  ┌─────────────┐         ┌─────────────┐         ┌─────────────┐          │
│  │   Deep      │ ◄─────► │  Knowledge  │ ◄─────► │ Brainstorm  │          │
│  │  Research   │ handoff │  Retrieval  │ handoff │   Agent     │          │
│  │   Agent     │         │   Agent     │         │             │          │
│  ├─────────────┤         ├─────────────┤         ├─────────────┤          │
│  │ Middleware: │         │ Tools:      │         │ Tools:      │          │
│  │ • TodoList  │         │ • RAG Query │         │ • Ideation  │          │
│  │ • Filesystem│         │ • Neo4j KG  │         │ • Critique  │          │
│  │ • SubAgents │         │ • Milvus VS │         │ • Refinement│          │
│  │ • WebSearch │         │ • WebSearch │         │ • Synthesis │          │
│  └─────────────┘         └─────────────┘         └─────────────┘          │
│         │                       │                       │                  │
└─────────┼───────────────────────┼───────────────────────┼──────────────────┘
          │                       │                       │
          ▼                       ▼                       ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                        Existing Service Layer (ISDP/FCDS)                    │
│  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐         │
│  │Diagnosis │ │Scheduling│ │Risk-Check│ │ Decision │ │Execution │         │
│  │ Agent    │ │  Agent   │ │ Service  │ │ Service  │ │ Service  │         │
│  └──────────┘ └──────────┘ └──────────┘ └──────────┘ └──────────┘         │
│  ┌──────────┐ ┌──────────┐ ┌──────────┐                                    │
│  │Knowledge │ │Retrieval │ │ LLM      │                                    │
│  │ Service  │ │ Service  │ │ Engine   │                                    │
│  │ (Neo4j)  │ │ (Milvus) │ │ (vLLM)   │                                    │
│  └──────────┘ └──────────┘ └──────────┘                                    │
└─────────────────────────────────────────────────────────────────────────────┘
```

### 2.2 Agent Interaction Pattern (混合模式)

```
                    ┌─────────────────────────────────┐
                    │         Supervisor Agent        │
                    │   (复杂多步骤任务的中央调度)      │
                    └───────────────┬─────────────────┘
                                    │
              ┌─────────────────────┼─────────────────────┐
              │                     │                     │
              ▼                     ▼                     ▼
     ┌─────────────┐       ┌─────────────┐       ┌─────────────┐
     │    Deep     │       │  Knowledge  │       │  Brainstorm │
     │  Research   │◄─────►│  Retrieval  │◄─────►│    Agent    │
     │    Agent    │       │    Agent    │       │             │
     └─────────────┘       └─────────────┘       └─────────────┘
           │                     │                     │
           │     Direct Handoff (简单单次调用)          │
           └─────────────────────┴─────────────────────┘

调用规则：
┌────────────────────────────────────────────────────────────────────┐
│ 1. 简单查询（单次调用）→ Direct Handoff                             │
│    例：Deep Research 需要查一个知识点 → 直接调用 Knowledge Agent     │
│                                                                    │
│ 2. 复杂协作（多步骤/多 Agent）→ 返回 Supervisor 编排                │
│    例：需要先调研、再头脑风暴、最后生成方案 → Supervisor 统一调度    │
│                                                                    │
│ 3. 循环/迭代任务 → Supervisor 监控防止无限循环                      │
│    例：Brainstorm 需要多轮迭代优化 → Supervisor 控制迭代次数        │
└────────────────────────────────────────────────────────────────────┘
```

---

## 3. Agent Specifications

### 3.1 Supervisor Agent

**职责**：全局任务调度、复杂协作编排、人工介入决策

```python
# 使用 langgraph-supervisor
from langgraph_supervisor import create_supervisor, create_handoff_tool

supervisor = create_supervisor(
    agents=[deep_research_agent, knowledge_agent, brainstorm_agent],
    model=llm,
    prompt=SUPERVISOR_PROMPT,
    add_handoff_messages=True,
    output_mode="full_history",  # 保留完整对话历史
)
```

**Supervisor Prompt 核心指令**：
```
你是 Grid AutoPilot 的主控调度 Agent，负责：

1. 任务分析与路由
   - 分析用户意图，判断应该调用哪个 Agent
   - 简单任务直接 handoff，复杂任务拆分后逐步执行

2. 协作编排
   - 当任务需要多个 Agent 协作时，规划执行顺序
   - 监控各 Agent 的执行状态和结果

3. 人工介入决策（仅在以下情况触发）：
   - 涉及关键操作（停电、倒闸、紧急处置）
   - 置信度低于 0.7 的诊断结论
   - Agent 执行失败超过 2 次
   - 用户明确要求人工确认

4. 质量把控
   - 验证 Agent 返回结果的完整性
   - 防止循环调用（最大深度 5）
```

### 3.2 Deep Research Agent

**职责**：深度调研、故障根因分析、多轮迭代研究

**技术基础**：基于 `deepagents` 库

```python
from deepagents import create_deep_agent
from deepagents.middleware import (
    TodoListMiddleware,
    FilesystemMiddleware,
    SubAgentMiddleware,
)

deep_research_agent = create_deep_agent(
    model=llm,
    tools=[
        # 内置工具（自动注入）
        # - write_todos, read_todos (TodoListMiddleware)
        # - ls, read_file, write_file, edit_file (FilesystemMiddleware)
        # - task (SubAgentMiddleware)

        # 自定义工具
        web_search_tool,           # 外部搜索
        call_knowledge_agent,      # Handoff 到 Knowledge Agent
        call_diagnosis_service,    # 调用现有诊断服务
        call_topology_service,     # 调用拓扑服务
    ],
    prompt=DEEP_RESEARCH_PROMPT,
)
```

**能力矩阵**：

| 能力 | 描述 | 工具/方法 |
|------|------|----------|
| 任务规划 | 将复杂研究任务分解为子任务 | TodoListMiddleware |
| 上下文管理 | 大文档存储、防止上下文溢出 | FilesystemMiddleware |
| 子 Agent 生成 | 生成专用研究子 Agent | SubAgentMiddleware |
| 知识检索 | 查询内部/外部知识 | Handoff → Knowledge Agent |
| 故障分析 | 深度根因分析 | 调用 DiagnosisAgent |
| 迭代研究 | 多轮搜索-分析-总结 | 内置循环机制 |

**使用场景示例**：
```
用户：分析一下 #1 主变跳闸的深层原因

Deep Research Agent 执行流程：
1. [TodoList] 创建任务：收集告警 → 分析保护动作 → 查询历史案例 → 拓扑分析 → 综合诊断
2. [Handoff → Knowledge] 检索类似故障案例
3. [Call Diagnosis] 获取初步诊断结果
4. [Call Topology] 获取拓扑和潮流信息
5. [Filesystem] 保存中间分析结果
6. [SubAgent] 生成专门的保护动作分析子 Agent
7. [Synthesis] 综合所有信息生成深度分析报告
```

### 3.3 Knowledge Retrieval Agent

**职责**：知识检索、RAG 查询、知识图谱探索

```python
knowledge_agent = create_react_agent(
    model=llm,
    tools=[
        # 内部知识库
        query_knowledge_graph,     # Neo4j 知识图谱查询
        vector_similarity_search,  # Milvus 向量检索
        search_regulations,        # 规程规范检索
        search_cases,              # 历史案例检索

        # 外部知识
        search_papers,             # 学术论文检索
        search_standards,          # 行业标准检索
        web_search,                # 通用网络搜索
    ],
    prompt=KNOWLEDGE_AGENT_PROMPT,
)
```

**检索策略**：

```
┌─────────────────────────────────────────────────────────────┐
│                    Knowledge Retrieval Flow                  │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│  Query Analysis                                             │
│       │                                                     │
│       ▼                                                     │
│  ┌─────────┐    ┌─────────┐    ┌─────────┐               │
│  │ 内部优先 │ OR │ 外部优先 │ OR │ 混合检索 │               │
│  └────┬────┘    └────┬────┘    └────┬────┘               │
│       │              │              │                      │
│       ▼              ▼              ▼                      │
│  ┌─────────────────────────────────────────────┐          │
│  │ 1. Semantic Router 判断查询类型              │          │
│  │ 2. 优先查询相关知识库                        │          │
│  │ 3. 结果不足时扩展到其他来源                   │          │
│  │ 4. 融合排序返回 Top-K                        │          │
│  └─────────────────────────────────────────────┘          │
│                                                             │
└─────────────────────────────────────────────────────────────┘

检索优先级规则：
- 电网专业问题 → 先 Neo4j KG → 补充 Milvus → 可选外部
- 通用技术问题 → 先 Milvus → 可选外部论文/标准
- 新闻/时效问题 → 直接 Web Search
```

### 3.4 Brainstorm Agent

**职责**：创意生成、方案迭代、多角度思考

```python
brainstorm_agent = create_react_agent(
    model=llm,
    tools=[
        # 创意工具
        generate_ideas,            # 发散性思考
        critique_idea,             # 批判性分析
        refine_solution,           # 方案优化
        synthesize_options,        # 方案综合

        # 领域工具
        call_scheduling_service,   # 调度方案生成
        call_decision_service,     # 处置决策生成
        call_risk_check,           # 风险校核

        # 协作工具
        call_knowledge_agent,      # 检索支撑信息
    ],
    prompt=BRAINSTORM_AGENT_PROMPT,
)
```

**头脑风暴流程**：

```
                    ┌─────────────────┐
                    │   用户需求输入   │
                    └────────┬────────┘
                             │
                             ▼
                    ┌─────────────────┐
                    │  Phase 1: 发散  │
                    │  生成多个方案    │
                    └────────┬────────┘
                             │
              ┌──────────────┼──────────────┐
              ▼              ▼              ▼
         ┌────────┐    ┌────────┐    ┌────────┐
         │ 方案 A │    │ 方案 B │    │ 方案 C │
         └────┬───┘    └────┬───┘    └────┬───┘
              │              │              │
              └──────────────┼──────────────┘
                             │
                             ▼
                    ┌─────────────────┐
                    │  Phase 2: 评估  │
                    │  多维度打分      │
                    │  (可行性/风险/成本)│
                    └────────┬────────┘
                             │
                             ▼
                    ┌─────────────────┐
                    │  Phase 3: 收敛  │
                    │  选择最优方案    │
                    └────────┬────────┘
                             │
                             ▼
                    ┌─────────────────┐
                    │  Phase 4: 优化  │
                    │  迭代改进       │
                    │  (可能调用       │
                    │   Knowledge/     │
                    │   Risk-Check)    │
                    └────────┬────────┘
                             │
                             ▼
                    ┌─────────────────┐
                    │   输出最终方案   │
                    └─────────────────┘
```

---

## 4. Logic Loop Closure Mechanisms

### 4.1 Task Tracking (TodoList)

每个 Agent 使用统一的任务追踪机制：

```python
class AgentTodoList:
    """Agent 任务追踪"""

    def __init__(self, agent_id: str):
        self.agent_id = agent_id
        self.todos: list[TodoItem] = []

    async def write_todos(self, items: list[str]) -> None:
        """写入任务列表"""
        for item in items:
            self.todos.append(TodoItem(
                id=uuid4(),
                description=item,
                status="pending",
                created_at=datetime.now(),
            ))
        # 持久化到数据库
        await self._persist()

    async def update_todo(self, todo_id: str, status: str) -> None:
        """更新任务状态"""
        todo = self._find(todo_id)
        todo.status = status
        todo.updated_at = datetime.now()
        await self._persist()

    def get_progress(self) -> float:
        """获取完成进度"""
        if not self.todos:
            return 0.0
        completed = sum(1 for t in self.todos if t.status == "completed")
        return completed / len(self.todos)
```

### 4.2 Result Validation (Critic)

每次 Agent 调用返回后进行结果验证：

```python
class ResultValidator:
    """结果验证器"""

    async def validate(
        self,
        agent_name: str,
        input_request: dict,
        output_result: dict,
    ) -> ValidationResult:
        """验证 Agent 输出"""
        checks = [
            self._check_completeness(input_request, output_result),
            self._check_consistency(output_result),
            self._check_confidence(output_result),
        ]

        results = await asyncio.gather(*checks)

        return ValidationResult(
            passed=all(r.passed for r in results),
            issues=[r.issue for r in results if not r.passed],
            confidence=min(r.confidence for r in results),
        )

    async def _check_completeness(self, request, result) -> CheckResult:
        """检查结果完整性"""
        required_fields = self._get_required_fields(request)
        missing = [f for f in required_fields if f not in result]
        return CheckResult(
            passed=len(missing) == 0,
            issue=f"Missing fields: {missing}" if missing else None,
            confidence=1.0 - len(missing) / len(required_fields),
        )
```

### 4.3 Cycle Detection

防止 Agent 之间无限循环调用：

```python
class CycleDetector:
    """循环调用检测器"""

    MAX_DEPTH = 5
    MAX_SAME_CALL = 3

    def __init__(self):
        self.call_stack: list[AgentCall] = []
        self.call_counts: dict[str, int] = defaultdict(int)

    def check_and_record(self, caller: str, callee: str) -> bool:
        """检查并记录调用，返回是否允许"""
        call_key = f"{caller}->{callee}"

        # 检查调用深度
        if len(self.call_stack) >= self.MAX_DEPTH:
            logger.warning(f"Max call depth reached: {self.call_stack}")
            return False

        # 检查重复调用
        self.call_counts[call_key] += 1
        if self.call_counts[call_key] > self.MAX_SAME_CALL:
            logger.warning(f"Too many same calls: {call_key}")
            return False

        # 检查循环
        if self._has_cycle(caller, callee):
            logger.warning(f"Cycle detected: {caller} -> {callee}")
            return False

        self.call_stack.append(AgentCall(caller, callee, datetime.now()))
        return True

    def _has_cycle(self, caller: str, callee: str) -> bool:
        """检测是否形成循环"""
        # A -> B -> C -> A 形成循环
        visited = {caller}
        for call in reversed(self.call_stack):
            if call.callee == caller:
                if call.caller in visited:
                    return True
                visited.add(call.caller)
        return False
```

### 4.4 Timeout & Retry

超时和重试机制：

```python
class AgentExecutor:
    """Agent 执行器（带超时和重试）"""

    DEFAULT_TIMEOUT = 60  # seconds
    MAX_RETRIES = 3

    async def execute_with_retry(
        self,
        agent: BaseAgent,
        input_data: dict,
        timeout: int = None,
    ) -> AgentResult:
        """执行 Agent 并支持重试"""
        timeout = timeout or self.DEFAULT_TIMEOUT

        for attempt in range(self.MAX_RETRIES):
            try:
                result = await asyncio.wait_for(
                    agent.execute(input_data),
                    timeout=timeout,
                )

                # 验证结果
                validation = await self.validator.validate(
                    agent.name, input_data, result
                )

                if validation.passed:
                    return AgentResult(
                        success=True,
                        data=result,
                        attempts=attempt + 1,
                    )
                else:
                    logger.warning(
                        f"Validation failed for {agent.name}: {validation.issues}"
                    )
                    # 继续重试

            except asyncio.TimeoutError:
                logger.warning(
                    f"Agent {agent.name} timeout (attempt {attempt + 1})"
                )
            except Exception as e:
                logger.error(f"Agent {agent.name} error: {e}")

        # 所有重试失败，触发人工介入
        return AgentResult(
            success=False,
            error="Max retries exceeded",
            requires_human=True,
        )
```

### 4.5 Audit Logging

完整的调用链路审计：

```python
class AuditLogger:
    """审计日志记录器"""

    async def log_agent_call(
        self,
        session_id: str,
        trace_id: str,
        caller: str,
        callee: str,
        input_data: dict,
        output_data: dict,
        duration_ms: int,
        status: str,
    ) -> None:
        """记录 Agent 调用"""
        log_entry = AgentAuditLog(
            id=uuid4(),
            session_id=session_id,
            trace_id=trace_id,
            caller=caller,
            callee=callee,
            input_summary=self._summarize(input_data),
            output_summary=self._summarize(output_data),
            duration_ms=duration_ms,
            status=status,
            timestamp=datetime.now(),
        )

        # 写入数据库
        await self.db.insert(log_entry)

        # 发送到监控系统
        await self.metrics.record_agent_call(log_entry)
```

### 4.6 Human-in-the-Loop (智能触发)

人工介入由语义规则智能判断：

```python
class HumanInterventionDecider:
    """人工介入决策器"""

    # 关键操作关键词
    CRITICAL_OPERATIONS = [
        "停电", "倒闸", "紧急处置", "跳闸", "事故处理",
        "shutdown", "trip", "emergency", "outage",
    ]

    # 低置信度阈值
    CONFIDENCE_THRESHOLD = 0.7

    # 最大失败次数
    MAX_FAILURES = 2

    def should_involve_human(
        self,
        context: ExecutionContext,
        result: AgentResult,
    ) -> tuple[bool, str]:
        """判断是否需要人工介入"""

        # 规则 1: 关键操作
        if self._involves_critical_operation(context):
            return True, "涉及关键操作，需要人工确认"

        # 规则 2: 低置信度
        if result.confidence < self.CONFIDENCE_THRESHOLD:
            return True, f"置信度 {result.confidence:.2f} 低于阈值"

        # 规则 3: 多次失败
        if context.failure_count > self.MAX_FAILURES:
            return True, f"执行失败 {context.failure_count} 次"

        # 规则 4: 用户明确要求
        if context.user_requested_confirmation:
            return True, "用户请求确认"

        # 规则 5: LLM 判断（兜底）
        if result.metadata.get("llm_suggests_human"):
            return True, result.metadata.get("llm_reason", "LLM 建议人工介入")

        return False, ""

    def _involves_critical_operation(self, context: ExecutionContext) -> bool:
        """检查是否涉及关键操作"""
        text = f"{context.user_query} {context.current_task}".lower()
        return any(kw in text for kw in self.CRITICAL_OPERATIONS)
```

**Supervisor Prompt 中的人工介入指令**：

```
## 人工介入触发条件

你需要在以下情况下暂停执行并请求人工确认：

1. **关键操作**：
   - 涉及停电、倒闸、跳闸等电气操作
   - 涉及紧急事故处理
   - 可能影响超过 1000 户用户

2. **低置信度**：
   - 诊断结论置信度 < 70%
   - 方案推荐存在重大不确定性

3. **异常情况**：
   - 同一任务失败超过 2 次
   - 检测到数据异常或不一致

4. **用户要求**：
   - 用户明确表示"请确认"、"需要审批"

在触发人工介入时，你需要：
- 清晰说明暂停原因
- 提供当前分析结果摘要
- 列出待确认的选项或决策点
- 建议的默认选项（如有）
```

---

## 5. Frontend Integration

### 5.1 Technology Stack

```
┌─────────────────────────────────────────────────────────────────┐
│                    Frontend Architecture                         │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│  Existing Components (保留)           New Components (新增)      │
│  ├── ChatProvider                    ├── AgentStreamProvider    │
│  ├── ChatMessageList                 ├── useAgentStream()       │
│  ├── ChatInput                       ├── GenerativeUIRenderer   │
│  ├── CardRenderer                    ├── AgentStateSync         │
│  └── ArtifactPane                    └── HumanInterventionModal │
│                                                                 │
│  Integration Layer                                              │
│  ├── @langchain/langgraph-sdk (useStream)                      │
│  ├── @copilotkit/react (useAgent, AG-UI Protocol)              │
│  └── Custom WebSocket handlers                                  │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘
```

### 5.2 Package Dependencies

```json
{
  "dependencies": {
    // 新增
    "@langchain/langgraph-sdk": "^0.0.x",
    "@copilotkit/react-core": "^1.x",
    "@copilotkit/react-ui": "^1.x",

    // 保留现有
    "@tanstack/react-query": "^5.90.20",
    "zustand": "^4.5.0"
  }
}
```

### 5.3 Core Integration: useStream Hook

```typescript
// hooks/useAgentStream.ts
import { useStream } from "@langchain/langgraph-sdk/react";

export function useAgentStream(sessionId: string) {
  const {
    messages,
    isLoading,
    error,
    submit,
    stop,
  } = useStream({
    apiUrl: "/api/agent/stream",
    threadId: sessionId,
    onMessage: (message) => {
      // 处理 Agent 消息
      if (message.type === "tool_call") {
        // 更新工具调用状态
      }
      if (message.type === "human_intervention_required") {
        // 触发人工介入 Modal
        setShowInterventionModal(true);
      }
    },
    onError: (error) => {
      console.error("Agent stream error:", error);
    },
  });

  return {
    messages,
    isLoading,
    error,
    sendMessage: submit,
    stopGeneration: stop,
  };
}
```

### 5.4 Generative UI Components

```typescript
// components/GenerativeUI/AgentUIRenderer.tsx
import { uiMessageReducer, useStreamContext } from "@langchain/langgraph-sdk/react-ui";

// Agent 可以返回的动态 UI 组件
const UI_COMPONENTS = {
  // 诊断结果卡片
  DiagnosisCard: ({ data }) => (
    <Card>
      <CardHeader>故障诊断结果</CardHeader>
      <CardContent>
        <div>根因: {data.root_cause}</div>
        <div>置信度: {data.confidence}</div>
        <ProgressBar value={data.confidence} />
      </CardContent>
    </Card>
  ),

  // 方案对比表格
  SolutionComparison: ({ solutions }) => (
    <Table>
      <TableHeader>
        <TableRow>
          <TableHead>方案</TableHead>
          <TableHead>可行性</TableHead>
          <TableHead>风险</TableHead>
          <TableHead>成本</TableHead>
        </TableRow>
      </TableHeader>
      <TableBody>
        {solutions.map(s => (
          <TableRow key={s.id}>
            <TableCell>{s.name}</TableCell>
            <TableCell>{s.feasibility}</TableCell>
            <TableCell>{s.risk}</TableCell>
            <TableCell>{s.cost}</TableCell>
          </TableRow>
        ))}
      </TableBody>
    </Table>
  ),

  // 知识图谱可视化
  KnowledgeGraph: ({ nodes, edges }) => (
    <GraphVisualization nodes={nodes} edges={edges} />
  ),

  // 人工介入确认
  HumanConfirmation: ({ question, options, onConfirm }) => (
    <AlertDialog>
      <AlertDialogContent>
        <AlertDialogHeader>需要您的确认</AlertDialogHeader>
        <AlertDialogDescription>{question}</AlertDialogDescription>
        <div className="flex gap-2">
          {options.map(opt => (
            <Button key={opt.value} onClick={() => onConfirm(opt.value)}>
              {opt.label}
            </Button>
          ))}
        </div>
      </AlertDialogContent>
    </AlertDialog>
  ),
};

export function AgentUIRenderer({ message }) {
  if (message.type !== "ui") return null;

  const Component = UI_COMPONENTS[message.component];
  if (!Component) {
    console.warn(`Unknown UI component: ${message.component}`);
    return null;
  }

  return <Component {...message.props} />;
}
```

### 5.5 CopilotKit Integration (AG-UI Protocol)

```typescript
// providers/AgentProvider.tsx
import { CopilotKit } from "@copilotkit/react-core";
import { useAgent } from "@copilotkit/react-core";

export function AgentProvider({ children }) {
  return (
    <CopilotKit
      runtimeUrl="/api/copilot"
      agent={{
        name: "grid-autopilot",
        description: "电网自主巡航智能助手",
      }}
    >
      {children}
    </CopilotKit>
  );
}

// 在组件中使用
export function ChatWorkspace() {
  const {
    state,           // Agent 状态（实时同步）
    run,             // 执行 Agent
    stop,            // 停止执行
    setAgentState,   // 手动更新状态（双向同步）
  } = useAgent({
    name: "grid-autopilot",
    initialState: {
      currentTask: null,
      progress: 0,
      agents: [],
    },
  });

  return (
    <div>
      {/* Agent 状态面板 */}
      <AgentStatusPanel
        currentTask={state.currentTask}
        progress={state.progress}
        activeAgents={state.agents}
      />

      {/* 聊天界面 */}
      <ChatMessageList />

      {/* 输入框 */}
      <ChatInput onSubmit={(msg) => run({ message: msg })} />
    </div>
  );
}
```

### 5.6 Agent State Synchronization

```typescript
// stores/agentStore.ts
import { create } from "zustand";

interface AgentState {
  // Supervisor 状态
  supervisor: {
    isActive: boolean;
    currentTask: string | null;
    activeAgents: string[];
  };

  // 各 Agent 状态
  agents: {
    deepResearch: {
      isRunning: boolean;
      todos: TodoItem[];
      progress: number;
      currentPhase: string;
    };
    knowledge: {
      isRunning: boolean;
      lastQuery: string | null;
      results: any[];
    };
    brainstorm: {
      isRunning: boolean;
      ideas: Idea[];
      selectedSolution: Solution | null;
    };
  };

  // 人工介入
  humanIntervention: {
    required: boolean;
    reason: string | null;
    options: Option[];
    onResolve: ((choice: string) => void) | null;
  };

  // Actions
  updateAgentState: (agentName: string, state: Partial<any>) => void;
  setHumanIntervention: (intervention: HumanIntervention | null) => void;
  resolveIntervention: (choice: string) => void;
}

export const useAgentStore = create<AgentState>((set, get) => ({
  supervisor: {
    isActive: false,
    currentTask: null,
    activeAgents: [],
  },
  agents: {
    deepResearch: { isRunning: false, todos: [], progress: 0, currentPhase: "idle" },
    knowledge: { isRunning: false, lastQuery: null, results: [] },
    brainstorm: { isRunning: false, ideas: [], selectedSolution: null },
  },
  humanIntervention: {
    required: false,
    reason: null,
    options: [],
    onResolve: null,
  },

  updateAgentState: (agentName, newState) => {
    set((state) => ({
      agents: {
        ...state.agents,
        [agentName]: { ...state.agents[agentName], ...newState },
      },
    }));
  },

  setHumanIntervention: (intervention) => {
    set({ humanIntervention: intervention || { required: false, reason: null, options: [], onResolve: null } });
  },

  resolveIntervention: (choice) => {
    const { onResolve } = get().humanIntervention;
    if (onResolve) {
      onResolve(choice);
    }
    set({ humanIntervention: { required: false, reason: null, options: [], onResolve: null } });
  },
}));
```

---

## 6. Backend API Design

### 6.1 Agent Orchestration API

```python
# services/isdp/chat/api/v1/agent_routes.py

from fastapi import APIRouter, WebSocket
from langgraph_supervisor import create_supervisor

router = APIRouter(prefix="/agent", tags=["agent"])

@router.post("/run")
async def run_agent(
    request: AgentRunRequest,
    user: User = Depends(get_current_user),
) -> AgentRunResponse:
    """运行 Agent（非流式）"""
    orchestrator = get_agent_orchestrator()
    result = await orchestrator.run(
        user_intent=request.message,
        context=request.context,
        session_id=request.session_id,
    )
    return AgentRunResponse(
        execution_id=result.execution_id,
        status=result.status,
        result=result.data,
    )

@router.websocket("/stream")
async def agent_stream(
    websocket: WebSocket,
    session_id: str,
    token: str = Query(...),
):
    """Agent 流式输出（WebSocket）"""
    await websocket.accept()

    user = await verify_token(token)
    orchestrator = get_agent_orchestrator()

    try:
        async for event in orchestrator.stream(session_id):
            await websocket.send_json(event.model_dump())

            # 处理人工介入请求
            if event.type == "human_intervention_required":
                # 等待用户响应
                response = await websocket.receive_json()
                await orchestrator.resolve_intervention(
                    session_id,
                    response["choice"],
                )
    except WebSocketDisconnect:
        await orchestrator.pause(session_id)

@router.post("/intervention/{session_id}/resolve")
async def resolve_intervention(
    session_id: str,
    request: InterventionResolveRequest,
) -> None:
    """解决人工介入"""
    orchestrator = get_agent_orchestrator()
    await orchestrator.resolve_intervention(
        session_id,
        request.choice,
        request.comment,
    )
```

### 6.2 Agent State API

```python
@router.get("/state/{session_id}")
async def get_agent_state(
    session_id: str,
) -> AgentStateResponse:
    """获取 Agent 状态"""
    orchestrator = get_agent_orchestrator()
    state = await orchestrator.get_state(session_id)
    return AgentStateResponse(
        supervisor=state.supervisor,
        agents=state.agents,
        todos=state.todos,
        audit_log=state.recent_audit_log,
    )

@router.get("/audit/{session_id}")
async def get_audit_log(
    session_id: str,
    limit: int = 50,
) -> list[AuditLogEntry]:
    """获取审计日志"""
    return await audit_logger.get_logs(session_id, limit=limit)
```

---

## 7. Implementation Roadmap

### Phase 1: Core Infrastructure (Week 1-2)

- [ ] 安装和配置 `langgraph-supervisor`, `deepagents`
- [ ] 创建 Supervisor Agent 基础框架
- [ ] 实现 Agent 间 handoff 机制
- [ ] 实现循环检测和超时重试机制
- [ ] 创建审计日志系统

### Phase 2: Agent Implementation (Week 3-4)

- [ ] 实现 Deep Research Agent
  - [ ] 集成 deepagents middleware
  - [ ] 连接现有 Diagnosis/Topology 服务
  - [ ] 实现 Web Search 工具
- [ ] 实现 Knowledge Retrieval Agent
  - [ ] 集成 Neo4j Knowledge Service
  - [ ] 集成 Milvus Retrieval Service
  - [ ] 实现混合检索策略
- [ ] 实现 Brainstorm Agent
  - [ ] 实现创意生成工具
  - [ ] 连接 Scheduling/Decision 服务
  - [ ] 实现方案评估机制

### Phase 3: Frontend Integration (Week 5-6)

- [ ] 安装 `@langchain/langgraph-sdk`, `@copilotkit/react-*`
- [ ] 实现 `useAgentStream` hook
- [ ] 创建 Generative UI 组件
- [ ] 实现 Agent 状态同步 (AG-UI Protocol)
- [ ] 创建人工介入 Modal
- [ ] 集成到现有 ChatWorkspace

### Phase 4: Testing & Optimization (Week 7-8)

- [ ] 单元测试覆盖
- [ ] 集成测试（Agent 协作场景）
- [ ] 性能测试和优化
- [ ] 人工介入流程测试
- [ ] 文档完善

---

## 8. Appendix

### A. Prompt Templates

详见 `/prompts/agents/` 目录：
- `supervisor_prompt.md`
- `deep_research_prompt.md`
- `knowledge_retrieval_prompt.md`
- `brainstorm_prompt.md`

### B. Configuration

详见 `/configs/agents/` 目录：
- `supervisor_config.yaml`
- `deep_research_config.yaml`
- `knowledge_config.yaml`
- `brainstorm_config.yaml`

### C. References

- [LangGraph Supervisor GitHub](https://github.com/langchain-ai/langgraph-supervisor-py)
- [DeepAgents Documentation](https://docs.langchain.com/oss/python/deepagents/overview)
- [CopilotKit LangGraph Integration](https://docs.copilotkit.ai/langgraph/)
- [AG-UI Protocol Specification](https://www.copilotkit.ai/blog/how-to-add-a-frontend-to-any-langgraph-agent-using-ag-ui-protocol)
- [LangGraph Multi-Agent Workflows](https://www.blog.langchain.com/langgraph-multi-agent-workflows/)

---

## Changelog

| Version | Date | Author | Changes |
|---------|------|--------|---------|
| 1.0.0 | 2026-01-28 | AI Architect | Initial design |
