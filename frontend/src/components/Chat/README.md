# Chat 智能对话系统

Grid AutoPilot 的完整 AI 对话系统,支持多 LLM 提供商、流式响应、会话管理、业务卡片渲染和 RLHF 反馈。

---

## 📋 目录

- [组件架构](#组件架构)
- [核心组件](#核心组件)
- [使用指南](#使用指南)
- [API 说明](#api-说明)
- [卡片系统](#卡片系统)
- [反馈系统](#反馈系统)
- [配置选项](#配置选项)

---

## 组件架构

```
Chat/
├── core/                    # 核心聊天功能
│   ├── ChatProvider.tsx                 # 全局状态管理和数据加载
│   ├── GlobalChatSidebar.tsx            # 全局侧边栏容器
│   ├── ChatHeader.tsx                   # 侧边栏头部(新建/历史/关闭)
│   ├── ChatInput.tsx                    # 消息输入(支持后台执行)
│   ├── ChatMessageList.tsx              # 消息列表展示
│   └── ChatSessionList.tsx              # 会话历史管理
│
├── floating/                # 浮动聊天功能
│   ├── FloatingChatCard.tsx             # 可拖拽/缩放的浮动聊天窗口
│   ├── PlatformChatProvider.tsx         # 平台特定聊天提供者
│   └── QuickChatDialog.tsx              # 快捷对话框
│
├── assistants/              # 辅助功能
│   ├── CursorAssistant.tsx              # 输入框聚焦时的AI助手
│   ├── TextSelectionPopover.tsx         # 文本选择快捷操作
│   └── FeedbackWidget.tsx               # RLHF反馈系统
│
├── ui/                      # UI组件
│   └── ChatToggleButton.tsx             # 聊天开关按钮
│
└── cards/                   # 业务卡片系统
    ├── CardRegistry.tsx                 # 卡片注册和渲染
    ├── CardBase.tsx                     # 卡片基础组件
    ├── CardActionHandler.ts             # 卡片动作处理
    └── [8种业务卡片].tsx               # 具体卡片实现
```

---

## 核心组件

### 组件 Props 参考

详细的组件 Props 和类型定义，便于开发时快速查阅。

#### ChatProvider

**Props:** 无

**功能:**
- 在应用启动时自动加载会话列表
- 监听 activeSessionId 变化并加载对应消息
- 提供全局状态上下文

---

#### GlobalChatSidebar

**Props:** 无

**状态来源:** `useChatStore`

**控制方式:**
```typescript
const { isSidebarOpen, openSidebar, closeSidebar } = useChatStore();
```

---

#### FloatingChatCard

```typescript
interface FloatingChatCardProps {
  isOpen: boolean;                           // 是否打开
  onClose: () => void;                       // 关闭回调
  initialPosition?: { x: number; y: number }; // 初始位置
  contextPlatform?: "gmcp" | "isdp" | "fcds"; // 平台上下文
}
```

**示例:**
```tsx
<FloatingChatCard
  isOpen={isOpen}
  onClose={() => setIsOpen(false)}
  initialPosition={{ x: 100, y: 100 }}
  contextPlatform="gmcp"
/>
```

---

#### FloatingChatButton

```typescript
interface FloatingChatButtonProps {
  onClick: () => void;                // 点击回调
  isActive?: boolean;                 // 是否激活状态
  platform?: "gmcp" | "isdp" | "fcds"; // 平台标识
}
```

---

#### FeedbackWidget

```typescript
interface FeedbackWidgetProps {
  message: ChatMessage;  // 要反馈的消息
}
```

**消息对象必需字段:**
- `id` - 消息 ID
- `sessionId` - 会话 ID
- `content` - 消息内容

---

#### ChatCardRenderer

```typescript
interface ChatCardRendererProps {
  data: CardData;  // 卡片数据
  onAction?: (actionId: string, payload?: Record<string, unknown>) => void;
}

interface CardData {
  card_id: string;                      // 卡片唯一 ID
  card_type: CardType;                  // 卡片类型
  title: string;                        // 卡片标题
  content: Record<string, unknown>;     // 卡片内容数据
  actions: CardAction[];                // 可用动作列表
  expandable: boolean;                  // 是否可展开
  expanded: boolean;                    // 默认展开状态
  metadata?: Record<string, unknown>;   // 额外元数据
}
```

---

#### CardBase

```typescript
interface CardBaseProps {
  cardId: string;                       // 卡片 ID
  title: string;                        // 卡片标题
  expandable?: boolean;                 // 是否可展开 (默认: true)
  defaultExpanded?: boolean;            // 默认展开 (默认: false)
  actions?: CardAction[];               // 动作列表
  onAction?: (actionId: string, payload?: Record<string, unknown>) => void;
  children: React.ReactNode;            // 卡片内容
  className?: string;                   // 额外 CSS 类
  variant?: 'default' | 'success' | 'warning' | 'error' | 'info';
}
```

---

#### CursorAssistant

**Props:** 无

**行为:**
- 自动检测页面上的文本输入框
- 在输入框获得焦点时显示 AI 助手按钮
- 跟随输入框位置和滚动

---

#### TextSelectionPopover

**Props:** 无

**行为:**
- 监听页面文本选择事件
- 在选择文本时显示快捷操作菜单
- 支持 "发送到 AI" 和 "复制" 操作

---

### 1. ChatProvider

全局聊天状态管理和数据加载提供者。

**使用方式:**
```tsx
import { ChatProvider } from "@/components/Chat";

function App() {
  return (
    <ChatProvider>
      <YourApp />
    </ChatProvider>
  );
}
```

**功能:**
- 自动加载会话列表
- 自动加载当前会话的消息
- 管理 chatStore 状态

---

### 2. GlobalChatSidebar

全局聊天侧边栏,从右侧滑入的对话界面。

**使用方式:**
```tsx
import { GlobalChatSidebar } from "@/components/Chat";

function Layout() {
  return (
    <>
      <YourContent />
      <GlobalChatSidebar />
    </>
  );
}
```

**特性:**
- 动画滑入/滑出 (Framer Motion)
- 点击背景关闭
- 包含完整的聊天功能(头部、会话列表、消息列表、输入框)

---

### 3. FloatingChatCard

可拖拽、可调整大小的浮动聊天窗口,支持多 LLM 提供商。

**使用方式:**
```tsx
import { FloatingChatCard, PlatformChatProvider } from "@/components/Chat";

function App() {
  return (
    <PlatformChatProvider enabledPlatforms={["gmcp", "fcds"]}>
      <YourApp />
    </PlatformChatProvider>
  );
}
```

**功能:**
- **多 LLM 提供商支持:**
  - ollama (本地)
  - vLLM (本地)
  - OpenAI
  - Anthropic
  - Azure OpenAI
  - DeepSeek (深度求索)
  - Kimi (月之暗面)
  - MiniMax
  - OpenRouter
  - 兼容的 OpenAI 接口

- **界面功能:**
  - 拖拽移动
  - 最小化/展开/放大
  - 清空对话
  - 设置面板(模型、温度、系统提示词)
  - 状态持久化(localStorage)

- **聊天功能:**
  - 流式响应
  - 复制消息
  - 消息历史
  - 上下文管理

---

### 4. FeedbackWidget

完整的 RLHF (人类反馈强化学习) 反馈系统。

**使用方式:**
```tsx
import { FeedbackWidget } from "@/components/Chat";

function MessageBubble({ message }: { message: ChatMessage }) {
  return (
    <div>
      <p>{message.content}</p>
      {message.role === "assistant" && <FeedbackWidget message={message} />}
    </div>
  );
}
```

**功能:**
- **5星评分** - 对回答质量打分
- **快捷标签** - 有帮助/不准确/不完整/太慢
- **修正建议** - 提供更准确的答案
- **拒绝建议** - 说明拒绝原因和替代操作

**API集成:**
- `POST /api/v1/feedback/rating` - 提交评分
- `POST /api/v1/feedback/correction` - 提交修正
- `POST /api/v1/feedback/rejection` - 提交拒绝

---

### 5. CursorAssistant

在输入框获得焦点时,显示一个浮动的 AI 助手按钮,点击打开快捷对话。

**功能:**
- 自动检测文本输入框(input/textarea/contenteditable)
- 动态定位到输入框右侧
- 跟随滚动和窗口大小变化
- 点击打开 QuickChatDialog

---

### 6. TextSelectionPopover

选择页面文本时,显示快捷操作菜单。

**功能:**
- 发送到AI - 将选中文本发送到聊天
- 复制 - 复制选中文本
- 自动定位到选区位置

---

## 使用指南

### 基础集成

```tsx
// main.tsx 或 App.tsx
import { ChatProvider } from "@/components/Chat";
import { GlobalChatSidebar } from "@/components/Chat";
import { CursorAssistant } from "@/components/Chat";
import { TextSelectionPopover } from "@/components/Chat";

function App() {
  return (
    <ChatProvider>
      <YourRoutes />
      <GlobalChatSidebar />
      <CursorAssistant />
      <TextSelectionPopover />
    </ChatProvider>
  );
}
```

### 平台特定聊天

对于 GMCP/FCDS 平台,使用 `PlatformChatProvider` 提供平台特定的浮动聊天:

```tsx
import { PlatformChatProvider } from "@/components/Chat";

function App() {
  return (
    <PlatformChatProvider
      enabledPlatforms={["gmcp", "fcds"]}
    >
      <YourApp />
    </PlatformChatProvider>
  );
}
```

这会在指定平台的页面上显示浮动聊天按钮和卡片。

### 打开聊天侧边栏

```tsx
import { useChatStore } from "@/stores/chatStore";

function MyButton() {
  const openSidebar = useChatStore((state) => state.openSidebar);

  return (
    <button onClick={openSidebar}>
      打开AI对话
    </button>
  );
}
```

### 发送消息

```tsx
import { useChatStore } from "@/stores/chatStore";

function MyComponent() {
  const sendMessage = useChatStore((state) => state.sendMessage);

  const handleAskAI = async () => {
    await sendMessage("请帮我分析当前系统状态");
  };

  return <button onClick={handleAskAI}>询问AI</button>;
}
```

---

## API 说明

### chatStore API

Chat 系统使用 Zustand 管理状态,主要 API:

```typescript
import { useChatStore } from "@/stores/chatStore";

// 状态
const isSidebarOpen = useChatStore(state => state.isSidebarOpen);
const activeSessionId = useChatStore(state => state.activeSessionId);
const messages = useChatStore(state => state.messages);

// 操作
const openSidebar = useChatStore(state => state.openSidebar);
const closeSidebar = useChatStore(state => state.closeSidebar);
const sendMessage = useChatStore(state => state.sendMessage);
const createSession = useChatStore(state => state.createSession);
const setActiveSession = useChatStore(state => state.setActiveSession);
const deleteSession = useChatStore(state => state.deleteSession);
```

### LLM API 集成

FloatingChatCard 使用 `llmApi` 调用后端 LLM 服务:

```typescript
import { llmApi } from "@/api/client";

// 列出可用的提供商和模型
const providers = await llmApi.listProviders();

// 流式聊天
await llmApi.chatStream(
  {
    messages: [{ role: "user", content: "你好" }],
    provider: "ollama",
    model: "deepseek-r1:latest",
    temperature: 0.7,
    max_tokens: 2048,
  },
  (chunk) => console.log(chunk), // 流式内容
  (usage) => console.log(usage),  // 完成回调
  (error) => console.error(error) // 错误回调
);
```

### 反馈 API

FeedbackWidget 使用 `feedbackApi` 提交反馈:

```typescript
import { feedbackApi } from "@/services/feedbackApi";

// 提交评分
await feedbackApi.submitRating({
  sessionId: "session-123",
  taskId: "task-456",
  agentId: "chat-agent",
  stars: 5,
  tags: ["helpful", "accurate"],
  comment: "很有帮助",
});

// 提交修正
await feedbackApi.submitCorrection({
  sessionId: "session-123",
  taskId: "task-456",
  agentId: "chat-agent",
  originalSuggestion: "原始回答",
  userCorrection: "正确的回答应该是...",
});

// 提交拒绝
await feedbackApi.submitRejection({
  sessionId: "session-123",
  taskId: "task-456",
  agentId: "chat-agent",
  reason: "不适用于我的场景",
  alternativeAction: "我最终采用了方案B",
});
```

---

## 卡片系统

Chat 系统支持渲染结构化的业务卡片,用于展示任务、计划、风险评估等信息。

### 可用卡片类型

| 卡片类型 | 用途 |
|---------|------|
| `TaskCard` | 任务信息展示 |
| `PlanCard` | 计划详情展示 |
| `ExecutionLogCard` | 执行日志展示 |
| `AlarmClusterCard` | 告警聚类信息 |
| `TopologyLocateCard` | 拓扑定位结果 |
| `TicketDraftCard` | 票据草稿 |
| `RiskAssessmentCard` | 风险评估报告 |
| `CruiseReportCard` | 巡航报告 |

### 使用卡片

卡片通过 `CardRegistry` 自动渲染:

```tsx
import { CardRegistry, ChatCardRenderer } from "@/components/Chat/cards";
import type { CardData } from "@/components/Chat/cards";

function MyComponent() {
  const cardData: CardData = {
    card_id: "card-123",
    card_type: "task",
    title: "任务标题",
    content: { /* 卡片内容 */ },
    actions: [
      {
        action_id: "approve",
        label: "批准",
        action_type: "approve",
        primary: true,
      }
    ],
    expandable: true,
    expanded: false,
  };

  return (
    <CardRegistry>
      <ChatCardRenderer
        data={cardData}
        onAction={(actionId, payload) => {
          console.log("Action:", actionId, payload);
        }}
      />
    </CardRegistry>
  );
}
```

详细信息请参阅 [cards/README.md](./cards/README.md)

---

## 反馈系统

### RLHF 数据收集流程

```
用户交互 → FeedbackWidget → feedbackApi → autopilot服务
                                              ↓
                                          数据存储
                                              ↓
                                         模型微调
```

### 反馈数据结构

```typescript
interface RatingFeedback {
  sessionId: string;
  taskId: string;
  agentId: string;
  stars: 1 | 2 | 3 | 4 | 5;
  tags?: string[];
  comment?: string;
  context?: Record<string, unknown>;
}

interface CorrectionFeedback {
  sessionId: string;
  taskId: string;
  agentId: string;
  originalSuggestion: string;
  userCorrection: string;
  context?: Record<string, unknown>;
}

interface RejectionFeedback {
  sessionId: string;
  taskId: string;
  agentId: string;
  reason?: string;
  alternativeAction?: string;
  context?: Record<string, unknown>;
}
```

---

## 配置选项

### FloatingChatCard 配置

FloatingChatCard 支持以下配置:

- **initialPosition** - 初始位置 `{x: number, y: number}`
- **contextPlatform** - 平台上下文 `"gmcp" | "isdp" | "fcds"`

配置通过 localStorage 持久化:

```typescript
// 存储键
const FLOATING_CHAT_KEY = "grid-floating-chat-state";

// 存储内容
interface FloatingChatState {
  messages: ChatMessage[];
  provider: LLMProvider;
  model: string;
  systemPrompt: string;
  temperature: number;
  maxTokens: number;
}
```

### PlatformChatProvider 配置

```tsx
<PlatformChatProvider
  enabledPlatforms={["gmcp", "fcds"]} // 启用浮动聊天的平台
>
  {children}
</PlatformChatProvider>
```

---

## 开发指南

### 添加新的卡片类型

1. 在 `cards/` 目录创建新卡片组件:

```tsx
// cards/MyNewCard.tsx
import { CardBase } from "./CardBase";
import type { CardData } from "./index";

export interface MyNewCardProps {
  data: CardData;
  onAction?: (actionId: string, payload?: Record<string, unknown>) => void;
}

export function MyNewCard({ data, onAction }: MyNewCardProps) {
  return (
    <CardBase data={data} onAction={onAction}>
      {/* 自定义卡片内容 */}
    </CardBase>
  );
}
```

2. 在 `CardRegistry.tsx` 中注册:

```tsx
import { MyNewCard } from './MyNewCard';

const defaultRegistry: Map<CardType, CardComponent> = new Map([
  // ... 现有卡片
  ['my_new_card', MyNewCard],
]);
```

3. 更新类型定义 `cards/index.ts`:

```typescript
export type CardType =
  | 'task'
  | 'plan'
  // ... 其他类型
  | 'my_new_card'; // 新增
```

### 添加新的 LLM 提供商

在 `FloatingChatCard.tsx` 的 `providerDisplayInfo` 中添加:

```tsx
const providerDisplayInfo: Record<LLMProvider, { ... }> = {
  // ... 现有提供商
  my_provider: {
    name: "My Provider",
    nameZh: "我的提供商",
    icon: Cloud,
    color: "text-blue-500",
  },
};
```

---

## 常见问题

### Q: 如何自定义聊天窗口的样式?

A: 所有组件都使用 Tailwind CSS 类名,可以通过修改组件文件中的 className 来自定义。建议使用 `grid-*` 主题变量以保持一致性。

### Q: 如何集成自己的 LLM 服务?

A: 在 `api/client.ts` 的 `llmApi` 中添加新的提供商,然后在 `FloatingChatCard.tsx` 中注册显示信息。

### Q: 消息历史如何持久化?

A: 当前使用 localStorage 持久化浮动聊天的状态。全局侧边栏的消息通过后端 API 持久化。

### Q: 如何禁用某些平台的浮动聊天?

A: 在 `PlatformChatProvider` 中设置 `enabledPlatforms` 数组,只包含需要启用的平台。

---

## 贡献指南

欢迎贡献新功能和改进!请遵循以下规范:

1. **组件命名** - 使用 PascalCase,如 `MyComponent.tsx`
2. **类型定义** - 所有组件都要有完整的 TypeScript 类型
3. **代码风格** - 遵循项目的 ESLint 和 Prettier 配置
4. **文档更新** - 新增功能请更新相应的 README

---

## 许可

Copyright © 2026 Grid AutoPilot Team
