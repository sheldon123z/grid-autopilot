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

### Requirement: Supervisor Agent SHALL orchestrate multi-agent collaboration
The Supervisor Agent SHALL coordinate multiple agents when a task requires collaboration between different agents.

#### Scenario: Coordinate research then brainstorm workflow
- **WHEN** user asks "调研一下继电保护最新技术，然后给出改进建议"
- **THEN** Supervisor SHALL first call Deep Research Agent for research, then pass results to Brainstorm Agent for suggestions

#### Scenario: Coordinate knowledge retrieval and research
- **WHEN** Deep Research Agent requests knowledge lookup during execution
- **THEN** Supervisor SHALL coordinate the handoff to Knowledge Agent and return results to Deep Research Agent

### Requirement: Supervisor Agent SHALL support direct handoff for simple tasks
The Supervisor Agent SHALL allow sub-agents to directly handoff to other agents for simple single-call requests without routing back through Supervisor.

#### Scenario: Direct handoff from Deep Research to Knowledge
- **WHEN** Deep Research Agent needs a single knowledge lookup
- **THEN** Deep Research Agent SHALL directly call Knowledge Agent using handoff_tool without Supervisor intervention

#### Scenario: Simple task bypass Supervisor
- **WHEN** task complexity score < 0.3 and involves only one agent
- **THEN** request SHALL be handled directly by target agent without Supervisor orchestration

### Requirement: Supervisor Agent SHALL manage global state
The Supervisor Agent SHALL maintain global state including active agents, current task, and execution progress.

#### Scenario: Track active agents
- **WHEN** any sub-agent starts or stops execution
- **THEN** Supervisor SHALL update active_agents list in state

#### Scenario: Track task progress
- **WHEN** sub-agent reports progress update
- **THEN** Supervisor SHALL update global progress percentage

### Requirement: Supervisor Agent SHALL use LangGraph Supervisor framework
The Supervisor Agent SHALL be implemented using `langgraph-supervisor` library's `create_supervisor()` function.

#### Scenario: Initialize with create_supervisor
- **WHEN** Supervisor Agent is instantiated
- **THEN** system SHALL use `create_supervisor(agents=[...], model=llm, prompt=SUPERVISOR_PROMPT)`

#### Scenario: Support add_handoff_messages
- **WHEN** Supervisor is created
- **THEN** configuration SHALL include `add_handoff_messages=True` for conversation history preservation
