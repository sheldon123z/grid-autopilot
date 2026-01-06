# Grid AutoPilot LLM对话功能设计文档

> 创建时间: 2026-01-04
> 状态: 待实现
> 优先级: 高

## 1. 功能概述

### 1.1 核心需求

1. **全局悬浮侧边栏对话界面** - 类似ChatGPT风格的侧边栏
2. **文字引用功能** - 选中页面文字后可直接发送给大模型
3. **悬浮光标助手** - 在可输入文字的地方显示悬浮图标，点击展开快捷对话框
4. **多会话管理** - 支持创建、切换、删除多个对话会话
5. **对话历史持久化** - 将对话保存到数据库
6. **上下文注入** - 自动将当前页面上下文（任务/故障信息）注入对话

### 1.2 技术选型

| 组件 | 技术选择 | 理由 |
|------|---------|------|
| 后端服务 | FastAPI | 与现有服务架构一致 |
| 数据库 | PostgreSQL + asyncpg | 项目已有配置，无ORM轻量化 |
| LLM调用 | HTTP调用llm-engine | 复用现有服务 |
| 前端状态 | Zustand | 已安装，支持持久化 |
| 流式输出 | SSE | 简单高效，OpenAI兼容 |
| UI样式 | Tailwind CSS | 复用现有设计系统 |

---

## 2. 后端架构设计

### 2.1 服务目录结构

```
services/isdp/chat/
├── __init__.py
├── main.py                           # FastAPI应用入口 (~150行)
├── config.py                         # 配置管理 (~120行)
├── requirements.txt                  # 依赖声明
├── Dockerfile                        # 容器化配置
├── api/
│   ├── __init__.py
│   └── v1/
│       ├── __init__.py
│       └── routes.py                 # API路由定义 (~200行)
├── models/
│   ├── __init__.py
│   ├── chat.py                       # 核心数据模型 (~80行)
│   ├── requests.py                   # 请求模型 (~60行)
│   └── responses.py                  # 响应模型 (~60行)
├── database/
│   ├── __init__.py
│   ├── connection.py                 # 连接池管理 (~60行)
│   ├── schema.sql                    # 数据库表结构
│   └── migrations.py                 # 迁移工具 (~40行)
├── repositories/
│   ├── __init__.py
│   ├── session_repository.py         # 会话CRUD (~150行)
│   └── message_repository.py         # 消息CRUD (~120行)
└── services/
    ├── __init__.py
    ├── chat_service.py               # 核心业务逻辑 (~200行)
    ├── llm_client.py                 # llm-engine客户端 (~100行)
    └── context_injector.py           # 上下文注入 (~80行)
```

### 2.2 数据库Schema

```sql
-- 文件: services/isdp/chat/database/schema.sql

CREATE TABLE IF NOT EXISTS chat_sessions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id VARCHAR(255) NOT NULL,
    title VARCHAR(500) NOT NULL DEFAULT '新对话',
    context_data JSONB DEFAULT '{}',
    metadata JSONB DEFAULT '{}',
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS chat_messages (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    session_id UUID NOT NULL REFERENCES chat_sessions(id) ON DELETE CASCADE,
    role VARCHAR(50) NOT NULL CHECK (role IN ('user', 'assistant', 'system')),
    content TEXT NOT NULL,
    tokens_used INTEGER,
    latency_ms REAL,
    metadata JSONB DEFAULT '{}',
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- 索引
CREATE INDEX IF NOT EXISTS idx_sessions_user_id ON chat_sessions(user_id);
CREATE INDEX IF NOT EXISTS idx_sessions_updated_at ON chat_sessions(updated_at DESC);
CREATE INDEX IF NOT EXISTS idx_messages_session_id ON chat_messages(session_id);
CREATE INDEX IF NOT EXISTS idx_messages_created_at ON chat_messages(created_at);
```

### 2.3 API端点设计

