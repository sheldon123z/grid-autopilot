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

#### Scenario: Reconnection with backoff
- **WHEN** stream disconnects unexpectedly
- **THEN** frontend SHALL attempt reconnection with exponential backoff (1s, 2s, 4s, max 30s)

#### Scenario: Message buffering
- **WHEN** messages arrive faster than rendering
- **THEN** frontend SHALL buffer and batch render for smooth UX

#### Scenario: Stream cancellation
- **WHEN** user sends new message before previous completes
- **THEN** frontend SHALL cancel previous stream and start new one

#### Scenario: Connection state tracking
- **WHEN** stream state changes
- **THEN** frontend SHALL update connection indicator (connected, connecting, disconnected)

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

#### Scenario: Render HumanConfirmation
- **WHEN** agent requires human confirmation
- **THEN** frontend SHALL render confirmation dialog with options

#### Scenario: Handle unknown component
- **WHEN** agent returns unknown component type
- **THEN** frontend SHALL log warning and render fallback text

#### Scenario: Component props validation
- **WHEN** rendering Generative UI component
- **THEN** frontend SHALL validate props against component schema before rendering

#### Scenario: Component loading state
- **WHEN** component requires async data loading
- **THEN** frontend SHALL show skeleton placeholder while loading

#### Scenario: Component error boundary
- **WHEN** component throws render error
- **THEN** frontend SHALL catch error and display fallback UI with retry option

### Requirement: Frontend SHALL implement DiagnosisCard component
The frontend SHALL implement a DiagnosisCard component for displaying fault diagnosis results.

#### Scenario: Display diagnosis summary
- **WHEN** DiagnosisCard renders
- **THEN** it SHALL show: fault_type, confidence_score, affected_equipment, timestamp

#### Scenario: Display confidence indicator
- **WHEN** confidence < 0.7
- **THEN** DiagnosisCard SHALL show warning indicator and suggest review

#### Scenario: Display evidence list
- **WHEN** DiagnosisCard has evidence data
- **THEN** it SHALL show expandable list of supporting evidence

#### Scenario: Interactive equipment highlight
- **WHEN** user hovers over equipment in card
- **THEN** related equipment SHALL be highlighted in topology view (if visible)

### Requirement: Frontend SHALL implement SolutionComparison component
The frontend SHALL implement a SolutionComparison component for comparing multiple solutions.

#### Scenario: Display comparison table
- **WHEN** SolutionComparison renders
- **THEN** it SHALL show solutions as columns with criteria as rows

#### Scenario: Highlight best scores
- **WHEN** displaying scores
- **THEN** it SHALL highlight best score in each row with green color

#### Scenario: Interactive selection
- **WHEN** user clicks on solution column
- **THEN** that solution SHALL be marked as selected and highlighted

#### Scenario: Sort by criteria
- **WHEN** user clicks criteria header
- **THEN** solutions SHALL be reordered by that criteria

#### Scenario: Expand solution details
- **WHEN** user clicks "详情" button
- **THEN** modal SHALL show full solution steps and details

### Requirement: Frontend SHALL implement KnowledgeGraph component
The frontend SHALL implement a KnowledgeGraph component for visualizing knowledge relationships.

#### Scenario: Render graph visualization
- **WHEN** KnowledgeGraph renders with nodes and edges
- **THEN** it SHALL display interactive force-directed graph

#### Scenario: Node interaction
- **WHEN** user clicks on node
- **THEN** node details panel SHALL appear with entity information

#### Scenario: Edge labels
- **WHEN** displaying relationships
- **THEN** edges SHALL show relationship type labels

#### Scenario: Zoom and pan
- **WHEN** user interacts with graph
- **THEN** it SHALL support zoom (wheel), pan (drag), and fit-to-view

#### Scenario: Highlight paths
- **WHEN** user selects two nodes
- **THEN** graph SHALL highlight shortest path between them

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

#### Scenario: State conflict resolution
- **WHEN** frontend and backend states conflict
- **THEN** backend state SHALL take precedence with merge strategy

#### Scenario: Optimistic updates
- **WHEN** user action changes state
- **THEN** frontend SHALL optimistically update and reconcile with backend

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

#### Scenario: Store schema
- **WHEN** defining store
- **THEN** it SHALL include: supervisor, agents (map), intervention, connection, errors

#### Scenario: State persistence
- **WHEN** page refreshes
- **THEN** store SHALL restore critical state from sessionStorage

#### Scenario: State reset
- **WHEN** session ends
- **THEN** store SHALL reset to initial state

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

#### Scenario: Modal accessibility
- **WHEN** modal opens
- **THEN** focus SHALL trap within modal and support keyboard navigation

#### Scenario: Prevent accidental dismissal
- **WHEN** user clicks outside modal or presses Escape
- **THEN** modal SHALL show confirmation before closing (for critical interventions)

#### Scenario: Intervention timeout warning
- **WHEN** intervention approaches timeout
- **THEN** modal SHALL display countdown with visual urgency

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

#### Scenario: Agent avatar/icon
- **WHEN** displaying agent
- **THEN** frontend SHALL show distinctive icon for each agent type

#### Scenario: Execution timeline
- **WHEN** multi-agent workflow runs
- **THEN** frontend SHALL show timeline of agent activations

#### Scenario: Error state display
- **WHEN** agent encounters error
- **THEN** frontend SHALL display error badge with expandable details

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

#### Scenario: Agent message styling
- **WHEN** message is from agent (not LLM)
- **THEN** frontend SHALL show agent badge and distinct styling

#### Scenario: Tool call display
- **WHEN** agent makes tool call
- **THEN** frontend SHALL optionally show tool call details in collapsible section

### Requirement: Frontend SHALL implement responsive design for agent UI
The frontend SHALL ensure agent UI components work across device sizes.

#### Scenario: Mobile intervention modal
- **WHEN** intervention modal shows on mobile
- **THEN** it SHALL be full-screen with touch-friendly buttons

#### Scenario: Compact progress display
- **WHEN** screen width < 768px
- **THEN** agent status SHALL show in compact single-line format

#### Scenario: Graph responsive sizing
- **WHEN** KnowledgeGraph renders on small screen
- **THEN** it SHALL adjust node sizes and enable mobile gestures

### Requirement: Frontend SHALL implement agent-specific keyboard shortcuts
The frontend SHALL support keyboard shortcuts for power users.

#### Scenario: Cancel agent execution
- **WHEN** user presses Escape during agent execution
- **THEN** frontend SHALL prompt to cancel current operation

#### Scenario: Quick approve intervention
- **WHEN** user presses Enter on intervention modal
- **THEN** default/recommended option SHALL be selected

#### Scenario: Navigate intervention options
- **WHEN** user presses arrow keys in modal
- **THEN** selection SHALL move between options
