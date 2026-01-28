# Agent Frontend Integration Specification

## ADDED Requirements

### Requirement: Frontend SHALL implement useAgentStream hook
The frontend SHALL provide a React hook for streaming agent responses using LangGraph SDK.

#### Scenario: Initialize stream connection
- **WHEN** user sends message to agent
- **THEN** frontend SHALL establish stream connection via `useStream({ apiUrl, threadId })`

#### Scenario: Handle streaming messages
- **WHEN** agent sends streamed message
- **THEN** frontend SHALL append message to display in real-time

#### Scenario: Handle stream error
- **WHEN** stream connection fails
- **THEN** frontend SHALL display error and offer retry option

#### Scenario: Handle stream completion
- **WHEN** agent signals completion
- **THEN** frontend SHALL update loading state and enable user input

### Requirement: Frontend SHALL implement Generative UI components
The frontend SHALL render dynamic UI components returned by agents.

#### Scenario: Render DiagnosisCard
- **WHEN** agent returns `{type: "ui", component: "DiagnosisCard", props: {...}}`
- **THEN** frontend SHALL render DiagnosisCard component with provided props

#### Scenario: Render SolutionComparison
- **WHEN** agent returns solution comparison data
- **THEN** frontend SHALL render interactive comparison table

#### Scenario: Render KnowledgeGraph
- **WHEN** agent returns graph data
- **THEN** frontend SHALL render interactive knowledge graph visualization

#### Scenario: Handle unknown component
- **WHEN** agent returns unknown component type
- **THEN** frontend SHALL log warning and render fallback text

### Requirement: Frontend SHALL implement AG-UI Protocol state sync
The frontend SHALL synchronize agent state using CopilotKit AG-UI Protocol.

#### Scenario: Initialize CopilotKit provider
- **WHEN** app loads
- **THEN** frontend SHALL wrap app with `<CopilotKit runtimeUrl="/api/copilot">`

#### Scenario: Sync agent state
- **WHEN** agent state changes on backend
- **THEN** frontend SHALL receive state update via AG-UI protocol

#### Scenario: Send frontend state to agent
- **WHEN** user interacts with UI
- **THEN** frontend SHALL sync relevant state to agent via `setAgentState()`

### Requirement: Frontend SHALL implement agent state store
The frontend SHALL maintain local agent state using Zustand store.

#### Scenario: Track supervisor state
- **WHEN** supervisor state changes
- **THEN** store SHALL update isActive, currentTask, activeAgents

#### Scenario: Track individual agent state
- **WHEN** sub-agent state changes
- **THEN** store SHALL update agent-specific state (isRunning, progress, etc.)

#### Scenario: Track human intervention state
- **WHEN** intervention is required
- **THEN** store SHALL set required=true with reason and options

### Requirement: Frontend SHALL implement human intervention modal
The frontend SHALL display intervention request modal when required.

#### Scenario: Show intervention modal
- **WHEN** agent requires human intervention
- **THEN** frontend SHALL display modal with reason and options

#### Scenario: Submit intervention response
- **WHEN** user selects option and confirms
- **THEN** frontend SHALL send response to backend and close modal

#### Scenario: Allow custom input
- **WHEN** user selects "Other" option
- **THEN** frontend SHALL display text input for custom response

### Requirement: Frontend SHALL display agent execution status
The frontend SHALL show real-time agent execution status to users.

#### Scenario: Show active agent indicator
- **WHEN** agent is executing
- **THEN** frontend SHALL display agent name and current phase

#### Scenario: Show progress bar
- **WHEN** agent reports progress
- **THEN** frontend SHALL display progress bar with percentage

#### Scenario: Show TodoList progress
- **WHEN** Deep Research Agent is active
- **THEN** frontend SHALL display task checklist with completion status

### Requirement: Frontend SHALL integrate with existing chat components
The frontend SHALL preserve and extend existing chat UI components.

#### Scenario: Use existing ChatMessageList
- **WHEN** displaying conversation
- **THEN** frontend SHALL use existing ChatMessageList component

#### Scenario: Extend message rendering
- **WHEN** message contains Generative UI
- **THEN** frontend SHALL render both text and UI components

#### Scenario: Preserve existing features
- **WHEN** rendering chat
- **THEN** frontend SHALL maintain existing features (typing indicator, timestamps, etc.)
