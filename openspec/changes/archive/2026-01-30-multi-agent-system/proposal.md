## Why

当前 Grid AutoPilot 项目的 Agent 系统存在以下问题需要升级：

1. **功能局限**：现有 Agent（DiagnosisAgent、SchedulingAgent）仅支持电网专业任务，缺乏通用知识调研、创意生成能力
2. **架构老化**：未采用 LangGraph 2025 最新生态（langgraph-supervisor、deepagents），无法高效实现多 Agent 协作
3. **闭环缺失**：缺乏完善的任务追踪、循环检测、超时重试、审计日志等逻辑闭环机制
4. **前端集成弱**：未使用 AG-UI Protocol，无法实现 Agent 状态实时同步和 Generative UI
5. **用户体验差**：调度员无法实时查看 Agent 执行进度，人工介入流程不智能

### 业务驱动

- **电网调度自主化需求**：新型电力系统要求更高的自动化水平，调度员需要 AI 助手帮助完成深度分析和方案生成
- **知识管理升级**：现有知识图谱和向量库缺乏统一检索入口，调度员难以快速获取相关知识
- **故障处置效率**：复杂故障需要多轮迭代分析，现有单轮对话模式效率低下

## What Changes

### 新增 Agent 系统

#### 1. Supervisor Agent（主控调度器）
- 基于 `langgraph-supervisor` (v0.0.31) 实现
- 负责任务路由、复杂多 Agent 协作编排
- 全局状态管理（active_agents、current_task、progress）
- 人工介入决策触发（基于语义规则）
- 支持 `create_supervisor()` + `create_handoff_tool()` API

#### 2. Deep Research Agent（深度研究）
- 基于 `deepagents` 库实现多轮迭代调研
- **TodoListMiddleware**：将复杂研究任务分解为可追踪子任务
- **FilesystemMiddleware**：存储中间分析结果，防止上下文溢出
- **SubAgentMiddleware**：动态生成专用研究子 Agent
- 支持电网故障深度分析 + 通用知识探索双模式
- 集成现有 DiagnosisAgent、TopologyService

#### 3. Knowledge Retrieval Agent（知识检索）
- 整合多源知识检索能力：
  - **Neo4j 知识图谱**：设备关系、故障模式、保护逻辑
  - **Milvus 向量库**：规程规范、历史案例、技术文档
  - **Web Search**：学术论文、行业标准、最新资讯
- **混合检索策略**：Semantic Router 根据查询类型自动选择最优检索源
- **结果融合排序**：Reciprocal Rank Fusion 合并多源结果

#### 4. Brainstorm Agent（头脑风暴）
- 四阶段创意生成流程：
  - **发散 (Divergence)**：生成多个候选方案（≥3 个）
  - **评估 (Evaluation)**：多维度打分（可行性/风险/成本/时间）
  - **收敛 (Convergence)**：选择最优方案并解释理由
  - **优化 (Refinement)**：迭代改进直到满意
- 集成 SchedulingService、DecisionService、RiskCheckService
- 支持检修方案、故障处置策略、优化建议等场景

### 新增核心机制

#### 逻辑闭环系统
| 机制 | 描述 | 实现方式 |
|------|------|----------|
| **任务追踪** | 跟踪所有 Agent 任务状态 | AgentTodoList + PostgreSQL 持久化 |
| **结果验证** | 验证 Agent 输出完整性和一致性 | ResultValidator (completeness/consistency/confidence) |
| **循环检测** | 防止 Agent 无限循环调用 | CycleDetector (max_depth=5, max_same_call=3) |
| **超时重试** | 处理超时并自动重试 | AgentExecutor (timeout=60s, max_retries=3) |
| **审计日志** | 记录所有调用链路 | AuditLogger + agent_audit_logs 表 |
| **状态检查点** | 支持断点续传和回放 | LangGraph PostgresSaver |

#### 智能人工介入
- **触发条件**（语义规则）：
  1. 关键操作（停电、倒闸、跳闸、紧急处置）
  2. 低置信度（confidence < 0.7）
  3. 多次失败（failure_count > 2）
  4. 用户明确要求（"请确认"、"需要审批"）
  5. LLM 建议（metadata.llm_suggests_human）
- **介入方式**：暂停执行 → 展示上下文 → 等待用户选择 → 继续执行

