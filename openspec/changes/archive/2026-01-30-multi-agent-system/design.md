## Context

### Background

Grid AutoPilot 项目已完成 23 个微服务的基础建设，包括：
- **GMCP** (8 个服务)：数据接入、时序分析、视觉识别、NLP、拓扑、校验、知识图谱、数字孪生
- **ISDP** (8 个服务)：LLM 引擎、检索、调度、风险校核、票据生成、任务图谱、Chat、自主巡航、人机协同
- **FCDS** (6 个服务)：告警汇聚、态势感知、诊断、决策、解释、执行

### Current State

现有 Agent 系统位于 `shared/agent/` 目录：
- `DiagnosisAgent` - 7 阶段故障诊断（PhaseMachineBuilder）
- `SchedulingAgent` - 调度计划生成
- `DecisionAgent` - 处置决策
- `ChatAgentOrchestrator` - route→plan→execute→observe→format→deliver 流程
- `MultiAgentOrchestrator` - Planner→Executor→Critic→Reviewer 模式

**痛点**：
1. Agent 之间协作通过硬编码路由，缺乏灵活的动态调度
2. 无 TodoList 任务追踪，无法支持多轮迭代研究
3. 无循环检测，存在无限调用风险
4. 前端集成弱，无法实时展示 Agent 执行状态
5. 缺乏统一的人工介入机制

### Constraints

- **兼容性**：必须与现有 Chat 服务 WebSocket 通知系统兼容
- **性能**：单次 Agent 响应延迟 < 30s（含 LLM 推理）
- **可观测性**：所有 Agent 调用必须有完整审计日志
- **安全性**：关键操作必须经过人工确认
- **可扩展性**：便于后续添加更多专业 Agent
- **向后兼容**：现有 Agent（DiagnosisAgent 等）继续可用

### Stakeholders

| 角色 | 需求 | 优先级 |
|------|------|--------|
| 电力调度员 | 故障诊断、方案生成、知识查询 | P0 |
| 运维团队 | 监控 Agent 状态、审计日志查询 | P1 |
| 开发团队 | 可扩展框架、便于添加新 Agent | P1 |
| 安全团队 | 关键操作审批、风险控制 | P0 |

## Goals / Non-Goals

**Goals:**

1. 构建基于 LangGraph 2025 生态的多 Agent 协作系统
2. 实现 4 个核心 Agent：Supervisor、Deep Research、Knowledge Retrieval、Brainstorm
3. 实现 Supervisor 统一调度 + Direct Handoff 混合模式
4. 完善逻辑闭环：TodoList、Result Validation、Cycle Detection、Timeout/Retry、Audit
5. 实现智能人工介入机制（基于语义规则，非每节点）
6. 前端集成 LangGraph SDK useStream + CopilotKit AG-UI Protocol
7. 保持与现有服务（Knowledge 8007、Retrieval 8102、LLM 8101）的集成
8. 单元测试覆盖率 > 80%

**Non-Goals:**

1. 不重写现有 DiagnosisAgent、SchedulingAgent（保留并作为子 Agent 被调用）
2. 不在本次迭代中实现多租户 Agent 隔离
3. 不实现 Agent 自学习/自优化能力（仅使用预定义 prompt）
4. 不替换现有 Chat WebSocket 通知系统（而是扩展）
5. 不涉及模型微调或训练
6. 不实现 Agent 并行执行（本期仅支持串行）

## Decisions

### D1: Agent 框架选型

**Decision**: 采用 `langgraph-supervisor` + `deepagents` 组合

**Alternatives Considered**:
| 方案 | 优点 | 缺点 |
|------|------|------|
| A. 自研 Agent 框架 | 完全可控 | 开发成本高，缺乏社区支持 |
| B. AutoGen/CrewAI | 功能丰富 | 与 LangGraph 生态不兼容，学习成本高 |
| **C. langgraph-supervisor + deepagents** | LangGraph 原生支持，middleware 机制强大 | 需要跟进版本更新 |