```
# 会话管理
POST   /api/v1/chat/sessions                    # 创建会话
GET    /api/v1/chat/sessions                    # 列出会话 (分页)
GET    /api/v1/chat/sessions/{session_id}       # 获取会话详情
DELETE /api/v1/chat/sessions/{session_id}       # 删除会话
PATCH  /api/v1/chat/sessions/{session_id}       # 更新会话标题

# 消息操作
POST   /api/v1/chat/sessions/{session_id}/messages       # 发送消息(流式响应)
GET    /api/v1/chat/sessions/{session_id}/messages       # 获取消息历史

# 健康检查
GET    /health
GET    /ready
GET    /metrics
```

### 2.4 核心配置

```python
# 文件: services/isdp/chat/config.py

from pydantic_settings import BaseSettings
from pydantic import Field

class DatabaseConfig(BaseSettings):
    """数据库配置"""
    host: str = Field(default="localhost")
    port: int = Field(default=5432)
    database: str = Field(default="gmcp")
    user: str = Field(default="gmcp")
    password: str = Field(default="")
    min_connections: int = Field(default=5)
    max_connections: int = Field(default=20)

    @property
    def dsn(self) -> str:
        return f"postgresql://{self.user}:{self.password}@{self.host}:{self.port}/{self.database}"

class LLMEngineConfig(BaseSettings):
    """LLM Engine服务配置"""
    base_url: str = Field(default="http://localhost:8101")
    timeout: float = Field(default=120.0)
    max_retries: int = Field(default=3)

class ServiceConfig(BaseSettings):
    """主服务配置"""
    model_config = {"env_prefix": "CHAT_"}

    service_name: str = Field(default="isdp-chat")
    host: str = Field(default="0.0.0.0")
    port: int = Field(default=8102)
    debug: bool = Field(default=False)
    log_level: str = Field(default="INFO")

    database: DatabaseConfig = Field(default_factory=DatabaseConfig)
    llm_engine: LLMEngineConfig = Field(default_factory=LLMEngineConfig)

    # 对话配置
    max_history_messages: int = Field(default=50)
    default_system_prompt: str = Field(
        default="你是Grid AutoPilot电网调度助手，帮助调度员分析和处理电网相关问题。"
    )
```

### 2.5 核心数据模型

```python
# 文件: services/isdp/chat/models/chat.py

from datetime import datetime
from typing import Any, Optional
from pydantic import BaseModel, Field
import uuid

class ChatSession(BaseModel):
    """对话会话"""
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    user_id: str
    title: str = "新对话"
    context_data: dict[str, Any] = Field(default_factory=dict)
    metadata: dict[str, Any] = Field(default_factory=dict)
    created_at: datetime = Field(default_factory=datetime.now)
    updated_at: datetime = Field(default_factory=datetime.now)

class ChatMessage(BaseModel):
    """对话消息"""
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    session_id: str
    role: str  # "user" | "assistant" | "system"
    content: str
    tokens_used: Optional[int] = None
    latency_ms: Optional[float] = None
    metadata: dict[str, Any] = Field(default_factory=dict)
    created_at: datetime = Field(default_factory=datetime.now)
    updated_at: datetime = Field(default_factory=datetime.now)
```

### 2.6 请求/响应模型

```python
# 文件: services/isdp/chat/models/requests.py

from pydantic import BaseModel, Field
from typing import Any, Optional

class CreateSessionRequest(BaseModel):
    """创建会话请求"""
    user_id: str = Field(..., min_length=1)
    title: Optional[str] = Field(default="新对话", max_length=500)
    context: Optional[dict[str, Any]] = Field(default_factory=dict)

class SendMessageRequest(BaseModel):
    """发送消息请求"""
    content: str = Field(..., min_length=1, max_length=32000)
    stream: bool = Field(default=True)

class UpdateSessionRequest(BaseModel):
    """更新会话请求"""
    title: Optional[str] = Field(default=None, max_length=500)
```

```python
# 文件: services/isdp/chat/models/responses.py

from pydantic import BaseModel, Field
from typing import Any, Optional
from datetime import datetime

class SessionResponse(BaseModel):
    """会话响应"""
    id: str
    user_id: str
    title: str
    context_data: dict[str, Any]
    message_count: int = 0
    created_at: datetime
    updated_at: datetime

class MessageResponse(BaseModel):
    """消息响应"""
    id: str
    session_id: str
    role: str
    content: str
    tokens_used: Optional[int]
    latency_ms: Optional[float]
    created_at: datetime

class SessionListResponse(BaseModel):
    """会话列表响应"""
    sessions: list[SessionResponse]
    total: int
    page: int
    page_size: int

class MessageListResponse(BaseModel):
    """消息列表响应"""
    messages: list[MessageResponse]
    total: int
    has_more: bool
```

