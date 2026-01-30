# Agent Loop Closure Specification

## ADDED Requirements

### Requirement: System SHALL implement TodoList task tracking
The system SHALL track all agent tasks using a persistent TodoList mechanism.

#### Scenario: Create task list
- **WHEN** agent starts a multi-step operation
- **THEN** system SHALL create TodoList with all planned steps

#### Scenario: Persist task state
- **WHEN** task status changes (pending → in_progress → completed)
- **THEN** system SHALL persist state to PostgreSQL database

#### Scenario: Resume interrupted tasks
- **WHEN** agent execution is interrupted
- **THEN** system SHALL be able to resume from last completed task

#### Scenario: Task schema definition
- **WHEN** creating TodoItem
- **THEN** it SHALL have: id, description, status, priority, created_at, updated_at, blocked_by[]

#### Scenario: Status transitions
- **WHEN** updating task status
- **THEN** valid transitions SHALL be: pending→in_progress, in_progress→completed, in_progress→failed, pending→skipped

#### Scenario: Bulk task operations
- **WHEN** agent needs to update multiple tasks
- **THEN** system SHALL support batch status updates in single transaction

#### Scenario: Task expiration
- **WHEN** task remains in_progress for > 10 minutes
- **THEN** system SHALL mark as stale and emit warning event

### Requirement: System SHALL implement result validation
The system SHALL validate all agent outputs before proceeding to next step.

#### Scenario: Completeness check
- **WHEN** agent returns result
- **THEN** system SHALL verify all required fields are present

#### Scenario: Consistency check
- **WHEN** result contains numerical data
- **THEN** system SHALL verify data consistency (e.g., percentages sum to 100%)

#### Scenario: Confidence check
- **WHEN** result includes confidence score
- **THEN** system SHALL flag results with confidence < 0.7 for review

#### Scenario: Schema validation
- **WHEN** agent returns structured result
- **THEN** system SHALL validate against expected JSON schema

#### Scenario: Range validation
- **WHEN** result contains numerical values
- **THEN** system SHALL verify values are within expected ranges

#### Scenario: Reference validation
- **WHEN** result references external entities
- **THEN** system SHALL verify referenced entities exist

#### Scenario: Custom validation rules
- **WHEN** domain-specific validation is needed
- **THEN** system SHALL support pluggable validation functions

#### Scenario: Validation failure handling
- **WHEN** validation fails
- **THEN** system SHALL return detailed error with field-level messages

### Requirement: System SHALL implement cycle detection
The system SHALL detect and prevent infinite agent call loops.

#### Scenario: Detect direct cycle
- **WHEN** Agent A calls Agent B calls Agent A
- **THEN** system SHALL block the cyclic call and log warning

#### Scenario: Detect repeated call
- **WHEN** same agent call (caller-callee pair) occurs more than 3 times
- **THEN** system SHALL block additional calls and return error

#### Scenario: Enforce max depth
- **WHEN** call stack depth exceeds 5
- **THEN** system SHALL block further nesting and return error

#### Scenario: Track call chain
- **WHEN** any agent call is made
- **THEN** system SHALL record (caller, callee, timestamp) in call chain

#### Scenario: Detect semantic cycles
- **WHEN** agent outputs lead to same input pattern repeatedly
- **THEN** system SHALL detect and break the semantic loop

#### Scenario: Reset cycle counters
- **WHEN** successful progress is made
- **THEN** system MAY reset cycle counters to allow legitimate repeated calls

#### Scenario: Exempt whitelisted patterns
- **WHEN** cycle pattern matches known-safe pattern (e.g., polling)
- **THEN** system MAY allow with warning instead of blocking

### Requirement: System SHALL implement timeout and retry mechanism
The system SHALL handle agent timeouts and implement retry logic.

#### Scenario: Agent timeout
- **WHEN** agent execution exceeds 60 seconds
- **THEN** system SHALL cancel execution and log timeout error

#### Scenario: Automatic retry
- **WHEN** agent execution fails
- **THEN** system SHALL retry up to 3 times with exponential backoff

#### Scenario: Escalate after max retries
- **WHEN** all 3 retries fail
- **THEN** system SHALL trigger human intervention

#### Scenario: Configurable timeouts
- **WHEN** agent is configured
- **THEN** timeout SHALL be configurable per agent type (default 60s, research 120s, brainstorm 90s)

#### Scenario: Graceful cancellation
- **WHEN** timeout triggers
- **THEN** system SHALL attempt graceful cancellation before force-kill

#### Scenario: Partial result preservation
- **WHEN** agent times out with partial results
- **THEN** system SHALL preserve partial results for potential recovery

#### Scenario: Backoff configuration
- **WHEN** implementing retry backoff
- **THEN** delays SHALL be: 1s, 3s, 9s (base 3 exponential)

#### Scenario: Circuit breaker integration
- **WHEN** an agent fails 3 consecutive times
- **THEN** system SHALL trip circuit breaker and skip that agent for 5 minutes