**Rationale**:
- `langgraph-supervisor` (v0.0.31) 提供 `create_supervisor()` 和 `create_handoff_tool()` 原语，天然支持 Supervisor 模式
- `deepagents` 提供 TodoListMiddleware、FilesystemMiddleware、SubAgentMiddleware，正是 Deep Research 需要的能力
- 两者都基于 LangGraph，状态管理和 checkpointing 可复用

**Implementation**:
```python
from langgraph_supervisor import create_supervisor, create_handoff_tool
from deepagents import create_deep_agent
from deepagents.middleware import TodoListMiddleware, FilesystemMiddleware, SubAgentMiddleware

# Supervisor 创建
supervisor = create_supervisor(
    agents=[deep_research_agent, knowledge_agent, brainstorm_agent],
    model=llm,
    prompt=SUPERVISOR_PROMPT,
    add_handoff_messages=True,
    output_mode="full_history",
)

# Deep Research Agent 创建
deep_research_agent = create_deep_agent(
    model=llm,
    tools=[web_search_tool, call_knowledge_agent, call_diagnosis_service],
    middlewares=[TodoListMiddleware(), FilesystemMiddleware(), SubAgentMiddleware()],
    prompt=DEEP_RESEARCH_PROMPT,
)
```

### D2: Agent 调度模式

**Decision**: 采用混合调度模式（Mode C）

```
Mode C: 混合模式
├── 简单单次调用 → Direct Handoff（Agent A 直接调用 Agent B）
└── 复杂多步骤/多 Agent → Supervisor 统一编排
```

**Alternatives Considered**:
| 方案 | 优点 | 缺点 |
|------|------|------|
| A. 纯 Supervisor 模式 | 统一管理，易于监控 | 简单调用也要经过 Supervisor，延迟增加 |
| B. 纯 P2P 模式 | 低延迟 | 无法协调复杂任务，难以监控 |
| **C. 混合模式** | 灵活，兼顾效率和可控性 | 需要定义清晰的模式切换规则 |

**Rationale**:
- 70% 的 Agent 调用是简单单次查询（如查一个知识点），Direct Handoff 更高效
- 30% 的任务需要多 Agent 协作（如先调研→再头脑风暴→最后生成方案），Supervisor 编排更可靠
- 通过 Supervisor Prompt 定义切换规则，由 Supervisor 判断何时介入

**切换规则**:
```python
class DispatchMode(Enum):
    DIRECT_HANDOFF = "direct"      # 简单单次调用
    SUPERVISOR = "supervisor"       # 复杂多步骤

def determine_dispatch_mode(task: str, context: dict) -> DispatchMode:
    """判断调度模式"""
    # 规则 1: 明确需要多 Agent 协作
    if requires_multi_agent(task):
        return DispatchMode.SUPERVISOR

    # 规则 2: 迭代任务需要 Supervisor 监控
    if is_iterative_task(task):
        return DispatchMode.SUPERVISOR

    # 规则 3: 复杂度评分 > 0.7
    if calculate_complexity(task) > 0.7:
        return DispatchMode.SUPERVISOR

    # 默认使用 Direct Handoff
    return DispatchMode.DIRECT_HANDOFF
```

### D3: 人工介入触发机制

**Decision**: 基于语义规则的智能触发（非每节点中断）

**触发条件**:
1. **关键操作**：检测到停电/倒闸/跳闸/紧急处置等关键词
2. **低置信度**：Agent 返回 confidence < 0.7
3. **多次失败**：同一任务失败 > 2 次
4. **用户明确要求**：用户消息包含"请确认"/"需要审批"
5. **LLM 兜底判断**：Agent 在 metadata 中标记 `llm_suggests_human=True`

**Alternatives Considered**:
| 方案 | 优点 | 缺点 |
|------|------|------|
| A. 每节点人工确认 | 最安全 | 严重打断流程，用户体验差 |
| B. 完全自动化 | 效率最高 | 关键操作无人审核，风险高 |
| **C. 语义规则触发** | 平衡安全与效率 | 规则需要持续调优 |