### 2.7 数据流程

```
用户发送消息
    ↓
POST /api/v1/chat/sessions/{session_id}/messages
    ↓
routes.py → ChatService.send_message()
    ↓
SessionRepository.get_session(session_id)
    ↓ (获取会话及其context_data)
MessageRepository.get_messages(session_id, limit=20)
    ↓ (获取最近历史)
ContextInjector.build_messages_with_context()
    ↓ (构建system prompt + 历史 + 新消息)
LLMEngineClient.chat_completion_stream()
    ↓ POST http://llm-engine:8101/v1/chat/completions (stream=true)
    ↓ (SSE流式响应)
保存用户消息 → MessageRepository.create_message()
    ↓
保存AI回复 → MessageRepository.create_message()
    ↓
返回SSE流给前端
```

### 2.8 上下文注入示例

```python
# 文件: services/isdp/chat/services/context_injector.py

class ContextInjector:
    """上下文注入器"""

    def build_system_prompt(self, context_data: dict, default_prompt: str) -> str:
        """构建包含上下文的系统提示"""
        parts = [default_prompt]

        # 任务上下文
        if task := context_data.get("task"):
            parts.append(f"\n\n当前任务信息:\n- 任务ID: {task.get('id')}\n- 名称: {task.get('name')}\n- 状态: {task.get('status')}\n- 描述: {task.get('description')}")

        # 故障上下文
        if fault := context_data.get("fault"):
            parts.append(f"\n\n当前故障信息:\n- 故障ID: {fault.get('id')}\n- 类型: {fault.get('type')}\n- 位置: {fault.get('location')}\n- 严重程度: {fault.get('severity')}")

        # 选中文字上下文
        if selection := context_data.get("selection"):
            parts.append(f"\n\n用户选中的参考文字:\n```\n{selection.get('text')}\n```\n来源: {selection.get('source', '未知')}")

        return "\n".join(parts)

    def build_messages(
        self,
        context_data: dict,
        history: list[dict],
        new_message: str,
        default_prompt: str
    ) -> list[dict]:
        """构建完整的消息列表"""
        messages = []

        # 1. 系统提示(含上下文)
        system_prompt = self.build_system_prompt(context_data, default_prompt)
        messages.append({"role": "system", "content": system_prompt})

        # 2. 历史消息
        for msg in history:
            messages.append({"role": msg["role"], "content": msg["content"]})

        # 3. 新用户消息
        messages.append({"role": "user", "content": new_message})

        return messages
```

---

## 3. 前端架构设计

### 3.1 目录结构

```
frontend/src/
├── stores/
│   └── chatStore.ts                           # Zustand状态管理
├── components/
│   └── Chat/
│       ├── index.ts                           # 导出
│       ├── ChatProvider.tsx                   # Context包装器
│       ├── GlobalChatSidebar.tsx              # 主侧边栏 (~300行)
│       ├── ChatHeader.tsx                     # 侧边栏头部 (~80行)
│       ├── ChatSessionList.tsx                # 会话列表 (~150行)
│       ├── ChatMessageList.tsx                # 消息列表 (~200行)
│       ├── ChatMessage.tsx                    # 单条消息 (~100行)
│       ├── StreamingMessage.tsx               # 流式消息 (~80行)
│       ├── MessageActions.tsx                 # 消息操作按钮 (~60行)
│       ├── ChatInput.tsx                      # 输入框 (~150行)
│       ├── ChatToggleButton.tsx               # 悬浮开关按钮 (~50行)
│       ├── TextSelectionPopover.tsx           # 文字选中弹窗 (~120行)
│       ├── CursorAssistant.tsx                # 光标助手 (~100行)
│       └── QuickChatDialog.tsx                # 快捷对话框 (~150行)
├── hooks/
│   └── chat/
│       ├── useChatStore.ts                    # store hook导出
│       ├── useTextSelection.ts                # 文字选择检测 (~80行)
│       ├── useStreamingResponse.ts            # SSE流处理 (~100行)
│       ├── useCursorPosition.ts               # 光标位置 (~60行)
│       └── useChatKeyboardShortcuts.ts        # 快捷键 (~40行)
├── services/
│   └── chatApi.ts                             # API调用封装 (~100行)
└── types/
    └── chat.ts                                # 类型定义 (~80行)
```

