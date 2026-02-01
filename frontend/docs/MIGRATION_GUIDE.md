# Migration Guide - Frontend Architecture Refactoring

## 目录

- [概述](#概述)
- [迁移策略](#迁移策略)
- [核心基础设施](#核心基础设施)
  - [HttpClient 迁移](#httpclient-迁移)
  - [EventBus 集成](#eventbus-集成)
  - [WebSocket 迁移](#websocket-迁移)
- [Store 迁移](#store-迁移)
  - [LLM Store 迁移](#llm-store-迁移)
  - [Agent Store 迁移](#agent-store-迁移)
- [聊天系统迁移](#聊天系统迁移)
- [平台适配器使用](#平台适配器使用)
- [常见问题](#常见问题)
- [迁移检查清单](#迁移检查清单)

---

## 概述

### 为什么要迁移？

旧架构存在以下问题：

1. **Store 臃肿** - `llmConfigStore.ts` 721 行，违反单一职责原则
2. **紧耦合** - Store 之间通过直接导入通信
3. **重复代码** - API 调用分散在各处，缺少统一错误处理
4. **WebSocket 管理** - 每个组件自己管理连接，无法复用
5. **难以测试** - 紧耦合的代码难以进行单元测试

### 新架构优势

1. **✅ 模块化** - 按功能域拆分，每个 Store < 300 行
2. **✅ 解耦** - EventBus 实现跨模块通信
3. **✅ 统一基础设施** - HttpClient、WSManager、EventBus
4. **✅ 易于扩展** - 适配器模式快速接入新平台
5. **✅ 向后兼容** - Legacy Adapter 保证零破坏性

---

## 迁移策略

### 渐进式迁移（推荐）

```
阶段 1: 新组件使用新架构 (2周)
  ↓
阶段 2: 核心组件逐个迁移 (4周)
  ↓
阶段 3: 移除 Legacy Adapter (2周)
  ↓
阶段 4: 清理旧代码 (1周)
```

### 迁移优先级

| 优先级 | 组件类型 | 理由 |
|--------|---------|------|
| P0 | 新功能开发 | 直接使用新架构，无迁移成本 |
| P1 | 核心业务组件 | 最大化收益，改善用户体验 |
| P2 | 工具类组件 | 低风险，易于验证 |
| P3 | Legacy 页面 | 保持现状，待重构时迁移 |

---

## 核心基础设施

### HttpClient 迁移

#### 旧方式：直接使用 fetch

```typescript
// ❌ 旧方式 - 分散的错误处理和重试逻辑
const fetchModels = async (provider: string) => {
  try {
    const response = await fetch(`/api/isdp/llm/v1/models?provider=${provider}`, {
      headers: {
        'Authorization': `Bearer ${localStorage.getItem('token')}`,
      },
    });

    if (!response.ok) {
      throw new Error(`HTTP ${response.status}`);
    }

    return await response.json();
  } catch (error) {
    console.error('Failed to fetch models:', error);
    throw error;
  }
};
```

#### 新方式：使用 HttpClient

```typescript
// ✅ 新方式 - 自动认证、重试、错误处理
import { httpClient } from '@/core/http';

const fetchModels = async (provider: string) => {
  return await httpClient.get('/api/isdp/llm/v1/models', {
    params: { provider },
  });
};
```

**优势：**
- ✅ 自动添加认证 token
- ✅ 失败自动重试（指数退避）
- ✅ 统一的错误处理
- ✅ 请求/响应拦截器链

#### 配置自定义拦截器

```typescript
import { httpClient } from '@/core/http';

// 添加自定义请求拦截器
httpClient.addRequestInterceptor({
  onFulfilled: (config) => {
    // 添加自定义 header
    config.headers = {
      ...config.headers,
      'X-Custom-Header': 'value',
    };
    return config;
  },
});

// 添加自定义响应拦截器
httpClient.addResponseInterceptor({
  onFulfilled: (response) => {
    // 记录响应时间
    console.log(`Request to ${response.url} took ${response.headers.get('X-Response-Time')}ms`);
    return response;
  },
  onRejected: (error) => {
    // 自定义错误处理
    if (error.status === 429) {
      console.warn('Rate limited, please slow down');
    }
    throw error;
  },
});
```

---

### EventBus 集成

#### 旧方式：直接导入 Store

```typescript
// ❌ 旧方式 - 紧耦合
import { useLLMConfigStore } from '@/stores/llmConfigStore';
import { useChatStore } from '@/stores/chatStore';

// 在 llmConfigStore 中
const setProvider = (provider: string) => {
  set({ activeProvider: provider });

  // 直接调用另一个 store 的方法 - 紧耦合！
  useChatStore.getState().resetConversation();
};
```

#### 新方式：使用 EventBus

```typescript
// ✅ 新方式 - 解耦通信
import { eventBus, EventTopics } from '@/core/events';

// 在 providerStore 中 - 发布事件
const setActiveProvider = (provider: LLMProviderType) => {
  set({ activeProvider: provider });

  // 发布事件，不关心谁会订阅
  eventBus.publish(EventTopics.LLM_PROVIDER_CHANGED, {
    providerId: provider,
    timestamp: Date.now(),
  });
};

// 在 chatStore 中 - 订阅事件
useEffect(() => {
  const unsubscribe = eventBus.subscribe(
    EventTopics.LLM_PROVIDER_CHANGED,
    ({ providerId }) => {
      console.log(`Provider changed to ${providerId}, resetting conversation`);
      resetConversation();
    }
  );

  return unsubscribe; // 组件卸载时取消订阅
}, []);
```

**优势：**
- ✅ 解耦 - Store 之间无直接依赖
- ✅ 可扩展 - 多个订阅者可监听同一事件
- ✅ 易于测试 - 可以 mock EventBus
- ✅ 调试友好 - 事件历史记录

#### EventBus 最佳实践

```typescript
import { eventBus, EventTopics } from '@/core/events';

// 1. 使用预定义的事件主题
eventBus.publish(EventTopics.LLM_MODEL_LOADED, { models });

// 2. 使用 TypeScript 类型约束 payload
interface LLMProviderChangedPayload {
  providerId: string;
  timestamp: number;
}

eventBus.publish<LLMProviderChangedPayload>(
  EventTopics.LLM_PROVIDER_CHANGED,
  { providerId: 'openai', timestamp: Date.now() }
);

// 3. 在组件卸载时取消订阅
useEffect(() => {
  const unsubscribe = eventBus.subscribe(
    EventTopics.CHAT_MESSAGE_SENT,
    handleMessage
  );

  return () => unsubscribe(); // 重要！
}, []);

// 4. 错误处理 - EventBus 会捕获 handler 中的错误
eventBus.subscribe(EventTopics.AGENT_EXECUTION_STARTED, (payload) => {
  try {
    // 业务逻辑
  } catch (error) {
    console.error('Handler error:', error);
    // EventBus 会记录错误但不影响其他订阅者
  }
});

// 5. 调试 - 查看事件历史
const history = eventBus.getHistory(EventTopics.LLM_PROVIDER_CHANGED);
console.log('Recent provider changes:', history);
```

---

### WebSocket 迁移

#### 旧方式：手动管理 WebSocket

```typescript
// ❌ 旧方式 - 每个组件自己管理连接
const [ws, setWs] = useState<WebSocket | null>(null);
const [reconnectAttempts, setReconnectAttempts] = useState(0);

useEffect(() => {
  const socket = new WebSocket('ws://localhost:8001/ws/digital-twin');

  socket.onopen = () => {
    console.log('Connected');
    setReconnectAttempts(0);
  };

  socket.onmessage = (event) => {
    const data = JSON.parse(event.data);
    if (data.topic === 'grid-state') {
      updateGridState(data.payload);
    } else if (data.topic === 'topology') {
      updateTopology(data.payload);
    }
  };

  socket.onerror = (error) => {
    console.error('WebSocket error:', error);
  };

  socket.onclose = () => {
    console.log('Disconnected');
    // 手动重连逻辑
    if (reconnectAttempts < 5) {
      setTimeout(() => {
        setReconnectAttempts(prev => prev + 1);
        // 重新创建连接...
      }, 3000);
    }
  };

  setWs(socket);

  return () => {
    socket.close();
  };
}, [reconnectAttempts]);

// 发送消息
const sendMessage = (action: string) => {
  if (ws && ws.readyState === WebSocket.OPEN) {
    ws.send(JSON.stringify({ action }));
  } else {
    console.warn('WebSocket not connected');
  }
};
```

#### 新方式：使用 WSManager

```typescript
// ✅ 新方式 - 10 行代码完成相同功能
import { WSManager } from '@/core/websocket';
import { useEffect, useState } from 'react';

const [wsManager] = useState(() => new WSManager({
  url: 'ws://localhost:8001/ws/digital-twin',
  reconnect: {
    enabled: true,
    maxAttempts: 5,
    delay: 3000,
  },
  heartbeat: {
    enabled: true,
    interval: 30000,
    message: 'ping',
  },
}));

useEffect(() => {
  wsManager.connect();

  // 订阅主题
  const unsubscribeGrid = wsManager.subscribe('grid-state', updateGridState);
  const unsubscribeTopology = wsManager.subscribe('topology', updateTopology);

  return () => {
    unsubscribeGrid();
    unsubscribeTopology();
    wsManager.disconnect();
  };
}, []);

// 发送消息
const sendMessage = (action: string) => {
  wsManager.send({ action }, 'commands');
};
```

**优势：**
- ✅ 自动重连（指数退避）
- ✅ 心跳检测
- ✅ 主题路由
- ✅ 简洁的 API

#### WSManager 高级用法

```typescript
import { WSManager } from '@/core/websocket';

// 创建单例实例
export const digitalTwinWS = new WSManager({
  url: 'ws://localhost:8001/ws/digital-twin',
  protocols: ['v1'],
  reconnect: {
    enabled: true,
    maxAttempts: 10,
    delay: 2000,
  },
  heartbeat: {
    enabled: true,
    interval: 30000,
    message: 'ping',
  },
});

// 监听连接状态变化
digitalTwinWS.onConnection((event) => {
  console.log('WebSocket connected:', event);
  // 连接建立后订阅所有需要的主题
  digitalTwinWS.send({ action: 'subscribe', topics: ['grid-state', 'topology', 'alarms'] });
});

// 在多个组件中复用同一个 WebSocket 连接
// Component A
const unsubscribeA = digitalTwinWS.subscribe('grid-state', (data) => {
  console.log('Component A received:', data);
});

// Component B
const unsubscribeB = digitalTwinWS.subscribe('grid-state', (data) => {
  console.log('Component B received:', data);
});
```

---

## Store 迁移

### LLM Store 迁移

旧架构：一个 721 行的 `llmConfigStore.ts`

新架构：三个专注的 Store
- `providerStore.ts` (230 行) - Provider 管理
- `modelStore.ts` (250 行) - 模型缓存
- `configStore.ts` (200 行) - 运行时配置

#### 迁移方案 1: 使用 Legacy Adapter（零破坏性）

```typescript
// ✅ 方案 1 - 无需修改现有代码，使用 Legacy Adapter
import { useLLMConfigStore } from '@/features/llm/stores/legacyAdapter';

// 现有代码无需修改，接口保持不变
const { activeProvider, models, setProvider, fetchModels } = useLLMConfigStore();
```

这种方式适用于：
- 快速迁移，无破坏性变更
- 大量组件依赖旧接口
- 暂时没有时间重构

#### 迁移方案 2: 逐步迁移到新 Store（推荐）

**步骤 1: 分析依赖**

```bash
# 查找所有使用 llmConfigStore 的文件
grep -r "useLLMConfigStore" src/
```

**步骤 2: 识别使用的功能**

```typescript
// 旧代码分析
const {
  activeProvider,      // → providerStore
  models,              // → modelStore
  selectedModel,       // → modelStore
  config,              // → configStore
  setProvider,         // → providerStore
  fetchModels,         // → modelStore
  updateConfig,        // → configStore
} = useLLMConfigStore();
```

**步骤 3: 替换为新 Store**

```typescript
// ✅ 新代码 - 明确的职责分离
import { useProviderStore } from '@/features/llm/stores/providerStore';
import { useModelStore } from '@/features/llm/stores/modelStore';
import { useConfigStore } from '@/features/llm/stores/configStore';

// Provider 相关
const { activeProvider, setActiveProvider } = useProviderStore();

// Model 相关
const { models, selectedModel, fetchModels, selectModel } = useModelStore();

// Config 相关
const { getConfig, updateConfig } = useConfigStore();
const config = getConfig(activeProvider);
```

#### 对比示例：Provider 选择

```typescript
// ❌ 旧方式
import { useLLMConfigStore } from '@/stores/llmConfigStore';

function ProviderSelector() {
  const {
    providers,
    activeProvider,
    setProvider,
    validateProvider,
  } = useLLMConfigStore();

  const handleSelect = async (provider: string) => {
    const isValid = await validateProvider(provider);
    if (isValid) {
      setProvider(provider);
    }
  };

  return (
    <select value={activeProvider} onChange={(e) => handleSelect(e.target.value)}>
      {Object.keys(providers).map(id => (
        <option key={id} value={id}>{providers[id].name}</option>
      ))}
    </select>
  );
}
```

```typescript
// ✅ 新方式
import { useProviderStore } from '@/features/llm/stores/providerStore';

function ProviderSelector() {
  const {
    providers,
    activeProvider,
    setActiveProvider,
    validateProvider,
  } = useProviderStore();

  const handleSelect = async (provider: LLMProviderType) => {
    const isValid = await validateProvider(provider);
    if (isValid) {
      setActiveProvider(provider);
    }
  };

  return (
    <select value={activeProvider} onChange={(e) => handleSelect(e.target.value as LLMProviderType)}>
      {Object.keys(providers).map(id => (
        <option key={id} value={id}>{providers[id].name}</option>
      ))}
    </select>
  );
}
```

#### 对比示例：Model 加载

```typescript
// ❌ 旧方式 - 无缓存，每次都重新获取
import { useLLMConfigStore } from '@/stores/llmConfigStore';

function ModelSelector() {
  const {
    activeProvider,
    models,
    selectedModel,
    fetchModels,
    selectModel,
  } = useLLMConfigStore();

  useEffect(() => {
    // 每次 provider 切换都重新获取 - 浪费资源
    fetchModels(activeProvider);
  }, [activeProvider]);

  return (
    <select value={selectedModel} onChange={(e) => selectModel(e.target.value)}>
      {models.map(m => (
        <option key={m.id} value={m.id}>{m.name}</option>
      ))}
    </select>
  );
}
```

```typescript
// ✅ 新方式 - 自动缓存，24小时 TTL
import { useProviderStore } from '@/features/llm/stores/providerStore';
import { useModelStore } from '@/features/llm/stores/modelStore';

function ModelSelector() {
  const { activeProvider } = useProviderStore();
  const {
    models,
    activeModel,
    fetchModels,
    selectModel,
    getCachedModels,
  } = useModelStore();

  useEffect(() => {
    // 如果有缓存且未过期，不会重新获取
    const cached = getCachedModels(activeProvider);
    if (!cached) {
      fetchModels(activeProvider);
    }
  }, [activeProvider]);

  const providerModels = models[activeProvider] || [];

  return (
    <select value={activeModel} onChange={(e) => selectModel(e.target.value)}>
      {providerModels.map(m => (
        <option key={m.id} value={m.id}>{m.displayName}</option>
      ))}
    </select>
  );
}
```

#### 对比示例：Config 管理

```typescript
// ❌ 旧方式 - 配置和 provider 混在一起
import { useLLMConfigStore } from '@/stores/llmConfigStore';

function ConfigPanel() {
  const {
    activeProvider,
    config,
    updateConfig,
  } = useLLMConfigStore();

  return (
    <div>
      <label>Temperature</label>
      <input
        type="number"
        value={config.temperature}
        onChange={(e) => updateConfig({ temperature: parseFloat(e.target.value) })}
        min={0}
        max={2}
        step={0.1}
      />
    </div>
  );
}
```

```typescript
// ✅ 新方式 - 配置独立管理，带验证
import { useProviderStore } from '@/features/llm/stores/providerStore';
import { useConfigStore } from '@/features/llm/stores/configStore';

function ConfigPanel() {
  const { activeProvider } = useProviderStore();
  const { getConfig, updateConfig, validateConfig } = useConfigStore();

  const config = getConfig(activeProvider);

  const handleChange = (key: string, value: number) => {
    // 验证配置
    const validation = validateConfig({ [key]: value });
    if (!validation.valid) {
      alert(validation.errors.join('\n'));
      return;
    }

    updateConfig(activeProvider, { [key]: value });
  };

  return (
    <div>
      <label>Temperature ({CONFIG_CONSTRAINTS.temperature.min} - {CONFIG_CONSTRAINTS.temperature.max})</label>
      <input
        type="number"
        value={config.temperature}
        onChange={(e) => handleChange('temperature', parseFloat(e.target.value))}
        min={CONFIG_CONSTRAINTS.temperature.min}
        max={CONFIG_CONSTRAINTS.temperature.max}
        step={CONFIG_CONSTRAINTS.temperature.step}
      />
    </div>
  );
}
```

---

### Agent Store 迁移

旧架构：一个 484 行的 `agentStore.ts`

新架构：三个专注的 Store
- `executionStore.ts` (200 行) - 执行跟踪
- `taskStore.ts` (150 行) - 任务管理
- `feedbackStore.ts` (180 行) - RLHF 反馈

#### 对比示例：Agent 执行

```typescript
// ❌ 旧方式
import { useAgentStore } from '@/stores/agentStore';

function AgentExecutor() {
  const {
    executions,
    startExecution,
    updateExecution,
    completeExecution,
  } = useAgentStore();

  const handleExecute = async (agentId: string) => {
    const execId = startExecution(agentId);

    try {
      // 执行逻辑...
      completeExecution(execId, result);
    } catch (error) {
      updateExecution(execId, { error: error.message });
    }
  };

  return (
    <div>
      {executions.map(exec => (
        <ExecutionCard key={exec.id} execution={exec} />
      ))}
    </div>
  );
}
```

```typescript
// ✅ 新方式 - 职责分离 + EventBus 集成
import { useExecutionStore } from '@/features/agent/stores/executionStore';
import { useTaskStore } from '@/features/agent/stores/taskStore';
import { useFeedbackStore } from '@/features/agent/stores/feedbackStore';
import { eventBus, EventTopics } from '@/core/events';

function AgentExecutor() {
  const {
    executions,
    startExecution,
    updateExecution,
    completeExecution,
    failExecution,
  } = useExecutionStore();

  const { createTask, updateTask } = useTaskStore();
  const { submitRating } = useFeedbackStore();

  const handleExecute = async (agentId: string) => {
    // 启动执行 - 自动发布 AGENT_EXECUTION_STARTED 事件
    const execId = startExecution(agentId, { source: 'manual' });

    try {
      // 创建任务
      const taskId = createTask(execId, {
        name: '分析电网拓扑',
        order: 1,
      });

      // 执行任务...
      updateTask(taskId, { status: 'running', progress: 50 });

      // 完成执行 - 自动发布 AGENT_EXECUTION_COMPLETED 事件
      completeExecution(execId, result);

      // 收集用户反馈
      submitRating(execId, 5, '执行成功');
    } catch (error) {
      failExecution(execId, error.message);
    }
  };

  // 监听执行事件
  useEffect(() => {
    const unsubscribe = eventBus.subscribe(
      EventTopics.AGENT_EXECUTION_COMPLETED,
      ({ executionId, result }) => {
        console.log(`Execution ${executionId} completed:`, result);
        // 触发 UI 更新、通知等
      }
    );

    return unsubscribe;
  }, []);

  return (
    <div>
      {Object.values(executions).map(exec => (
        <ExecutionCard key={exec.id} execution={exec} />
      ))}
    </div>
  );
}
```

---

## 聊天系统迁移

### Provider 结构简化

#### 旧方式：嵌套 Provider

```typescript
// ❌ 旧方式 - App.tsx 中嵌套多个 Provider
import { BrowserRouter } from 'react-router-dom';
import { ChatProvider } from '@/components/Chat/ChatProvider';
import { PlatformChatProvider } from '@/components/Chat/PlatformChatProvider';

function App() {
  return (
    <BrowserRouter>
      <ChatProvider>
        <PlatformChatProvider enabledPlatforms={['gmcp', 'isdp', 'fcds']}>
          <Routes>
            {/* ... routes */}
          </Routes>
          <GlobalChatSidebar />
          <ChatToggleButton />
        </PlatformChatProvider>
      </ChatProvider>
    </BrowserRouter>
  );
}
```

#### 新方式：统一 AppProviders

```typescript
// ✅ 新方式 - 使用统一的 AppProviders
import { BrowserRouter } from 'react-router-dom';
import { AppProviders } from '@/features/chat/components/AppProviders';

function App() {
  return (
    <BrowserRouter>
      <AppProviders>
        <Routes>
          {/* ... routes */}
        </Routes>
        <GlobalChatSidebar />
        <ChatToggleButton />
      </AppProviders>
    </BrowserRouter>
  );
}
```

### 流式响应迁移

#### 旧方式：组件内实现 SSE

```typescript
// ❌ 旧方式 - 每个组件自己处理流式响应
const [streaming, setStreaming] = useState(false);
const [content, setContent] = useState('');

const sendMessage = async (message: string) => {
  setStreaming(true);
  setContent('');

  try {
    const response = await fetch('/api/isdp/llm/v1/chat/completions', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        messages: [{ role: 'user', content: message }],
        stream: true,
      }),
    });

    const reader = response.body.getReader();
    const decoder = new TextDecoder();

    while (true) {
      const { done, value } = await reader.read();
      if (done) break;

      const text = decoder.decode(value);
      const lines = text.split('\n');

      for (const line of lines) {
        if (!line.startsWith('data: ')) continue;
        const data = line.slice(6).trim();
        if (!data || data === '[DONE]') continue;

        try {
          const parsed = JSON.parse(data);
          const chunk = parsed.choices?.[0]?.delta?.content;
          if (chunk) {
            setContent(prev => prev + chunk);
          }
        } catch (e) {
          console.error('Parse error:', e);
        }
      }
    }
  } finally {
    setStreaming(false);
  }
};
```

#### 新方式：使用 StreamingService

```typescript
// ✅ 新方式 - 使用统一的 StreamingService
import { streamingService } from '@/features/chat/services/StreamingService';
import { eventBus, EventTopics } from '@/core/events';

const [streaming, setStreaming] = useState(false);
const [content, setContent] = useState('');

const sendMessage = async (message: string) => {
  setStreaming(true);
  setContent('');

  await streamingService.streamChat({
    messages: [{ role: 'user', content: message }],
    model: 'qwen2.5-72b',
    provider: 'ollama',

    onChunk: (chunk) => {
      setContent(prev => prev + chunk);
    },

    onComplete: (metadata) => {
      console.log('Stream completed:', metadata);
      setStreaming(false);
    },

    onError: (error) => {
      console.error('Stream error:', error);
      setStreaming(false);
    },
  });
};

// 监听流式事件 (可选)
useEffect(() => {
  const unsubscribe = eventBus.subscribe(
    EventTopics.CHAT_STREAMING_CHUNK,
    ({ streamId, content }) => {
      console.log(`Stream ${streamId}:`, content);
    }
  );

  return unsubscribe;
}, []);

// 取消流式响应
const cancelStream = () => {
  streamingService.cancelAllStreams();
  setStreaming(false);
};
```

---

## 平台适配器使用

### 快速接入新服务

#### 旧方式：分散的 API 调用

```typescript
// ❌ 旧方式 - 每个组件自己调用 API
const fetchDataSources = async () => {
  const response = await fetch('/api/gmcp/data-ingestion/v1/sources');
  return response.json();
};

const fetchTopology = async (gridId: string) => {
  const response = await fetch(`/api/gmcp/topology/v1/grid/${gridId}`);
  return response.json();
};

const createSchedule = async (params: any) => {
  const response = await fetch('/api/isdp/scheduling/v1/schedule', {
    method: 'POST',
    body: JSON.stringify(params),
  });
  return response.json();
};
```

#### 新方式：使用平台适配器

```typescript
// ✅ 新方式 - 统一的适配器接口
import {
  gmcpAdapter,
  isdpAdapter,
  fcdsAdapter,
  initializeAdapters,
} from '@/core/adapters';

// 初始化所有适配器 (在 App 启动时)
useEffect(() => {
  initializeAdapters();
}, []);

// GMCP - 电网多模态认知平台
const fetchDataSources = async () => {
  return await gmcpAdapter.getDataSources();
};

const fetchTopology = async (gridId: string) => {
  return await gmcpAdapter.getTopology(gridId);
};

// ISDP - 智能调度决策平台
const createSchedule = async (params: ScheduleParams) => {
  return await isdpAdapter.createSchedule(params);
};

// FCDS - 故障协同处置系统
const diagnoseFault = async (alarmId: string) => {
  return await fcdsAdapter.diagnoseFault({ alarmId });
};
```

### 添加新平台适配器

```typescript
// 1. 创建新适配器类
import { BaseAdapter, AdapterConfig, AdapterOptions } from '@/core/adapters/BaseAdapter';

export class MyPlatformAdapter extends BaseAdapter {
  constructor(config: AdapterConfig, options: AdapterOptions) {
    super(
      {
        ...config,
        baseURL: config.baseURL || '/api/myplatform',
      },
      options
    );
  }

  async initialize(): Promise<void> {
    console.log('[MyPlatformAdapter] Initializing...');
    // 初始化逻辑
  }

  dispose(): void {
    console.log('[MyPlatformAdapter] Disposing...');
    // 清理资源
  }

  async healthCheck(): Promise<boolean> {
    try {
      await this.httpClient.get(`${this.config.baseURL}/health`);
      return true;
    } catch {
      return false;
    }
  }

  getName(): string {
    return 'MyPlatform';
  }

  // 添加平台特定方法
  async getResource(id: string) {
    return this.httpClient.get(`${this.config.baseURL}/resources/${id}`);
  }
}

// 2. 在 adapters/index.ts 中注册
import { MyPlatformAdapter } from './MyPlatformAdapter';

export const myPlatformAdapter = new MyPlatformAdapter({}, adapterOptions);

// 3. 更新初始化函数
export async function initializeAdapters(): Promise<void> {
  await Promise.allSettled([
    gmcpAdapter.initialize(),
    isdpAdapter.initialize(),
    fcdsAdapter.initialize(),
    myPlatformAdapter.initialize(), // 添加新适配器
  ]);
}
```

---

## 常见问题

### Q1: 迁移后性能会变差吗？

**A:** 不会，反而会更好。

- **模型缓存**: 新的 `modelStore` 实现 24h TTL 缓存，避免重复请求
- **HTTP 拦截器**: 自动重试和错误处理提升可靠性
- **WebSocket 复用**: WSManager 允许多个组件共享同一连接
- **EventBus**: 极轻量的发布订阅实现，几乎零开销

### Q2: 必须一次性迁移所有组件吗？

**A:** 不需要，推荐渐进式迁移。

1. **使用 Legacy Adapter**: 现有组件无需修改，直接使用
2. **新组件优先**: 新功能开发直接使用新架构
3. **逐步重构**: 核心组件逐个迁移，低优先级组件可以保持现状
4. **移除 Legacy**: 等所有组件迁移完成后再移除 Legacy Adapter

### Q3: EventBus 会导致代码难以追踪吗？

**A:** 不会，反而更易于调试。

- **事件历史**: `eventBus.getHistory()` 可查看所有事件
- **明确的事件主题**: 使用 `EventTopics` 常量，IDE 可以跳转
- **TypeScript 类型**: Payload 有明确的类型定义
- **调试工具**: 可以在 DevTools 中查看事件流

```typescript
// 调试技巧
import { eventBus } from '@/core/events';

// 1. 查看所有事件历史
console.log('Event history:', eventBus.getHistory());

// 2. 查看特定主题的历史
console.log('LLM events:', eventBus.getHistory(EventTopics.LLM_PROVIDER_CHANGED));

// 3. 添加全局事件监听器用于调试
if (import.meta.env.DEV) {
  Object.values(EventTopics).forEach(topic => {
    eventBus.subscribe(topic, (payload) => {
      console.log(`[EventBus] ${topic}:`, payload);
    });
  });
}
```

### Q4: HttpClient 的拦截器链会影响性能吗？

**A:** 影响极小，收益巨大。

- 拦截器执行是同步的，耗时 < 1ms
- 避免重复的认证、错误处理代码
- 自动重试减少手动处理失败的成本
- 统一的日志和监控

### Q5: WebSocket 重连会不会丢失消息？

**A:** WSManager 提供可靠的重连机制。

- **心跳检测**: 及时发现连接断开
- **自动重连**: 指数退避策略避免雪崩
- **重连后重新订阅**: 确保不丢失消息
- **状态同步**: 重连后可以请求最新状态

```typescript
// 推荐模式: 重连后同步状态
const ws = new WSManager({ url: 'ws://...' });

ws.onConnection(async () => {
  console.log('WebSocket connected, syncing state...');

  // 重连后重新订阅
  ws.send({ action: 'subscribe', topics: ['grid-state', 'topology'] });

  // 请求最新状态
  const latestState = await gmcpAdapter.getDigitalTwinState();
  updateLocalState(latestState);
});
```

### Q6: 如何测试使用 EventBus 的组件？

**A:** Mock EventBus 即可。

```typescript
// 测试示例
import { render, screen } from '@testing-library/react';
import { eventBus, EventTopics } from '@/core/events';
import MyComponent from './MyComponent';

// Mock EventBus
vi.mock('@/core/events', () => ({
  eventBus: {
    subscribe: vi.fn(),
    publish: vi.fn(),
  },
  EventTopics: {
    LLM_PROVIDER_CHANGED: 'llm:provider:changed',
  },
}));

test('should subscribe to provider changes', () => {
  render(<MyComponent />);

  expect(eventBus.subscribe).toHaveBeenCalledWith(
    EventTopics.LLM_PROVIDER_CHANGED,
    expect.any(Function)
  );
});

test('should handle provider change event', () => {
  render(<MyComponent />);

  // 获取订阅的 handler
  const handler = (eventBus.subscribe as any).mock.calls[0][1];

  // 模拟事件触发
  handler({ providerId: 'openai' });

  // 验证 UI 更新
  expect(screen.getByText(/openai/i)).toBeInTheDocument();
});
```

---

## 迁移检查清单

### 组件迁移检查清单

每迁移一个组件，使用此清单验证：

- [ ] **导入语句**
  - [ ] 替换 `@/stores/*` 为 `@/features/*/stores/*`
  - [ ] 添加 `@/core/http`, `@/core/events` 等基础设施导入

- [ ] **Store 使用**
  - [ ] 使用新 Store (providerStore, modelStore, configStore)
  - [ ] 或使用 Legacy Adapter (`@/features/llm/stores/legacyAdapter`)

- [ ] **API 调用**
  - [ ] 替换 `fetch` 为 `httpClient.get/post/put/delete`
  - [ ] 或使用平台适配器 (`gmcpAdapter`, `isdpAdapter`, `fcdsAdapter`)

- [ ] **WebSocket**
  - [ ] 替换手动 WebSocket 为 `WSManager`
  - [ ] 确保在 `useEffect` 中正确清理订阅

- [ ] **跨模块通信**
  - [ ] 替换直接 Store 导入为 `eventBus.publish/subscribe`
  - [ ] 确保 `unsubscribe` 在组件卸载时调用

- [ ] **类型安全**
  - [ ] 添加 TypeScript 类型注解
  - [ ] 使用 `EventTopics` 常量而非字符串

- [ ] **错误处理**
  - [ ] 移除重复的 try-catch (HttpClient 已处理)
  - [ ] 添加业务逻辑相关的错误处理

- [ ] **测试**
  - [ ] 单元测试通过
  - [ ] 集成测试通过
  - [ ] 手动测试功能正常

### 全局检查清单

- [ ] **基础设施初始化**
  - [ ] `App.tsx` 使用 `AppProviders`
  - [ ] 调用 `initializeAdapters()` 初始化平台适配器

- [ ] **构建验证**
  - [ ] `npm run build` 成功
  - [ ] 无 TypeScript 类型错误
  - [ ] 无 ESLint 警告

- [ ] **性能验证**
  - [ ] Bundle size 无显著增加
  - [ ] 页面加载速度无退化
  - [ ] WebSocket 连接稳定

- [ ] **文档更新**
  - [ ] README.md 更新
  - [ ] 组件文档更新
  - [ ] API 文档更新

---

## 总结

### 迁移收益

| 方面 | 改进 |
|------|------|
| **代码组织** | 按功能域组织，清晰的模块边界 |
| **可维护性** | Store < 300 行，单一职责 |
| **可扩展性** | 适配器模式，快速接入新平台 |
| **可测试性** | 解耦设计，易于 mock 和单元测试 |
| **开发体验** | 统一基础设施，减少重复代码 |
| **性能** | 模型缓存、连接复用、自动重试 |

### 推荐迁移顺序

1. **Phase 0: 准备阶段** (1周)
   - 学习新架构
   - 阅读文档
   - 运行示例代码

2. **Phase 1: 新功能优先** (2周)
   - 所有新功能使用新架构
   - 积累实战经验

3. **Phase 2: 核心组件** (4周)
   - 迁移核心业务组件
   - 高频使用的组件优先

4. **Phase 3: 工具组件** (2周)
   - 迁移工具类、辅助组件
   - 低风险组件

5. **Phase 4: 清理阶段** (1周)
   - 移除 Legacy Adapter
   - 清理旧代码
   - 更新文档

### 需要帮助？

- 查看 [IMPLEMENTATION_COMPLETE.md](./IMPLEMENTATION_COMPLETE.md) 了解详细实现
- 参考 `src/core/`, `src/features/` 中的代码示例
- 在团队会议中提出问题

---

**Happy Migrating! 🚀**
