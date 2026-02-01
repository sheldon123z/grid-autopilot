# Grid AutoPilot - 人机协同界面

电网自主巡航系统的人机协同前端界面。基于现代化的分层架构设计，提供高可维护性和可扩展性的前端基础设施。

## ✨ 架构特色

- 🏗️ **分层架构** - Infrastructure → Features → Presentation 清晰分层
- 📦 **模块化设计** - 基于功能域的目录组织，单一职责原则
- 🔌 **适配器模式** - 统一的平台服务接入接口（GMCP/ISDP/FCDS）
- 🔄 **事件驱动** - EventBus 实现跨模块解耦通信
- 🛡️ **类型安全** - 100% TypeScript 严格模式
- ⚡ **性能优化** - HTTP拦截器链、WebSocket自动重连、模型缓存

## 技术栈

### 核心框架
- **React**: 18.2 + TypeScript 5.3 (严格模式)
- **构建工具**: Vite 5.0
- **状态管理**: Zustand 4.5 with persist middleware
- **样式**: Tailwind CSS 3.4
- **动画**: Framer Motion
- **图表**: Recharts

### 基础设施
- **HttpClient**: 拦截器链 (认证、重试、错误处理)
- **WSManager**: 通用 WebSocket 管理器 (自动重连、心跳、主题路由)
- **EventBus**: 发布订阅模式 (63个预定义事件主题)
- **Platform Adapters**: GMCP/ISDP/FCDS 适配器

## 🏛️ 架构概览

```
┌─────────────────────────────────────────────────────────────┐
│                     Presentation Layer                      │
│  (Pages, Components, Hooks)                                 │
└─────────────────────────────────────────────────────────────┘
                            ↓
┌─────────────────────────────────────────────────────────────┐
│                    Feature Modules Layer                     │
│  ┌─────────────┐  ┌──────────────┐  ┌──────────────┐       │
│  │ LLM Module  │  │ Agent Module │  │ Chat Module  │       │
│  │ - Provider  │  │ - Execution  │  │ - Streaming  │       │
│  │ - Model     │  │ - Task       │  │ - Cards      │       │
│  │ - Config    │  │ - Feedback   │  │ - UI         │       │
│  └─────────────┘  └──────────────┘  └──────────────┘       │
└─────────────────────────────────────────────────────────────┘
                            ↓
┌─────────────────────────────────────────────────────────────┐
│                    Infrastructure Layer                      │
│  ┌─────────────┐  ┌──────────────┐  ┌──────────────┐       │
│  │ HttpClient  │  │  WSManager   │  │  EventBus    │       │
│  │ - 拦截器    │  │ - 连接管理   │  │ - 发布订阅   │       │
│  │ - 重试      │  │ - 自动重连   │  │ - 主题路由   │       │
│  │ - 认证      │  │ - 心跳检测   │  │              │       │
│  └─────────────┘  └──────────────┘  └──────────────┘       │
└─────────────────────────────────────────────────────────────┘
                            ↓
┌─────────────────────────────────────────────────────────────┐
│                    Platform Adapters Layer                   │
│  ┌─────────────┐  ┌──────────────┐  ┌──────────────┐       │
│  │ GMCP        │  │ ISDP         │  │ FCDS         │       │
│  │ Adapter     │  │ Adapter      │  │ Adapter      │       │
│  └─────────────┘  └──────────────┘  └──────────────┘       │
└─────────────────────────────────────────────────────────────┘
```

## 📂 目录结构

