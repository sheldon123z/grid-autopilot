# Grid AutoPilot Frontend - 组件说明文档

> **版本**: v1.0.0
> **更新日期**: 2026-01-16
> **技术栈**: React 18 + TypeScript + Vite + Zustand

---

## 📁 完整文件树

```
frontend/src/
├── 📄 App.tsx                                    # 应用根组件，定义路由和全局布局
├── 📄 main.tsx                                   # 应用入口文件，挂载 React 到 DOM
├── 📄 vite-env.d.ts                             # Vite 环境变量类型声明
│
├── 📂 __tests__/                                # 测试配置与用例
│   ├── 📄 setup.ts                              # Vitest 全局测试配置
│   ├── services/
│   │   └── 📄 chatApi.test.ts                   # Chat API 单元测试
│   └── stores/
│       └── 📄 chatStore.test.ts                 # Chat Store 单元测试
│
├── 📂 api/                                      # 底层网络请求封装
│   ├── 📄 client.ts                             # Axios HTTP 客户端实例与拦截器配置
│   └── 📄 websocket.ts                          # WebSocket 连接管理与重连逻辑
│
├── 📂 components/                               # 可复用组件库
│   │
│   ├── 📂 3d/                                   # 3D 数字孪生可视化组件
│   │   ├── 📄 EquipmentDetailModal.tsx          # 设备详情弹窗，显示设备参数与状态
│   │   ├── 📄 EquipmentModel.tsx                # 3D 设备模型渲染器（变压器/断路器等）
│   │   ├── 📄 ModelRegistry.ts                  # 3D 模型注册表，管理 GLB/GLTF 模型资源
│   │   ├── 📄 ScaleRuler.tsx                    # 3D 场景比例尺组件
│   │   ├── 📄 index.ts                          # 3D 组件统一导出
│   │   │
│   │   ├── 📂 cards/                            # 3D 场景悬浮卡片
│   │   │   ├── 📄 AlarmCard.tsx                 # 告警信息卡片（悬浮显示）
│   │   │   ├── 📄 Model3DPreviewCard.tsx        # 3D 模型预览卡片
│   │   │   ├── 📄 ParameterCard.tsx             # 设备参数实时显示卡片
│   │   │   ├── 📄 TopologyCard.tsx              # 拓扑关系导航卡片
│   │   │   └── 📄 index.ts                      # 卡片组件统一导出
│   │   │
│   │   └── 📂 environment/                      # 3D 场景环境元素
│   │       ├── 📄 ControlBuilding.tsx           # 控制中心建筑模型
│   │       ├── 📄 Fence.tsx                     # 围栏/围墙模型
│   │       ├── 📄 GroundPlane.tsx               # 地面网格平面
│   │       ├── 📄 PowerLines.tsx                # 电力线路渲染（悬链线）
│   │       ├── 📄 SkyDome.tsx                   # 天空盒/环境光照
│   │       └── 📄 index.ts                      # 环境组件统一导出
│   │
│   ├── 📂 Chat/                                 # Chat-Driven Agent 聊天系统
│   │   ├── 📄 ChatHeader.tsx                    # 聊天窗口顶部栏（标题/关闭按钮）
│   │   ├── 📄 ChatInput.tsx                     # 聊天输入框，支持多模态输入（文本/文件/图片）
│   │   ├── 📄 ChatMessageList.tsx               # 聊天消息列表，支持流式渲染
│   │   ├── 📄 ChatProvider.tsx                  # Chat 上下文提供者，管理会话状态
│   │   ├── 📄 ChatSessionList.tsx               # 聊天会话列表，支持多会话切换
│   │   ├── 📄 ChatToggleButton.tsx              # 全局聊天悬浮按钮（右下角）
│   │   ├── 📄 CursorAssistant.tsx               # 光标跟随助手提示气泡
│   │   ├── 📄 FeedbackWidget.tsx                # 反馈组件，收集用户对 Agent 响应的评价
│   │   ├── 📄 FloatingChatCard.tsx              # 浮动聊天窗口容器（可拖拽/最小化）
│   │   ├── 📄 GlobalChatSidebar.tsx             # 全局聊天侧边栏（适用于桌面端）
│   │   ├── 📄 PlatformChatProvider.tsx          # 平台级 Chat 提供者（跨页面聊天）
│   │   ├── 📄 QuickChatDialog.tsx               # 快捷聊天对话框（Ctrl+K 唤起）
│   │   ├── 📄 TextSelectionPopover.tsx          # 文本选择弹出菜单（Ask/Explain/Summarize）
│   │   ├── 📄 index.ts                          # Chat 组件统一导出
│   │   │
│   │   └── 📂 cards/                            # 聊天卡片组件（结构化响应）
│   │       ├── 📄 AlarmClusterCard.tsx          # 告警聚类卡片
│   │       ├── 📄 CardActionHandler.ts          # 卡片操作处理器（确认/拒绝/修改）
│   │       ├── 📄 CardBase.tsx                  # 卡片基础组件（提供统一样式和布局）
│   │       ├── 📄 CardRegistry.tsx              # 卡片注册表，根据类型渲染对应卡片
│   │       ├── 📄 CruiseReportCard.tsx          # 自主巡航报告卡片
│   │       ├── 📄 ExecutionLogCard.tsx          # 执行日志卡片，展示工具调用链
│   │       ├── 📄 PlanCard.tsx                  # 计划卡片（检修/巡视计划）
│   │       ├── 📄 RiskAssessmentCard.tsx        # 风险评估卡片（N-1 校核结果）
│   │       ├── 📄 TaskCard.tsx                  # 任务卡片（任务分解与依赖）
│   │       ├── 📄 TicketDraftCard.tsx           # 票据草稿卡片（操作票/工作票）
│   │       ├── 📄 TopologyLocateCard.tsx        # 拓扑定位卡片（设备在拓扑图中的位置）
│   │       ├── 📄 index.ts                      # 卡片组件统一导出
│   │       └── __tests__/
│   │           └── 📄 CardActionHandler.test.ts # 卡片操作处理器单元测试
│   │
│   ├── 📄 AgentMonitor.tsx                      # Agent 执行监控面板（状态/工具调用/日志）
│   ├── 📄 Dashboard.tsx                         # 仪表盘首页，展示关键指标与快捷入口
│   ├── 📄 DecisionExplainer.tsx                 # 决策解释组件，可视化推理链
│   ├── 📄 FaultPanel.tsx                        # 故障面板，展示当前故障与诊断进度
│   ├── 📄 TaskQueue.tsx                         # 任务队列组件，管理调度任务
│   ├── 📄 index.ts                              # 组件统一导出
│   │
│   ├── 📂 layout/                               # 布局组件
│   │   ├── 📄 CommandPalette.tsx                # 命令面板（Ctrl+K 快捷操作）
│   │   ├── 📄 Header.tsx                        # 页面顶部导航栏
│   │   ├── 📄 Layout.tsx                        # 主布局容器（Header + Sidebar + Content）
│   │   ├── 📄 SettingsModal.tsx                 # 系统设置弹窗
│   │   ├── 📄 Sidebar.tsx                       # 侧边栏导航菜单
│   │   └── 📄 index.ts                          # 布局组件统一导出
│   │
│   ├── 📂 metrics/                              # 指标展示组件
│   │   ├── 📄 CruiseSummaryCard.tsx             # 自主巡航摘要卡片
│   │   ├── 📄 ImprovementCard.tsx               # 改进建议卡片
│   │   └── 📄 index.ts                          # 指标组件统一导出
│   │
│   ├── 📂 security/                             # 安全审计组件
│   │   ├── 📄 AuditLogViewer.tsx                # 审计日志查看器
│   │   ├── 📄 ConfirmationDialog.tsx            # 操作确认对话框（用于关键操作）
│   │   └── 📄 index.ts                          # 安全组件统一导出
│   │
│   ├── 📂 settings/                             # 设置组件
│   │   ├── 📄 LLMProviderSettings.tsx           # LLM 提供商配置（OpenAI/Qwen/本地模型）
│   │   └── 📄 index.ts                          # 设置组件统一导出
│   │
│   └── 📂 ui/                                   # 基础 UI 组件
│       ├── 📄 EmptyState.tsx                    # 空状态占位组件
│       ├── 📄 FilterBar.tsx                     # 筛选条件栏
│       ├── 📄 LoadingState.tsx                  # 加载状态占位组件
│       ├── 📄 PageHeader.tsx                    # 页面头部组件（标题/操作按钮）
│       ├── 📄 StatCard.tsx                      # 统计卡片组件（数值+图标+趋势）
│       └── 📄 index.ts                          # UI 组件统一导出
│
├── 📂 config/                                   # 配置文件
│   ├── 📄 api.ts                                # API 端点配置（服务地址/超时时间）
│   ├── 📄 index.ts                              # 配置统一导出
│   └── 📄 quickActions.ts                       # 快捷操作配置（70+ 预定义操作）
│
├── 📂 hooks/                                    # 自定义 React Hooks
│   ├── 📄 useAgentExecution.ts                  # Agent 执行 Hook（SSE 流式订阅）
│   ├── 📄 useLocale.ts                          # 国际化 Hook
│   ├── 📄 usePlatformChat.ts                    # 平台级聊天 Hook（跨页面状态）
│   ├── 📄 useQuickActions.ts                    # 快捷操作 Hook
│   ├── 📄 useTranslation.ts                     # 翻译 Hook
│   ├── 📄 index.ts                              # Hooks 统一导出
│   ├── chat/
│   │   └── 📄 useTextSelection.ts               # 文本选择 Hook（监听用户选中文本）
│   └── __tests__/
│       └── 📄 useAgentExecution.test.ts         # Agent 执行 Hook 单元测试
│
├── 📂 locales/                                  # 国际化资源
│   ├── 📄 en-US.ts                              # 英文翻译
│   ├── 📄 zh-CN.ts                              # 中文翻译
│   └── 📄 index.ts                              # 国际化统一导出
│
├── 📂 pages/                                    # 页面组件（对应路由）
│   ├── 📄 Dashboard.tsx                         # 首页仪表盘
│   ├── 📄 HelpPage.tsx                          # 帮助文档页面
│   ├── 📄 index.ts                              # 页面统一导出
│   │
│   ├── 📂 fcds/                                 # FCDS 故障协同处置系统页面
│   │   ├── 📄 AIAssistant.tsx                   # AI 故障诊断助手页面
│   │   ├── 📄 AlarmCenter.tsx                   # 告警中心页面（实时告警列表）
│   │   ├── 📄 DecisionCenter.tsx                # 处置决策中心页面
│   │   ├── 📄 DiagnosisPanel.tsx                # 故障诊断面板页面
│   │   ├── 📄 SituationAwareness.tsx            # 态势感知页面（电网态势可视化）
│   │   └── __tests__/
│   │       ├── 📄 DecisionCenter.test.tsx       # 决策中心单元测试
│   │       ├── 📄 DiagnosisPanel.test.tsx       # 诊断面板单元测试
│   │       └── 📄 SituationAwareness.test.tsx   # 态势感知单元测试
│   │
│   ├── 📂 gmcp/                                 # GMCP 电网多模态认知平台页面
│   │   ├── 📄 AIAssistant.tsx                   # AI 认知助手页面
│   │   ├── 📄 ConsistencyChecker.tsx            # 图实校验页面（拓扑/量测/台账一致性）
│   │   ├── 📄 DataSourceManager.tsx             # 数据源管理页面（IEC104/61850/MQTT）
│   │   ├── 📄 DigitalTwin.tsx                   # 数字孪生3D可视化页面
│   │   ├── 📄 KnowledgeGraphExplorer.tsx        # 知识图谱浏览页面（CIM本体+Neo4j）
│   │   ├── 📄 TimeSeriesAnalyzer.tsx            # 时序分析页面（趋势/异常检测/预测）
│   │   ├── 📄 TopologyViewer.tsx                # 拓扑图浏览页面（电网拓扑可视化）
│   │   └── __tests__/
│   │       ├── 📄 ConsistencyChecker.test.tsx   # 图实校验单元测试
│   │       ├── 📄 KnowledgeGraphExplorer.test.tsx # 知识图谱单元测试
│   │       ├── 📄 TimeSeriesAnalyzer.test.tsx   # 时序分析单元测试
│   │       └── 📄 TopologyViewer.test.tsx       # 拓扑图单元测试
│   │
│   └── 📂 isdp/                                 # ISDP 智能调度决策平台页面
│       ├── 📄 ComplianceDashboard.tsx           # 合规性仪表盘（规程验证/票据审核）
│       ├── 📄 ExecutionCenter.tsx               # 执行中心页面（Agent 执行监控）
│       ├── 📄 LLMAssistant.tsx                  # LLM 调度助手页面
│       ├── 📄 RetrievalSearch.tsx               # 知识检索页面（RAG 相似案例搜索）
│       ├── 📄 RiskAssessment.tsx                # 风险评估页面（N-1校核/潮流计算）
│       ├── 📄 SchedulingPanel.tsx               # 调度计划面板页面（检修/巡视计划）
│       ├── 📄 TaskGraph.tsx                     # 任务图谱页面（DAG 可视化）
│       ├── 📄 TicketManager.tsx                 # 票据管理页面（操作票/工作票）
│       └── __tests__/
│           ├── 📄 RetrievalSearch.test.tsx      # 知识检索单元测试
│           ├── 📄 RiskAssessment.test.tsx       # 风险评估单元测试
│           ├── 📄 SchedulingPanel.test.tsx      # 调度计划单元测试
│           └── 📄 TicketManager.test.tsx        # 票据管理单元测试
│
├── 📂 services/                                 # API 服务层（封装后端接口）
│   ├── 📄 agentApi.ts                           # Agent 执行 API（启动/暂停/取消）
│   ├── 📄 alarmApi.ts                           # 告警 API（查询/聚类/确认）
│   ├── 📄 chatApi.ts                            # Chat API（发送消息/SSE 流式接收）
│   ├── 📄 diagnosisApi.ts                       # 故障诊断 API（诊断/根因追踪）
│   ├── 📄 digitalTwinApi.ts                     # 数字孪生 API（状态查询/仿真）
│   ├── 📄 digitalTwinWebSocket.ts               # 数字孪生 WebSocket 连接管理
│   ├── 📄 executionAdapters.ts                  # 执行事件适配器（SSE → Store）
│   ├── 📄 executionApi.ts                       # 执行 API（执行/暂停/恢复/取消）
│   ├── 📄 feedbackApi.ts                        # 反馈 API（提交用户反馈）
│   ├── 📄 modelForgeApi.ts                      # 3D 模型生成 API（文本生成3D模型）
│   ├── 📄 schedulingApi.ts                      # 调度 API（计划CRUD/冲突检测）
│   └── 📄 situationApi.ts                       # 态势感知 API（态势查询/风险预测）
│
├── 📂 stores/                                   # Zustand 状态管理
│   ├── 📄 agentStore.ts                         # Agent 状态（执行中的 Agent 列表）
│   ├── 📄 alarmStore.ts                         # 告警状态（实时告警数据）
│   ├── 📄 appStore.ts                           # 应用全局状态（主题/语言/侧边栏）
│   ├── 📄 chatStore.ts                          # 聊天状态（会话列表/消息历史）
│   ├── 📄 decisionStore.ts                      # 决策状态（处置方案/评分）
│   ├── 📄 digitalTwinStore.ts                   # 数字孪生状态（设备状态/仿真参数）
│   ├── 📄 executionStore.ts                     # 执行状态（Agent 执行进度/日志）
│   ├── 📄 faultStore.ts                         # 故障状态（当前故障/诊断结果）
│   ├── 📄 llmConfigStore.ts                     # LLM 配置状态（模型选择/提供商配置）
│   ├── 📄 scenarioStore.ts                      # 场景状态（仿真场景/事件注入）
│   ├── 📄 schedulingStore.ts                    # 调度状态（计划列表/审批状态）
│   ├── 📄 serviceStore.ts                       # 服务状态（后端服务健康状态）
│   ├── 📄 index.ts                              # Store 统一导出
│   └── __tests__/
│       └── 📄 executionStore.test.ts            # 执行 Store 单元测试
│
├── 📂 types/                                    # TypeScript 类型定义
│   ├── 📄 agent.ts                              # Agent 相关类型
│   ├── 📄 chat.ts                               # Chat 相关类型（消息/会话/卡片）
│   ├── 📄 decision.ts                           # 决策相关类型
│   ├── 📄 digitalTwin.ts                        # 数字孪生相关类型
│   ├── 📄 execution.ts                          # 执行相关类型（SSE 事件/执行状态）
│   ├── 📄 fault.ts                              # 故障相关类型
│   ├── 📄 index.ts                              # 类型统一导出
│   ├── 📄 llm.ts                                # LLM 相关类型（模型/提供商/配置）
│   ├── 📄 modelForge.ts                         # 模型生成相关类型
│   ├── 📄 scheduling.ts                         # 调度相关类型
│   └── 📄 three-fiber.d.ts                      # Three.js React Fiber 类型扩展
│
└── 📂 utils/                                    # 工具函数
    └── 📄 layoutCollision.ts                    # 布局碰撞检测算法（3D 标签防重叠）
```