#### 混合调度模式
```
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

### 前端升级

#### 核心集成
- **useAgentStream hook**：基于 `@langchain/langgraph-sdk/react` 的 `useStream()` 实现流式输出
- **AG-UI Protocol**：基于 `@copilotkit/react-*` 实现前后端状态双向同步
- **agentStore**：Zustand store 管理 Supervisor、Agent、Intervention 状态

#### Generative UI 组件
| 组件 | 用途 | 数据来源 |
|------|------|----------|
| `DiagnosisCard` | 展示故障诊断结果 | Deep Research Agent |
| `SolutionComparison` | 方案对比表格 | Brainstorm Agent |
| `KnowledgeGraph` | 知识图谱可视化 | Knowledge Agent |
| `HumanConfirmation` | 人工介入确认对话框 | HumanInterventionDecider |
| `AgentStatusPanel` | Agent 执行状态面板 | Supervisor |
| `TodoListProgress` | 任务进度检查清单 | Deep Research Agent |
| `AgentProgressBar` | 整体进度条 | Supervisor |

### 后端 API

#### Agent Orchestration API
| 端点 | 方法 | 描述 |
|------|------|------|
| `/api/v1/agent/run` | POST | 非流式 Agent 执行 |
| `/api/v1/agent/stream` | WebSocket | 流式输出 + 人工介入双向通信 |
| `/api/v1/agent/state/{session_id}` | GET | 获取 Agent 状态（supervisor、agents、todos） |
| `/api/v1/agent/intervention/{session_id}/resolve` | POST | 提交人工介入响应 |
| `/api/v1/agent/audit/{session_id}` | GET | 获取会话审计日志 |
| `/api/v1/agent/checkpoints/{session_id}` | GET | 获取检查点列表 |
| `/api/v1/agent/checkpoints/{checkpoint_id}/resume` | POST | 从检查点恢复执行 |

## Capabilities

### New Capabilities

- `agent-supervisor`: Supervisor Agent 主控调度器
  - 任务路由和分发（基于意图识别）
  - 多 Agent 协作编排（复杂任务拆分）
  - 全局状态管理（active_agents, current_task, progress）
  - 人工介入决策触发
  - 支持 Direct Handoff 和 Supervisor 编排两种模式

- `agent-deep-research`: Deep Research Agent 深度研究能力
  - TodoListMiddleware 任务分解和追踪
  - FilesystemMiddleware 上下文管理
  - SubAgentMiddleware 子 Agent 生成
  - 多轮迭代研究（最多 5 轮）
  - 集成 DiagnosisAgent、TopologyService
  - Web Search 外部调研

- `agent-knowledge-retrieval`: Knowledge Retrieval Agent 知识检索能力
  - Neo4j 知识图谱查询（设备关系、故障模式）
  - Milvus 向量检索（规程、案例、文档）
  - Web Search（论文、标准、资讯）
  - 混合检索策略（Semantic Router）
  - 结果融合排序（RRF）

- `agent-brainstorm`: Brainstorm Agent 头脑风暴能力
  - 发散阶段（generate_ideas）
  - 评估阶段（critique_idea, multi-dimensional scoring）
  - 收敛阶段（synthesize_options）
  - 优化阶段（refine_solution）
  - 集成 SchedulingService、DecisionService、RiskCheckService

- `agent-loop-closure`: 逻辑闭环机制
  - AgentTodoList 任务追踪
  - ResultValidator 结果验证
  - CycleDetector 循环检测
  - AgentExecutor 超时重试
  - AuditLogger 审计日志
  - LangGraph Checkpointer 状态检查点

- `agent-human-intervention`: 智能人工介入机制
  - HumanInterventionDecider 语义规则判断
  - 关键操作检测（停电/倒闸/跳闸/紧急处置）
  - 低置信度检测（< 0.7）
  - 失败重试检测（> 2 次）
  - LLM 建议检测（metadata flag）
  - InterventionModal 前端交互

- `agent-frontend-integration`: 前端 Agent 集成能力
  - useAgentStream hook（流式输出处理）
  - Generative UI 组件（动态渲染）
  - AG-UI Protocol 状态同步
  - agentStore 状态管理
  - HumanInterventionModal 人工介入

### Modified Capabilities

- `frontend-chat`: 扩展现有 Chat 组件
  - ChatProvider 支持 Agent 模式切换
  - ChatMessageList 支持 Generative UI 渲染
  - ChatInput 增加 Agent 模式开关
  - ChatHeader 增加 Agent 状态指示器
  - 集成 agentStore 与现有 chatStore

- `backend-services`: 新增 Agent API
  - agent_routes.py 路由模块
  - AgentOrchestrator 服务类
  - WebSocket 端点扩展
  - 审计日志数据库迁移

## Impact

### 代码影响

#### 新增目录结构
```
shared/agent/
├── supervisor/                    # Supervisor Agent
│   ├── __init__.py
│   ├── agent.py                   # SupervisorAgent 类
│   ├── prompt.py                  # SUPERVISOR_PROMPT
│   └── config.py                  # SupervisorConfig
├── deep_research/                 # Deep Research Agent
│   ├── __init__.py
│   ├── agent.py                   # DeepResearchAgent 类
│   ├── prompt.py                  # DEEP_RESEARCH_PROMPT
│   ├── tools.py                   # 自定义工具
│   └── config.py
├── knowledge/                     # Knowledge Retrieval Agent
│   ├── __init__.py
│   ├── agent.py                   # KnowledgeRetrievalAgent 类
│   ├── prompt.py                  # KNOWLEDGE_AGENT_PROMPT
│   ├── retrieval_strategy.py      # 混合检索策略
│   └── tools.py
├── brainstorm/                    # Brainstorm Agent
│   ├── __init__.py
│   ├── agent.py                   # BrainstormAgent 类
│   ├── prompt.py                  # BRAINSTORM_AGENT_PROMPT
│   ├── phases.py                  # 四阶段流程
│   └── tools.py
├── loop_closure/                  # 闭环机制
│   ├── __init__.py
│   ├── todo_list.py               # AgentTodoList
│   ├── result_validator.py        # ResultValidator
│   ├── cycle_detector.py          # CycleDetector
│   ├── executor.py                # AgentExecutor
│   └── audit_logger.py            # AuditLogger
├── intervention/                  # 人工介入
│   ├── __init__.py
│   ├── decider.py                 # HumanInterventionDecider
│   └── models.py                  # InterventionRequest/Response
└── tools/                         # 共享工具
    ├── __init__.py
    ├── handoff.py                 # create_handoff_tool
    └── service_tools.py           # 服务调用工具

