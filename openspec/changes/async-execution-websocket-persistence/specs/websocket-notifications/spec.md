# WebSocket Notifications Capability

## ADDED Requirements

### Requirement: WebSocket Connection Establishment

The system SHALL provide a WebSocket endpoint for authenticated real-time notifications.

#### Scenario: Successful connection with valid token
- **WHEN** a client connects to `/ws/notifications?token=<valid_jwt>`
- **THEN** the server validates the JWT and extracts user_id
- **AND** the connection is registered in the user's connection pool
- **AND** the server sends a `connected` message with user_id

#### Scenario: Reject connection with invalid token
- **WHEN** a client connects with an invalid or expired JWT
- **THEN** the server closes the connection with code 4001 (Unauthorized)
- **AND** no connection is registered

### Requirement: Multi-Connection Broadcasting

The system SHALL support multiple concurrent WebSocket connections per user and broadcast notifications to all of them.

#### Scenario: User connected from multiple tabs
- **WHEN** a user has 3 browser tabs connected via WebSocket
- **AND** an execution completes
- **THEN** all 3 connections receive the `execution_complete` notification
- **AND** the notification contains execution_id, status, and final_response

#### Scenario: Connection limit enforcement
- **WHEN** a user attempts to open more than 5 WebSocket connections
- **THEN** the oldest connection is closed with code 4002 (Connection Limit)
- **AND** the new connection is accepted

### Requirement: Execution Update Notifications

The system SHALL push real-time notifications when execution status or progress changes.

#### Scenario: Progress update notification
- **WHEN** an execution's progress changes (e.g., 30% → 50%)
- **THEN** all user's WebSocket connections receive an `execution_update` message
- **AND** the message contains execution_id, status, progress percentage, and step_title

#### Scenario: Completion notification
- **WHEN** an execution completes successfully
- **THEN** all user's WebSocket connections receive an `execution_complete` message
- **AND** the message contains execution_id, status="completed", final_response, and cards

#### Scenario: Failure notification
- **WHEN** an execution fails
- **THEN** all user's WebSocket connections receive an `execution_complete` message
- **AND** the message contains execution_id, status="failed", and errors array

### Requirement: Connection Health Management

The system SHALL maintain connection health through heartbeat mechanism.

#### Scenario: Heartbeat ping/pong
- **WHEN** 30 seconds pass without activity on a connection
- **THEN** the server sends a `ping` message
- **AND** if no `pong` is received within 30 seconds, the connection is closed

#### Scenario: Client-initiated ping
- **WHEN** a client sends a `ping` message
- **THEN** the server responds with a `pong` message immediately

### Requirement: Graceful Disconnection

The system SHALL handle client disconnections gracefully.

#### Scenario: Client disconnects normally
- **WHEN** a client closes the WebSocket connection
- **THEN** the connection is removed from the user's pool
- **AND** no error is logged

#### Scenario: Client disconnects unexpectedly
- **WHEN** a client connection is lost without proper close
- **THEN** the heartbeat timeout triggers cleanup
- **AND** the connection is removed from the user's pool

### Requirement: Subscription Filtering (Optional)

The system SHALL allow clients to subscribe to specific executions.

#### Scenario: Subscribe to specific execution
- **WHEN** a client sends `{"type": "subscribe", "payload": {"execution_ids": ["uuid1", "uuid2"]}}`
- **THEN** the client only receives notifications for those executions
- **AND** other executions for the same user are filtered out

#### Scenario: Unsubscribe resets to all
- **WHEN** a client sends `{"type": "unsubscribe"}`
- **THEN** the client receives notifications for all user's executions again