---

## 📊 统计信息

| 类别 | 数量 |
|------|------|
| **总文件数** | 150+ |
| **页面组件** | 20 |
| **可复用组件** | 45+ |
| **Hooks** | 6 |
| **Store** | 11 |
| **API 服务** | 11 |
| **测试文件** | 15 |
| **类型定义** | 10 |

---

## 🏗️ 架构设计原则

### 1. **组件化设计**
- 每个组件职责单一，高度可复用
- Chat 卡片采用注册表模式，支持动态扩展

### 2. **状态管理分离**
- Zustand 按业务领域划分 Store（agent/chat/fault/execution）
- 避免单一臃肿的全局 Store

### 3. **服务层封装**
- API 服务层统一封装后端接口
- 支持 HTTP/WebSocket/SSE 多种通信方式

### 4. **类型安全**
- 全面使用 TypeScript 类型定义
- 确保前后端数据结构一致性

### 5. **3D 可视化**
- 基于 Three.js + React Three Fiber
- 模块化场景元素（设备/环境/卡片）

### 6. **测试覆盖**
- Vitest + React Testing Library
- 关键组件与 Hooks 均有单元测试

---

## 🔄 数据流向

```
用户交互 → Components → Hooks → API Services → Backend
                ↓
              Stores (Zustand)
                ↓
           Components 更新
```

