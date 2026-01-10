# Chat-Driven Agent Capability

## ADDED Requirements

### Requirement: Intent Routing

The system SHALL classify user messages and route them to the appropriate backend module (GMCP, ISDP, or FCDS) based on intent analysis.

#### Scenario: Route data query to GMCP
- **WHEN** user sends "查看XX变电站的运行数据"
- **THEN** Router Agent classifies intent as GMCP/data-ingestion
- **AND** routes request to GMCP module agent

#### Scenario: Route scheduling request to ISDP
- **WHEN** user sends "制定明天的检修计划"
- **THEN** Router Agent classifies intent as ISDP/scheduling
- **AND** routes request to ISDP module agent

#### Scenario: Route fault handling to FCDS
- **WHEN** user sends "诊断当前告警的故障原因"
- **THEN** Router Agent classifies intent as FCDS/diagnosis
- **AND** routes request to FCDS module agent

#### Scenario: Handle ambiguous intent
- **WHEN** user message cannot be classified with high confidence
- **THEN** system requests clarification before proceeding

---

### Requirement: Tool-Driven Execution

The system SHALL execute user requests by invoking backend service APIs through a typed tool interface, not by generating free-form responses.

#### Scenario: Fetch real-time data via tool
- **WHEN** user requests equipment status
- **THEN** system invokes `fetch_realtime_data` tool with equipment_ids
- **AND** returns structured data from GMCP data-ingestion service

#### Scenario: Generate plan via tool
- **WHEN** user requests a scheduling plan
- **THEN** system invokes `generate_plan` tool with constraints
- **AND** returns plan structure from ISDP scheduling service

#### Scenario: Diagnose fault via tool
- **WHEN** user requests fault diagnosis
- **THEN** system invokes `diagnose_fault` tool with alarm context
- **AND** returns diagnosis result from FCDS diagnosis service

#### Scenario: Tool execution failure
- **WHEN** tool invocation fails after max retries
- **THEN** system reports error with failure reason
- **AND** suggests alternative actions or manual fallback

---

### Requirement: Execution Plan Generation

The system SHALL generate a multi-step execution plan for complex requests and present it to the user before execution.

#### Scenario: Generate inspection plan
- **WHEN** user requests "巡检XX区域设备状态"
- **THEN** system generates a plan with steps: data_fetch → anomaly_detection → topology_correlation → assessment
- **AND** presents plan to user for confirmation

#### Scenario: Generate fault recovery plan
- **WHEN** user requests fault handling for critical alarm
- **THEN** system generates a plan with steps: alarm_fusion → diagnosis → impact_assessment → plan_generation → evaluation
- **AND** presents plan with estimated time and risk level

#### Scenario: Skip planning for simple queries
- **WHEN** user requests simple data lookup (e.g., "当前有多少告警")
- **THEN** system executes directly without plan confirmation

---

### Requirement: Real-Time Execution Monitoring

The system SHALL provide real-time visibility into tool execution progress via streaming updates.

#### Scenario: Stream execution progress
- **WHEN** plan execution begins
- **THEN** system streams progress updates for each tool invocation
- **AND** displays current step, elapsed time, and partial results

#### Scenario: Support execution pause
- **WHEN** user requests to pause execution
- **THEN** system pauses after completing current tool invocation
- **AND** preserves state for later resume

#### Scenario: Support execution cancellation
- **WHEN** user cancels ongoing execution
- **THEN** system stops execution immediately
- **AND** returns partial results if available

---

### Requirement: Confirmation Gates

The system SHALL require explicit user confirmation before executing high-risk operations.

#### Scenario: Confirm plan execution
- **WHEN** execution plan includes tools marked as high-risk
- **THEN** system presents confirmation dialog with operation details
- **AND** proceeds only after user approval

#### Scenario: Confirm ticket submission
- **WHEN** user approves generated operation ticket
- **THEN** system requests final confirmation before submission
- **AND** includes ticket content summary in confirmation

#### Scenario: Reject without confirmation
- **WHEN** user declines confirmation
- **THEN** system aborts the operation
- **AND** returns to conversational state

---

### Requirement: Card-Based Response Formatting

The system SHALL format tool execution results as structured UI cards with defined types and action buttons.

#### Scenario: Format diagnosis result as DiagnosisCard
- **WHEN** fault diagnosis completes
- **THEN** system renders DiagnosisCard with fault_type, root_cause, confidence, evidence, and recommendations
- **AND** includes action buttons: "生成工单", "执行处置", "导出报告"

#### Scenario: Format plan as PlanCard
- **WHEN** plan generation completes
- **THEN** system renders PlanCard with steps, status, and estimated duration
- **AND** includes action buttons: "确认执行", "调整计划"

#### Scenario: Format ticket as TicketDraftCard
- **WHEN** ticket generation completes
- **THEN** system renders TicketDraftCard with ticket content and validation results
- **AND** includes action buttons: "提交审批", "编辑票据", "下载PDF"

---

### Requirement: Quick Actions

The system SHALL provide module-specific quick action buttons that trigger pre-defined workflows without requiring natural language input.

#### Scenario: Execute quick action
- **WHEN** user clicks "故障诊断" quick action button
- **THEN** system triggers fault_diagnosis_flow with default parameters
- **AND** displays parameter confirmation if requires_confirmation is true

#### Scenario: Load module-specific actions
- **WHEN** user context is set to FCDS/diagnosis module
- **THEN** QuickActionBar displays FCDS-diagnosis-specific actions
- **AND** hides unrelated module actions

#### Scenario: Custom quick action parameters
- **WHEN** quick action has params_schema defined
- **THEN** system displays parameter input form before execution

---

### Requirement: Session Context Management

The system SHALL maintain conversation context across turns and provide relevant context to each agent invocation.

#### Scenario: Reference previous results
- **WHEN** user says "对刚才的诊断结果生成工单"
- **THEN** system retrieves previous DiagnosisCard from session
- **AND** passes diagnosis data to ticket generation tool

#### Scenario: Context window limit
- **WHEN** conversation exceeds context window size
- **THEN** system summarizes older messages
- **AND** retains key entities and recent tool results

#### Scenario: New session starts clean
- **WHEN** user starts a new chat session
- **THEN** system initializes empty context
- **AND** does not carry over previous session state

---

### Requirement: Error Handling and Graceful Degradation

The system SHALL handle errors gracefully and provide actionable feedback to users.

#### Scenario: Service unavailable
- **WHEN** backend service is unreachable
- **THEN** system informs user of the specific service issue
- **AND** suggests retry or alternative manual steps

#### Scenario: Partial tool failure
- **WHEN** some tools in a plan fail while others succeed
- **THEN** system presents partial results from successful tools
- **AND** offers retry for failed tools or plan modification

#### Scenario: LLM parsing error
- **WHEN** LLM output cannot be parsed as valid tool call
- **THEN** system retries with clarified prompt
- **AND** falls back to asking user for clarification if retry fails

---

### Requirement: Audit and Tracing

The system SHALL log all agent decisions, tool invocations, and user confirmations for audit purposes.

#### Scenario: Log tool invocation
- **WHEN** any tool is invoked
- **THEN** system logs tool name, input parameters, output data, duration, and status
- **AND** associates log with session_id and user_id

#### Scenario: Log confirmation decision
- **WHEN** user confirms or rejects a confirmation gate
- **THEN** system logs the decision with timestamp and operation context

#### Scenario: Trace request end-to-end
- **WHEN** request processing completes
- **THEN** system generates trace_id linking all related logs
- **AND** trace can be retrieved for debugging or compliance