### Requirement: System SHALL implement audit logging
The system SHALL record all agent calls for audit and debugging.

#### Scenario: Log agent call
- **WHEN** any agent is invoked
- **THEN** system SHALL log caller, callee, input summary, output summary, duration, status

#### Scenario: Trace propagation
- **WHEN** agent calls sub-agent
- **THEN** system SHALL propagate trace_id for correlation

#### Scenario: Query audit logs
- **WHEN** user requests audit trail for session
- **THEN** system SHALL return all related log entries ordered by timestamp

#### Scenario: Audit log schema
- **WHEN** creating audit log entry
- **THEN** it SHALL include: id, trace_id, span_id, parent_span_id, caller_agent, callee_agent, input_summary, output_summary, status, duration_ms, error_message, created_at

#### Scenario: Input/output truncation
- **WHEN** logging input/output
- **THEN** system SHALL truncate to 500 characters max per field

#### Scenario: Sensitive data masking
- **WHEN** logging contains sensitive data
- **THEN** system SHALL mask credentials, tokens, and PII

#### Scenario: Log retention policy
- **WHEN** audit logs exceed 30 days
- **THEN** system SHALL archive to cold storage or delete based on policy

#### Scenario: Performance logging
- **WHEN** logging agent call
- **THEN** system SHALL include memory_used_mb and tokens_consumed

### Requirement: System SHALL support state checkpointing
The system SHALL checkpoint agent state for recovery and replay.

#### Scenario: Create checkpoint
- **WHEN** agent completes a major step
- **THEN** system SHALL save state checkpoint to PostgreSQL via LangGraph Checkpointer

#### Scenario: Resume from checkpoint
- **WHEN** user reconnects after disconnection
- **THEN** system SHALL resume execution from last checkpoint

#### Scenario: Replay for debugging
- **WHEN** developer requests execution replay
- **THEN** system SHALL replay from checkpoint with same inputs

#### Scenario: Checkpoint granularity
- **WHEN** checkpointing
- **THEN** system SHALL checkpoint after: tool calls, agent handoffs, phase transitions

#### Scenario: Checkpoint cleanup
- **WHEN** session completes successfully
- **THEN** intermediate checkpoints MAY be cleaned up (keep final only)

#### Scenario: Checkpoint versioning
- **WHEN** checkpoint format changes
- **THEN** system SHALL maintain backward compatibility for 2 versions

#### Scenario: Checkpoint size limits
- **WHEN** state size exceeds 1MB
- **THEN** system SHALL compress or split checkpoint

### Requirement: System SHALL implement progress reporting
The system SHALL report execution progress to frontend in real-time.

#### Scenario: Progress event emission
- **WHEN** task status changes
- **THEN** system SHALL emit progress event via WebSocket

#### Scenario: Progress percentage calculation
- **WHEN** reporting progress
- **THEN** system SHALL calculate: (completed_tasks + 0.5 * in_progress_tasks) / total_tasks

#### Scenario: Phase progress tracking
- **WHEN** agent moves between phases
- **THEN** system SHALL report phase name and phase progress

#### Scenario: ETA estimation
- **WHEN** progress is reported
- **THEN** system MAY include estimated time remaining based on historical data

#### Scenario: Stalled progress detection
- **WHEN** no progress for > 30 seconds
- **THEN** system SHALL emit stall warning event

### Requirement: System SHALL implement error classification
The system SHALL classify errors for appropriate handling.

#### Scenario: Classify transient errors
- **WHEN** error is network timeout or temporary service unavailability
- **THEN** system SHALL classify as transient and retry

#### Scenario: Classify permanent errors
- **WHEN** error is validation failure or resource not found
- **THEN** system SHALL classify as permanent and fail fast

#### Scenario: Classify partial errors
- **WHEN** operation partially succeeds
- **THEN** system SHALL classify as partial and report both success and failure

#### Scenario: Error escalation path
- **WHEN** error cannot be automatically resolved
- **THEN** system SHALL follow escalation path: retry → fallback → human intervention

#### Scenario: Error context preservation
- **WHEN** error occurs
- **THEN** system SHALL preserve full context for debugging

### Requirement: System SHALL support execution metrics
The system SHALL collect and expose execution metrics.

#### Scenario: Collect latency metrics
- **WHEN** agent executes
- **THEN** system SHALL record latency histogram

#### Scenario: Collect success rate
- **WHEN** agent completes
- **THEN** system SHALL update success/failure counters

#### Scenario: Expose Prometheus metrics
- **WHEN** metrics endpoint is called
- **THEN** system SHALL return Prometheus-formatted metrics

#### Scenario: Track resource usage
- **WHEN** agent executes
- **THEN** system SHALL track token usage, memory usage, and API calls

#### Scenario: Alert on anomalies
- **WHEN** metrics exceed thresholds
- **THEN** system SHALL emit alert events
