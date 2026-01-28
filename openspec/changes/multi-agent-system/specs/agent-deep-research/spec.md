# Agent Deep Research Specification

## ADDED Requirements

### Requirement: Deep Research Agent SHALL support TodoList task management
The Deep Research Agent SHALL use TodoListMiddleware from deepagents to decompose complex research tasks into trackable sub-tasks.

#### Scenario: Create research task list
- **WHEN** user requests deep analysis of a fault
- **THEN** Agent SHALL create a TodoList with steps: collect alarms → analyze protection → query history → topology analysis → synthesis

#### Scenario: Track task completion
- **WHEN** a sub-task is completed
- **THEN** Agent SHALL update TodoItem status to "completed" and persist to database

#### Scenario: Report progress
- **WHEN** frontend requests progress
- **THEN** Agent SHALL return completed_tasks / total_tasks ratio

### Requirement: Deep Research Agent SHALL support filesystem context management
The Deep Research Agent SHALL use FilesystemMiddleware to store intermediate research results and prevent context overflow.

#### Scenario: Save intermediate analysis
- **WHEN** analysis content exceeds 2000 tokens
- **THEN** Agent SHALL write content to virtual filesystem and reference by path

#### Scenario: Read previous analysis
- **WHEN** Agent needs to reference previous research step
- **THEN** Agent SHALL read content from virtual filesystem path

### Requirement: Deep Research Agent SHALL support sub-agent generation
The Deep Research Agent SHALL use SubAgentMiddleware to dynamically create specialized research sub-agents.

#### Scenario: Create protection analysis sub-agent
- **WHEN** research requires specialized protection relay analysis
- **THEN** Agent SHALL spawn a sub-agent with protection-specific prompt and tools

#### Scenario: Sub-agent result aggregation
- **WHEN** sub-agent completes its task
- **THEN** Deep Research Agent SHALL aggregate results into main analysis

### Requirement: Deep Research Agent SHALL integrate with grid services
The Deep Research Agent SHALL be able to call existing grid services (Diagnosis, Topology, Knowledge) for domain-specific analysis.

#### Scenario: Call DiagnosisAgent
- **WHEN** research requires fault diagnosis
- **THEN** Deep Research Agent SHALL invoke DiagnosisAgent and incorporate results

#### Scenario: Call TopologyService
- **WHEN** research requires topology or power flow information
- **THEN** Deep Research Agent SHALL call topology service API

#### Scenario: Handoff to Knowledge Agent
- **WHEN** research requires knowledge lookup
- **THEN** Deep Research Agent SHALL use handoff_tool to call Knowledge Retrieval Agent

### Requirement: Deep Research Agent SHALL support web search
The Deep Research Agent SHALL be able to search external sources for general knowledge research.

#### Scenario: Search technical papers
- **WHEN** user requests research on latest protection technology
- **THEN** Agent SHALL use web_search_tool to find relevant papers

#### Scenario: Search industry standards
- **WHEN** research requires regulatory information
- **THEN** Agent SHALL search relevant industry standards

### Requirement: Deep Research Agent SHALL support multi-round iteration
The Deep Research Agent SHALL support iterative research with multiple search-analyze-refine cycles.

#### Scenario: Iterative refinement
- **WHEN** initial analysis is insufficient (confidence < 0.7)
- **THEN** Agent SHALL create new TodoList items for deeper investigation

#### Scenario: Maximum iteration limit
- **WHEN** iteration count reaches MAX_ITERATIONS (5)
- **THEN** Agent SHALL stop and return best available analysis with warning
