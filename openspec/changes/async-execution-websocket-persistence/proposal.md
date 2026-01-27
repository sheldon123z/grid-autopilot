# Change: Async Execution WebSocket Persistence

## Why

The current async execution system uses in-memory storage that doesn't survive service restarts and relies on polling for status updates. Users expect real-time notifications when tasks complete (similar to OpenAI Deep Research), support for multi-device/multi-tab scenarios, and long-term task history for audit and compliance purposes in the power grid scheduling domain.

## What Changes

- Replace `InMemoryExecutionStore` with `PostgresExecutionStore` for durable persistence
- Add PostgreSQL LISTEN/NOTIFY triggers for execution status changes
- Implement WebSocket endpoint `/ws/notifications` for real-time push notifications
- Add `NotificationManager` to manage multi-connection broadcasting per user
- Enhance frontend with WebSocket provider and reconnection logic
- Add database migration scripts for `executions` and `execution_events` tables

## Capabilities

### New Capabilities
- `websocket-notifications`: Real-time push notifications via WebSocket
- `postgres-execution-persistence`: Durable execution storage with 30+ day retention

### Modified Capabilities
- `async-task-execution`: Extended with persistent storage backend

## Impact

- **Affected specs**:
  - New: `websocket-notifications`, `postgres-execution-persistence`
  - Modified: `async-task-execution`
- **Affected code**:
  - `services/isdp/chat/repositories/execution_repository.py` (new)
  - `services/isdp/chat/services/notification_manager.py` (new)
  - `services/isdp/chat/api/v1/websocket_routes.py` (new)
  - `services/isdp/chat/executions/store.py` (refactor to use DB)
  - `services/isdp/chat/database/migrations/` (new migration)
  - `frontend/src/components/notifications/` (new)
  - `frontend/src/hooks/useWebSocket.ts` (new)
- **Risk level**: Medium (new persistence layer, WebSocket infrastructure)
- **Testing scope**:
  - Unit tests for PostgresExecutionStore
  - Integration tests for LISTEN/NOTIFY
  - WebSocket connection/reconnection tests
  - Multi-tab notification broadcast tests
