# Async Task Execution Capability

## ADDED Requirements

### Requirement: Background Execution Start

The system SHALL allow starting an agent execution in background mode and return an `execution_id` without requiring a streaming connection.

#### Scenario: Start execution detached from chat
- **WHEN** a user submits a task with background execution enabled
- **THEN** the API returns an `execution_id` and `session_id` immediately
- **AND** execution continues even if the client disconnects

### Requirement: Execution Status Query

The system SHALL expose execution status and summary data by `execution_id` and via list endpoints.

#### Scenario: Retrieve status after leaving chat
- **WHEN** the user later requests status for a known `execution_id`
- **THEN** the system returns status, progress, and the latest summary/cards

#### Scenario: List recent executions
- **WHEN** the user requests executions filtered by session or status
- **THEN** the system returns a paginated list ordered by latest update time

### Requirement: Execution Source Metadata

The system SHALL include source metadata for executions to support aggregation across systems.

#### Scenario: Include source metadata for chat execution
- **WHEN** a chat-agent execution is listed
- **THEN** the response includes `source=chat-agent` and a stable source reference

#### Scenario: Include source metadata for autopilot task
- **WHEN** an autopilot task is listed in the execution view
- **THEN** the response includes `source=autopilot` and the autopilot task identifier

### Requirement: Event Replay for UI Recovery

The system SHALL provide a way to fetch execution events since a cursor to support UI recovery and notifications.

#### Scenario: Recover events after reconnect
- **WHEN** the UI reconnects with the last seen event cursor
- **THEN** the system returns events newer than the cursor
- **AND** includes completion or failure events when applicable

### Requirement: Detached Lifecycle Control

The system SHALL allow pause/resume/cancel actions for background executions after the initiating client has disconnected.

#### Scenario: Pause execution from execution center
- **WHEN** the user pauses a running execution from the execution center
- **THEN** the system updates status to paused and preserves execution state

### Requirement: Execution Retention and Cleanup

The system SHALL retain completed execution summaries for a configurable TTL and clean up expired execution state.

#### Scenario: Cleanup expired executions
- **WHEN** the retention window expires
- **THEN** the execution is removed from list results and detail queries return not found

#### Scenario: Retention configured via system settings
- **WHEN** operators update the retention configuration in `configs/`
- **THEN** the system applies the new retention window to future cleanup cycles

### Requirement: Configurable Concurrency Limits

The system SHALL enforce concurrency limits that are configurable via system settings.

#### Scenario: Limit exceeded
- **WHEN** a user starts a background execution beyond the configured limit
- **THEN** the system rejects the request with a limit exceeded error
