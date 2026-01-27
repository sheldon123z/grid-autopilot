# WebSocket 集成指南

本指南面向前端开发者，介绍如何在 Grid AutoPilot 前端项目中集成 WebSocket 实时通知功能。

## 快速开始

### 1. 启用通知提供者

在应用入口处包裹 `NotificationProvider`：

```tsx
// App.tsx
import { NotificationProvider } from '@/components/notifications/NotificationProvider';
import { NotificationToastContainer } from '@/components/notifications/NotificationToast';
import { DegradedModeBanner } from '@/components/notifications/ConnectionStatus';

function App() {
  return (
    <NotificationProvider>
      {/* 显示降级模式横幅（可选） */}
      <DegradedModeBanner />

      {/* 显示通知 Toast（可选） */}
      <NotificationToastContainer />

      {/* 你的应用内容 */}
      <Routes>
        {/* ... */}
      </Routes>
    </NotificationProvider>
  );
}
```

### 2. 监听执行更新

使用 `useNotificationContext` 获取连接状态和控制方法：

```tsx
import { useNotificationContext } from '@/components/notifications/NotificationProvider';

function TaskProgress() {
  const { connectionState, isPolling, syncNow } = useNotificationContext();

  return (
    <div>
      <span>连接状态: {connectionState}</span>
      {isPolling && <span>（轮询模式）</span>}
      <button onClick={syncNow}>手动同步</button>
    </div>
  );
}
```

### 3. 自动更新执行列表

执行更新会自动同步到 `executionStore`：

```tsx
import { useExecutionStore } from '@/stores/executionStore';

function ExecutionList() {
  const executions = useExecutionStore((state) => state.executions);
  const loadExecutions = useExecutionStore((state) => state.loadExecutions);

  useEffect(() => {
    loadExecutions(); // 初始加载
  }, []);

  // executions 会通过 WebSocket 自动更新
  return (
    <ul>
      {executions.map(exec => (
        <li key={exec.execution_id}>
          {exec.title} - {exec.status} ({exec.progress?.percentage}%)
        </li>
      ))}
    </ul>
  );
}
```

## 核心组件

### NotificationProvider

通知系统的根组件，管理 WebSocket 连接和状态。

**Props:**

| 属性 | 类型 | 默认值 | 说明 |
|-----|------|-------|------|
| wsUrl | string | 从环境变量 | WebSocket 端点 URL |
| pollingInterval | number | 60000 | 降级模式轮询间隔（毫秒） |
| children | ReactNode | - | 子组件 |

**Context 值:**

```typescript
interface NotificationContextValue {
  connectionState: ConnectionState;  // 'connected' | 'connecting' | 'disconnected' | 'degraded'
  isConnected: boolean;              // 是否已连接
  isDegraded: boolean;               // 是否处于降级模式
  isPolling: boolean;                // 是否正在轮询
  subscribe: (executionIds: string[]) => void;  // 订阅特定执行
  unsubscribe: () => void;           // 取消订阅过滤
  syncNow: () => Promise<void>;      // 立即同步数据
  lastError: string | null;          // 最后一次错误信息
  clearError: () => void;            // 清除错误信息
}
```

### ConnectionStatus

显示连接状态的小组件。

**用法:**

```tsx
import { ConnectionStatus } from '@/components/notifications/ConnectionStatus';

// 紧凑模式（只显示指示点）
<ConnectionStatus compact />

// 带标签
<ConnectionStatus showLabel />

// 自定义点击处理
<ConnectionStatus onClick={() => console.log('clicked')} />
```

**Props:**

| 属性 | 类型 | 默认值 | 说明 |
|-----|------|-------|------|
| compact | boolean | false | 紧凑模式 |
| showLabel | boolean | false | 显示文字标签 |
| className | string | - | 自定义 CSS 类 |
| onClick | () => void | syncNow | 点击处理函数 |

### DegradedModeBanner

降级模式警告横幅。

**用法:**

```tsx
import { DegradedModeBanner } from '@/components/notifications/ConnectionStatus';

// 放在页面顶部
<DegradedModeBanner />
```

