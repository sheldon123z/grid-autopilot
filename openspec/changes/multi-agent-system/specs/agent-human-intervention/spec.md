# Agent Human Intervention Specification

## ADDED Requirements

### Requirement: System SHALL implement HumanInterventionDecider
The system SHALL implement a HumanInterventionDecider class to determine when human intervention is needed.

#### Scenario: Initialize decider
- **WHEN** HumanInterventionDecider is instantiated
- **THEN** it SHALL load CRITICAL_OPERATIONS keywords and thresholds from configuration

#### Scenario: Evaluate intervention need
- **WHEN** should_involve_human() is called
- **THEN** it SHALL return (should_intervene: bool, reason: str) tuple

#### Scenario: Configure thresholds
- **WHEN** configuring decider
- **THEN** CONFIDENCE_THRESHOLD SHALL default to 0.7, MAX_FAILURES SHALL default to 2

### Requirement: System SHALL trigger human intervention for critical operations
The system SHALL pause and request human confirmation when agent task involves critical grid operations.

#### Scenario: Detect outage operation
- **WHEN** task contains keywords: 停电, 倒闸, 跳闸, 紧急处置
- **THEN** system SHALL pause execution and request human confirmation

#### Scenario: Detect safety-critical action
- **WHEN** generated solution affects more than 1000 users
- **THEN** system SHALL flag as critical and require human approval

#### Scenario: Detect irreversible actions
- **WHEN** action involves: 删除, 格式化, 永久, 不可恢复
- **THEN** system SHALL require human confirmation

#### Scenario: Detect financial impact
- **WHEN** action involves cost > 10000 CNY or revenue impact
- **THEN** system SHALL require human approval

#### Scenario: Detect regulatory compliance
- **WHEN** action affects regulatory-controlled operations
- **THEN** system SHALL require human oversight

#### Scenario: Critical operation keyword list
- **WHEN** checking for critical operations
- **THEN** keywords SHALL include: 停电, 倒闸, 跳闸, 紧急处置, 切除, 隔离, 投运, 退运, 合闸, 分闸

### Requirement: System SHALL trigger human intervention for low confidence results
The system SHALL request human review when agent confidence is below threshold.

#### Scenario: Low confidence diagnosis
- **WHEN** diagnosis result has confidence < 0.7
- **THEN** system SHALL present result with intervention request

#### Scenario: Present confidence context
- **WHEN** intervention is triggered by low confidence
- **THEN** system SHALL display confidence score and factors contributing to uncertainty

#### Scenario: Confidence score breakdown
- **WHEN** presenting low confidence
- **THEN** system SHALL show: overall_confidence, data_quality_score, model_certainty, evidence_strength

#### Scenario: Alternative hypotheses
- **WHEN** confidence is low
- **THEN** system SHALL present alternative possibilities with their confidence scores

#### Scenario: Gradual confidence warning
- **WHEN** confidence is between 0.7 and 0.8
- **THEN** system SHALL warn but not require intervention (optional review)

### Requirement: System SHALL trigger human intervention after multiple failures
The system SHALL escalate to human when agent execution fails repeatedly.

#### Scenario: Escalate after failures
- **WHEN** same task fails more than 2 times
- **THEN** system SHALL stop retrying and request human intervention

#### Scenario: Present failure context
- **WHEN** intervention is triggered by failures
- **THEN** system SHALL display failure history and error messages

#### Scenario: Failure pattern analysis
- **WHEN** presenting failures
- **THEN** system SHALL identify common patterns (e.g., all timeout, all validation error)

#### Scenario: Suggested actions
- **WHEN** escalating failures
- **THEN** system SHALL suggest: retry with modifications, skip task, manual execution, abort workflow

#### Scenario: Differentiate failure types
- **WHEN** analyzing failures
- **THEN** system SHALL distinguish: transient (retry), permanent (human needed), partial (review)

### Requirement: System SHALL respect explicit user confirmation requests
The system SHALL pause when user explicitly requests confirmation.

#### Scenario: Detect confirmation request
- **WHEN** user message contains: 请确认, 需要审批, 帮我检查
- **THEN** system SHALL mark subsequent decision points for confirmation

#### Scenario: Clear confirmation flag
- **WHEN** user provides confirmation
- **THEN** system SHALL clear the explicit confirmation flag

#### Scenario: Confirmation scope
- **WHEN** user requests confirmation
- **THEN** system SHALL clarify: this decision only, all decisions, until further notice

#### Scenario: Confirmation timeout
- **WHEN** confirmation is requested but user doesn't respond in 10 minutes
- **THEN** system SHALL send reminder notification

### Requirement: System SHALL support LLM-suggested intervention
The system SHALL allow LLM to suggest human intervention through metadata.

#### Scenario: LLM suggests intervention
- **WHEN** agent returns result with `llm_suggests_human=True` in metadata
- **THEN** system SHALL trigger intervention with LLM-provided reason

#### Scenario: LLM confidence override
- **WHEN** LLM detects nuanced situation requiring human judgment
- **THEN** LLM SHALL set metadata flag regardless of confidence score