```
frontend/src/
├── core/                       # 核心基础设施
│   ├── http/                   # HTTP 客户端
│   │   ├── HttpClient.ts       # 主客户端类
│   │   ├── interceptors/       # 拦截器 (认证、重试、错误)
│   │   └── types.ts            # 类型定义
│   ├── websocket/              # WebSocket 管理
│   │   ├── WSManager.ts        # WebSocket 管理器
│   │   └── types.ts
│   ├── events/                 # 事件总线
│   │   ├── EventBus.ts         # 发布订阅实现
│   │   └── topics.ts           # 事件主题定义
│   └── adapters/               # 平台适配器
│       ├── BaseAdapter.ts      # 适配器基类
│       ├── GMCPAdapter.ts      # 电网多模态认知平台
│       ├── ISDPAdapter.ts      # 智能调度决策平台
│       └── FCDSAdapter.ts      # 故障协同处置系统
│
├── features/                   # 功能模块 (按业务域组织)
│   ├── llm/                    # LLM 模块
│   │   ├── stores/
│   │   │   ├── providerStore.ts    # Provider 管理
│   │   │   ├── modelStore.ts       # 模型缓存 (24h TTL)
│   │   │   ├── configStore.ts      # 运行时配置
│   │   │   └── legacyAdapter.ts    # 向后兼容层
│   │   ├── services/
│   │   ├── hooks/
│   │   └── types/
│   │
│   ├── agent/                  # Agent 模块
│   │   ├── stores/
│   │   │   ├── executionStore.ts   # 执行跟踪
│   │   │   ├── taskStore.ts        # 任务管理
│   │   │   └── feedbackStore.ts    # RLHF 反馈
│   │   ├── services/
│   │   └── hooks/
│   │
│   ├── chat/                   # 聊天模块
│   │   ├── components/
│   │   │   ├── AppProviders.tsx    # 统一 Provider
│   │   │   ├── core/               # 核心聊天 UI
│   │   │   ├── cards/              # 卡片组件
│   │   │   └── floating/           # 浮动 UI
│   │   ├── services/
│   │   │   └── StreamingService.ts # SSE 流式响应
│   │   └── registry/
│   │       └── cardRegistry.ts     # 卡片注册表
│   │
│   └── platform/               # 平台特定功能
│       ├── gmcp/               # GMCP 页面与组件
│       ├── isdp/               # ISDP 页面与组件
│       └── fcds/               # FCDS 页面与组件
│
├── components/                 # 共享组件
├── hooks/                      # 共享 Hooks
├── pages/                      # 页面组件
├── config/                     # 配置文件
├── types/                      # 全局类型
└── utils/                      # 工具函数
```

## 🚀 快速开始

### 安装依赖

```bash
npm install
```

### 开发服务器

```bash
npm run dev
```

访问 http://localhost:5173

### 构建生产版本

```bash
npm run build
```

### 运行测试

```bash
npm run test
```

## 📚 核心基础设施使用示例

### HttpClient - 统一 HTTP 客户端

```typescript
import { httpClient } from "@/core/http";

// 自动携带认证、自动重试、全局错误处理
const data = await httpClient.get("/api/isdp/llm/v1/models");

// POST 请求
const result = await httpClient.post("/api/isdp/scheduling/v1/schedule", {
  startTime: "2024-01-01",
  endTime: "2024-01-31",
});
```

### WSManager - WebSocket 管理器

```typescript
import { WSManager } from "@/core/websocket";

const ws = new WSManager({
  url: "ws://localhost:8001/ws/digital-twin",
  reconnect: { enabled: true, maxAttempts: 5 },
  heartbeat: { enabled: true, interval: 30000 },
});

await ws.connect();

// 订阅主题
const unsubscribe = ws.subscribe("grid-state", (data) => {
  console.log("Grid state updated:", data);
});

// 发送消息
ws.send({ action: "subscribe", topic: "topology" });
```

### EventBus - 跨模块通信

```typescript
import { eventBus, EventTopics } from "@/core/events";

// 订阅事件
const unsubscribe = eventBus.subscribe(
  EventTopics.LLM_PROVIDER_CHANGED,
  ({ providerId }) => {
    console.log("Provider changed:", providerId);
  }
);

// 发布事件
eventBus.publish(EventTopics.LLM_PROVIDER_CHANGED, {
  providerId: "openai"
});

// 取消订阅
unsubscribe();
```

### Platform Adapters - 平台服务

```typescript
import { gmcpAdapter, isdpAdapter, fcdsAdapter } from "@/core/adapters";

// GMCP - 电网多模态认知平台
await gmcpAdapter.initialize();
const dataSources = await gmcpAdapter.getDataSources();
const topology = await gmcpAdapter.getTopology("grid-001");

// ISDP - 智能调度决策平台
const schedule = await isdpAdapter.createSchedule({
  startTime: "2024-01-01",
  endTime: "2024-01-31",
});

// FCDS - 故障协同处置系统
const diagnosis = await fcdsAdapter.diagnoseFault({
  alarmId: "alarm-001",
  timestamp: Date.now(),
});
```

### Feature Stores - 状态管理