services/isdp/chat/
├── api/v1/
│   └── agent_routes.py            # Agent API 路由
├── services/
│   └── agent_orchestrator.py      # AgentOrchestrator 服务

frontend/src/
├── hooks/
│   └── useAgentStream.ts          # 流式输出 hook
├── stores/
│   └── agentStore.ts              # Agent 状态 store
├── components/
│   └── GenerativeUI/
│       ├── AgentUIRenderer.tsx    # UI 渲染器
│       ├── DiagnosisCard.tsx
│       ├── SolutionComparison.tsx
│       ├── KnowledgeGraph.tsx
│       ├── HumanConfirmation.tsx
│       ├── AgentStatusPanel.tsx
│       ├── TodoListProgress.tsx
│       └── AgentProgressBar.tsx
└── providers/
    └── AgentProvider.tsx          # CopilotKit Provider
```

### 依赖变更

**后端新增**:
```toml
# pyproject.toml
langgraph-supervisor = ">=0.0.31"
deepagents = "*"
```

**前端新增**:
```json
// package.json
{
  "@langchain/langgraph-sdk": "^0.0.x",
  "@copilotkit/react-core": "^1.x",
  "@copilotkit/react-ui": "^1.x"
}
```

### 数据库变更

```sql
-- agent_audit_logs 表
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
    error_message TEXT,
    metadata JSONB,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_audit_session ON agent_audit_logs(session_id);
CREATE INDEX idx_audit_trace ON agent_audit_logs(trace_id);
CREATE INDEX idx_audit_time ON agent_audit_logs(created_at);
CREATE INDEX idx_audit_status ON agent_audit_logs(status);

-- agent_interventions 表
CREATE TABLE agent_interventions (
    id UUID PRIMARY KEY,
    session_id VARCHAR(64) NOT NULL,
    trigger_reason VARCHAR(128) NOT NULL,
    context JSONB,
    options JSONB,
    recommended_option VARCHAR(64),
    user_choice VARCHAR(64),
    user_comment TEXT,
    resolved_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_intervention_session ON agent_interventions(session_id);
```

### API 变更

- 新增 `/api/v1/agent/*` 路由组（7 个端点）
- 扩展现有 `/ws/notifications` 支持 Agent 事件类型：
  - `agent_started` / `agent_completed` / `agent_failed`
  - `tool_call` / `tool_result`
  - `human_intervention_required` / `human_intervention_resolved`
  - `progress_update` / `todo_update`

### 系统依赖

| 服务 | 端口 | 依赖说明 |
|------|------|----------|
| Knowledge Service (Neo4j) | 8007 | Knowledge Agent 图谱查询 |
| Retrieval Service (Milvus) | 8102 | Knowledge Agent 向量检索 |
| LLM Engine (vLLM) | 8101 | 所有 Agent 推理 |
| Diagnosis Service | 8203 | Deep Research Agent 诊断 |
| Topology Service | 8005 | Deep Research Agent 拓扑 |
| Scheduling Service | 8103 | Brainstorm Agent 调度 |
| Decision Service | 8204 | Brainstorm Agent 决策 |
| Risk-Check Service | 8104 | Brainstorm Agent 校核 |

### 性能预算

| 指标 | 目标值 | 说明 |
|------|--------|------|
| 单次 Agent 响应延迟 | < 30s | 含 LLM 推理 |
| 流式首 Token 延迟 | < 2s | 用户感知响应速度 |
| 人工介入响应超时 | 5 min | 超时自动取消 |
| 最大并发 Agent 会话 | 50 | 单实例 |
| 审计日志保留期 | 7 天 | 热存储 |
| 检查点保留期 | 24 小时 | 支持断点续传 |

### 成功指标

| 指标 | 目标 | 测量方式 |
|------|------|----------|
| Agent 路由准确率 | > 95% | 人工抽样评估 |
| 知识检索相关性 | MRR > 0.7 | 测试集评估 |
| 方案生成满意度 | > 4.0/5.0 | 用户反馈评分 |
| 人工介入触发准确率 | > 90% | 关键操作覆盖 |
| 单元测试覆盖率 | > 80% | pytest-cov |
| E2E 测试通过率 | 100% | CI/CD |
