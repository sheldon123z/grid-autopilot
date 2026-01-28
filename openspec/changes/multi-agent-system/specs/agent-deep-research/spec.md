# Agent Deep Research Specification

## ADDED Requirements

### Requirement: Deep Research Agent SHALL be implemented using deepagents library
The Deep Research Agent SHALL use `create_deep_agent()` from the deepagents library with appropriate middleware configuration.

#### Scenario: Initialize Deep Research Agent
- **WHEN** Deep Research Agent is instantiated
- **THEN** system SHALL use `create_deep_agent(model=llm, prompt=DEEP_RESEARCH_PROMPT, middlewares=[...])`
- **AND** configure TodoListMiddleware, FilesystemMiddleware, SubAgentMiddleware

#### Scenario: Configure agent with tools
- **WHEN** Deep Research Agent is created
- **THEN** it SHALL have access to: web_search_tool, call_knowledge_agent, call_diagnosis_service, call_topology_service

#### Scenario: Set agent parameters
- **WHEN** Deep Research Agent is configured
- **THEN** max_iterations SHALL be 5
- **AND** timeout_per_step SHALL be 60 seconds
- **AND** max_context_tokens SHALL be 8000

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

#### Scenario: Dynamic task addition
- **WHEN** agent discovers additional research is needed during execution
- **THEN** Agent SHALL add new TodoItems to the list with appropriate priority

#### Scenario: Task dependency management
- **WHEN** creating tasks with dependencies
- **THEN** Agent SHALL set `blocked_by` relationship to prevent premature execution

#### Scenario: Task reordering
- **WHEN** priorities change during research
- **THEN** Agent SHALL reorder pending tasks based on new information

### Requirement: Deep Research Agent SHALL support filesystem context management
The Deep Research Agent SHALL use FilesystemMiddleware to store intermediate research results and prevent context overflow.

#### Scenario: Save intermediate analysis
- **WHEN** analysis content exceeds 2000 tokens
- **THEN** Agent SHALL write content to virtual filesystem and reference by path

#### Scenario: Read previous analysis
- **WHEN** Agent needs to reference previous research step
- **THEN** Agent SHALL read content from virtual filesystem path

#### Scenario: Organize research artifacts
- **WHEN** saving research results
- **THEN** Agent SHALL use structured paths: `/research/{session_id}/{step_name}.md`

#### Scenario: Clean up expired artifacts
- **WHEN** research session ends or after 24 hours
- **THEN** system SHALL clean up filesystem artifacts for that session

#### Scenario: Handle filesystem quota
- **WHEN** filesystem usage exceeds 10MB per session
- **THEN** Agent SHALL compress or summarize older artifacts

### Requirement: Deep Research Agent SHALL support sub-agent generation
The Deep Research Agent SHALL use SubAgentMiddleware to dynamically create specialized research sub-agents.

#### Scenario: Create protection analysis sub-agent
- **WHEN** research requires specialized protection relay analysis
- **THEN** Agent SHALL spawn a sub-agent with protection-specific prompt and tools

#### Scenario: Sub-agent result aggregation
- **WHEN** sub-agent completes its task
- **THEN** Deep Research Agent SHALL aggregate results into main analysis

#### Scenario: Sub-agent isolation
- **WHEN** sub-agent is created
- **THEN** it SHALL have its own isolated context and cannot modify parent's state directly

#### Scenario: Sub-agent resource limits
- **WHEN** spawning sub-agent
- **THEN** max_tokens SHALL be limited to 2000
- **AND** timeout SHALL be 30 seconds
- **AND** no further sub-agent spawning allowed (depth=1)

#### Scenario: Parallel sub-agent execution
- **WHEN** multiple independent analyses are needed
- **THEN** Agent MAY spawn up to 3 sub-agents in parallel

#### Scenario: Sub-agent failure handling
- **WHEN** sub-agent fails or times out
- **THEN** Agent SHALL log error and continue with partial results or fallback strategy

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

