# backend-services Specification

## Purpose
TBD - created by archiving change add-service-completion. Update Purpose after archive.
## Requirements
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

#### Scenario: Batch intervention handling
- **WHEN** multiple related interventions are pending
- **THEN** system SHALL support batch approval/rejection

#### Scenario: Intervention analytics
- **WHEN** admin requests intervention metrics
- **THEN** system SHALL return: count by reason, avg response time, approval rate

---

### Requirement: Decision Explanation Service

The system SHALL provide a decision explanation service that generates human-readable explanations for AI decisions, including reasoning chains and risk analysis.

#### Scenario: Generate decision explanation
- **WHEN** a user requests an explanation for a decision_id
- **THEN** the system SHALL return a structured explanation containing:
  - Summary of the decision
  - Reasoning chain with steps
  - Risk factors considered
  - Alternative options evaluated

#### Scenario: Visualize reasoning chain
- **WHEN** a user requests reasoning chain visualization
- **THEN** the system SHALL return a graph representation of the decision process
- **AND** include confidence scores at each step

#### Scenario: Compare decision alternatives
- **WHEN** a user requests comparison of decision alternatives
- **THEN** the system SHALL return a comparison table with pros, cons, and risk scores for each alternative

---

### Requirement: Execution Monitoring Service

The system SHALL provide an execution monitoring service that tracks the execution of approved decisions, handles step confirmation, and supports rollback operations.

#### Scenario: Start execution
- **WHEN** an approved decision is submitted for execution
- **THEN** the system SHALL create an execution record with status "running"
- **AND** begin tracking progress of each step

#### Scenario: Confirm step completion
- **WHEN** a step in the execution plan is completed
- **THEN** the system SHALL update the step status to "completed"
- **AND** proceed to the next step if dependencies are met

#### Scenario: Handle execution failure
- **WHEN** a step fails during execution
- **THEN** the system SHALL mark the step as "failed"
- **AND** pause execution
- **AND** notify operators for intervention

#### Scenario: Rollback execution
- **WHEN** a rollback is requested for a running or failed execution
- **THEN** the system SHALL execute rollback steps in reverse order
- **AND** restore system state to pre-execution condition
- **AND** log all rollback actions

---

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

#### Scenario: Cancel agent execution
- **WHEN** client sends POST to `/api/v1/agent/cancel/{session_id}`
- **THEN** system SHALL gracefully cancel running agent
- **AND** return partial results if available

#### Scenario: Get agent history
- **WHEN** client sends GET to `/api/v1/agent/history/{session_id}`
- **THEN** system SHALL return full execution history with all events

---

### Requirement: Agent Run Endpoint Specification
The backend SHALL implement the `/api/v1/agent/run` endpoint with proper validation.

#### Scenario: Request validation
- **WHEN** request is received
- **THEN** system SHALL validate: message (required, max 10000 chars), session_id (optional UUID), context (optional object)

#### Scenario: Response format
- **WHEN** agent completes
- **THEN** response SHALL include: session_id, result, messages[], tool_calls[], duration_ms, token_usage

#### Scenario: Error response format
- **WHEN** agent execution fails
- **THEN** response SHALL include: error_code, error_message, partial_results (if any), retry_suggested

#### Scenario: Timeout handling
- **WHEN** execution exceeds 120 seconds
- **THEN** system SHALL return timeout error with partial results

---

### Requirement: WebSocket Stream Endpoint Specification
The backend SHALL implement the `/api/v1/agent/stream` WebSocket endpoint.

#### Scenario: Connection authentication
- **WHEN** client connects
- **THEN** system SHALL authenticate via JWT token in query param or header

#### Scenario: Event format
- **WHEN** streaming events
- **THEN** events SHALL be JSON with: type, payload, sequence, timestamp

#### Scenario: Supported event types
- **WHEN** streaming
- **THEN** system SHALL emit: text, tool_call, tool_result, ui, intervention, progress, error, done, heartbeat

#### Scenario: Bidirectional communication
- **WHEN** client sends message
- **THEN** system SHALL process: user_message, intervention_response, cancel_request

#### Scenario: Connection management
- **WHEN** connection is established
- **THEN** system SHALL register connection for session
- **AND** clean up on disconnect

#### Scenario: Heartbeat mechanism
- **WHEN** stream is idle
- **THEN** system SHALL send heartbeat every 30 seconds
- **AND** disconnect if client doesn't respond to 2 consecutive heartbeats

---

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

#### Scenario: Audit log table schema
- **WHEN** storing audit log
- **THEN** table SHALL have: id, trace_id, span_id, parent_span_id, session_id, caller_agent, callee_agent, input_summary (500 char), output_summary (500 char), status, error_message, duration_ms, tokens_input, tokens_output, created_at

