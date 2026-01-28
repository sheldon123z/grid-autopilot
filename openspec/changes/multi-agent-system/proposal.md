## Why

当前 Grid AutoPilot 项目的 Agent 系统存在以下问题需要升级：

1. **功能局限**：现有 Agent（DiagnosisAgent、SchedulingAgent）仅支持电网专业任务，缺乏通用知识调研、创意生成能力
2. **架构老化**：未采用 LangGraph 2025 最新生态（langgraph-supervisor、deepagents），无法高效实现多 Agent 协作
3. **闭环缺失**：缺乏完善的任务追踪、循环检测、超时重试、审计日志等逻辑闭环机制
4. **前端集成弱**：未使用 AG-UI Protocol，无法实现 Agent 状态实时同步和 Generative UI

## What Changes

### 新增 Agent 系统

- **Supervisor Agent**：全局任务调度器，基于 `langgraph-supervisor` 实现复杂多 Agent 协作编排
- **Deep Research Agent**：深度研究 Agent，基于 `deepagents` 实现多轮迭代调研（支持电网故障分析 + 通用知识探索）
- **Knowledge Retrieval Agent**：知识检索 Agent，整合 Neo4j KG + Milvus 向量库 + Web Search
- **Brainstorm Agent**：头脑风暴 Agent，支持方案发散-评估-收敛-优化四阶段流程

### 新增核心机制

- **混合调度模式**：简单任务 Direct Handoff，复杂任务 Supervisor 统一编排
- **逻辑闭环系统**：TodoList 任务追踪、Result Validation、Cycle Detection、Timeout/Retry、Audit Logging
- **智能人工介入**：基于语义规则判断（关键操作/低置信度/多次失败），非每节点介入

### 前端升级

- 集成 `@langchain/langgraph-sdk` 的 `useStream()` hook
- 集成 `@copilotkit/react-*` 实现 AG-UI Protocol
- 新增 Generative UI 组件（DiagnosisCard、SolutionComparison、KnowledgeGraph、HumanConfirmation）
- Agent 状态实时同步到前端

### 后端 API

- `/api/agent/run` - 非流式 Agent 执行
- `/api/agent/stream` - WebSocket 流式输出
- `/api/agent/state/{session_id}` - Agent 状态查询
- `/api/agent/intervention/{session_id}/resolve` - 人工介入解决

## Capabilities

### New Capabilities

- `agent-supervisor`: Supervisor Agent 主控调度器，负责任务路由、多 Agent 协作编排、全局状态管理、人工介入决策触发
- `agent-deep-research`: Deep Research Agent 深度研究能力，基于 deepagents 实现 TodoList/Filesystem/SubAgent middleware，支持多轮迭代调研
- `agent-knowledge-retrieval`: Knowledge Retrieval Agent 知识检索能力，整合 Neo4j 知识图谱、Milvus 向量检索、外部 Web Search
- `agent-brainstorm`: Brainstorm Agent 头脑风暴能力，实现方案发散-评估-收敛-优化四阶段创意生成流程
- `agent-loop-closure`: 逻辑闭环机制，包括任务追踪、结果验证、循环检测、超时重试、审计日志
- `agent-human-intervention`: 智能人工介入机制，基于语义规则判断何时需要人工确认（关键操作/低置信度/失败重试）
- `agent-frontend-integration`: 前端 Agent 集成能力，包括 useStream hook、Generative UI、AG-UI Protocol 状态同步

### Modified Capabilities

- `frontend-chat`: 需要扩展现有 ChatProvider 以支持新的 Agent 流式输出和状态同步，集成 Generative UI 组件渲染
- `backend-services`: 需要在 ISDP chat 服务中新增 Agent orchestration API 路由，扩展 WebSocket 支持

## Impact

### 代码影响

- `shared/agent/` - 新增 supervisor、deep_research、knowledge、brainstorm agent 模块
- `shared/agent/multi/` - 重构现有 MultiAgentOrchestrator，适配 langgraph-supervisor
- `services/isdp/chat/` - 新增 agent orchestration API、扩展 WebSocket 端点
- `frontend/src/` - 新增 hooks/useAgentStream、components/GenerativeUI、stores/agentStore

### 依赖变更

**后端新增**:
- `langgraph-supervisor>=0.0.31`
- `deepagents>=latest`

**前端新增**:
- `@langchain/langgraph-sdk`
- `@copilotkit/react-core`
- `@copilotkit/react-ui`

### API 变更

- 新增 `/api/v1/agent/*` 路由组
- 扩展现有 `/ws/notifications` 支持 Agent 事件推送

### 系统影响

- 需要确保 Neo4j Knowledge Service (8007) 和 Milvus Retrieval Service (8102) 可用
- Agent 执行需要 LLM Engine (8101) 支持
- 审计日志写入 PostgreSQL，需要新增 `agent_audit_logs` 表
