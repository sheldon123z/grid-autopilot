# WebSocket 实时通知 API 文档

本文档描述了 ISDP Chat 服务的 WebSocket 实时通知 API，用于接收任务执行的实时进度更新。

## 概述

WebSocket 通知系统提供：
- 实时任务执行状态推送
- 多设备/多标签页同步
- 自动重连和降级机制
- 订阅过滤功能

## 连接端点

```
GET /api/v1/chat/ws/notifications?token=<JWT_ACCESS_TOKEN>
```

### 认证

通过查询参数传递 JWT access token 进行认证：

```javascript
const ws = new WebSocket(`wss://api.example.com/api/v1/chat/ws/notifications?token=${accessToken}`);
```

### 连接限制

- 每用户最多 5 个并发 WebSocket 连接
- 超出限制时，最旧的连接将被关闭（code: 4002）

## 消息格式

所有消息采用 JSON 格式。

### 服务端消息

#### 1. 连接成功 (connected)

```json
{
  "type": "connected",
  "payload": {
    "user_id": "user-uuid",
    "message": "WebSocket connection established"
  }
}
```

#### 2. 执行更新 (execution_update)

当任务状态或进度变化时发送：

```json
{
  "type": "execution_update",
  "payload": {
    "execution_id": "exec-uuid",
    "status": "running",
    "progress": 45.5,
    "title": "数据分析任务",
    "step_title": "正在处理数据...",
    "completed_at": null
  },
  "timestamp": "2026-01-27T10:30:00Z"
}
```

**status 可能值：**
- `pending` - 等待执行
- `running` - 执行中
- `paused` - 已暂停
- `completed` - 已完成
- `failed` - 执行失败
- `cancelled` - 已取消

#### 3. 执行完成 (execution_complete)

当任务完成（成功或失败）时发送：

```json
{
  "type": "execution_complete",
  "payload": {
    "execution_id": "exec-uuid",
    "status": "completed",
    "progress": 100,
    "title": "数据分析任务",
    "step_title": "完成",
    "completed_at": "2026-01-27T10:35:00Z"
  },
  "timestamp": "2026-01-27T10:35:00Z"
}
```

#### 4. 心跳 (ping/pong)

服务端每 30 秒发送心跳：

```json
{
  "type": "ping",
  "timestamp": "2026-01-27T10:30:00Z"
}
```

#### 5. 订阅确认 (subscribed/unsubscribed)

```json
{
  "type": "subscribed",
  "payload": {
    "execution_ids": ["exec-1", "exec-2"]
  }
}
```

```json
{
  "type": "unsubscribed",
  "payload": {
    "message": "Receiving all execution updates"
  }
}
```

#### 6. 错误消息 (error)

```json
{
  "type": "error",
  "payload": {
    "message": "Invalid JSON",
    "valid_types": ["ping", "subscribe", "unsubscribe"]
  }
}
```

### 客户端消息

#### 1. 心跳响应 (ping)

```json
{
  "type": "ping"
}
```

服务端响应：

```json
{
  "type": "pong"
}
```

#### 2. 订阅特定执行 (subscribe)

只接收指定执行的更新：

```json
{
  "type": "subscribe",
  "payload": {
    "execution_ids": ["exec-uuid-1", "exec-uuid-2"]
  }
}
```

#### 3. 取消订阅过滤 (unsubscribe)

恢复接收所有执行的更新：

```json
{
  "type": "unsubscribe"
}
```

## 关闭代码

| 代码 | 常量名 | 说明 |
|-----|-------|------|
| 1000 | NORMAL | 正常关闭 |
| 4001 | UNAUTHORIZED | 认证失败或 token 无效 |
| 4002 | CONNECTION_LIMIT | 超出用户连接限制 |
| 4003 | INVALID_MESSAGE | 无效的消息格式 |
| 4004 | HEARTBEAT_TIMEOUT | 心跳超时 |

## 前端集成示例

### React Hook 使用

```typescript
import { useNotifications } from '@/hooks/useNotifications';

function MyComponent() {
  const {
    connectionState,  // 'connected' | 'connecting' | 'disconnected' | 'degraded'
    isPolling,        // 降级模式下是否在轮询
    subscribe,        // 订阅特定执行
    unsubscribe,      // 取消订阅过滤
    syncNow,          // 手动同步数据
  } = useNotifications();

  // 订阅特定执行
  useEffect(() => {
    if (executionId) {
      subscribe([executionId]);
      return () => unsubscribe();
    }
  }, [executionId]);

  return (
    <div>
      <ConnectionStatus connectionState={connectionState} isPolling={isPolling} />
      {/* 其他组件 */}
    </div>
  );
}
```

### NotificationProvider 配置

```tsx
import { NotificationProvider } from '@/components/notifications/NotificationProvider';

