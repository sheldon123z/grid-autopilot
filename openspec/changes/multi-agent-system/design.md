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

### Constraints

- **兼容性**：必须与现有 Chat 服务 WebSocket 通知系统兼容
- **性能**：单次 Agent 响应延迟 < 30s（含 LLM 推理）
- **可观测性**：所有 Agent 调用必须有完整审计日志
- **安全性**：关键操作必须经过人工确认

### Stakeholders

- **电力调度员**：最终用户，需要故障诊断、方案生成能力
- **运维团队**：需要监控 Agent 运行状态和审计日志
- **开发团队**：需要可扩展的 Agent 框架，便于后续添加新 Agent

## Goals / Non-Goals

**Goals:**

1. 构建基于 LangGraph 2025 生态的多 Agent 协作系统
2. 实现 3 个新 Agent：Deep Research、Knowledge Retrieval、Brainstorm
3. 实现 Supervisor 统一调度 + Direct Handoff 混合模式
4. 完善逻辑闭环：TodoList、Result Validation、Cycle Detection、Timeout/Retry、Audit
5. 实现智能人工介入机制（基于语义规则，非每节点）
6. 前端集成 LangGraph SDK useStream + CopilotKit AG-UI Protocol
7. 保持与现有服务（Knowledge 8007、Retrieval 8102、LLM 8101）的集成

**Non-Goals:**

1. 不重写现有 DiagnosisAgent、SchedulingAgent（保留并作为子 Agent 被调用）
2. 不在本次迭代中实现多租户 Agent 隔离
3. 不实现 Agent 自学习/自优化能力（仅使用预定义 prompt）
4. 不替换现有 Chat WebSocket 通知系统（而是扩展）
5. 不涉及模型微调或训练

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

**Rationale**:
- 电网调度场景对安全性要求高，但并非每个步骤都需要人工确认
- 通过明确的语义规则（Prompt + 代码双重约束），在关键点触发人工介入
- 规则可配置，便于根据实际运行情况调整

### D4: 前端集成策略

**Decision**: 增量集成，保留现有组件

**架构**:
```
现有组件（保留）              新增组件
├── ChatProvider             ├── AgentStreamProvider
├── ChatMessageList          ├── useAgentStream() hook
├── ChatInput                ├── GenerativeUIRenderer
├── CardRenderer             ├── AgentStateSync
└── ArtifactPane             └── HumanInterventionModal
```

**Alternatives Considered**:
| 方案 | 优点 | 缺点 |
|------|------|------|
| A. 完全重写 Chat UI | 统一架构 | 工作量大，风险高 |
| **B. 增量集成** | 风险低，保留现有功能 | 可能存在两套状态管理 |
| C. 仅后端集成 | 最小改动 | 无法发挥 Generative UI 优势 |

**Rationale**:
- 现有 ChatProvider + chatStore 已稳定运行，无需替换
- 新增 `useAgentStream` hook 独立处理 Agent 流式输出
- 通过 Zustand agentStore 管理 Agent 状态，与 chatStore 并行
- Generative UI 组件按需渲染，不影响现有消息列表

### D5: 审计日志存储

**Decision**: PostgreSQL 关系表 + 异步写入

**Schema**:
```sql
CREATE TABLE agent_audit_logs (
    id UUID PRIMARY KEY,
    session_id VARCHAR(64) NOT NULL,
    trace_id VARCHAR(64) NOT NULL,
    caller VARCHAR(64) NOT NULL,
    callee VARCHAR(64) NOT NULL,
    input_summary TEXT,
    output_summary TEXT,
    duration_ms INTEGER,
    status VARCHAR(32),
    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_audit_session ON agent_audit_logs(session_id);
CREATE INDEX idx_audit_trace ON agent_audit_logs(trace_id);
CREATE INDEX idx_audit_time ON agent_audit_logs(created_at);
```

**Alternatives Considered**:
| 方案 | 优点 | 缺点 |
|------|------|------|
| A. Elasticsearch | 全文搜索强 | 额外运维成本 |
| **B. PostgreSQL** | 复用现有数据库 | 大量日志可能影响性能 |
| C. 文件日志 | 简单 | 查询困难 |

**Rationale**:
- 项目已使用 PostgreSQL，无需引入新组件
- 审计日志需要按 session/trace 查询，关系表更合适
- 通过异步写入 + 批量 insert 优化性能
- 保留 7 天数据，定期归档到冷存储

### D6: Agent 状态持久化

**Decision**: LangGraph Checkpointer + PostgreSQL

**实现**:
```python
from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver

checkpointer = AsyncPostgresSaver.from_conn_string(DATABASE_URL)
supervisor = create_supervisor(...).with_config(
    configurable={"checkpointer": checkpointer}
)
```

**Rationale**:
- LangGraph 原生支持 PostgreSQL checkpointer
- 支持断点续传：用户断开连接后可恢复
- 支持状态回放：用于调试和审计

