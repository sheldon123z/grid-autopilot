# 异步任务执行系统设计方案

> 实现类似 OpenAI Deep Research 的异步执行功能，用户下达指令后可离开对话框，任务完成后通过 WebSocket 推送通知。

**创建日期**: 2026-01-27
**状态**: 待实现
**预计工期**: 5-7 天

## 1. 需求概述

### 1.1 核心需求

- 用户发起任务后可以离开聊天界面
- 任务在后台异步执行
- 任务完成后实时通知用户（WebSocket 推送）
- 支持多设备/多标签页同时接收通知
- 任务记录长期保留（30天+）用于历史查询和审计

### 1.2 设计决策

| 决策项 | 选择 | 理由 |
|--------|------|------|
| 通知方式 | WebSocket 推送 | 实时性高，用户体验好 |
| 数据保留 | 长期持久化 (30天+) | 支持审计追溯，电网系统合规要求 |
| UI 布局 | 聊天内嵌 + 独立任务中心 | 综合体验最佳 |
| 连接管理 | 多连接广播 | 支持多设备/多标签页 |
| 技术方案 | PostgreSQL LISTEN/NOTIFY | 无新依赖，事务一致性好 |

## 2. 系统架构

```
┌─────────────────────────────────────────────────────────────────┐
│                        前端 (React)                              │
├─────────────────────────────────────────────────────────────────┤
│  ChatInterface          │  TaskCenter        │  NotificationBar │
│  - 发起异步任务          │  - 任务历史列表     │  - 实时通知提示   │
│  - 显示进行中任务        │  - 任务详情查看     │  - WebSocket状态  │
│  - 内嵌任务状态卡片      │  - 筛选/搜索       │                   │
└────────────┬────────────┴────────┬──────────┴─────────┬─────────┘
             │ REST API            │ REST API           │ WebSocket
             ▼                     ▼                    ▼
┌─────────────────────────────────────────────────────────────────┐
│                     Chat Service (FastAPI)                       │
├─────────────────────────────────────────────────────────────────┤
│  /executions/async     │  /executions/*      │  /ws/notifications│
│  启动后台任务           │  查询任务状态/历史   │  推送通知连接     │
└────────────┬───────────┴────────┬─────────────┴────────┬────────┘
             │                    │                      │
             ▼                    ▼                      │
┌─────────────────────────────────────────────────────────────────┐
│                     PostgreSQL                                   │
├─────────────────────────────────────────────────────────────────┤
│  executions 表         │  execution_events 表 │   NOTIFY 触发器  │
│  任务主记录            │  事件流记录          │   状态变更通知    │
└─────────────────────────┴──────────────────────┴────────┬────────┘
                                                          │ LISTEN
                                                          ▼
                                               NotificationManager
                                               (广播到用户 WebSocket)
```

### 2.1 核心组件

| 组件 | 职责 | 位置 |
|------|------|------|
| ExecutionRepository | 任务持久化到 PostgreSQL | `services/isdp/chat/repositories/` |
| NotificationManager | 管理 WebSocket 连接池，监听数据库通知 | `services/isdp/chat/services/` |
| WebSocket 端点 | 处理客户端连接和消息 | `services/isdp/chat/api/v1/` |
| TaskCenter | 前端任务历史页面 | `frontend/src/pages/tasks/` |
| ActiveTasksBar | 聊天界面内嵌任务栏 | `frontend/src/components/chat/` |

## 3. 数据库设计

### 3.1 执行任务表 (executions)

```sql
CREATE TABLE executions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    session_id UUID NOT NULL,
    user_id UUID NOT NULL REFERENCES users(id),
    organization_id UUID REFERENCES organizations(id),

    -- 任务信息
    title VARCHAR(200),
    source VARCHAR(50) NOT NULL DEFAULT 'chat-agent',  -- chat-agent | autopilot
    source_ref VARCHAR(100),  -- 关联的会话/工单ID

    -- 状态追踪
    status VARCHAR(50) NOT NULL DEFAULT 'pending',
    progress_percentage DECIMAL(5,2) DEFAULT 0,
    current_step INT,
    total_steps INT,
    step_title VARCHAR(200),

    -- 结果
    final_response TEXT,
    result_cards JSONB DEFAULT '[]',
    errors JSONB DEFAULT '[]',

    -- 时间戳
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    completed_at TIMESTAMPTZ,
    expires_at TIMESTAMPTZ,  -- 用于清理策略

    -- 约束
    CONSTRAINT valid_status CHECK (status IN (
        'pending', 'running', 'paused', 'completed', 'failed', 'cancelled'
    ))
);

-- 索引
CREATE INDEX idx_executions_user_id ON executions(user_id);
CREATE INDEX idx_executions_session_id ON executions(session_id);
CREATE INDEX idx_executions_status ON executions(status);
CREATE INDEX idx_executions_created_at ON executions(created_at DESC);
CREATE INDEX idx_executions_user_status ON executions(user_id, status);
```