**Implementation**:
```python
class HumanInterventionDecider:
    CRITICAL_OPERATIONS = [
        "停电", "倒闸", "跳闸", "紧急处置", "事故处理",
        "shutdown", "trip", "emergency", "outage",
    ]
    CONFIDENCE_THRESHOLD = 0.7
    MAX_FAILURES = 2

    def should_involve_human(
        self,
        context: ExecutionContext,
        result: AgentResult,
    ) -> tuple[bool, str]:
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

        # 规则 5: LLM 判断
        if result.metadata.get("llm_suggests_human"):
            return True, result.metadata.get("llm_reason", "LLM 建议人工介入")

        return False, ""
```

### D4: 前端集成策略

**Decision**: 增量集成，保留现有组件

**架构**:
```
现有组件（保留）              新增组件
├── ChatProvider             ├── AgentProvider (CopilotKit)
├── ChatMessageList          ├── useAgentStream() hook
├── ChatInput                ├── AgentUIRenderer
├── CardRenderer             ├── agentStore (Zustand)
└── ArtifactPane             └── HumanInterventionModal
```

**Alternatives Considered**:
| 方案 | 优点 | 缺点 |
|------|------|------|
| A. 完全重写 Chat UI | 统一架构 | 工作量大，风险高 |
| **B. 增量集成** | 风险低，保留现有功能 | 可能存在两套状态管理 |
| C. 仅后端集成 | 最小改动 | 无法发挥 Generative UI 优势 |

**State Management Strategy**:
```typescript
// 现有 store (保留)
const chatStore = useChatStore();  // messages, sessions, etc.

// 新增 store (并行)
const agentStore = useAgentStore();  // supervisor, agents, intervention

// 同步策略
useEffect(() => {
  // 当 Agent 生成消息时，同步到 chatStore
  if (agentStore.lastAgentMessage) {
    chatStore.addMessage(agentStore.lastAgentMessage);
  }
}, [agentStore.lastAgentMessage]);
```

### D5: 审计日志存储

**Decision**: PostgreSQL 关系表 + 异步写入

**Schema**:
```sql
CREATE TABLE agent_audit_logs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    session_id VARCHAR(64) NOT NULL,
    trace_id VARCHAR(64) NOT NULL,
    parent_span_id VARCHAR(64),  -- 支持调用链追踪
    span_id VARCHAR(64) NOT NULL,
    caller VARCHAR(64) NOT NULL,
    callee VARCHAR(64) NOT NULL,
    input_summary TEXT,
    output_summary TEXT,
    input_tokens INTEGER,
    output_tokens INTEGER,
    duration_ms INTEGER,
    status VARCHAR(32) NOT NULL,  -- success, failure, timeout, cancelled
    error_message TEXT,
    error_type VARCHAR(64),
    metadata JSONB,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- 索引优化
CREATE INDEX idx_audit_session ON agent_audit_logs(session_id);
CREATE INDEX idx_audit_trace ON agent_audit_logs(trace_id);
CREATE INDEX idx_audit_time ON agent_audit_logs(created_at);
CREATE INDEX idx_audit_status ON agent_audit_logs(status);
CREATE INDEX idx_audit_caller ON agent_audit_logs(caller);
CREATE INDEX idx_audit_callee ON agent_audit_logs(callee);

-- 分区表（按天分区，便于归档）
CREATE TABLE agent_audit_logs_partitioned (
    LIKE agent_audit_logs INCLUDING ALL
) PARTITION BY RANGE (created_at);

-- 创建当天分区
CREATE TABLE agent_audit_logs_2026_01_28
    PARTITION OF agent_audit_logs_partitioned
    FOR VALUES FROM ('2026-01-28') TO ('2026-01-29');
```

