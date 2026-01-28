# backend-services Delta Specification

## MODIFIED Requirements

### Requirement: Human-AI Collaboration Service
The system SHALL provide a human-AI collaboration service that enables feedback collection, approval workflows, and task escalation between AI agents and human operators, extended to support new agent system interventions.

#### Scenario: Submit feedback on AI decision
- **WHEN** a user submits feedback on an AI decision with decision_id, feedback_type, score, and optional comments
- **THEN** the system SHALL record the feedback and return a feedback_id
- **AND** if feedback_type is "correction", the system SHALL apply the correction data

#### Scenario: Request human approval
- **WHEN** an AI agent requests human approval for a high-risk task
- **THEN** the system SHALL create an approval request with status "pending"
- **AND** assign the request to an available operator
- **AND** set an expiration time based on configuration

#### Scenario: Escalate task to human
- **WHEN** an AI agent escalates a task due to low confidence or high risk
- **THEN** the system SHALL create an escalation record
- **AND** assign a handler based on priority
- **AND** notify the assigned handler

#### Scenario: Approve or reject task
- **WHEN** an operator approves or rejects a pending approval
- **THEN** the system SHALL update the approval status
- **AND** log the decision with operator ID and timestamp

#### Scenario: Handle agent intervention request
- **WHEN** new agent system triggers human intervention via HumanInterventionDecider
- **THEN** the system SHALL create intervention record with trigger reason
- **AND** pause agent execution until response received
- **AND** resume agent with intervention context after human response

## ADDED Requirements

### Requirement: Agent Orchestration API
The backend SHALL provide API endpoints for agent execution and management.

#### Scenario: Run agent (non-streaming)
- **WHEN** client sends POST to `/api/v1/agent/run` with message and context
- **THEN** system SHALL invoke agent orchestrator and return execution result

#### Scenario: Stream agent execution
- **WHEN** client connects to WebSocket at `/api/v1/agent/stream`
- **THEN** system SHALL establish bidirectional connection
- **AND** stream agent events in real-time
- **AND** accept human intervention responses

#### Scenario: Get agent state
- **WHEN** client sends GET to `/api/v1/agent/state/{session_id}`
- **THEN** system SHALL return current supervisor state, agent states, and todos

#### Scenario: Resolve intervention
- **WHEN** client sends POST to `/api/v1/agent/intervention/{session_id}/resolve`
- **THEN** system SHALL record human response
- **AND** resume agent execution with intervention context

### Requirement: Agent Audit Logging
The backend SHALL record all agent calls for audit and debugging.

#### Scenario: Log agent invocation
- **WHEN** any agent is invoked
- **THEN** system SHALL insert audit log with caller, callee, input_summary, output_summary, duration_ms, status

#### Scenario: Query audit logs by session
- **WHEN** client requests audit logs for session_id
- **THEN** system SHALL return all related log entries ordered by timestamp

#### Scenario: Query audit logs by trace
- **WHEN** client requests audit logs for trace_id
- **THEN** system SHALL return all entries in the call chain

### Requirement: Agent State Persistence
The backend SHALL persist agent state for recovery and replay.

#### Scenario: Checkpoint agent state
- **WHEN** agent completes major step
- **THEN** system SHALL save checkpoint via LangGraph PostgresSaver

#### Scenario: Resume from checkpoint
- **WHEN** client reconnects with session_id
- **THEN** system SHALL load last checkpoint and resume execution

#### Scenario: List session checkpoints
- **WHEN** client requests checkpoints for session
- **THEN** system SHALL return list of checkpoint IDs with timestamps