### 3.2 执行事件表 (execution_events)

```sql
CREATE TABLE execution_events (
    id BIGSERIAL PRIMARY KEY,
    execution_id UUID NOT NULL REFERENCES executions(id) ON DELETE CASCADE,
    event_type VARCHAR(50) NOT NULL,
    event_data JSONB NOT NULL DEFAULT '{}',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_execution_events_execution_id ON execution_events(execution_id);
CREATE INDEX idx_execution_events_created_at ON execution_events(created_at);
```

### 3.3 状态变更通知触发器

```sql
CREATE OR REPLACE FUNCTION notify_execution_change() RETURNS TRIGGER AS $$
BEGIN
    PERFORM pg_notify(
        'execution_updates',
        json_build_object(
            'execution_id', NEW.id,
            'user_id', NEW.user_id,
            'status', NEW.status,
            'progress', NEW.progress_percentage,
            'title', NEW.title,
            'completed_at', NEW.completed_at
        )::text
    );
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER execution_status_notify
    AFTER INSERT OR UPDATE OF status, progress_percentage ON executions
    FOR EACH ROW EXECUTE FUNCTION notify_execution_change();
```

## 4. WebSocket 协议设计

### 4.1 消息格式

**客户端 → 服务端:**

```typescript
interface ClientMessage {
  type: 'subscribe' | 'unsubscribe' | 'ping';
  payload?: {
    execution_ids?: string[];  // 订阅特定任务
  };
}
```

**服务端 → 客户端:**

```typescript
interface ServerMessage {
  type: 'execution_update' | 'execution_complete' | 'error' | 'pong' | 'connected';
  payload: {
    execution_id?: string;
    status?: string;
    progress?: number;
    title?: string;
    final_response?: string;
    cards?: CardData[];
    error?: string;
  };
  timestamp: string;
}
```

### 4.2 连接生命周期

1. **建立连接**: `ws://host/ws/notifications?token=<jwt>`
2. **认证**: 服务端验证 JWT，提取 user_id
3. **注册**: 将连接加入用户连接池 `Map<user_id, Set<WebSocket>>`
4. **心跳**: 每 30 秒 ping/pong，60 秒无响应断开
5. **断开**: 从连接池移除，清理资源

### 4.3 重连策略

- 初始延迟: 1 秒
- 指数退避: 1s → 2s → 4s → 8s → 16s
- 最大重试: 5 次
- 重连后: 主动拉取 missed 更新

## 5. API 设计

### 5.1 启动异步任务

```
POST /api/v1/executions/async

Request:
{
  "message": "分析今日告警趋势",
  "session_id": "uuid",           // 可选
  "notify_on_complete": true      // 是否推送通知
}

Response:
{
  "execution_id": "uuid",
  "status": "pending",
  "title": "分析今日告警趋势",
  "created_at": "2026-01-27T10:00:00Z"
}
```

### 5.2 查询任务列表

```
GET /api/v1/executions?status=running&page=1&page_size=20

Response:
{
  "items": [
    {
      "execution_id": "uuid",
      "title": "分析今日告警趋势",
      "status": "running",
      "progress": 45.5,
      "created_at": "2026-01-27T10:00:00Z",
      "updated_at": "2026-01-27T10:01:30Z"
    }
  ],
  "total": 15,
  "page": 1,
  "pages": 1
}
```

### 5.3 WebSocket 端点

```
WebSocket /ws/notifications?token=<jwt>

# 连接成功后服务端发送
{"type": "connected", "payload": {"user_id": "uuid"}, "timestamp": "..."}

# 任务更新时服务端推送
{"type": "execution_update", "payload": {"execution_id": "...", "status": "running", "progress": 50}, "timestamp": "..."}

# 任务完成时服务端推送
{"type": "execution_complete", "payload": {"execution_id": "...", "status": "completed", "final_response": "..."}, "timestamp": "..."}
```

## 6. 前端组件设计

### 6.1 目录结构

