# Frontend Agent Integration Guide

本指南介绍如何在前端集成多智能体系统。

## 概述

多智能体系统前端集成包括以下组件：

1. **Hooks** - 状态管理和 WebSocket 通信
2. **Store** - Zustand 状态存储
3. **Generative UI** - 动态生成的 UI 组件
4. **Chat Extension** - 聊天界面扩展

## 快速开始

### 1. 启用 Agent 模式

```tsx
import { AgentModeWrapper } from '@/components/Chat/AgentModeWrapper';

function ChatWorkspace() {
  const [agentMode, setAgentMode] = useState(false);

  return (
    <AgentModeWrapper
      agentMode={agentMode}
      onToggleAgentMode={setAgentMode}
      autoConnect={true}
    >
      {/* 你的聊天组件 */}
    </AgentModeWrapper>
  );
}
```

### 2. 使用 Agent Store

```tsx
import { useAgentStore, useAgentInteraction } from '@/stores/agentStore';

function AgentStatus() {
  const { phase, isProcessing, intervention } = useAgentInteraction();

  return (
    <div>
      <span>Phase: {phase}</span>
      {isProcessing && <Spinner />}
      {intervention && <InterventionAlert />}
    </div>
  );
}
```

### 3. 显示 Generative UI

```tsx
import { AgentUIRenderer, type GenerativeUIEvent } from '@/components/GenerativeUI';

function MessageWithUI({ uiEvent }: { uiEvent: GenerativeUIEvent }) {
  return (
    <AgentUIRenderer
      event={uiEvent}
      onAction={(action, payload) => {
        console.log('UI Action:', action, payload);
      }}
    />
  );
}
```

## 核心组件

### useAgentStream Hook

管理 WebSocket 连接和事件流。

```tsx
const {
  connectionState,  // 'disconnected' | 'connecting' | 'connected' | 'error'
  sessionId,        // 当前会话 ID
  events,           // 事件缓冲区
  error,            // 最近的错误
  connect,          // 建立连接
  disconnect,       // 断开连接
  sendMessage,      // 发送用户消息
  submitIntervention, // 提交人工干预响应
  cancelStream,     // 取消当前流
  clearEvents,      // 清空事件缓冲区
} = useAgentStream({
  autoConnect: true,
  maxRetries: 5,
  retryDelay: 1000,
  heartbeatInterval: 30000,
});
```

### useAgentIntervention Hook

管理人工干预请求和超时。

```tsx
const {
  intervention,         // 当前干预请求
  hasPendingIntervention, // 是否有待处理的干预
  remainingTime,        // 剩余超时时间（秒）
  isTimedOut,           // 是否已超时
  submitResponse,       // 提交响应
  dismiss,              // 忽略干预
  reset,                // 重置状态
} = useAgentIntervention({
  defaultTimeout: 300,  // 5 分钟
  onTimeout: (id) => console.warn(`Intervention ${id} timed out`),
});
```

### Agent Store State

```typescript
interface AgentState {
  // 交互状态
  phase: SupervisorPhase;  // 当前阶段
  messages: AgentMessage[];  // 消息历史
  intervention: InterventionRequest | null;  // 干预请求
  todoProgress: { completed: number; total: number; items: TodoItem[] } | null;
  agentExecutions: Record<string, AgentExecInfo>;  // 子 Agent 执行状态

  // Actions
  setAgentPhase(phase: SupervisorPhase): void;
  addAgentMessage(msg: Omit<AgentMessage, 'id' | 'timestamp'>): void;
  setIntervention(intervention: InterventionRequest | null): void;
  clearIntervention(): void;
  // ...
}
```

## Generative UI 组件

### DiagnosisCard

显示故障诊断结果。

```tsx
<DiagnosisCard
  id="diag-001"
  summary="主变压器T1疑似绝缘故障"
  confidence={0.85}
  faultType="insulation_failure"
  evidence={[
    { id: '1', type: 'alarm', description: '油温异常', source: 'SCADA' },
    { id: '2', type: 'measurement', description: '介损增大', source: 'PMS' },
  ]}
  affectedEquipment={[
    { id: 'T1', name: '主变T1', type: 'transformer', status: 'fault' },
  ]}
  onEquipmentHover={(id) => highlightOnMap(id)}
/>
```

### SolutionComparison

对比多个解决方案。