#### Scenario: Call digital-twin service
- **WHEN** research requires simulation validation
- **THEN** Agent SHALL call digital-twin service for scenario simulation

#### Scenario: Handle service unavailability
- **WHEN** a grid service is unavailable
- **THEN** Agent SHALL log warning and continue with alternative data sources

#### Scenario: Service response caching
- **WHEN** calling grid services with repeated parameters
- **THEN** Agent SHALL cache responses for 5 minutes to reduce service load

### Requirement: Deep Research Agent SHALL support web search
The Deep Research Agent SHALL be able to search external sources for general knowledge research.

#### Scenario: Search technical papers
- **WHEN** user requests research on latest protection technology
- **THEN** Agent SHALL use web_search_tool to find relevant papers

#### Scenario: Search industry standards
- **WHEN** research requires regulatory information
- **THEN** Agent SHALL search relevant industry standards

#### Scenario: Search with domain focus
- **WHEN** performing web search
- **THEN** Agent SHALL add domain qualifiers (电力系统, 继电保护) to improve relevance

#### Scenario: Filter search results
- **WHEN** web search returns results
- **THEN** Agent SHALL filter by recency (prefer last 2 years) and source authority

#### Scenario: Cite sources properly
- **WHEN** using web search results
- **THEN** Agent SHALL include source URL and access date in analysis

### Requirement: Deep Research Agent SHALL support multi-round iteration
The Deep Research Agent SHALL support iterative research with multiple search-analyze-refine cycles.

#### Scenario: Iterative refinement
- **WHEN** initial analysis is insufficient (confidence < 0.7)
- **THEN** Agent SHALL create new TodoList items for deeper investigation

#### Scenario: Maximum iteration limit
- **WHEN** iteration count reaches MAX_ITERATIONS (5)
- **THEN** Agent SHALL stop and return best available analysis with warning

#### Scenario: Progressive confidence improvement
- **WHEN** each iteration completes
- **THEN** Agent SHALL recalculate confidence based on accumulated evidence

#### Scenario: Early termination on high confidence
- **WHEN** confidence reaches 0.9 before MAX_ITERATIONS
- **THEN** Agent MAY terminate early and return results

#### Scenario: Iteration history tracking
- **WHEN** performing iterations
- **THEN** Agent SHALL track what was tried and results for each iteration

### Requirement: Deep Research Agent SHALL produce structured output
The Deep Research Agent SHALL return analysis results in a structured format suitable for downstream consumption.

#### Scenario: Return analysis report
- **WHEN** research completes
- **THEN** Agent SHALL return structured report with: summary, findings, evidence, confidence_score, recommendations

#### Scenario: Include reasoning chain
- **WHEN** generating report
- **THEN** Agent SHALL include step-by-step reasoning chain for explainability

#### Scenario: Format for Generative UI
- **WHEN** results include visualizable data
- **THEN** Agent SHALL format data for DiagnosisCard or KnowledgeGraph components

#### Scenario: Include uncertainty markers
- **WHEN** analysis has uncertain portions
- **THEN** Agent SHALL explicitly mark areas of uncertainty with alternative hypotheses

#### Scenario: Generate executive summary
- **WHEN** analysis exceeds 1000 tokens
- **THEN** Agent SHALL include executive summary of key findings (< 200 tokens)

### Requirement: Deep Research Agent SHALL support context preservation
The Deep Research Agent SHALL maintain research context across interactions and interruptions.

#### Scenario: Save checkpoint on major progress
- **WHEN** a major research step completes
- **THEN** Agent SHALL save checkpoint via LangGraph Checkpointer

#### Scenario: Resume interrupted research
- **WHEN** user reconnects to interrupted session
- **THEN** Agent SHALL resume from last checkpoint with context

#### Scenario: Context compression
- **WHEN** accumulated context approaches limit (8000 tokens)
- **THEN** Agent SHALL compress older context while preserving key findings

#### Scenario: Cross-session context sharing
- **WHEN** user references previous research session
- **THEN** Agent SHALL retrieve relevant findings from previous session's filesystem artifacts
