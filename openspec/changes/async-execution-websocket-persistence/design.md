## Context

- Existing `add-async-task-execution` change implemented background execution with `InMemoryExecutionStore`
- Users need real-time notifications when tasks complete, similar to OpenAI Deep Research
- Power grid scheduling requires audit trails and long-term task history (30+ days)
- Users may access the system from multiple devices/browser tabs simultaneously

## Goals / Non-Goals

### Goals
- Provide real-time WebSocket push notifications for execution updates
- Persist execution records to PostgreSQL for durability and audit
- Support multi-device/multi-tab notification broadcasting
- Maintain backward compatibility with existing API endpoints
- Enable long-term (30+ day) execution history retention

### Non-Goals
- Email/SMS notifications (future enhancement)
- Cross-service execution aggregation (handled by existing autopilot adapter)
- Mobile push notifications (future enhancement)
- Distributed WebSocket scaling via Redis (future enhancement if needed)

## Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                        Frontend (React)                          │
├─────────────────────────────────────────────────────────────────┤
│  NotificationProvider    │  ActiveTasksBar    │  TaskCenter     │
│  - WebSocket管理         │  - 进行中任务       │  - 历史查询      │
│  - 重连逻辑              │  - 状态更新         │  - 筛选/分页     │
└────────────┬─────────────┴────────┬───────────┴────────┬────────┘
             │ WebSocket            │ REST API           │
             ▼                      ▼                    │