#### Scenario: Log partitioning
- **WHEN** table grows large
- **THEN** system SHALL partition by created_at (monthly partitions)

#### Scenario: Log retention
- **WHEN** logs exceed retention period (90 days default)
- **THEN** system SHALL archive to cold storage

---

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

#### Scenario: Checkpoint table schema
- **WHEN** storing checkpoint
- **THEN** table SHALL have: id, session_id, thread_id, checkpoint_id, state_data (JSONB), created_at

#### Scenario: Checkpoint compression
- **WHEN** state exceeds 100KB
- **THEN** system SHALL compress before storage

#### Scenario: Checkpoint cleanup
- **WHEN** session completes successfully
- **THEN** system MAY remove intermediate checkpoints after 7 days

---

### Requirement: Agent TodoList API
The backend SHALL provide API for managing agent TodoLists.

#### Scenario: Create TodoList
- **WHEN** agent creates TodoList
- **THEN** system SHALL persist with session_id association

#### Scenario: Update TodoItem
- **WHEN** task status changes
- **THEN** system SHALL update in database and emit event

#### Scenario: Get TodoList
- **WHEN** client requests TodoList for session
- **THEN** system SHALL return all items with current status

#### Scenario: TodoItem table schema
- **WHEN** storing TodoItem
- **THEN** table SHALL have: id, session_id, list_id, description, status, priority, blocked_by[], created_at, updated_at, completed_at

---

### Requirement: Agent Metrics and Monitoring
The backend SHALL expose metrics for agent execution monitoring.

#### Scenario: Prometheus metrics endpoint
- **WHEN** `/metrics` is called
- **THEN** system SHALL return Prometheus-formatted metrics

#### Scenario: Agent execution metrics
- **WHEN** agent executes
- **THEN** system SHALL record: execution_count, execution_duration_histogram, error_count, token_usage

#### Scenario: Per-agent metrics
- **WHEN** recording metrics
- **THEN** system SHALL tag with: agent_type, status, error_type

#### Scenario: Intervention metrics
- **WHEN** intervention occurs
- **THEN** system SHALL record: trigger_reason, response_time, outcome

#### Scenario: Real-time dashboard data
- **WHEN** dashboard requests stats
- **THEN** system SHALL return: active_sessions, agents_running, interventions_pending

---

### Requirement: Agent Configuration API
The backend SHALL provide API for managing agent configurations.

#### Scenario: Get agent config
- **WHEN** client requests agent configuration
- **THEN** system SHALL return: prompts, tools, thresholds, timeouts

#### Scenario: Update agent config
- **WHEN** admin updates configuration
- **THEN** system SHALL validate and persist changes
- **AND** new sessions SHALL use updated config

#### Scenario: Config versioning
- **WHEN** config changes
- **THEN** system SHALL maintain version history

#### Scenario: Config validation
- **WHEN** config is submitted
- **THEN** system SHALL validate against schema before saving

---

### Requirement: Agent Health Check
The backend SHALL implement health checks for agent system.

#### Scenario: Health endpoint
- **WHEN** `/health/agents` is called
- **THEN** system SHALL return status of: supervisor, agents, checkpointer, MCP connections

#### Scenario: Dependency health
- **WHEN** checking health
- **THEN** system SHALL verify: database, Redis, Neo4j, Milvus, LLM service

#### Scenario: Degraded mode indicator
- **WHEN** some dependencies are unhealthy
- **THEN** system SHALL indicate degraded mode with affected capabilities

---

### Requirement: Rate Limiting for Agent API
The backend SHALL implement rate limiting to prevent abuse.

#### Scenario: Per-user rate limit
- **WHEN** user exceeds rate limit
- **THEN** system SHALL return 429 with retry-after header

#### Scenario: Rate limit tiers
- **WHEN** applying rate limits
- **THEN** system SHALL use: free (10/min), standard (60/min), premium (unlimited)

#### Scenario: Token-based rate limiting
- **WHEN** tracking usage
- **THEN** system SHALL also limit by tokens consumed (100K/day free)

---

### Requirement: Agent Session Management
The backend SHALL manage agent session lifecycle.

#### Scenario: Create session
- **WHEN** new agent conversation starts
- **THEN** system SHALL create session with unique ID and metadata

#### Scenario: Session expiration
- **WHEN** session is idle for 30 minutes
- **THEN** system SHALL mark as expired and clean up resources

#### Scenario: Session cleanup
- **WHEN** session expires or completes
- **THEN** system SHALL: close WebSocket, save final state, release memory

#### Scenario: Session listing
- **WHEN** user requests sessions
- **THEN** system SHALL return paginated list with status and summary

#### Scenario: Session resume
- **WHEN** user resumes expired session (within 24h)
- **THEN** system SHALL restore from checkpoint if available