**Implementation**:
```python
class AuditLogger:
    def __init__(self, db_pool: asyncpg.Pool):
        self.db_pool = db_pool
        self._buffer: list[AuditLogEntry] = []
        self._flush_interval = 5  # seconds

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
        entry = AuditLogEntry(
            id=uuid4(),
            session_id=session_id,
            trace_id=trace_id,
            span_id=str(uuid4())[:8],
            caller=caller,
            callee=callee,
            input_summary=self._summarize(input_data, max_length=1000),
            output_summary=self._summarize(output_data, max_length=1000),
            duration_ms=duration_ms,
            status=status,
            created_at=datetime.utcnow(),
        )
        self._buffer.append(entry)

        # 批量写入优化
        if len(self._buffer) >= 100:
            await self._flush()

    async def _flush(self) -> None:
        if not self._buffer:
            return
        async with self.db_pool.acquire() as conn:
            await conn.copy_records_to_table(
                'agent_audit_logs',
                records=[(e.to_tuple() for e in self._buffer)],
            )
        self._buffer.clear()
```

### D6: Agent 状态持久化

**Decision**: LangGraph Checkpointer + PostgreSQL

**Implementation**:
```python
from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver

# 创建 checkpointer
checkpointer = AsyncPostgresSaver.from_conn_string(
    conn_string=DATABASE_URL,
    serde=None,  # 使用默认序列化
)

# 配置 Supervisor
supervisor = create_supervisor(
    agents=[...],
    model=llm,
    prompt=SUPERVISOR_PROMPT,
).with_config(
    configurable={
        "checkpointer": checkpointer,
        "thread_id": session_id,
    }
)

# 从检查点恢复
async def resume_from_checkpoint(session_id: str, checkpoint_id: str):
    config = {
        "configurable": {
            "checkpointer": checkpointer,
            "thread_id": session_id,
            "checkpoint_id": checkpoint_id,
        }
    }
    async for event in supervisor.astream(None, config=config):
        yield event
```

### D7: Generative UI 组件设计

**Decision**: 基于 Message 类型的组件映射

**Component Registry**:
```typescript
// frontend/src/components/GenerativeUI/registry.ts
export const UI_COMPONENTS: Record<string, React.ComponentType<any>> = {
  // 诊断类
  DiagnosisCard: lazy(() => import('./DiagnosisCard')),
  DiagnosisTimeline: lazy(() => import('./DiagnosisTimeline')),
  FaultTree: lazy(() => import('./FaultTree')),

  // 方案类
  SolutionComparison: lazy(() => import('./SolutionComparison')),
  SolutionDetail: lazy(() => import('./SolutionDetail')),
  RiskMatrix: lazy(() => import('./RiskMatrix')),

  // 知识类
  KnowledgeGraph: lazy(() => import('./KnowledgeGraph')),
  SearchResults: lazy(() => import('./SearchResults')),
  DocumentPreview: lazy(() => import('./DocumentPreview')),

  // 交互类
  HumanConfirmation: lazy(() => import('./HumanConfirmation')),
  MultipleChoice: lazy(() => import('./MultipleChoice')),
  TextInput: lazy(() => import('./TextInput')),

  // 状态类
  AgentStatusPanel: lazy(() => import('./AgentStatusPanel')),
  TodoListProgress: lazy(() => import('./TodoListProgress')),
  AgentProgressBar: lazy(() => import('./AgentProgressBar')),
};

// 消息类型定义
interface UIMessage {
  type: 'ui';
  component: keyof typeof UI_COMPONENTS;
  props: Record<string, any>;
}
```

**Component Example**:
```typescript
// frontend/src/components/GenerativeUI/DiagnosisCard.tsx
interface DiagnosisCardProps {
  rootCause: string;
  confidence: number;
  factors: Array<{ name: string; weight: number }>;
  suggestions: string[];
  timestamp: string;
}

export function DiagnosisCard({
  rootCause,
  confidence,
  factors,
  suggestions,
  timestamp,
}: DiagnosisCardProps) {
  const confidenceColor = confidence > 0.8 ? 'green' : confidence > 0.6 ? 'yellow' : 'red';

  return (
    <Card className="w-full max-w-2xl">
      <CardHeader>
        <CardTitle className="flex items-center gap-2">
          <AlertCircle className="h-5 w-5" />
          故障诊断结果
        </CardTitle>
        <CardDescription>{timestamp}</CardDescription>
      </CardHeader>
      <CardContent>
        <div className="space-y-4">
          <div>
            <Label>根因分析</Label>
            <p className="text-lg font-medium">{rootCause}</p>
          </div>

          <div>
            <Label>置信度</Label>
            <div className="flex items-center gap-2">
              <Progress value={confidence * 100} className={`bg-${confidenceColor}-500`} />
              <span>{(confidence * 100).toFixed(1)}%</span>
            </div>
          </div>

          <div>
            <Label>影响因素</Label>
            <div className="space-y-2">
              {factors.map((factor, i) => (
                <div key={i} className="flex justify-between">
                  <span>{factor.name}</span>
                  <Badge>{(factor.weight * 100).toFixed(0)}%</Badge>
                </div>
              ))}
            </div>
          </div>

          <div>
            <Label>建议措施</Label>
            <ul className="list-disc list-inside">
              {suggestions.map((s, i) => <li key={i}>{s}</li>)}
            </ul>
          </div>
        </div>
      </CardContent>
    </Card>
  );
}
```

