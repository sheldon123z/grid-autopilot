# PostgreSQL Execution Persistence Capability

## ADDED Requirements

### Requirement: Durable Execution Storage

The system SHALL persist execution records to PostgreSQL for long-term retention.

#### Scenario: Create execution record
- **WHEN** a new execution is started
- **THEN** a record is inserted into the `executions` table
- **AND** the record includes user_id, session_id, title, source, and status="pending"
- **AND** the record includes estimated_duration_seconds if available

#### Scenario: Update execution progress
- **WHEN** execution progress changes
- **THEN** the `executions` record is updated with new progress_percentage, current_step, step_title
- **AND** the `updated_at` timestamp is refreshed

#### Scenario: Complete execution
- **WHEN** an execution completes (success or failure)
- **THEN** the record is updated with final status, completed_at, final_response, result_cards, and errors

### Requirement: Execution Duration Estimation

The system SHALL provide estimated execution duration to help users understand task completion time.

#### Scenario: Estimate based on task type
- **WHEN** an execution is created with a known task_type (e.g., diagnosis, report, query)
- **THEN** the system sets `estimated_duration_seconds` based on historical averages for that task type
- **AND** the estimate is included in the API response

#### Scenario: Update estimate during execution
- **WHEN** execution planning phase completes and total_steps is known
- **THEN** the system may refine `estimated_duration_seconds` based on step count
- **AND** broadcasts the updated estimate via WebSocket

#### Scenario: No estimate available
- **WHEN** task type is unknown or no historical data exists
- **THEN** `estimated_duration_seconds` is set to NULL
- **AND** frontend displays "估计时间未知" instead of a specific duration

#### Scenario: Track actual duration for future estimates
- **WHEN** an execution completes successfully
- **THEN** the system records actual_duration_seconds = completed_at - created_at
- **AND** this data can be used to improve future estimates (out of scope for initial implementation)

### Requirement: Execution Event Stream

The system SHALL persist execution events for audit and replay.

#### Scenario: Record execution event
- **WHEN** an execution event occurs (status change, tool start, tool end, error)
- **THEN** a record is inserted into `execution_events` table
- **AND** the record includes execution_id, event_type, event_data (JSON), and timestamp

#### Scenario: Query events for replay
- **WHEN** a client requests events for an execution with `after_cursor`
- **THEN** the system returns events with id > after_cursor
- **AND** events are ordered by id ascending

### Requirement: Database Change Notifications

The system SHALL trigger PostgreSQL NOTIFY on execution status changes for real-time propagation.

#### Scenario: NOTIFY on status change
- **WHEN** an execution's status or progress is updated
- **THEN** a PostgreSQL NOTIFY is triggered on channel `execution_updates`
- **AND** the payload contains execution_id, user_id, status, progress, and title

#### Scenario: LISTEN for notifications
- **WHEN** the NotificationManager starts
- **THEN** it establishes a LISTEN connection to `execution_updates` channel
- **AND** received notifications are routed to appropriate WebSocket connections

### Requirement: Query and Pagination

The system SHALL support efficient querying and pagination of execution records.

#### Scenario: List executions by user
- **WHEN** a user requests their execution list
- **THEN** records are filtered by user_id
- **AND** results are paginated with page, page_size parameters
- **AND** results are sorted by created_at descending by default

#### Scenario: Filter by status
- **WHEN** a user requests executions with status="running"
- **THEN** only executions with that status are returned

#### Scenario: Filter by time range
- **WHEN** a user requests executions from the last 7 days
- **THEN** only executions with created_at within that range are returned

### Requirement: Retention and Cleanup

The system SHALL enforce configurable retention policies.

#### Scenario: Set expiration on creation
- **WHEN** an execution is created
- **THEN** the `expires_at` field is set to created_at + retention_days (default 30)

#### Scenario: Scheduled cleanup job
- **WHEN** the cleanup job runs (daily)
- **THEN** executions with expires_at < NOW() are deleted
- **AND** associated execution_events are cascade deleted

#### Scenario: Configurable retention period
- **WHEN** operators set `EXECUTION_RETENTION_DAYS=60` in environment
- **THEN** new executions use 60-day retention

### Requirement: Service Recovery

The system SHALL recover gracefully after service restart.

#### Scenario: Recover running executions on startup
- **WHEN** the service starts
- **THEN** it queries for executions with status in ('running', 'pending')
- **AND** marks stale executions (updated_at > 10 minutes ago) as "failed" with error "Service restarted"
- **AND** logs the recovery action

### Requirement: Concurrency and Locking

The system SHALL handle concurrent updates safely.

#### Scenario: Optimistic locking on update
- **WHEN** two processes attempt to update the same execution
- **THEN** the database uses optimistic locking via updated_at check
- **AND** conflicting updates are retried or rejected

#### Scenario: Enforce user concurrency limit
- **WHEN** creating a new execution
- **THEN** the system checks count of active executions for user
- **AND** rejects if count >= max_concurrent_per_user (configurable, default 5)

## MODIFIED Requirements

### Requirement: ExecutionStore Interface Compatibility

The new PostgresExecutionStore SHALL implement the same interface as InMemoryExecutionStore.

#### Scenario: Drop-in replacement
- **WHEN** PostgresExecutionStore replaces InMemoryExecutionStore
- **THEN** all existing API endpoints continue to work
- **AND** the orchestrator requires no changes to use the new store

#### Scenario: Fallback to in-memory
- **WHEN** database connection fails
- **THEN** the system logs an error
- **AND** optionally falls back to InMemoryExecutionStore with degraded functionality warning