#### Scenario: LLM-detected ambiguity
- **WHEN** LLM detects ambiguous user intent
- **THEN** LLM SHALL suggest intervention for clarification

#### Scenario: LLM-detected risk
- **WHEN** LLM identifies potential safety or business risk
- **THEN** LLM SHALL suggest intervention with risk description

#### Scenario: LLM-detected policy violation
- **WHEN** LLM detects potential policy or compliance issue
- **THEN** LLM SHALL suggest intervention with policy reference

### Requirement: System SHALL provide intervention UI with context
The system SHALL display comprehensive context when requesting human intervention.

#### Scenario: Display intervention modal
- **WHEN** intervention is triggered
- **THEN** system SHALL display: reason, current analysis summary, options, recommended default

#### Scenario: Support multiple choice response
- **WHEN** intervention requires decision
- **THEN** system SHALL present predefined options plus custom input field

#### Scenario: Support text comment
- **WHEN** human provides response
- **THEN** system SHALL accept optional comment for audit trail

#### Scenario: Rich context display
- **WHEN** displaying intervention context
- **THEN** system SHALL show: task description, current progress, relevant data, history

#### Scenario: Urgency indication
- **WHEN** intervention has deadline
- **THEN** system SHALL display countdown and urgency level (high/medium/low)

#### Scenario: Related documentation links
- **WHEN** displaying intervention
- **THEN** system SHALL include links to relevant regulations, procedures, or cases

#### Scenario: Previous decisions reference
- **WHEN** similar intervention occurred before
- **THEN** system SHALL show previous decision for reference

### Requirement: System SHALL support intervention options configuration
The system SHALL allow configuring intervention options per scenario type.

#### Scenario: Default options
- **WHEN** no specific options configured
- **THEN** system SHALL present: Approve, Reject, Modify, Defer

#### Scenario: Custom options per scenario
- **WHEN** scenario has custom options
- **THEN** system SHALL present configured options (e.g., for outage: Approve, Reschedule, Cancel)

#### Scenario: Recommended option highlighting
- **WHEN** presenting options
- **THEN** system SHALL highlight recommended option with reasoning

#### Scenario: Option consequences
- **WHEN** presenting options
- **THEN** system SHALL describe consequence of each option

### Requirement: System SHALL record intervention decisions
The system SHALL log all human intervention events and decisions.

#### Scenario: Log intervention trigger
- **WHEN** intervention is triggered
- **THEN** system SHALL log trigger reason, context, timestamp

#### Scenario: Log human response
- **WHEN** human provides response
- **THEN** system SHALL log user_id, choice, comment, response_time

#### Scenario: Continue execution after intervention
- **WHEN** human approves continuation
- **THEN** system SHALL resume agent execution with intervention context

#### Scenario: Intervention schema
- **WHEN** recording intervention
- **THEN** record SHALL include: id, session_id, trigger_reason, trigger_type, context_snapshot, options, selected_option, user_id, user_comment, response_time_ms, created_at, resolved_at

#### Scenario: Intervention analytics
- **WHEN** querying intervention history
- **THEN** system SHALL support aggregation by: reason, user, outcome, response_time

#### Scenario: Response time tracking
- **WHEN** human responds
- **THEN** system SHALL record time from trigger to response

### Requirement: System SHALL support intervention escalation
The system SHALL escalate interventions based on urgency and unresponsiveness.

#### Scenario: First-level escalation
- **WHEN** intervention not responded in 5 minutes
- **THEN** system SHALL send reminder to original user

#### Scenario: Second-level escalation
- **WHEN** intervention not responded in 15 minutes
- **THEN** system SHALL escalate to supervisor role

#### Scenario: Emergency escalation
- **WHEN** intervention is marked urgent AND not responded in 5 minutes
- **THEN** system SHALL escalate immediately to on-call personnel

#### Scenario: Escalation notification
- **WHEN** escalation occurs
- **THEN** system SHALL notify via configured channels (WebSocket, email, SMS)

### Requirement: System SHALL support intervention delegation
The system SHALL allow users to delegate intervention to others.

#### Scenario: Delegate to specific user
- **WHEN** user delegates intervention
- **THEN** system SHALL transfer intervention to specified user

#### Scenario: Delegate to role
- **WHEN** user delegates to role
- **THEN** system SHALL assign to available user with that role

#### Scenario: Delegation audit
- **WHEN** intervention is delegated
- **THEN** system SHALL record delegation chain

### Requirement: System SHALL support batch interventions
The system SHALL allow resolving multiple related interventions together.

#### Scenario: Group related interventions
- **WHEN** multiple interventions are related (same session or task)
- **THEN** system SHALL offer batch resolution option

#### Scenario: Batch approval
- **WHEN** user approves batch
- **THEN** system SHALL apply same decision to all grouped interventions

#### Scenario: Selective batch
- **WHEN** user wants partial batch
- **THEN** system SHALL allow selecting which interventions to include