### D8: WebSocket 协议扩展

**Decision**: 扩展现有 WebSocket 协议支持 Agent 事件

**Event Types**:
```python
class AgentEventType(str, Enum):
    # Agent 生命周期
    AGENT_STARTED = "agent_started"
    AGENT_COMPLETED = "agent_completed"
    AGENT_FAILED = "agent_failed"

    # 工具调用
    TOOL_CALL = "tool_call"
    TOOL_RESULT = "tool_result"

    # 流式输出
    TEXT_CHUNK = "text_chunk"
    TEXT_COMPLETE = "text_complete"

    # UI 消息
    UI_COMPONENT = "ui_component"

    # 人工介入
    INTERVENTION_REQUIRED = "intervention_required"
    INTERVENTION_RESOLVED = "intervention_resolved"

    # 进度更新
    PROGRESS_UPDATE = "progress_update"
    TODO_UPDATE = "todo_update"

    # 状态同步
    STATE_SYNC = "state_sync"

# 事件结构
class AgentEvent(BaseModel):
    event_type: AgentEventType
    session_id: str
    agent_name: str | None = None
    payload: dict
    timestamp: datetime = Field(default_factory=datetime.utcnow)

# WebSocket 处理
@router.websocket("/api/v1/agent/stream")
async def agent_stream(
    websocket: WebSocket,
    session_id: str,
    token: str = Query(...),
):
    await websocket.accept()
    user = await verify_token(token)

    try:
        orchestrator = get_agent_orchestrator()

        async for event in orchestrator.stream(session_id):
            await websocket.send_json(event.model_dump(mode='json'))

            # 处理人工介入
            if event.event_type == AgentEventType.INTERVENTION_REQUIRED:
                response = await websocket.receive_json()
                await orchestrator.resolve_intervention(
                    session_id,
                    response["choice"],
                    response.get("comment"),
                )

    except WebSocketDisconnect:
        await orchestrator.pause(session_id)
    except Exception as e:
        await websocket.send_json({
            "event_type": "error",
            "payload": {"message": str(e)},
        })
```

## Risks / Trade-offs

### R1: langgraph-supervisor 版本稳定性
**Risk**: `langgraph-supervisor` 目前为 v0.0.31，API 可能在未来版本变更
**Impact**: High
**Probability**: Medium
**Mitigation**:
- 创建 adapter 层封装 supervisor API，隔离版本变更影响
- 锁定 pyproject.toml 版本号：`langgraph-supervisor = "==0.0.31"`
- 定期关注 changelog，提前适配
- 编写兼容性测试，CI 中运行

### R2: 混合调度模式复杂性
**Risk**: Direct Handoff 和 Supervisor 模式切换逻辑可能导致难以调试的问题
**Impact**: Medium
**Probability**: Medium
**Mitigation**:
- 在 Supervisor Prompt 中明确定义切换规则
- 所有调用都记录审计日志，便于追踪
- 提供调试模式：`FORCE_SUPERVISOR_MODE=true` 强制所有调用经过 Supervisor
- 实现调用链可视化工具