### 3.2 类型定义

```typescript
// 文件: frontend/src/types/chat.ts

export interface ChatSession {
  id: string;
  userId: string;
  title: string;
  contextData: {
    task?: {
      id: string;
      name: string;
      status: string;
      description?: string;
    };
    fault?: {
      id: string;
      type: string;
      location: string;
      severity: string;
    };
    selection?: {
      text: string;
      source: string;
    };
  };
  messageCount: number;
  createdAt: string;
  updatedAt: string;
}

export interface ChatMessage {
  id: string;
  sessionId: string;
  role: 'user' | 'assistant' | 'system';
  content: string;
  tokensUsed?: number;
  latencyMs?: number;
  streaming?: boolean;
  createdAt: string;
}

export interface SelectionContext {
  text: string;
  position: { x: number; y: number };
  source?: string;
}

export interface QuickChatState {
  isOpen: boolean;
  position: { x: number; y: number };
  prefillText?: string;
}
```

### 3.3 Zustand Store设计

```typescript
// 文件: frontend/src/stores/chatStore.ts

import { create } from 'zustand';
import { persist, createJSONStorage } from 'zustand/middleware';
import type { ChatSession, ChatMessage, SelectionContext, QuickChatState } from '../types/chat';

interface ChatState {
  // 会话数据
  sessions: ChatSession[];
  activeSessionId: string | null;
  messages: Record<string, ChatMessage[]>; // sessionId -> messages

  // UI状态
  isSidebarOpen: boolean;
  isSessionListOpen: boolean;
  isLoading: boolean;

  // 选中和光标
  selectionContext: SelectionContext | null;
  quickChat: QuickChatState;

  // 流式消息
  streamingMessageId: string | null;

  // Actions - 会话管理
  createSession: (title?: string, context?: ChatSession['contextData']) => Promise<string>;
  deleteSession: (sessionId: string) => Promise<void>;
  setActiveSession: (sessionId: string) => void;
  updateSessionTitle: (sessionId: string, title: string) => Promise<void>;
  loadSessions: () => Promise<void>;

  // Actions - 消息
  sendMessage: (content: string, sessionId?: string) => Promise<void>;
  loadMessages: (sessionId: string) => Promise<void>;

  // Actions - UI
  toggleSidebar: () => void;
  openSidebar: () => void;
  closeSidebar: () => void;
  toggleSessionList: () => void;

  // Actions - 选中和快捷对话
  setSelectionContext: (context: SelectionContext | null) => void;
  openQuickChat: (position: { x: number; y: number }, prefillText?: string) => void;
  closeQuickChat: () => void;

  // Actions - 流式
  setStreamingMessage: (messageId: string | null) => void;
  appendToStreamingMessage: (content: string) => void;
}

export const useChatStore = create<ChatState>()(
  persist(
    (set, get) => ({
      // 初始状态
      sessions: [],
      activeSessionId: null,
      messages: {},
      isSidebarOpen: false,
      isSessionListOpen: false,
      isLoading: false,
      selectionContext: null,
      quickChat: { isOpen: false, position: { x: 0, y: 0 } },
      streamingMessageId: null,

      // 实现...
      createSession: async (title = '新对话', context = {}) => {
        // API调用创建会话
        // 返回sessionId
      },

      sendMessage: async (content, sessionId) => {
        // 1. 确定目标会话
        // 2. 添加用户消息到本地
        // 3. 创建流式AI消息占位
        // 4. 调用API发送消息
        // 5. 处理SSE流式响应
        // 6. 更新消息内容
      },

      // ... 其他方法实现
    }),
    {
      name: 'grid-chat-storage',
      storage: createJSONStorage(() => localStorage),
      partialize: (state) => ({
        activeSessionId: state.activeSessionId,
        isSidebarOpen: state.isSidebarOpen,
      }),
    }
  )
);
```

