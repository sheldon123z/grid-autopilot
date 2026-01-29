## Why

当前 Grid AutoPilot 系统缺乏知识库管理能力，用户无法上传领域文档（操作规程、设备手册、历史案例）进行 RAG 检索增强。同时，前端存在网络不稳定、状态不一致、性能瓶颈等问题，影响用户体验。本次变更旨在集成开源 RAGFlow 系统实现知识库功能，并全面提升前端稳定性。

## What Changes

### RAGFlow 知识库集成
- 新增 RAGFlow API 代理层，通过后端统一转发请求，实现前端无感集成
- 新增知识库管理面板（创建/删除知识库、上传文档、查看解析状态）
- 新增检索测试界面，支持单独测试知识库检索效果
- 集成到现有聊天流程，用户可选择是否启用知识库增强
- 统一 UI 风格，与现有 Grid 设计系统保持一致

### 前端稳定性优化
- **网络弹性**: 请求重试（指数退避）、离线消息队列、WebSocket 心跳与自动重连
- **性能优化**: 消息列表虚拟滚动优化、组件懒加载、Markdown 渲染性能提升
- **状态一致性**: Zustand 状态持久化、乐观更新与回滚机制、跨标签页状态同步
- **监控可观测性**: 前端错误捕获与上报、性能指标采集（Core Web Vitals）、用户行为分析

## Capabilities

### New Capabilities
- `ragflow-integration`: RAGFlow 独立部署与 API 代理，包含知识库 CRUD、文档管理、检索服务
- `knowledge-base-ui`: 知识库管理前端组件，包含面板、上传器、状态指示器
- `network-resilience`: 网络弹性层，包含重试策略、离线队列、连接状态管理
- `frontend-performance`: 前端性能优化，包含虚拟滚动、懒加载、渲染优化
- `state-consistency`: 状态一致性机制，包含持久化、乐观更新、跨标签同步
- `frontend-observability`: 前端监控可观测性，包含错误上报、性能指标、用户分析

### Modified Capabilities
<!-- 无需修改现有规范，所有变更为新增能力 -->

## Impact

### 后端变更
- `services/isdp/chat/` - 新增 RAGFlow 代理路由和服务
- 新增环境变量: `RAGFLOW_API_URL`, `RAGFLOW_API_KEY`

### 前端变更
- `frontend/src/components/Chat/` - 新增知识库相关组件
- `frontend/src/services/` - 新增 RAGFlow API 客户端、网络弹性层
- `frontend/src/stores/` - 扩展 chatStore，新增知识库状态
- `frontend/src/hooks/` - 新增性能监控、状态同步 hooks
- `frontend/src/utils/` - 新增错误处理、重试策略工具

### 依赖变更
- 后端: `httpx` (异步 HTTP 客户端)
- 前端: `@tanstack/react-virtual` (虚拟滚动), `idb-keyval` (IndexedDB 封装)

### 外部系统
- RAGFlow 独立部署实例 (Docker Compose)
- 可选: Sentry 错误监控服务