### NotificationToastContainer

执行完成时的 Toast 通知。

**用法:**

```tsx
import { NotificationToastContainer } from '@/components/notifications/NotificationToast';

// 放在应用根部
<NotificationToastContainer
  maxVisible={3}           // 最多显示数量
  duration={5000}          // 自动关闭延迟（毫秒）
  position="top-right"     // 位置
/>
```

**Props:**

| 属性 | 类型 | 默认值 | 说明 |
|-----|------|-------|------|
| maxVisible | number | 3 | 最多同时显示的通知数 |
| duration | number | 5000 | 自动关闭延迟（毫秒） |
| position | string | 'top-right' | 位置：'top-right' | 'top-left' | 'bottom-right' | 'bottom-left' |

## 核心 Hooks

### useNotifications

底层通知管理 Hook。

```typescript
const {
  connectionState,  // 连接状态
  isPolling,        // 是否轮询中
  subscribe,        // 订阅函数
  unsubscribe,      // 取消订阅函数
  syncNow,          // 同步函数
  ping,             // 发送心跳
} = useNotifications({
  wsUrl: 'wss://...',
  pollingInterval: 60000,
  onMessage: (msg) => console.log('收到消息', msg),
  onStateChange: (state) => console.log('状态变化', state),
});
```

### useWebSocket

通用 WebSocket Hook。

```typescript
const {
  state,           // 'connecting' | 'connected' | 'disconnected' | 'degraded'
  send,            // 发送消息
  close,           // 关闭连接
  reconnect,       // 手动重连
} = useWebSocket({
  url: 'wss://...',
  onMessage: (data) => console.log(data),
  onOpen: () => console.log('已连接'),
  onClose: (event) => console.log('已断开', event.code),
  onError: (error) => console.error(error),
  reconnectAttempts: 5,
  reconnectInterval: 1000,
  heartbeatInterval: 30000,
});
```

## 状态管理集成

### executionStore

执行状态存储，自动与 WebSocket 同步：

```typescript
interface ExecutionStore {
  // 状态
  executions: ExecutionSummary[];
  notifications: NotificationItem[];
  loading: boolean;
  error: string | null;

  // 动作
  loadExecutions: () => Promise<void>;
  updateExecution: (id: string, data: Partial<ExecutionSummary>) => void;
  addNotification: (notification: NotificationItem) => void;
  markNotificationRead: (id: string) => void;
}
```

**使用示例:**

```tsx
import { useExecutionStore } from '@/stores/executionStore';

function TaskCenter() {
  const {
    executions,
    notifications,
    loading,
    loadExecutions,
    markNotificationRead
  } = useExecutionStore();

  useEffect(() => {
    loadExecutions();
  }, []);

  const unreadCount = notifications.filter(n => !n.read).length;

  return (
    <div>
      <h2>任务中心 ({unreadCount} 条未读通知)</h2>
      {loading ? (
        <Spinner />
      ) : (
        <ExecutionTable data={executions} />
      )}
    </div>
  );
}
```

## 订阅过滤

### 订阅特定执行

当只关心特定执行时，使用订阅过滤减少不必要的消息：

```tsx
function ExecutionDetail({ executionId }) {
  const { subscribe, unsubscribe } = useNotificationContext();

  useEffect(() => {
    // 只接收这个执行的更新
    subscribe([executionId]);

    return () => {
      // 离开页面时恢复接收所有
      unsubscribe();
    };
  }, [executionId]);

  // ...
}
```

### 订阅多个执行

```tsx
function ExecutionBatchView({ executionIds }) {
  const { subscribe } = useNotificationContext();

  useEffect(() => {
    subscribe(executionIds);
  }, [executionIds]);

  // ...
}
```

## 错误处理

### 连接错误

```tsx
function ConnectionErrorHandler() {
  const { connectionState, lastError, clearError, syncNow } = useNotificationContext();

  if (connectionState === 'disconnected' && lastError) {
    return (
      <Alert variant="error">
        <p>连接失败: {lastError}</p>
        <Button onClick={syncNow}>重试</Button>
        <Button variant="ghost" onClick={clearError}>关闭</Button>
      </Alert>
    );
  }

  return null;
}
```