```
frontend/src/
├── components/
│   ├── chat/
│   │   └── ActiveTasksBar.tsx      # 聊天界面底部任务栏
│   ├── notifications/
│   │   ├── NotificationProvider.tsx # WebSocket 上下文提供者
│   │   ├── NotificationToast.tsx    # 任务完成 toast 提示
│   │   └── useNotifications.ts      # 通知 hook
│   └── tasks/
│       ├── TaskCard.tsx             # 任务卡片组件
│       ├── TaskDetail.tsx           # 任务详情弹窗/页面
│       ├── TaskFilters.tsx          # 状态/时间筛选器
│       ├── TaskList.tsx             # 任务列表组件
│       └── TaskProgress.tsx         # 进度条组件
├── pages/
│   └── tasks/
│       └── TaskCenter.tsx           # 任务中心页面
├── hooks/
│   └── useExecutions.ts             # 任务 CRUD hooks (React Query)
├── stores/
│   └── executionStore.ts            # Zustand 全局状态
└── api/
    └── executions.ts                # API 客户端
```

### 6.2 ActiveTasksBar 组件

**位置**: 聊天界面底部
**状态**:
- 折叠: 显示徽章 "3 个任务进行中"
- 展开: 显示任务列表，每个任务带进度条

**交互**:
- 点击徽章展开/折叠
- 点击任务打开详情弹窗
- "查看全部" 跳转到 TaskCenter

### 6.3 TaskCenter 页面

**路由**: `/tasks`
**功能**:
- 任务列表（分页、虚拟滚动）
- 状态筛选（全部/进行中/已完成/失败）
- 时间范围筛选
- 搜索（按标题）
- 批量操作（取消、删除）

## 7. 错误处理与恢复

| 场景 | 处理策略 |
|------|----------|
| WebSocket 断连 | 指数退避重连，重连后调用 `/executions?status=running` 同步状态 |
| 任务执行失败 | 记录错误到 `errors` 字段，通知用户，提供重试按钮 |
| 数据库连接中断 | 任务状态保持，连接恢复后继续（LangGraph checkpointer） |
| 服务重启 | 启动时扫描 `status=running` 的任务，标记为需要恢复或失败 |
| 通知丢失 | 前端每 60 秒轮询一次 active 任务作为兜底 |

## 8. 实现计划

### Phase 1: 后端基础 (2天)

- [ ] 创建数据库迁移脚本 (executions, execution_events 表)
- [ ] 实现 ExecutionRepository (CRUD + 分页查询)
- [ ] 实现 NotificationManager (连接池管理 + PG LISTEN)
- [ ] 添加 WebSocket 端点 `/ws/notifications`
- [ ] 修改 ChatAgentOrchestrator 使用数据库持久化
- [ ] 单元测试

### Phase 2: 后端完善 (1天)

- [ ] 增强 `/executions/async` 端点
- [ ] 添加任务清理定时任务 (删除过期记录)
- [ ] 添加服务重启恢复逻辑
- [ ] 集成测试

### Phase 3: 前端基础 (2天)

- [ ] 实现 NotificationProvider (WebSocket 管理)
- [ ] 实现 useNotifications hook
- [ ] 实现 executionStore (Zustand)
- [ ] 实现 useExecutions hook (React Query)
- [ ] 实现 TaskCard, TaskProgress 组件

### Phase 4: 前端完善 (1-2天)

- [ ] 实现 ActiveTasksBar 组件
- [ ] 实现 TaskCenter 页面
- [ ] 实现 TaskDetail 组件
- [ ] 添加路由 `/tasks`
- [ ] 端到端测试

### Phase 5: 集成与测试 (1天)

- [ ] 前后端联调
- [ ] 性能测试 (并发 WebSocket 连接)
- [ ] 边界情况测试
- [ ] 文档更新

## 9. 风险与缓解

| 风险 | 影响 | 缓解措施 |
|------|------|----------|
| WebSocket 连接数过多 | 服务器资源耗尽 | 限制每用户最大连接数 (5)，超时断开 |
| PostgreSQL NOTIFY 消息丢失 | 用户漏收通知 | 前端轮询兜底 + 重连后同步 |
| 长时间运行任务 | 用户体验差 | 显示预估时间，支持取消 |
| 数据库表膨胀 | 查询变慢 | 定期清理 + 分区表 (按月) |

## 10. 后续优化

- **Redis 缓存层**: 热点任务状态缓存，减少数据库压力
- **多实例支持**: 引入 Redis Pub/Sub 实现跨实例广播
- **邮件通知**: 长时间任务完成后发送邮件
- **任务优先级**: 支持高优先级任务插队执行
- **任务依赖**: 支持任务链式执行

---

*文档版本: 1.0*
*最后更新: 2026-01-27*
