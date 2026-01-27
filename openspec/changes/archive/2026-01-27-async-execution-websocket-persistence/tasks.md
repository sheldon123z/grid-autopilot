## 1. Database Layer

- [x] 1.1 Create database migration script `007_add_executions_tables.sql`:
  - `executions` table with all fields (including estimated_duration_seconds, actual_duration_seconds)
  - `execution_events` table
  - Indexes for user_id, session_id, status, created_at
  - NOTIFY trigger function and trigger

- [x] 1.2 Implement `ExecutionRepository` in `services/isdp/chat/repositories/execution_repository.py`:
  - CRUD operations for executions
  - Event append and query methods
  - Pagination support for list queries
  - Filter by status, user_id, time range

- [x] 1.3 Implement `PostgresExecutionStore` in `services/isdp/chat/executions/postgres_store.py`:
  - Implement same interface as `InMemoryExecutionStore`
  - Delegate to `ExecutionRepository`
  - Handle connection errors gracefully

## 2. WebSocket Infrastructure

- [x] 2.1 Implement `NotificationManager` in `services/isdp/chat/services/notification_manager.py`:
  - User connection pool: `Dict[str, Set[WebSocket]]`
  - Add/remove connection methods
  - Broadcast to user method
  - Connection limit enforcement (5 per user)
  - PostgreSQL LISTEN loop with asyncpg

- [x] 2.2 Implement WebSocket endpoint in `services/isdp/chat/api/v1/websocket_routes.py`:
  - `/ws/notifications` endpoint
  - JWT token validation from query param
  - Heartbeat ping/pong (30s interval)
  - Message handling (subscribe/unsubscribe)
  - Graceful disconnection handling

- [x] 2.3 Integrate NotificationManager with application lifecycle:
  - Start LISTEN on application startup
  - Route NOTIFY payloads to WebSocket broadcast
  - Clean shutdown on application stop

## 3. Backend Integration

- [x] 3.1 Update `ChatAgentOrchestrator` to use `PostgresExecutionStore`:
  - Replace InMemoryExecutionStore injection
  - Verify all execution lifecycle methods work

- [x] 3.2 Implement execution duration estimation:
  - Add `DurationEstimator` service with task_type → estimated_seconds mapping
  - Default estimates: query=30s, diagnosis=120s, report=180s, ticket=60s
  - Calculate actual_duration_seconds on completion
  - Include estimated_duration_seconds in API responses

- [x] 3.3 Update execution API routes to support new features:
  - Add pagination parameters (page, page_size) to list endpoint
  - Add time range filter support
  - Add soft delete endpoint
  - Include estimated_duration_seconds in response

- [x] 3.4 Add service recovery on startup:
  - Query stale running executions
  - Mark as failed with "Service restarted" error
  - Log recovery actions

- [x] 3.5 Add daily cleanup job:
  - Delete executions where expires_at < NOW()
  - Use asyncio-based CleanupScheduler for scheduling
  - Log cleanup statistics

## 4. Frontend WebSocket

- [x] 4.1 Implement `NotificationProvider` in `frontend/src/components/notifications/NotificationProvider.tsx`:
  - WebSocket connection management
  - Reconnection with exponential backoff (1s, 2s, 4s, 8s, 16s, max 5 retries)
  - Context for child components
  - Degraded mode indicator when WebSocket unavailable

- [x] 4.2 Implement `useNotifications` hook in `frontend/src/hooks/useNotifications.ts`:
  - Subscribe to execution updates
  - Handle message types (update, complete, error)
  - Sync with executionStore on reconnect
  - Fallback polling every 60s when WebSocket fails after max retries

- [x] 4.3 Implement `useWebSocket` hook in `frontend/src/hooks/useWebSocket.ts`:
  - Generic WebSocket hook with auto-reconnect
  - Connection state tracking (connected, connecting, disconnected, degraded)
  - Send message helper
  - Background WebSocket retry every 5 minutes in degraded mode

## 5. Frontend UI Components

- [x] 5.1 Implement `NotificationToast` component:
  - Show toast on execution complete
  - Different styles for success/failure
  - Click to navigate to execution detail

- [x] 5.2 Update `ActiveTasksBar` to use WebSocket updates:
  - Real-time progress updates
  - New task appears immediately
  - Completion notification inline
  - Display estimated remaining time (estimated_duration - elapsed)
  - Note: ExecutionCenter.tsx updated with WebSocket integration

- [x] 5.3 Update `TaskCenter` page:
  - Add pagination controls
  - Add time range filter
  - Add status filter
  - Real-time list updates via WebSocket
  - Note: ExecutionCenter.tsx serves as Task Center with filters and real-time updates

## 6. Testing

- [x] 6.1 Unit tests for PostgresExecutionStore:
  - CRUD operations
  - Pagination and filtering
  - Concurrency limit enforcement
  - Note: Created test_postgres_execution_store.py with 15+ test cases

- [x] 6.2 Unit tests for NotificationManager:
  - Connection pool management
  - Broadcast to multiple connections
  - Connection limit enforcement
  - Note: Created test_notification_manager.py with 25+ test cases

- [x] 6.3 Integration tests for LISTEN/NOTIFY:
  - Database trigger fires on update
  - NotificationManager receives notification
  - WebSocket client receives message
  - Note: Created test_listen_notify_integration.py with 17 test cases

- [x] 6.4 Frontend tests:
  - NotificationProvider connection lifecycle
  - useNotifications hook message handling
  - Toast component rendering
  - Note: Created 3 test files in __tests__/ directory

- [x] 6.5 End-to-end test scenarios:
  - Start task → leave page → receive notification on return
  - Multi-tab: start task in tab A, see update in tab B
  - Reconnection: disconnect → reconnect → sync state
  - Fallback polling: block WebSocket → verify polling kicks in after 5 retries
  - Duration estimation: verify estimated time displays and updates
  - Note: Created frontend/e2e/websocket-notifications.spec.ts with 15+ Playwright tests

## 7. Documentation

- [x] 7.1 Update API documentation with new endpoints:
  - WebSocket endpoint specification
  - Updated list endpoint with pagination
  - New query parameters
  - Note: Created docs/api/websocket-notifications-api.md

- [x] 7.2 Create WebSocket integration guide for frontend developers
  - Note: Created docs/guides/websocket-integration-guide.md

- [x] 7.3 Update CLAUDE.md with new service capabilities
  - Note: Added "实时通知系统 (WebSocket)" section
