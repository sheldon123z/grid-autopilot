# Agent Supervisor Specification

## ADDED Requirements

### Requirement: Supervisor Agent SHALL route tasks to appropriate sub-agents
The Supervisor Agent SHALL analyze user intent and route tasks to the most appropriate sub-agent (Deep Research, Knowledge Retrieval, or Brainstorm) based on task characteristics.

#### Scenario: Route knowledge query to Knowledge Agent
- **WHEN** user asks "什么是差动保护的原理？"
- **THEN** Supervisor SHALL identify this as a knowledge retrieval task and handoff to Knowledge Retrieval Agent

#### Scenario: Route research request to Deep Research Agent
- **WHEN** user asks "分析一下 #1 主变跳闸的深层原因"
- **THEN** Supervisor SHALL identify this as a research task and handoff to Deep Research Agent

#### Scenario: Route creative request to Brainstorm Agent
- **WHEN** user asks "帮我设计一个停电检修方案"
- **THEN** Supervisor SHALL identify this as a creative task and handoff to Brainstorm Agent

#### Scenario: Route ambiguous request with clarification
- **WHEN** user asks "帮我处理这个故障" without sufficient context
- **THEN** Supervisor SHALL request clarification before routing

#### Scenario: Route multi-intent request
- **WHEN** user asks "查一下差动保护原理，然后分析这次主变跳闸是不是差动保护误动"
- **THEN** Supervisor SHALL decompose into Knowledge query then Deep Research, executing sequentially

### Requirement: Supervisor Agent SHALL orchestrate multi-agent collaboration
The Supervisor Agent SHALL coordinate multiple agents when a task requires collaboration between different agents.

#### Scenario: Coordinate research then brainstorm workflow
- **WHEN** user asks "调研一下继电保护最新技术，然后给出改进建议"
- **THEN** Supervisor SHALL first call Deep Research Agent for research, then pass results to Brainstorm Agent for suggestions

#### Scenario: Coordinate knowledge retrieval and research
- **WHEN** Deep Research Agent requests knowledge lookup during execution
- **THEN** Supervisor SHALL coordinate the handoff to Knowledge Agent and return results to Deep Research Agent

#### Scenario: Coordinate iterative brainstorm with knowledge support
- **WHEN** Brainstorm Agent needs additional information during refinement phase
- **THEN** Supervisor SHALL orchestrate Knowledge Agent lookup without losing brainstorm context

#### Scenario: Handle failed agent gracefully
- **WHEN** a sub-agent fails during multi-agent workflow
- **THEN** Supervisor SHALL decide whether to retry, skip, or abort based on failure severity

### Requirement: Supervisor Agent SHALL support direct handoff for simple tasks
The Supervisor Agent SHALL allow sub-agents to directly handoff to other agents for simple single-call requests without routing back through Supervisor.

#### Scenario: Direct handoff from Deep Research to Knowledge
- **WHEN** Deep Research Agent needs a single knowledge lookup
- **THEN** Deep Research Agent SHALL directly call Knowledge Agent using handoff_tool without Supervisor intervention

#### Scenario: Simple task bypass Supervisor
- **WHEN** task complexity score < 0.3 and involves only one agent
- **THEN** request SHALL be handled directly by target agent without Supervisor orchestration

#### Scenario: Direct handoff chain limit
- **WHEN** direct handoff chain reaches depth 3
- **THEN** control SHALL return to Supervisor for orchestration

### Requirement: Supervisor Agent SHALL manage global state
The Supervisor Agent SHALL maintain global state including active agents, current task, and execution progress.

#### Scenario: Track active agents
- **WHEN** any sub-agent starts or stops execution
- **THEN** Supervisor SHALL update active_agents list in state

#### Scenario: Track task progress
- **WHEN** sub-agent reports progress update
- **THEN** Supervisor SHALL update global progress percentage

#### Scenario: Track accumulated context
- **WHEN** sub-agent completes and returns results
- **THEN** Supervisor SHALL merge results into accumulated_context

#### Scenario: Expose state to frontend
- **WHEN** frontend requests current state
- **THEN** Supervisor SHALL provide supervisor.isActive, supervisor.currentTask, supervisor.activeAgents, supervisor.progress

### Requirement: Supervisor Agent SHALL use LangGraph Supervisor framework
The Supervisor Agent SHALL be implemented using `langgraph-supervisor` library's `create_supervisor()` function.

#### Scenario: Initialize with create_supervisor
- **WHEN** Supervisor Agent is instantiated
- **THEN** system SHALL use `create_supervisor(agents=[...], model=llm, prompt=SUPERVISOR_PROMPT)`

#### Scenario: Support add_handoff_messages
- **WHEN** Supervisor is created
- **THEN** configuration SHALL include `add_handoff_messages=True` for conversation history preservation

#### Scenario: Support full_history output mode
- **WHEN** Supervisor completes execution
- **THEN** output SHALL include full conversation history via `output_mode="full_history"`

#### Scenario: Support checkpointer configuration
- **WHEN** Supervisor is configured
- **THEN** it SHALL accept configurable checkpointer for state persistence

### Requirement: Supervisor Agent SHALL implement intelligent routing
The Supervisor Agent SHALL use multi-factor analysis to determine optimal routing.

#### Scenario: Route by intent classification
- **WHEN** user message is received
- **THEN** Supervisor SHALL classify intent into: research, query, generate, analyze, compare

#### Scenario: Route by domain detection
- **WHEN** user message contains domain-specific keywords
- **THEN** Supervisor SHALL detect domain: grid_operation, general_knowledge, technical_analysis

#### Scenario: Route by complexity assessment
- **WHEN** determining routing strategy
- **THEN** Supervisor SHALL calculate complexity score based on: message length, keyword density, context dependency

#### Scenario: Route with confidence threshold
- **WHEN** routing confidence < 0.7
- **THEN** Supervisor SHALL request user clarification before proceeding

### Requirement: Supervisor Agent SHALL handle errors gracefully
The Supervisor Agent SHALL implement error handling for all failure scenarios.

#### Scenario: Handle agent timeout
- **WHEN** sub-agent execution exceeds timeout
- **THEN** Supervisor SHALL cancel execution, log error, and attempt recovery or report to user

#### Scenario: Handle agent exception
- **WHEN** sub-agent raises exception
- **THEN** Supervisor SHALL catch exception, log details, and decide retry or escalate

#### Scenario: Handle resource exhaustion
- **WHEN** token limit is reached during execution
- **THEN** Supervisor SHALL gracefully terminate and return partial results with explanation

#### Scenario: Handle circuit breaker
- **WHEN** an agent fails 3 consecutive times in current session
- **THEN** Supervisor SHALL mark agent as unhealthy and route to alternatives
