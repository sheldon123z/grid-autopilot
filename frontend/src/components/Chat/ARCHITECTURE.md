# Chat System Architecture

Grid AutoPilot 前端聊天系统架构设计文档

**Version:** 2.0
**Last Updated:** 2026-01-17
**Author:** Grid AutoPilot Team

---

## 📑 目录

- [1. 系统概述](#1-系统概述)
- [2. 架构设计](#2-架构设计)
- [3. 状态管理](#3-状态管理)
- [4. 数据流](#4-数据流)
- [5. 组件层次](#5-组件层次)
- [6. 卡片系统架构](#6-卡片系统架构)
- [7. 性能优化策略](#7-性能优化策略)
- [8. 错误处理](#8-错误处理)
- [9. 扩展性设计](#9-扩展性设计)

---

## 1. 系统概述

### 1.1 设计目标

Grid AutoPilot 聊天系统旨在提供企业级 AI 对话能力，支持：

- **多模态交互** - 文本、卡片、文件、图表等多种交互形式
- **实时流式响应** - 基于 SSE 的流式传输，提供即时反馈
- **会话持久化** - 服务端存储，支持跨设备访问
- **上下文感知** - 基于业务场景的智能上下文管理
- **可扩展性** - 插件化卡片系统，易于添加新业务类型

### 1.2 技术栈

| 技术 | 用途 | 版本 |
|------|------|------|
| React 18 | UI 框架 | ^18.2.0 |
| TypeScript | 类型系统 | ^5.0.0 |
| Zustand | 状态管理 | ^4.4.0 |
| Framer Motion | 动画库 | ^10.0.0 |
| TanStack Query | 数据获取 (计划中) | ^5.0.0 |
| Tailwind CSS | 样式框架 | ^3.3.0 |

### 1.3 核心特性

```
┌─────────────────────────────────────────┐
│           Chat System Core              │
├─────────────────────────────────────────┤
│ ✓ 多会话管理                             │
│ ✓ 流式消息传输 (SSE)                    │
│ ✓ 上下文绑定 (任务/故障/选择)            │
│ ✓ 结构化卡片渲染                         │
│ ✓ RLHF 反馈收集                          │
│ ✓ 多 LLM 提供商支持                      │
│ ✓ 离线状态持久化                         │
└─────────────────────────────────────────┘
```

---

## 2. 架构设计

### 2.1 分层架构

```
┌──────────────────────────────────────────────────────────┐
│                    Presentation Layer                     │
│  (组件层 - 负责 UI 渲染和用户交互)                         │
├──────────────────────────────────────────────────────────┤
│  GlobalChatSidebar  │  FloatingChatCard  │  QuickChat   │
│  ChatProvider       │  FeedbackWidget    │  Assistants  │
└──────────────────────────────────────────────────────────┘
                            │
                            ▼
┌──────────────────────────────────────────────────────────┐
│                     Business Layer                        │
│  (业务逻辑层 - 状态管理和业务规则)                         │
├──────────────────────────────────────────────────────────┤
│  chatStore      │  sessionStore  │  messageStore         │
│  uiStore        │  CardRegistry  │  ActionHandler        │
└──────────────────────────────────────────────────────────┘
                            │
                            ▼
┌──────────────────────────────────────────────────────────┐
│                      Service Layer                        │
│  (服务层 - API 调用和数据转换)                             │
├──────────────────────────────────────────────────────────┤
│  chatApi        │  feedbackApi   │  executionApi         │
│  llmApi         │  cardActionApi │                       │
└──────────────────────────────────────────────────────────┘
                            │
                            ▼
┌──────────────────────────────────────────────────────────┐
│                      Backend APIs                         │
│  (后端服务)                                                │
├──────────────────────────────────────────────────────────┤
│  /api/v1/chat/*             - 会话和消息管理              │
│  /api/v1/feedback/*         - RLHF 反馈收集               │
│  /api/v1/execution/*        - 后台任务执行                │
│  /api/v1/agent/card-actions/* - 卡片动作处理              │
└──────────────────────────────────────────────────────────┘
```

### 2.2 模块职责

#### Presentation Layer (展示层)

**职责**: UI 组件渲染、事件处理、动画效果

**核心组件**:
- `GlobalChatSidebar` - 全局聊天侧边栏容器
- `FloatingChatCard` - 浮动聊天卡片 (支持拖拽、缩放)
- `ChatProvider` - 全局状态提供者和生命周期管理
- `FeedbackWidget` - RLHF 反馈组件
- `CursorAssistant` / `TextSelectionPopover` - 辅助交互

**设计原则**:
- 组件职责单一，每个组件只负责一个功能模块
- 使用 React Hooks 管理组件内部状态
- 通过 props 接收数据，通过回调函数通知父组件
- 避免在组件内部直接调用 API

#### Business Layer (业务层)

**职责**: 状态管理、业务逻辑、数据缓存

**核心 Store**:

```typescript
// 会话管理 Store
sessionStore: {
  sessions: ChatSession[]           // 会话列表
  activeSessionId: string | null    // 当前会话 ID
  createSession()                   // 创建会话
  deleteSession()                   // 删除会话
  setActiveSession()                // 切换会话
}

// 消息管理 Store
messageStore: {
  messages: Record<sessionId, ChatMessage[]>  // 按会话分组的消息
  streamingMessageId: string | null           // 当前流式消息 ID
  sendMessage()                               // 发送消息
  appendToStreamingMessage()                  // 追加流式内容
  finalizeStreamingMessage()                  // 完成流式传输
}

// UI 状态 Store
uiStore: {
  isSidebarOpen: boolean            // 侧边栏开关
  isSessionListOpen: boolean        // 会话列表开关
  selectionContext: SelectionContext // 文本选择上下文
  quickChat: QuickChatState         // 快捷对话状态
}
```

**设计原则**:
- 使用 Zustand 进行状态管理，避免 prop drilling
- Store 按功能模块拆分，避免单一巨型 Store
- 使用 `persist` 中间件实现关键状态持久化
- 异步操作在 Store 中统一处理，组件只负责调用

#### Service Layer (服务层)

**职责**: API 调用、数据转换、错误处理

**核心服务**:
- `chatApi` - 会话和消息 CRUD 操作
- `feedbackApi` - RLHF 反馈提交
- `executionApi` - 后台任务执行
- `llmApi` - 多 LLM 提供商接口

**设计原则**:
- 所有 API 调用集中在 Service 层
- 统一错误处理和重试逻辑
- 数据转换 (snake_case ↔ camelCase) 在服务层完成
- 返回类型化的 TypeScript 对象

---

## 3. 状态管理

### 3.1 状态分割策略

为了避免单一 Store 过于庞大，采用功能模块化分割:

```
┌───────────────────────────────────────────────┐
│              State Management                 │
├───────────────────────────────────────────────┤
│                                               │
│  ┌──────────────┐  ┌──────────────┐          │
│  │ sessionStore │  │ messageStore │          │
│  │              │  │              │          │
│  │ - sessions   │  │ - messages   │          │
│  │ - activeId   │  │ - streaming  │          │
│  └──────────────┘  └──────────────┘          │
│         │                   │                 │
│         └───────┬───────────┘                 │
│                 │                             │
│         ┌───────▼───────┐                     │
│         │   uiStore     │                     │
│         │               │                     │
│         │ - sidebar     │                     │
│         │ - quickChat   │                     │
│         │ - selection   │                     │
│         └───────────────┘                     │
│                                               │
└───────────────────────────────────────────────┘
```

### 3.2 状态持久化

使用 Zustand 的 `persist` 中间件持久化关键状态:

**持久化的状态**:
- `sessionStore.activeSessionId` - 当前活跃会话 ID
- `uiStore.isSidebarOpen` - 侧边栏开关状态
- `FloatingChatCard` 的完整状态 (通过 localStorage)

**不持久化的状态**:
- 消息内容 (从服务端加载)
- 流式传输状态 (临时状态)
- 加载状态 (瞬态)

### 3.3 状态同步

```typescript
// ChatProvider 负责应用启动时的状态同步
export function ChatProvider({ children }) {
  const loadSessions = useChatStore(state => state.loadSessions);
  const activeSessionId = useChatStore(state => state.activeSessionId);
  const loadMessages = useChatStore(state => state.loadMessages);

  // 1. 应用启动时加载会话列表
  useEffect(() => {
    loadSessions().catch(() => undefined);
  }, []);

  // 2. 当前会话变化时，加载对应消息
  useEffect(() => {
    if (activeSessionId && !messages[activeSessionId]) {
      loadMessages(activeSessionId).catch(() => undefined);
    }
  }, [activeSessionId]);

  return <>{children}</>;
}
```

---

## 4. 数据流

### 4.1 消息发送流程

```
┌──────────────┐
│   用户输入    │
│  (ChatInput) │
└──────┬───────┘
       │
       ▼
┌──────────────────────────────┐
│  messageStore.sendMessage()   │
│                              │
│  1. 创建用户消息              │
│  2. 创建空的 AI 消息          │
│  3. 设置 streamingMessageId   │
└──────┬───────────────────────┘
       │
       ▼
┌──────────────────────────────┐
│  chatApi.sendMessage()        │
│                              │
│  POST /sessions/{id}/messages│
│  { content, stream: true }   │
└──────┬───────────────────────┘
       │
       ▼
┌──────────────────────────────┐
│  SSE Stream Processing        │
│                              │
│  for each chunk:             │
│    onChunk(chunk)            │
│    → appendToStreamingMessage│
│                              │
│  on complete:                │
│    onComplete()              │
│    → finalizeStreamingMessage│
└──────────────────────────────┘
```

### 4.2 会话管理流程

```
创建会话:
  User Click → createSession() → POST /sessions → Update sessionStore

删除会话:
  User Click → Confirm → deleteSession() → DELETE /sessions/{id}
            → Update sessionStore → Switch to next session

切换会话:
  User Click → setActiveSession(sessionId) → loadMessages(sessionId)
            → GET /sessions/{id}/messages → Update messageStore
```

### 4.3 卡片动作流程

```
┌──────────────┐
│ 用户点击卡片  │
│  动作按钮     │
└──────┬───────┘
       │
       ▼
┌────────────────────────────┐
│ CardActionHandler          │
│                            │
│ 1. 检查是否高风险动作       │
│ 2. 显示确认对话框 (如需要)  │
│ 3. 调用 API 执行动作        │
└──────┬─────────────────────┘
       │
       ▼
┌────────────────────────────┐
│ POST /card-actions/execute │
│ {                          │
│   card_type,               │
│   action_id,               │
│   card_data                │
│ }                          │
└──────┬─────────────────────┘
       │
       ▼
┌────────────────────────────┐
│ 显示执行结果 Toast          │
│ 更新卡片状态 (如需要)       │
└────────────────────────────┘
```

---

## 5. 组件层次

### 5.1 全局聊天侧边栏组件树

```
<ChatProvider>                          // 全局状态管理
  <GlobalChatSidebar>                   // 侧边栏容器
    <motion.div>                        // 背景遮罩
    <motion.aside>                      // 侧边栏面板
      <ChatHeader />                    // 头部 (新建/历史/关闭)
      <ChatSessionList />               // 会话列表
      <ChatMessageList>                 // 消息列表
        {messages.map(msg => (
          <MessageBubble>               // 单条消息
            {msg.role === 'assistant' && (
              <FeedbackWidget />        // 反馈组件
            )}
            {msg.cards && (
              <CardRegistry>            // 卡片注册器
                <ChatCardRenderer />    // 卡片渲染器
              </CardRegistry>
            )}
          </MessageBubble>
        ))}
      </ChatMessageList>
      <ChatInput />                     // 输入框
    </motion.aside>
  </GlobalChatSidebar>
</ChatProvider>
```

### 5.2 浮动聊天卡片组件树

```
<FloatingChatCard>                      // 浮动卡片容器
  <motion.div drag>                     // 可拖拽容器
    <ChatHeader>                        // 头部
      <DragHandle />                    // 拖拽手柄
      <ControlButtons />                // 控制按钮
    </ChatHeader>

    <ChatSettings>                      // 设置面板
      <ProviderSelector />              // LLM 提供商选择
      <ModelSelector />                 // 模型选择
      <TemperatureSlider />             // 温度调节
      <SystemPromptEditor />            // 系统提示词
    </ChatSettings>

    <ChatBody>                          // 消息区域
      {messages.map(msg => (
        <MessageBubble />               // 消息气泡
      ))}
      {isLoading && <StreamingMessage />}
    </ChatBody>

    <ChatInput>                         // 输入框
      <textarea />
      <SendButton />
    </ChatInput>
  </motion.div>
</FloatingChatCard>
```

### 5.3 组件通信方式

| 通信场景 | 方式 | 示例 |
|---------|------|------|
| 父子组件 | Props | `<ChatInput onSend={handleSend} />` |
| 跨层级组件 | Zustand Store | `useChatStore(state => state.sendMessage)` |
| 兄弟组件 | 通过共享 Store | `sessionStore` / `messageStore` |
| 事件通知 | 回调函数 | `onAction(actionId, payload)` |

---

## 6. 卡片系统架构

### 6.1 卡片注册机制

卡片系统采用注册表模式，支持动态扩展:

```typescript
// 1. 定义卡片类型
type CardType = 'task' | 'plan' | 'execution_log' | ...;

// 2. 注册卡片组件
const defaultRegistry = new Map<CardType, CardComponent>([
  ['task', TaskCard],
  ['plan', PlanCard],
  // ...
]);

// 3. 渲染卡片
const Component = registry.get(cardData.card_type);
return <Component data={cardData} onAction={handleAction} />;
```

### 6.2 卡片动作系统

```
┌─────────────────────────────────────────┐
│         Card Action System              │
├─────────────────────────────────────────┤
│                                         │
│  动作类型:                               │
│  - confirm   → 确认操作                 │
│  - reject    → 拒绝操作                 │
│  - modify    → 修改请求                 │
│  - execute   → 执行操作                 │
│  - navigate  → 页面跳转                 │
│  - copy      → 复制内容                 │
│  - download  → 下载文件                 │
│                                         │
│  高风险动作:                             │
│  - DiagnosisCard.execute_plan           │
│  - TicketDraftCard.submit_ticket        │
│  - ExecutionLogCard.rollback_execution  │
│                                         │
│  → 需要二次确认                         │
│                                         │
└─────────────────────────────────────────┘
```

### 6.3 卡片生命周期

```
1. 创建阶段:
   Backend → CardData (JSON) → Frontend

2. 渲染阶段:
   CardRegistry.get(card_type) → CardComponent
   → <CardBase> with custom content

3. 交互阶段:
   User Click Action Button
   → CardActionHandler.handleAction()
   → API Call → Toast Notification

4. 销毁阶段:
   Session Cleared / Message Deleted
   → Component Unmount
```

---

## 7. 性能优化策略

### 7.1 已实施的优化

| 优化项 | 技术 | 效果 |
|-------|------|------|
| 状态持久化 | Zustand persist | 减少不必要的 API 调用 |
| 组件代码分割 | 拆分子组件 | 提升可维护性和复用性 |
| 动画性能 | Framer Motion | GPU 加速动画 |
| 条件渲染 | React lazy loading | 按需加载组件 |

### 7.2 计划中的优化

```
┌─────────────────────────────────────────┐
│        Performance Roadmap              │
├─────────────────────────────────────────┤
│                                         │
│  P0 - 虚拟滚动:                         │
│    @tanstack/react-virtual              │
│    → 支持千条消息流畅滚动               │
│                                         │
│  P1 - 消息分页:                         │
│    Infinite scroll + lazy load          │
│    → 降低内存占用                       │
│                                         │
│  P2 - 请求缓存:                         │
│    TanStack Query                       │
│    → 减少重复请求                       │
│                                         │
│  P3 - Bundle 优化:                      │
│    Code splitting + Tree shaking        │
│    → 减少首屏加载时间                   │
│                                         │
└─────────────────────────────────────────┘
```

### 7.3 性能监控指标

目标指标 (来自 OpenSpec):

- **首屏加载时间** < 2s
- **消息列表滚动** > 60fps
- **内存占用** 降低 40%
- **API 响应时间** < 500ms

---

## 8. 错误处理

### 8.1 错误分类

```typescript
// 网络错误
class NetworkError extends Error {
  constructor(message: string, public statusCode?: number) {
    super(message);
  }
}

// API 错误
class APIError extends Error {
  constructor(message: string, public errorCode?: string) {
    super(message);
  }
}

// 业务逻辑错误
class BusinessError extends Error {
  constructor(message: string, public context?: Record<string, any>) {
    super(message);
  }
}
```

### 8.2 错误处理流程

```
┌────────────────┐
│  Error Occurs  │
└───────┬────────┘
        │
        ▼
┌────────────────────────┐
│  Service Layer Catch   │
│                        │
│  - Log error           │
│  - Classify error type │
│  - Return typed error  │
└───────┬────────────────┘
        │
        ▼
┌────────────────────────┐
│  Store Layer Handle    │
│                        │
│  - Update error state  │
│  - Trigger retry logic │
│  - Notify UI layer     │
└───────┬────────────────┘
        │
        ▼
┌────────────────────────┐
│  UI Layer Display      │
│                        │
│  - Show error message  │
│  - Offer retry button  │
│  - Suggest solutions   │
└────────────────────────┘
```

### 8.3 重试策略

```typescript
// Exponential backoff with max retries
async function retryWithBackoff<T>(
  fn: () => Promise<T>,
  maxRetries = 3,
  baseDelay = 1000
): Promise<T> {
  for (let i = 0; i < maxRetries; i++) {
    try {
      return await fn();
    } catch (error) {
      if (i === maxRetries - 1) throw error;
      const delay = baseDelay * Math.pow(2, i);
      await new Promise(resolve => setTimeout(resolve, delay));
    }
  }
  throw new Error('Max retries exceeded');
}
```

---

## 9. 扩展性设计

### 9.1 添加新的 LLM 提供商

```typescript
// 1. 在后端添加提供商配置
// services/isdp/llm-engine/providers/new_provider.py

// 2. 前端 FloatingChatCard 添加显示信息
const providerInfo = {
  new_provider: {
    name: 'New Provider',
    nameZh: '新提供商',
    icon: Cloud,
    color: 'text-blue-500'
  }
};

// 3. 自动生成模型选择 UI
// 无需额外配置，通过 llmApi.listProviders() 自动获取
```

### 9.2 添加新的卡片类型

```typescript
// 1. 创建卡片组件
// components/Chat/cards/MyNewCard.tsx
export function MyNewCard({ data, onAction }: MyNewCardProps) {
  return (
    <CardBase
      cardId={data.card_id}
      title={data.title}
      actions={data.actions}
      onAction={onAction}
    >
      {/* 自定义内容 */}
    </CardBase>
  );
}

// 2. 注册到 CardRegistry
// cards/CardRegistry.tsx
const defaultRegistry = new Map([
  ['my_new_card', MyNewCard],
  // ...
]);

// 3. 更新类型定义
// cards/index.ts
export type CardType = 'task' | 'plan' | 'my_new_card';
```

### 9.3 添加新的辅助功能

```typescript
// 示例: 添加语音输入功能
// components/Chat/VoiceInput.tsx

export function VoiceInput() {
  const sendMessage = useChatStore(state => state.sendMessage);

  const handleVoiceInput = async () => {
    const transcript = await recognizeSpeech();
    await sendMessage(transcript);
  };

  return <button onClick={handleVoiceInput}>🎤</button>;
}

// 在 ChatInput 中集成
<ChatInput>
  <textarea />
  <VoiceInput />
  <SendButton />
</ChatInput>
```

### 9.4 插件系统 (Future)

计划中的插件架构:

```
┌─────────────────────────────────────────┐
│           Plugin System                 │
├─────────────────────────────────────────┤
│                                         │
│  Plugin Interface:                      │
│  - name: string                         │
│  - version: string                      │
│  - install(): void                      │
│  - uninstall(): void                    │
│                                         │
│  Plugin Types:                          │
│  - MessageTransform Plugin              │
│  - CustomCard Plugin                    │
│  - ActionHandler Plugin                 │
│  - UIExtension Plugin                   │
│                                         │
└─────────────────────────────────────────┘
```

---

## 附录

### A. 相关文档

- [README.md](./README.md) - 组件使用文档
- [cards/README.md](./cards/README.md) - 卡片系统详细文档
- [../services/chatApi.ts](../../services/chatApi.ts) - API 文档 (JSDoc)

### B. 开发规范

- 使用 TypeScript 严格模式
- 遵循 ESLint + Prettier 规范
- 组件命名使用 PascalCase
- 函数命名使用 camelCase
- 常量命名使用 UPPER_SNAKE_CASE

### C. 测试策略

```
单元测试:
  - Store 逻辑测试 (Zustand)
  - 工具函数测试
  - API 服务测试 (Mock)

集成测试:
  - 组件交互测试
  - 状态流转测试
  - API 集成测试

E2E 测试:
  - 创建会话 → 发送消息 → 接收响应
  - 卡片渲染 → 点击动作 → 验证结果
  - 反馈提交 → 验证数据持久化
```

### D. 性能基准

当前性能数据 (2026-01-17):

| 指标 | 当前值 | 目标值 | 状态 |
|-----|--------|--------|------|
| 首屏加载 | 2.8s | < 2s | 🟡 待优化 |
| 消息渲染 | 45fps | > 60fps | 🟡 待优化 |
| 内存占用 | 85MB | < 60MB | 🟡 待优化 |
| API 延迟 | 380ms | < 500ms | ✅ 达标 |

---

**Copyright © 2026 Grid AutoPilot Team**