### 安全的 Context 访问

当组件可能在 Provider 外部渲染时：

```tsx
import { useNotificationContextSafe } from '@/components/notifications/NotificationProvider';

function OptionalStatusIndicator() {
  const context = useNotificationContextSafe();

  if (!context) {
    return null; // Provider 外部，不显示
  }

  return <ConnectionStatus connectionState={context.connectionState} />;
}
```

## 降级模式处理

### 检测降级状态

```tsx
function StatusIndicator() {
  const { isDegraded, isPolling, syncNow } = useNotificationContext();

  if (isDegraded) {
    return (
      <div className="bg-orange-100 p-2 rounded">
        <p>实时更新不可用，正在使用轮询模式</p>
        <Button size="sm" onClick={syncNow}>
          立即刷新
        </Button>
      </div>
    );
  }

  return <span className="text-green-500">● 实时连接</span>;
}
```

### 自定义轮询间隔

```tsx
<NotificationProvider pollingInterval={30000}>
  {/* 降级模式下每 30 秒轮询 */}
</NotificationProvider>
```

## 最佳实践

### 1. 只在需要时订阅

```tsx
// ✅ 好：只在详情页订阅特定执行
function ExecutionDetail({ id }) {
  const { subscribe, unsubscribe } = useNotificationContext();
  useEffect(() => {
    subscribe([id]);
    return () => unsubscribe();
  }, [id]);
}

// ❌ 差：在列表页仍然订阅特定执行
function ExecutionList() {
  // 列表页应该接收所有更新，不需要过滤
}
```

### 2. 处理组件卸载

```tsx
function ExecutionProgress({ id }) {
  const [execution, setExecution] = useState(null);

  useEffect(() => {
    let mounted = true;

    api.getExecution(id).then(data => {
      if (mounted) setExecution(data);
    });

    return () => { mounted = false; };
  }, [id]);
}
```

### 3. 优雅降级 UI

```tsx
function TaskCard({ execution }) {
  const { connectionState } = useNotificationContext();

  return (
    <Card>
      <h3>{execution.title}</h3>
      <Progress value={execution.progress?.percentage} />

      {connectionState !== 'connected' && (
        <span className="text-xs text-gray-500">
          数据可能不是最新的
        </span>
      )}
    </Card>
  );
}
```

### 4. 避免重复请求

```tsx
function ExecutionList() {
  const { syncNow } = useNotificationContext();
  const [syncing, setSyncing] = useState(false);

  const handleSync = async () => {
    if (syncing) return;

    setSyncing(true);
    try {
      await syncNow();
    } finally {
      setSyncing(false);
    }
  };

  return (
    <Button onClick={handleSync} disabled={syncing}>
      {syncing ? '同步中...' : '刷新'}
    </Button>
  );
}
```

## 调试

### 开发工具

在开发模式下，可以通过浏览器控制台查看 WebSocket 消息：

```javascript
// 在控制台执行
localStorage.setItem('DEBUG_WEBSOCKET', 'true');
```

### 连接状态日志

```tsx
function DebugPanel() {
  const context = useNotificationContext();

  useEffect(() => {
    console.log('WebSocket state:', context.connectionState);
  }, [context.connectionState]);

  return null;
}
```

## 常见问题

### Q: 为什么收不到通知？

1. 检查 JWT token 是否有效
2. 确认 `NotificationProvider` 已正确包裹应用
3. 查看浏览器网络面板中的 WebSocket 连接状态
4. 确认后端服务已启动且 NOTIFY 触发器已创建

### Q: 如何测试 WebSocket 功能？

参考 `frontend/src/components/notifications/__tests__/` 目录中的测试文件。

### Q: 降级模式下数据延迟多久？

默认轮询间隔为 60 秒。可以通过 `pollingInterval` prop 调整。

## 版本历史

| 版本 | 日期 | 变更 |
|-----|------|-----|
| 1.0.0 | 2026-01-27 | 初始版本 |