### 3.4 核心组件设计

#### GlobalChatSidebar.tsx

```typescript
/**
 * 全局悬浮侧边栏
 *
 * 特性:
 * - 固定在屏幕右侧，宽度480px
 * - 毛玻璃效果背景
 * - 滑入/滑出动画
 * - ESC键关闭
 * - 包含: 头部、会话列表(可折叠)、消息列表、输入框
 */

// 样式参考:
// bg-grid-surface/95 backdrop-blur-xl
// border-l border-grid-border
// shadow-2xl shadow-grid-accent/10
```

#### TextSelectionPopover.tsx

```typescript
/**
 * 文字选中弹出菜单
 *
 * 触发: 用户在页面上选中文字时
 * 位置: 选中文字的上方或下方
 * 功能按钮:
 * - "发送到AI" - 打开侧边栏并发送选中内容
 * - "询问关于此内容" - 预填问题模板
 * - "复制" - 复制到剪贴板
 *
 * 自动关闭: 点击其他区域、选择消失时
 */
```

#### CursorAssistant.tsx

```typescript
/**
 * 光标助手图标
 *
 * 显示条件: 焦点在文本输入框时
 * 位置: 光标右侧
 * 图标: Sparkles (from lucide-react)
 * 交互:
 * - 悬停显示tooltip "AI助手 (Cmd+/)"
 * - 点击打开QuickChatDialog
 * - Cmd+/ 快捷键触发
 */
```

#### QuickChatDialog.tsx

```typescript
/**
 * 快捷对话框
 *
 * 尺寸: 320x400px
 * 位置: 光标位置附近
 * 功能:
 * - 小型输入框
 * - 快捷命令: /explain, /translate, /summarize
 * - 简化的消息显示
 * - "在侧边栏打开" 按钮
 */
```

### 3.5 API调用封装

```typescript
// 文件: frontend/src/services/chatApi.ts

const API_BASE = '/api/v1/chat';

export const chatApi = {
  // 会话
  createSession: async (data: CreateSessionRequest): Promise<ChatSession> => {
    const res = await fetch(`${API_BASE}/sessions`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(data),
    });
    return res.json();
  },

  listSessions: async (page = 1, pageSize = 20): Promise<SessionListResponse> => {
    const res = await fetch(`${API_BASE}/sessions?page=${page}&page_size=${pageSize}`);
    return res.json();
  },

  deleteSession: async (sessionId: string): Promise<void> => {
    await fetch(`${API_BASE}/sessions/${sessionId}`, { method: 'DELETE' });
  },

  // 消息 (流式)
  sendMessage: async (
    sessionId: string,
    content: string,
    onChunk: (chunk: string) => void,
    onComplete: (message: ChatMessage) => void,
    onError: (error: Error) => void
  ): Promise<void> => {
    const res = await fetch(`${API_BASE}/sessions/${sessionId}/messages`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ content, stream: true }),
    });

    const reader = res.body?.getReader();
    const decoder = new TextDecoder();

    while (reader) {
      const { done, value } = await reader.read();
      if (done) break;

      const text = decoder.decode(value);
      const lines = text.split('\n');

      for (const line of lines) {
        if (line.startsWith('data: ')) {
          const data = line.slice(6);
          if (data === '[DONE]') {
            // 流结束
          } else {
            const parsed = JSON.parse(data);
            onChunk(parsed.content || '');
          }
        }
      }
    }
  },

  getMessages: async (sessionId: string, limit = 50): Promise<MessageListResponse> => {
    const res = await fetch(`${API_BASE}/sessions/${sessionId}/messages?limit=${limit}`);
    return res.json();
  },
};
```

### 3.6 集成到App.tsx