---

## 📦 关键依赖

| 依赖 | 版本 | 用途 |
|------|------|------|
| React | 18.2.0 | UI 框架 |
| TypeScript | 5.3.3 | 类型系统 |
| Vite | 5.0.12 | 构建工具 |
| Zustand | 4.5.0 | 状态管理 |
| React Router DOM | 6.21.3 | 路由管理 |
| Three.js | 0.160.0 | 3D 渲染 |
| ECharts | 6.0.0 | 图表可视化 |
| Tailwind CSS | 3.4.1 | CSS 框架 |
| Radix UI | - | 无样式组件库 |
| Vitest | 1.2.0 | 测试框架 |

---

## 📝 命名规范

### 组件命名
- **页面组件**: 使用 PascalCase（如 `DigitalTwin.tsx`）
- **功能组件**: 使用 PascalCase（如 `ChatInput.tsx`）
- **工具函数**: 使用 camelCase（如 `layoutCollision.ts`）

### 目录结构
- **pages/**: 按业务模块分组（gmcp/isdp/fcds）
- **components/**: 按功能分组（Chat/3d/layout/ui）
- **stores/**: 按领域分组（chatStore/faultStore）

---

## 🚀 快速导航

### 核心页面
- 📊 **首页**: `pages/Dashboard.tsx`
- 🤖 **Chat助手**: `pages/isdp/LLMAssistant.tsx`
- 🌐 **数字孪生**: `pages/gmcp/DigitalTwin.tsx`
- 🚨 **告警中心**: `pages/fcds/AlarmCenter.tsx`
- 📅 **调度计划**: `pages/isdp/SchedulingPanel.tsx`

### 核心组件
- 💬 **聊天系统**: `components/Chat/`
- 🎨 **3D可视化**: `components/3d/`
- 🎴 **卡片系统**: `components/Chat/cards/`
- 🛠️ **布局组件**: `components/layout/`

### 状态管理
- 💬 **聊天状态**: `stores/chatStore.ts`
- 🤖 **Agent状态**: `stores/agentStore.ts`
- ⚡ **执行状态**: `stores/executionStore.ts`
- 🔧 **数字孪生**: `stores/digitalTwinStore.ts`

---

**文档维护**: 随代码更新同步维护，确保描述准确性