### R3: 前端状态同步延迟
**Risk**: AG-UI Protocol 状态同步可能存在延迟，导致 UI 与实际状态不一致
**Impact**: Medium
**Probability**: Low
**Mitigation**:
- 采用乐观更新策略（先更新 UI，失败后回滚）
- 实现 heartbeat 机制检测连接健康（每 30s）
- 提供手动刷新按钮
- 断线重连后自动同步最新状态

### R4: LLM 推理成本
**Risk**: Supervisor + 多 Agent 模式会增加 LLM 调用次数，成本上升
**Impact**: High
**Probability**: High
**Mitigation**:
- 实现 prompt 缓存（相同上下文复用）
- 简单任务使用轻量模型（如 Qwen-7B）
- 设置每会话 token 上限（默认 10K）
- 监控 token 使用量，超限告警

### R5: 循环检测误报
**Risk**: 过于严格的循环检测可能阻断合法的迭代研究
**Impact**: Medium
**Probability**: Medium
**Mitigation**:
- 区分"相同调用"和"迭代调用"
- 迭代调用（带递增 iteration_id）不计入循环检测
- 允许配置每 Agent 的最大迭代次数
- 提供绕过机制：`allow_iteration=True`

### R6: deepagents 兼容性
**Risk**: deepagents 库可能与现有 LangGraph 版本不兼容
**Impact**: High
**Probability**: Low
**Mitigation**:
- 在 CI 中进行兼容性测试
- 准备 fallback 方案：自行实现 middleware
- 锁定依赖版本组合

## Migration Plan

### Phase 1: Core Infrastructure (Week 1-2)

**Week 1: 依赖和数据库**

1. **Day 1-2: 依赖安装和验证**
   ```bash
   # 后端
   uv add langgraph-supervisor deepagents
   uv lock
   pytest tests/agent/test_dependencies.py

   # 前端
   cd frontend
   npm install @langchain/langgraph-sdk @copilotkit/react-core @copilotkit/react-ui
   npm run type-check
   ```

2. **Day 3: 数据库迁移**
   ```bash
   # 创建迁移文件
   alembic revision -m "add_agent_audit_logs_table"
   alembic revision -m "add_agent_interventions_table"

   # 应用迁移
   alembic upgrade head
   ```

3. **Day 4-5: Agent 基础框架**
   - 创建目录结构
   - 实现基础类：AgentConfig、AgentState、AgentResult
   - 编写单元测试

**Week 2: 闭环机制**

4. **Day 1-2: 闭环机制实现**
   - AgentTodoList
   - ResultValidator
   - CycleDetector

5. **Day 3-4: 超时重试和审计**
   - AgentExecutor
   - AuditLogger
   - LangGraph Checkpointer 配置

6. **Day 5: 集成测试**
   - 闭环机制集成测试
   - 性能基准测试

### Phase 2: Agent Implementation (Week 3-4)

**Week 3: Core Agents**

1. **Day 1-2: Supervisor Agent**
   - SupervisorAgent 类
   - SUPERVISOR_PROMPT
   - Handoff tools
   - 单元测试

2. **Day 3-4: Knowledge Retrieval Agent**
   - KnowledgeRetrievalAgent 类
   - Neo4j/Milvus 工具
   - 混合检索策略
   - 单元测试

3. **Day 5: 集成测试**
   - Supervisor + Knowledge 协作测试

**Week 4: Research & Brainstorm**

4. **Day 1-2: Deep Research Agent**
   - DeepResearchAgent 类
   - deepagents middleware 配置
   - 服务集成工具
   - 单元测试

5. **Day 3-4: Brainstorm Agent**
   - BrainstormAgent 类
   - 四阶段流程实现
   - 服务集成工具
   - 单元测试

6. **Day 5: 全 Agent 集成测试**
   - 端到端场景测试
   - 性能测试

### Phase 3: Frontend Integration (Week 5-6)

**Week 5: Hooks and Store**

1. **Day 1-2: useAgentStream hook**
   - 流式输出处理
   - 错误处理和重连
   - 单元测试

2. **Day 3-4: agentStore**
   - Zustand store 实现
   - 状态同步逻辑
   - 与 chatStore 集成

