## 1. RAGFlow 部署与配置

- [x] 1.1 创建 RAGFlow Docker Compose 配置文件 (infrastructure/docker/ragflow/)
- [x] 1.2 配置 RAGFlow 环境变量 (RAGFLOW_API_URL, RAGFLOW_API_KEY)
- [x] 1.3 编写 RAGFlow 启动脚本和健康检查
- [x] 1.4 更新项目 README 添加 RAGFlow 部署说明

## 2. 后端 RAGFlow API 代理层

- [x] 2.1 创建 ragflow_service.py - RAGFlow HTTP 客户端封装
- [x] 2.2 创建 ragflow_routes.py - API 代理路由 (/api/v1/ragflow/*)
- [x] 2.3 实现知识库 CRUD API (datasets)
- [x] 2.4 实现文档上传和管理 API (documents)
- [x] 2.5 实现文档解析触发和状态查询 API (chunks)
- [x] 2.6 实现检索 API 代理 (retrieval) - 支持元数据过滤
- [x] 2.7 实现 GraphRAG 知识图谱 API (knowledge_graph, run_graphrag)
- [x] 2.8 实现 Chat 助手 API 代理 (chats, sessions)
- [x] 2.9 添加熔断器和超时配置
- [x] 2.10 添加健康检查端点 (/api/v1/ragflow/health)
- [x] 2.11 编写后端 API 单元测试

## 3. 前端知识库 UI 组件

- [x] 3.1 创建 ragflowApi.ts - RAGFlow API 客户端
- [x] 3.2 扩展 chatStore.ts - 添加知识库状态管理
- [x] 3.3 创建 KnowledgeBasePanel 组件 - 侧边栏面板
- [x] 3.4 创建 KnowledgeBaseList 组件 - 知识库列表
- [x] 3.5 创建 KnowledgeBaseCard 组件 - 单个知识库卡片
- [x] 3.6 创建 CreateKnowledgeBaseDialog 组件 - 创建对话框（含高级配置）
- [x] 3.7 创建 DocumentUploader 组件 - 文档上传（拖拽+进度）
- [x] 3.8 创建 DocumentList 组件 - 文档列表及解析状态
- [x] 3.9 创建 ChunkViewer 组件 - 查看和编辑 chunks
- [x] 3.10 创建 KnowledgeBaseSelector 组件 - 聊天输入框选择器
- [x] 3.11 创建 RetrievalTestDialog 组件 - 检索测试界面
- [x] 3.12 创建 KnowledgeGraphViewer 组件 - 知识图谱可视化 (Canvas)
- [x] 3.13 创建 CitationDisplay 组件 - 引用来源显示
- [x] 3.14 集成到 ChatWorkspace - 添加知识库面板入口
- [x] 3.15 移动端适配 - 知识库抽屉模式

## 4. 网络弹性层

- [x] 4.1 创建 retryFetch.ts - HTTP 请求重试封装（指数退避）
- [x] 4.2 创建 WebSocketManager.ts - 心跳检测和自动重连
- [x] 4.3 创建 OfflineQueue.ts - 离线消息队列 (IndexedDB)
- [x] 4.4 创建 NetworkStatus.tsx - 网络状态监测组件
- [x] 4.5 创建 useNetworkStatus hook - 网络状态 hook
- [x] 4.6 更新 chatStore.ts - 集成离线队列
- [x] 4.7 更新 NotificationProvider - 集成网络状态监测和离线队列
- [x] 4.8 添加请求超时配置（普通/上传/流式）

## 5. 前端性能优化

- [ ] 5.1 重构 VirtualChatMessageList - 使用 @tanstack/react-virtual
- [ ] 5.2 实现动态高度测量和缓存
- [ ] 5.3 添加 "跳转到最新" 功能
- [x] 5.4 创建 LazyComponent 高阶组件 - 组件懒加载
- [x] 5.5 对知识库面板实施懒加载
- [ ] 5.6 优化 Markdown 渲染 - 增量渲染 + 异步代码高亮
- [x] 5.7 实现长消息截断和展开
- [x] 5.8 实现图片懒加载 (IntersectionObserver)
- [x] 5.9 创建 RequestCache.ts - 请求去重和缓存
- [ ] 5.10 添加依赖 @tanstack/react-virtual

## 6. 状态一致性

- [x] 6.1 配置 Zustand persist middleware - IndexedDB 存储 (createIDBStorage)
- [x] 6.2 添加依赖 idb-keyval (使用原生 IndexedDB 实现，无需额外依赖)
- [x] 6.3 实现状态持久化 - 会话列表、当前会话、知识库选择
- [x] 6.4 实现消息持久化限制（每会话最多 100 条）
- [x] 6.5 创建 useOptimisticUpdate hook - 乐观更新
- [x] 6.6 实现消息发送乐观更新和回滚 (已集成到 chatStore 离线队列)
- [x] 6.7 创建 useCrossTabSync hook - 跨标签页同步 (BroadcastChannel)
- [x] 6.8 实现状态版本控制和迁移 (stateVersioning.ts)
- [x] 6.9 实现定期状态一致性校验 (useStateConsistency.ts)

## 7. 前端监控可观测性

- [x] 7.1 创建 ErrorBoundary 组件 - React 错误边界
- [x] 7.2 创建 errorReporter.ts - 全局错误捕获
- [x] 7.3 创建 metricsCollector.ts - 性能指标采集
- [x] 7.4 添加依赖 web-vitals (使用 PerformanceObserver 原生实现)
- [x] 7.5 采集 Core Web Vitals (LCP, FID, CLS, TTFB)
- [x] 7.6 采集自定义业务指标（消息发送耗时、API 错误率）
- [x] 7.7 实现批量上报机制（缓冲区 + 定时刷新 + sendBeacon）
- [x] 7.8 创建后端指标接收端点 (/api/v1/metrics/*)
- [ ] 7.9 可选 Sentry 集成配置

## 8. 测试

- [ ] 8.1 后端 RAGFlow API 代理单元测试
- [ ] 8.2 后端 RAGFlow 服务集成测试（mock RAGFlow）
- [ ] 8.3 前端知识库组件单元测试
- [ ] 8.4 前端网络弹性层单元测试
- [ ] 8.5 前端状态持久化测试
- [ ] 8.6 E2E 测试 - 知识库创建和检索流程

## 9. 文档与清理

- [x] 9.1 更新 CLAUDE.md - 添加 RAGFlow 集成说明
- [x] 9.2 更新 API 文档 - RAGFlow 代理 API (docs/api/ragflow-proxy-api.md)
- [x] 9.3 编写知识库使用指南 (docs/guides/knowledge-base-guide.md)
- [x] 9.4 更新 TODO.md - 标记完成状态
