## 1. Database Layer

- [ ] 1.1 Create database migration script `007_add_executions_tables.sql`:
  - `executions` table with all fields (including estimated_duration_seconds, actual_duration_seconds)
  - `execution_events` table
  - Indexes for user_id, session_id, status, created_at
  - NOTIFY trigger function and trigger

- [ ] 1.2 Implement `ExecutionRepository` in `services/isdp/chat/repositories/execution_repository.py`:
  - CRUD operations for executions
  - Event append and query methods
  - Pagination support for list queries
  - Filter by status, user_id, time range

- [ ] 1.3 Implement `PostgresExecutionStore` in `services/isdp/chat/executions/postgres_store.py`:
  - Implement same interface as `InMemoryExecutionStore`
  - Delegate to `ExecutionRepository`
  - Handle connection errors gracefully

## 2. WebSocket Infrastructure

- [ ] 2.1 Implement `NotificationManager` in `services/isdp/chat/services/notification_manager.py`:
  - User connection pool: `Dict[str, Set[WebSocket]]`
  - Add/remove connection methods
  - Broadcast to user method
  - Connection limit enforcement (5 per user)
  - PostgreSQL LISTEN loop with asyncpg

- [ ] 2.2 Implement WebSocket endpoint in `services/isdp/chat/api/v1/websocket_routes.py`:
  - `/ws/notifications` endpoint
  - JWT token validation from query param
  - Heartbeat ping/pong (30s interval)
  - Message handling (subscribe/unsubscribe)
  - Graceful disconnection handling

- [ ] 2.3 Integrate NotificationManager with application lifecycle:
  - Start LISTEN on application startup
  - Route NOTIFY payloads to WebSocket broadcast
  - Clean shutdown on application stop

## 3. Backend Integration

- [ ] 3.1 Update `ChatAgentOrchestrator` to use `PostgresExecutionStore`:
  - Replace InMemoryExecutionStore injection
  - Verify all execution lifecycle methods work

- [ ] 3.2 Implement execution duration estimation:
  - Add `DurationEstimator` service with task_type → estimated_seconds mapping
  - Default estimates: query=30s, diagnosis=120s, report=180s, ticket=60s
  - Calculate actual_duration_seconds on completion
  - Include estimated_duration_seconds in API responses

- [ ] 3.3 Update execution API routes to support new features:
  - Add pagination parameters (page, page_size) to list endpoint
  - Add time range filter support
  - Add soft delete endpoint
  - Include estimated_duration_seconds in response

- [ ] 3.4 Add service recovery on startup:
  - Query stale running executions
  - Mark as failed with "Service restarted" error
  - Log recovery actions

- [ ] 3.5 Add daily cleanup job:
  - Delete executions where expires_at < NOW()
  - Use APScheduler or similar for scheduling
  - Log cleanup statistics

## 4. Frontend WebSocket

- [ ] 4.1 Implement `NotificationProvider` in `frontend/src/components/notifications/NotificationProvider.tsx`:
  - WebSocket connection management
  - Reconnection with exponential backoff (1s, 2s, 4s, 8s, 16s, max 5 retries)
  - Context for child components
  - Degraded mode indicator when WebSocket unavailable

- [ ] 4.2 Implement `useNotifications` hook in `frontend/src/hooks/useNotifications.ts`:
  - Subscribe to execution updates
  - Handle message types (update, complete, error)
  - Sync with executionStore on reconnect
  - Fallback polling every 60s when WebSocket fails after max retries

- [ ] 4.3 Implement `useWebSocket` hook in `frontend/src/hooks/useWebSocket.ts`:
  - Generic WebSocket hook with auto-reconnect
  - Connection state tracking (connected, connecting, disconnected, degraded)
  - Send message helper
  - Background WebSocket retry every 5 minutes in degraded mode

## 5. Frontend UI Components

- [ ] 5.1 Implement `NotificationToast` component:
  - Show toast on execution complete
  - Different styles for success/failure
  - Click to navigate to execution detail

- [ ] 5.2 Update `ActiveTasksBar` to use WebSocket updates:
  - Real-time progress updates
  - New task appears immediately
  - Completion notification inline
  - Display estimated remaining time (estimated_duration - elapsed)

- [ ] 5.3 Update `TaskCenter` page:
  - Add pagination controls
  - Add time range filter
  - Add status filter
  - Real-time list updates via WebSocket

## 6. Testing

- [ ] 6.1 Unit tests for PostgresExecutionStore:
  - CRUD operations
  - Pagination and filtering
  - Concurrency limit enforcement

- [ ] 6.2 Unit tests for NotificationManager:
  - Connection pool management
  - Broadcast to multiple connections
  - Connection limit enforcement

- [ ] 6.3 Integration tests for LISTEN/NOTIFY:
  - Database trigger fires on update
  - NotificationManager receives notification
  - WebSocket client receives message

- [ ] 6.4 Frontend tests:
  - NotificationProvider connection lifecycle
  - useNotifications hook message handling
  - Toast component rendering

- [ ] 6.5 End-to-end test scenarios:
  - Start task → leave page → receive notification on return
  - Multi-tab: start task in tab A, see update in tab B
  - Reconnection: disconnect → reconnect → sync state
  - Fallback polling: block WebSocket → verify polling kicks in after 5 retries
  - Duration estimation: verify estimated time displays and updates

## 7. Documentation

- [ ] 7.1 Update API documentation with new endpoints:
  - WebSocket endpoint specification
  - Updated list endpoint with pagination
  - New query parameters

- [ ] 7.2 Create WebSocket integration guide for frontend developers

- [ ] 7.3 Update CLAUDE.md with new service capabilities