function App() {
  return (
    <NotificationProvider
      wsUrl="wss://api.example.com/api/v1/chat/ws/notifications"
      pollingInterval={60000}  // 降级模式轮询间隔（毫秒）
    >
      <YourApp />
    </NotificationProvider>
  );
}
```

## 重连机制

### 指数退避策略

连接断开后自动重连，使用指数退避：

- 第 1 次重试: 1 秒后
- 第 2 次重试: 2 秒后
- 第 3 次重试: 4 秒后
- 第 4 次重试: 8 秒后
- 第 5 次重试: 16 秒后
- 最大重试次数: 5 次

### 降级模式

WebSocket 重连失败 5 次后进入降级模式：

1. 切换到 HTTP 轮询（默认每 60 秒）
2. 显示降级模式提示
3. 每 5 分钟尝试重新建立 WebSocket 连接

## 执行列表 API（配合使用）

### 分页查询

```http
GET /api/v1/chat/executions/user/list?page=1&page_size=20&status=running
```

**查询参数：**

| 参数 | 类型 | 默认值 | 说明 |
|-----|------|-------|------|
| page | int | 1 | 页码（从 1 开始） |
| page_size | int | 20 | 每页数量（1-100） |
| status | string | - | 单一状态过滤 |
| statuses | string | - | 多状态过滤（逗号分隔） |
| start_time | datetime | - | 起始时间过滤 |
| end_time | datetime | - | 结束时间过滤 |
| days | int | - | 最近 N 天快捷过滤 |

**响应示例：**

```json
{
  "items": [
    {
      "execution_id": "exec-uuid",
      "session_id": "session-uuid",
      "user_id": "user-uuid",
      "source": "chat-agent",
      "title": "数据分析任务",
      "status": "running",
      "created_at": "2026-01-27T10:00:00Z",
      "updated_at": "2026-01-27T10:30:00Z",
      "completed_at": null,
      "progress": {
        "current_step": 3,
        "total_steps": 5,
        "percentage": 60.0,
        "step_title": "处理数据"
      },
      "estimated_duration_seconds": 120,
      "actual_duration_seconds": null,
      "estimated_remaining_seconds": 48
    }
  ],
  "total": 15,
  "page": 1,
  "page_size": 20,
  "total_pages": 1
}
```

### 执行详情

```http
GET /api/v1/chat/executions/{execution_id}/detail
```

### 执行事件流

用于断线重连后同步历史事件：

```http
GET /api/v1/chat/executions/{execution_id}/events?after_cursor=0&limit=200
```

### 软删除执行

```http
DELETE /api/v1/chat/executions/{execution_id}
```

## 数据库触发器

执行更新通过 PostgreSQL NOTIFY 机制实现实时推送：

```sql
-- 触发器在以下情况触发 NOTIFY:
-- 1. INSERT 新执行记录
-- 2. UPDATE status 字段
-- 3. UPDATE progress_percentage 字段
-- 4. UPDATE step_title 字段

NOTIFY execution_updates, '{"execution_id": "...", "user_id": "...", ...}'
```

## 时序图

```
┌────────┐     ┌─────────┐     ┌─────────────────┐     ┌──────────┐
│ Client │     │ WebSocket│     │ NotificationMgr │     │ PostgreSQL│
└───┬────┘     └────┬────┘     └────────┬────────┘     └─────┬────┘
    │               │                    │                    │
    │──connect()───▶│                    │                    │
    │               │──add_connection()─▶│                    │
    │◀──connected───│                    │                    │
    │               │                    │                    │
    │               │                    │   ┌────────────────┤
    │               │                    │   │ UPDATE executions
    │               │                    │   │ SET status='running'
    │               │                    │◀──┤                │
    │               │                    │   │ NOTIFY         │
    │               │                    │   └────────────────┘
    │               │◀──broadcast()──────│                    │
    │◀──execution_update──│               │                    │
    │               │                    │                    │
    │──ping────────▶│                    │                    │
    │◀──pong────────│                    │                    │
    │               │                    │                    │
```

## 最佳实践

1. **连接管理**：使用 `NotificationProvider` 在应用顶层管理连接
2. **订阅过滤**：仅订阅当前页面需要的执行，减少不必要的消息
3. **降级处理**：在 UI 中显示连接状态，让用户知道当前是实时还是轮询
4. **错误处理**：监听 `error` 消息并适当显示给用户
5. **数据同步**：重连后调用 `syncNow()` 确保数据一致性

## 版本历史

| 版本 | 日期 | 变更说明 |
|-----|------|---------|
| 1.0.0 | 2026-01-27 | 初始版本，支持实时通知和降级轮询 |