3. **Day 5: 基础 UI 组件**
   - AgentStatusPanel
   - AgentProgressBar
   - TodoListProgress

**Week 6: Generative UI**

4. **Day 1-2: 核心 UI 组件**
   - DiagnosisCard
   - SolutionComparison
   - KnowledgeGraph

5. **Day 3-4: 交互组件**
   - HumanConfirmation
   - HumanInterventionModal
   - AgentUIRenderer

6. **Day 5: 集成到 ChatWorkspace**
   - ChatProvider 扩展
   - ChatMessageList 扩展
   - E2E 测试

### Phase 4: Testing & Optimization (Week 7-8)

**Week 7: Testing**

1. **Day 1-2: 单元测试完善**
   - 覆盖率检查
   - 边界条件测试

2. **Day 3-4: 集成测试**
   - Agent 协作场景
   - 人工介入流程
   - 断点续传

3. **Day 5: E2E 测试**
   - 完整用户流程
   - 性能基准

**Week 8: Optimization and Launch**

4. **Day 1-2: 性能优化**
   - LLM 缓存
   - 审计日志批量写入
   - 前端渲染优化

5. **Day 3-4: 文档和配置**
   - Prompt 文件
   - 配置文件
   - API 文档更新

6. **Day 5: 发布准备**
   - CLAUDE.md 更新
   - 发布检查清单
   - 灰度发布计划

### Rollback Strategy

1. **代码回滚**：通过 Git revert 回退到上一个稳定版本
   ```bash
   git revert <commit-hash>
   ```

2. **数据库回滚**：
   ```bash
   alembic downgrade -2  # 回退两个迁移
   ```

3. **前端回滚**：使用 Vercel 回滚到上一个部署
   ```bash
   vercel rollback
   ```

4. **配置开关**：通过环境变量禁用新 Agent 系统
   ```bash
   ENABLE_NEW_AGENT_SYSTEM=false
   ENABLE_GENERATIVE_UI=false
   ```

5. **灰度回退**：在 Nginx/Kong 中切换流量到旧版本

## Open Questions

### Q1: deepagents SubAgentMiddleware 是否支持自定义子 Agent 模板？
**Status**: 待确认
**Impact**: 影响 Deep Research Agent 是否能动态生成专用研究子 Agent
**Action**: 阅读 deepagents 源码，必要时提 Issue
**Fallback**: 如不支持，改为使用预定义的子 Agent 类型

### Q2: CopilotKit AG-UI Protocol 与现有 WebSocket 通知系统如何共存？
**Status**: 初步方案已定
**Current Plan**:
- 现有 WebSocket (`/ws/notifications`) 保留，用于执行状态通知
- 新增 `/api/v1/agent/stream` WebSocket 端点支持 Agent 流式输出
- 新增 `/api/copilot` HTTP 端点支持 CopilotKit 状态同步
- 前端根据使用场景选择连接方式

### Q3: 是否需要为 Agent 提供独立的 LLM 实例？
**Status**: 待评估
**Consideration**:
- Supervisor 需要快速响应，可能需要低延迟模型
- Deep Research 需要强推理能力，可能需要大参数模型
- Knowledge 需要高准确率，可能需要专门微调
**Default Plan**: 先使用统一 LLM Engine (8101)，后续根据实际需求拆分
**Metrics**: 记录各 Agent 的推理延迟和质量，作为后续优化依据

### Q4: 审计日志的保留策略和合规要求？
**Status**: 待与运维团队确认
**Default Plan**:
- 热存储：7 天（PostgreSQL）
- 冷存储：90 天（S3/对象存储归档）
- 敏感信息脱敏存储
**Questions to Confirm**:
- 是否有监管合规要求？
- 日志是否需要加密？
- 归档策略是否需要审批？

### Q5: Agent 并行执行是否需要支持？
**Status**: 非本期目标
**Consideration**:
- 当前设计为串行执行，简化状态管理
- 并行执行可提升效率，但增加复杂度
**Future Work**: 如需支持，需要：
- 实现并行安全的状态管理
- 解决 LLM 并发限制
- 处理结果合并逻辑