```tsx
<SolutionComparison
  solutions={[
    {
      id: 'sol-1',
      name: '方案A: 紧急停运',
      description: '立即停运主变进行检修',
      scores: { safety: 0.95, feasibility: 0.8, cost: 0.3, timeliness: 0.9 },
      isRecommended: true,
    },
    {
      id: 'sol-2',
      name: '方案B: 负荷转移',
      description: '转移负荷后再停运',
      scores: { safety: 0.85, feasibility: 0.9, cost: 0.5, timeliness: 0.6 },
    },
  ]}
  onSelect={(id) => selectSolution(id)}
  weights={{ safety: 0.3, feasibility: 0.3, cost: 0.2, timeliness: 0.2 }}
/>
```

### KnowledgeGraph

显示知识图谱。

```tsx
<KnowledgeGraph
  nodes={[
    { id: 'T1', label: '主变T1', type: 'equipment' },
    { id: 'F1', label: '绝缘故障', type: 'fault' },
    { id: 'R1', label: 'DL/T 596', type: 'regulation' },
  ]}
  edges={[
    { id: 'e1', source: 'T1', target: 'F1', label: 'has_fault' },
    { id: 'e2', source: 'F1', target: 'R1', label: 'references' },
  ]}
  highlightPath={['T1', 'F1']}
  onNodeClick={(id) => showNodeDetail(id)}
/>
```

### HumanConfirmation

人工确认对话框。

```tsx
<HumanConfirmation
  id="int-001"
  title="确认停运方案"
  description="系统建议立即停运主变T1进行检修"
  options={[
    { id: 'approve', label: '批准执行', isRecommended: true },
    { id: 'modify', label: '修改方案' },
    { id: 'reject', label: '拒绝', isDestructive: true },
  ]}
  urgency="high"
  timeout={300}
  onSelect={(option, comment) => handleDecision(option, comment)}
/>
```

## 事件类型

WebSocket 流支持以下事件类型：

| 事件类型 | 说明 |
|---------|------|
| `connected` | 连接成功，包含 session_id |
| `text` | 文本消息，来自 Agent |
| `tool_call` | Agent 调用工具 |
| `tool_result` | 工具执行结果 |
| `ui` | Generative UI 组件 |
| `intervention` | 人工干预请求 |
| `intervention_resolved` | 干预已解决 |
| `progress` | 阶段更新 |
| `error` | 错误 |
| `done` | 执行完成 |
| `cancelled` | 执行已取消 |
| `heartbeat` | 心跳 |

## 阶段 (Phase)

Supervisor 执行阶段：

| 阶段 | 说明 |
|------|------|
| `idle` | 空闲 |
| `analyzing` | 分析中 |
| `dispatching` | 分派中 |
| `executing` | 执行中 |
| `waiting_human` | 等待人工 |
| `aggregating` | 聚合中 |
| `completed` | 已完成 |
| `failed` | 已失败 |
| `cancelled` | 已取消 |

## 最佳实践

### 1. 错误处理

```tsx
const { error } = useAgentStream();

useEffect(() => {
  if (error) {
    toast.error(`Agent 错误: ${error.message}`);
  }
}, [error]);
```

### 2. 连接重试

Hook 内置了指数退避重试机制，但你可以监听连接状态手动处理：

```tsx
const { connectionState, connect } = useAgentStream();

if (connectionState === 'error') {
  return (
    <div>
      <p>连接失败</p>
      <button onClick={connect}>重新连接</button>
    </div>
  );
}
```

### 3. 取消执行

```tsx
const { cancelStream } = useAgentStream();
const { phase } = useAgentInteraction();

const canCancel = ['analyzing', 'dispatching', 'executing'].includes(phase);

<button
  onClick={cancelStream}
  disabled={!canCancel}
>
  取消执行
</button>
```

### 4. 干预超时处理

```tsx
const { intervention, remainingTime, isTimedOut } = useAgentIntervention({
  onTimeout: (id) => {
    // 超时后自动选择默认选项
    submitResponse('default', '超时自动选择');
  },
});

{intervention && remainingTime && remainingTime < 60 && (
  <span className="text-red-500">
    即将超时: {remainingTime}秒
  </span>
)}
```

## 调试

开启调试日志：

```tsx
// 在 AgentProvider 中
<AgentProvider
  onComplete={(result) => console.log('Agent completed:', result)}
  onError={(error) => console.error('Agent error:', error)}
  onInterventionRequest={(int) => console.log('Intervention:', int)}
>
```

查看 WebSocket 消息（浏览器开发者工具）：

1. 打开 Network 面板
2. 筛选 WS
3. 点击 `/api/v1/agent/stream` 连接
4. 查看 Messages 标签