```typescript
// 修改: frontend/src/App.tsx

import { Dashboard } from "./components/Dashboard";
import { ChatProvider } from "./components/Chat";
import { GlobalChatSidebar, ChatToggleButton, TextSelectionPopover, CursorAssistant } from "./components/Chat";
import "./styles/globals.css";

export default function App() {
  return (
    <ChatProvider>
      <Dashboard />

      {/* 全局Chat组件 */}
      <GlobalChatSidebar />
      <ChatToggleButton />
      <TextSelectionPopover />
      <CursorAssistant />
    </ChatProvider>
  );
}
```

---

## 4. 实现顺序

### Phase 1: 后端基础 (优先)

1. `services/isdp/chat/config.py` - 配置管理
2. `services/isdp/chat/database/schema.sql` - 数据库表
3. `services/isdp/chat/database/connection.py` - 连接池
4. `services/isdp/chat/models/` - 所有数据模型

### Phase 2: 后端Repository层

5. `services/isdp/chat/repositories/session_repository.py`
6. `services/isdp/chat/repositories/message_repository.py`

### Phase 3: 后端Service层

7. `services/isdp/chat/services/llm_client.py`
8. `services/isdp/chat/services/context_injector.py`
9. `services/isdp/chat/services/chat_service.py`

### Phase 4: 后端API层

10. `services/isdp/chat/api/v1/routes.py`
11. `services/isdp/chat/main.py`
12. `services/isdp/chat/requirements.txt`

### Phase 5: 前端状态和API

13. `frontend/src/types/chat.ts`
14. `frontend/src/services/chatApi.ts`
15. `frontend/src/stores/chatStore.ts`

### Phase 6: 前端核心组件

16. `frontend/src/components/Chat/GlobalChatSidebar.tsx`
17. `frontend/src/components/Chat/ChatMessageList.tsx`
18. `frontend/src/components/Chat/ChatInput.tsx`
19. `frontend/src/components/Chat/ChatToggleButton.tsx`

### Phase 7: 前端高级功能

20. `frontend/src/components/Chat/TextSelectionPopover.tsx`
21. `frontend/src/components/Chat/CursorAssistant.tsx`
22. `frontend/src/components/Chat/QuickChatDialog.tsx`
23. `frontend/src/hooks/chat/useTextSelection.ts`

### Phase 8: 集成和测试

24. 修改 `frontend/src/App.tsx`
25. 添加单元测试
26. 端到端测试

---

## 5. 环境变量配置

```bash
# Chat Service
CHAT_SERVICE_NAME=isdp-chat
CHAT_HOST=0.0.0.0
CHAT_PORT=8102
CHAT_DEBUG=false
CHAT_LOG_LEVEL=INFO

# Database
CHAT_DATABASE__HOST=localhost
CHAT_DATABASE__PORT=5432
CHAT_DATABASE__DATABASE=gmcp
CHAT_DATABASE__USER=gmcp
CHAT_DATABASE__PASSWORD=your_password

# LLM Engine
CHAT_LLM_ENGINE__BASE_URL=http://localhost:8101
CHAT_LLM_ENGINE__TIMEOUT=120.0
CHAT_LLM_ENGINE__MAX_RETRIES=3

# Chat Settings
CHAT_MAX_HISTORY_MESSAGES=50
CHAT_DEFAULT_SYSTEM_PROMPT=你是Grid AutoPilot电网调度助手
```

---

## 6. 依赖清单

### 后端 (requirements.txt)

```
fastapi>=0.109.0
uvicorn>=0.27.0
pydantic>=2.5.0
pydantic-settings>=2.1.0
httpx>=0.26.0
asyncpg>=0.29.0
python-dotenv>=1.0.0
sse-starlette>=1.6.0
```

### 前端 (已有，无需新增)

- zustand (已安装)
- framer-motion (已安装)
- lucide-react (已安装)
- tailwind-merge (已安装)

---

## 7. 后续扩展

1. **WebSocket支持** - 双向实时通信
2. **消息搜索** - 全文搜索历史消息
3. **导出功能** - 导出对话为Markdown/PDF
4. **语音输入** - 集成语音识别
5. **Agent集成** - 允许AI调用内部工具
6. **RAG增强** - 接入知识库检索

---

> 此文档为实现蓝图，请按照Phase顺序依次实现。如有问题可随时调整。