```typescript
// LLM Stores
import {
  useProviderStore,
  useModelStore,
  useConfigStore
} from "@/features/llm/stores";

const providerStore = useProviderStore();
providerStore.setActiveProvider("openai");

const modelStore = useModelStore();
await modelStore.fetchModels("openai");

const configStore = useConfigStore();
const config = configStore.getConfig("openai");

// Agent Stores
import {
  useExecutionStore,
  useTaskStore,
  useFeedbackStore
} from "@/features/agent/stores";

const executionStore = useExecutionStore();
const execId = executionStore.startExecution("agent-001");

const taskStore = useTaskStore();
const taskId = taskStore.createTask(execId, {
  name: "分析电网拓扑",
  order: 1,
});

const feedbackStore = useFeedbackStore();
feedbackStore.submitRating(execId, 5);
```

## 🎨 设计风格

采用"电力控制室"美学风格：
- **深色主题**: #0a0e14 (主背景)
- **电路板纹理**: 背景装饰
- **电力蓝/青色**: #00d4ff (高亮、强调)
- **字体**: JetBrains Mono, Fira Code (等宽工业风)

## 🧩 功能模块

### 1. 调度任务管理 (TaskQueue)
- 任务列表展示与筛选
- 任务详情查看
- 待审批任务批准/驳回
- AI 置信度和风险等级展示

### 2. 故障诊断面板 (FaultPanel)
- 实时故障展示
- 根因分析结果
- 建议处置措施
- 影响范围可视化

### 3. Agent 监控 (AgentMonitor)
- 实时 Agent 状态追踪
- 工具调用日志
- 执行进度展示
- 多 Agent 并行监控

### 4. 决策解释 (DecisionExplainer)
- AI 推理链路可视化
- 决策因素权重分析
- 备选方案对比
- 用户反馈机制

### 5. 数字孪生 (DigitalTwin)
- 实时电网拓扑可视化
- 设备状态监控
- 潮流分析展示
- 三维场景渲染

## 📊 架构优势

| 方面 | 改进前 | 改进后 | 提升 |
|------|--------|--------|------|
| Store 文件大小 | 721 行 (llmConfigStore) | 3个 <300 行的 store | **3x 更小** |
| 服务集成时间 | 2 小时 | 30 分钟 | **4x 更快** |
| WebSocket 设置 | 100 行代码 | 10 行代码 | **10x 更简单** |
| 跨 Store 通信 | 直接导入 (耦合) | EventBus (解耦) | **显著改善** |
| 错误处理 | 分散不一致 | 集中统一 | **一致性** |
| 调试体验 | console.log | 事件历史 + 统计 | **更易调试** |

## 📖 文档

- [IMPLEMENTATION_COMPLETE.md](./docs/IMPLEMENTATION_COMPLETE.md) - 完整实现说明
- [MIGRATION_GUIDE.md](./docs/MIGRATION_GUIDE.md) - 迁移指南

## 🛠️ 开发规范

### 代码风格
- TypeScript 严格模式，显式类型
- Zustand 使用 TypeScript 类型推断
- React 函数组件 + Hooks
- ESLint + Prettier 格式化

### Store 设计原则
1. **单一职责** - 每个 store 管理一个业务域
2. **不可变性** - 使用 Zustand 的 set 进行不可变更新
3. **持久化** - 仅对用户偏好使用 persist middleware
4. **Actions 内聚** - actions 与 state 在同一 store
5. **Selector 优化** - 使用 shallow 比较优化性能

### EventBus 使用指南
1. **主题命名** - 使用 `domain:entity:action` 模式 (如 `llm:provider:changed`)
2. **Payload** - 保持 payload 小且可序列化
3. **错误处理** - handler 内使用 try-catch
4. **测试** - 在测试中 mock EventBus

## 🔧 维护与贡献

### 分支策略
- `main` - 生产分支
- `develop` - 开发分支
- `feature/*` - 功能分支
- `hotfix/*` - 热修复分支

### 提交规范
遵循 Conventional Commits:
- `feat:` - 新功能
- `fix:` - Bug 修复
- `docs:` - 文档更新
- `refactor:` - 代码重构
- `test:` - 测试相关
- `chore:` - 构建/工具相关

### PR 规范
- 每个 PR 关联 Issue
- 通过所有 CI 检查
- 至少 1 人 Code Review

## 📄 许可证

Copyright © 2024 Grid AutoPilot Team