## Risks / Trade-offs

### R1: langgraph-supervisor 版本稳定性
**Risk**: `langgraph-supervisor` 目前为 v0.0.31，API 可能在未来版本变更
**Mitigation**:
- 创建 adapter 层封装 supervisor API，隔离版本变更影响
- 锁定 pyproject.toml 版本号
- 定期关注 changelog，提前适配

### R2: 混合调度模式复杂性
**Risk**: Direct Handoff 和 Supervisor 模式切换逻辑可能导致难以调试的问题
**Mitigation**:
- 在 Supervisor Prompt 中明确定义切换规则
- 所有调用都记录审计日志，便于追踪
- 提供调试模式：强制所有调用经过 Supervisor

### R3: 前端状态同步延迟
**Risk**: AG-UI Protocol 状态同步可能存在延迟，导致 UI 与实际状态不一致
**Mitigation**:
- 采用乐观更新策略（先更新 UI，失败后回滚）
- 实现 heartbeat 机制检测连接健康
- 提供手动刷新按钮

### R4: LLM 推理成本
**Risk**: Supervisor + 多 Agent 模式会增加 LLM 调用次数，成本上升
**Mitigation**:
- 实现 prompt 缓存（相同上下文复用）
- 简单任务使用轻量模型（如 Qwen-7B）
- 设置每会话 token 上限

### R5: 循环检测误报
**Risk**: 过于严格的循环检测可能阻断合法的迭代研究
**Mitigation**:
- 区分"相同调用"和"迭代调用"
- 迭代调用（带递增 iteration_id）不计入循环检测
- 允许配置每 Agent 的最大迭代次数

## Migration Plan

### Phase 1: Core Infrastructure (Week 1-2)

1. **依赖安装**
   ```bash
   # 后端
   uv add langgraph-supervisor deepagents

   # 前端
   cd frontend && npm install @langchain/langgraph-sdk @copilotkit/react-core @copilotkit/react-ui
   ```

2. **数据库迁移**
   ```bash
   # 创建审计日志表
   alembic revision -m "add_agent_audit_logs_table"
   alembic upgrade head
   ```

3. **创建 Agent 基础框架**
   - `shared/agent/supervisor/` - Supervisor Agent
   - `shared/agent/loop_closure/` - 闭环机制
   - `services/isdp/chat/api/v1/agent_routes.py` - API 路由

### Phase 2: Agent Implementation (Week 3-4)

1. **Deep Research Agent**
   - 集成 deepagents middleware
   - 连接 Diagnosis/Topology 服务
   - 单元测试覆盖

2. **Knowledge Retrieval Agent**
   - 集成 Neo4j/Milvus 服务
   - 实现混合检索策略

3. **Brainstorm Agent**
   - 实现四阶段流程
   - 连接 Scheduling/Decision 服务

### Phase 3: Frontend Integration (Week 5-6)

1. **useAgentStream hook** - 流式输出处理
2. **Generative UI 组件** - 动态 UI 渲染
3. **agentStore** - Agent 状态管理
4. **HumanInterventionModal** - 人工介入弹窗
5. **集成到 ChatWorkspace**

### Phase 4: Testing & Optimization (Week 7-8)

1. **测试覆盖**
   - 单元测试：Agent 核心逻辑
   - 集成测试：Agent 协作场景
   - E2E 测试：完整用户流程

2. **性能优化**
   - LLM 缓存
   - 并发调用优化
   - 前端渲染优化

### Rollback Strategy

1. **代码回滚**：通过 Git revert 回退到上一个稳定版本
2. **数据库回滚**：`alembic downgrade -1` 回退审计日志表
3. **前端回滚**：使用 Vercel 回滚到上一个部署
4. **配置开关**：通过环境变量 `ENABLE_NEW_AGENT_SYSTEM=false` 禁用新 Agent 系统

## Open Questions

### Q1: deepagents SubAgentMiddleware 是否支持自定义子 Agent 模板？
**Status**: 待确认
**Impact**: 影响 Deep Research Agent 是否能动态生成专用研究子 Agent
**Action**: 阅读 deepagents 源码，必要时提 Issue

### Q2: CopilotKit AG-UI Protocol 与现有 WebSocket 通知系统如何共存？
**Status**: 初步方案
**Current Plan**:
- 现有 WebSocket (`/ws/notifications`) 保留，用于执行状态通知
- 新增 `/api/copilot` 端点支持 CopilotKit
- 前端根据使用场景选择连接方式

### Q3: 是否需要为 Agent 提供独立的 LLM 实例？
**Status**: 待评估
**Consideration**:
- Supervisor 需要快速响应，可能需要低延迟模型
- Deep Research 需要强推理能力，可能需要大参数模型
- 建议先使用统一 LLM Engine，后续根据实际需求拆分

### Q4: 审计日志的保留策略和合规要求？
**Status**: 待与运维团队确认
**Default Plan**: 7 天热存储 + 90 天冷存储归档