┌─────────────────────────────────────────────────────────────────┐
│                     Chat Service (FastAPI)                       │
├─────────────────────────────────────────────────────────────────┤
│  /ws/notifications       │  /executions/*      │                │
│  WebSocket端点           │  REST API端点        │                │
├─────────────────────────────────────────────────────────────────┤
│  NotificationManager                                             │
│  - 用户连接池管理 Map<user_id, Set<WebSocket>>                   │
│  - PostgreSQL LISTEN监听                                         │
│  - 消息广播                                                      │
├─────────────────────────────────────────────────────────────────┤
│  PostgresExecutionStore (implements ExecutionStore interface)    │
│  - CRUD操作              │  事件记录           │  查询/分页      │
└────────────┬─────────────┴────────┬───────────┴────────┬────────┘
             │                      │                    │
             ▼                      ▼                    ▼
┌─────────────────────────────────────────────────────────────────┐
│                        PostgreSQL                                │
├─────────────────────────────────────────────────────────────────┤
│  executions表            │  execution_events表  │  NOTIFY触发器  │
└─────────────────────────────────────────────────────────────────┘
```

## Decisions

### Decision 1: PostgreSQL LISTEN/NOTIFY for Real-time Notifications

Use PostgreSQL's built-in LISTEN/NOTIFY mechanism instead of Redis Pub/Sub or Kafka.

**Rationale:**
- PostgreSQL already exists in the stack, no new infrastructure
- NOTIFY is transactional - notifications only sent after commit
- Sufficient for single-instance deployment (current scale)
- Latency <10ms for local notifications

**Trade-off:** Limited to single database connection for LISTEN; if horizontal scaling needed later, can add Redis layer.

### Decision 2: WebSocket Connection Pool per User

Maintain a `Map<user_id, Set<WebSocket>>` in NotificationManager to support multi-device broadcasting.

**Rationale:**
- Users commonly have multiple tabs/devices open
- Broadcasting to all connections ensures no missed notifications
- Connection limit (5 per user) prevents resource exhaustion

### Decision 3: Interface Compatibility with InMemoryExecutionStore

PostgresExecutionStore implements the same interface, allowing drop-in replacement.

**Rationale:**
- Minimal changes to orchestrator and API routes
- Enables gradual rollout and easy rollback
- Supports optional fallback to in-memory for degraded mode

### Decision 4: Database Trigger for NOTIFY

Use PostgreSQL trigger function instead of application-level NOTIFY.

**Rationale:**
- Guarantees notification on any update path (direct SQL, ORM, migrations)
- Atomicity with transaction - no notification if rollback
- Decouples notification logic from application code

### Decision 5: Cursor-based Event Pagination

Use auto-increment `id` as cursor for event pagination instead of timestamps.

**Rationale:**
- No precision issues with timestamps
- Guaranteed uniqueness and ordering
- Efficient index usage

### Decision 6: 30-Day Default Retention with Configurable Override

Default retention period of 30 days, configurable via environment variable.

**Rationale:**
- Balances storage costs with audit requirements
- Power grid compliance may require longer retention
- Daily cleanup job prevents unbounded growth

### Decision 7: Fallback Polling with Degraded Mode

When WebSocket connection fails after max retries, frontend falls back to REST polling.

**Rationale:**
- Ensures users receive updates even when WebSocket is blocked (corporate firewalls, network issues)
- 60-second polling interval balances freshness with server load
- Degraded mode indicator keeps users informed
- Background WebSocket retry (every 5 minutes) allows automatic recovery

### Decision 8: Execution Duration Estimation

Provide estimated task duration based on task type, with actual duration tracking.

**Rationale:**
- Users want to know how long tasks will take before deciding to wait or leave
- Historical data (actual_duration_seconds) enables future ML-based estimation
- Graceful handling of unknown estimates (display "估计时间未知")

## Database Schema

### executions Table

```sql
CREATE TABLE executions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    session_id UUID NOT NULL,
    user_id UUID NOT NULL REFERENCES users(id),
    organization_id UUID REFERENCES organizations(id),
    title VARCHAR(200),
    source VARCHAR(50) NOT NULL DEFAULT 'chat-agent',
    source_ref VARCHAR(100),
    status VARCHAR(50) NOT NULL DEFAULT 'pending',
    progress_percentage DECIMAL(5,2) DEFAULT 0,
    current_step INT,
    total_steps INT,
    step_title VARCHAR(200),
    estimated_duration_seconds INT,          -- 预估执行时长（秒）
    actual_duration_seconds INT,             -- 实际执行时长（秒），完成后计算
    final_response TEXT,
    result_cards JSONB DEFAULT '[]',
    errors JSONB DEFAULT '[]',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    completed_at TIMESTAMPTZ,
    expires_at TIMESTAMPTZ,
    CONSTRAINT valid_status CHECK (status IN (
        'pending', 'running', 'paused', 'completed', 'failed', 'cancelled'
    ))
);
```

### execution_events Table

```sql
CREATE TABLE execution_events (
    id BIGSERIAL PRIMARY KEY,
    execution_id UUID NOT NULL REFERENCES executions(id) ON DELETE CASCADE,
    event_type VARCHAR(50) NOT NULL,
    event_data JSONB NOT NULL DEFAULT '{}',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
```

### NOTIFY Trigger

```sql
CREATE OR REPLACE FUNCTION notify_execution_change() RETURNS TRIGGER AS $$
BEGIN
    PERFORM pg_notify('execution_updates', json_build_object(
        'execution_id', NEW.id,
        'user_id', NEW.user_id,
        'status', NEW.status,
        'progress', NEW.progress_percentage,
        'title', NEW.title,
        'completed_at', NEW.completed_at
    )::text);
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER execution_status_notify
    AFTER INSERT OR UPDATE OF status, progress_percentage ON executions
    FOR EACH ROW EXECUTE FUNCTION notify_execution_change();
```

## WebSocket Protocol

### Message Types

**Server → Client:**
- `connected`: Connection established
- `execution_update`: Progress/status change
- `execution_complete`: Task finished (success or failure)
- `pong`: Heartbeat response
- `error`: Error notification

**Client → Server:**
- `ping`: Heartbeat
- `subscribe`: Filter to specific executions
- `unsubscribe`: Reset to all executions

### Message Format

```json
{
  "type": "execution_update",
  "payload": {
    "execution_id": "uuid",
    "status": "running",
    "progress": 50.0,
    "title": "分析今日告警趋势",
    "step_title": "获取数据"
  },
  "timestamp": "2026-01-27T10:00:00Z"
}
```

## Risks / Trade-offs

| Risk | Mitigation |
|------|------------|
| LISTEN connection failure | Automatic reconnection with exponential backoff |
| WebSocket connection leaks | Heartbeat timeout + connection limits |
| Database growth | Daily cleanup job + expires_at field |
| Notification loss during reconnect | Frontend polls on reconnect to sync state |
| High concurrent connections | Per-user connection limit (5) |

## Migration Plan

1. Add database migration for new tables and triggers
2. Implement PostgresExecutionStore with same interface
3. Add NotificationManager and WebSocket endpoint
4. Update service initialization to use new store
5. Frontend: Add NotificationProvider and WebSocket hooks
6. Test with feature flag, then enable by default
7. Keep InMemoryExecutionStore as fallback option

## Open Questions

- Should we add Redis layer for horizontal scaling now or wait until needed?
- Notification grouping for rapid progress updates (debounce)?
- Archive old executions to cold storage instead of delete?
