# Multi-Agent System Implementation Tasks

## Overview

**Total Tasks**: 162 tasks across 16 sections
**Estimated Effort**: 8 weeks (2 developers)
**Priority**: P0 (Critical Path) → P1 (High) → P2 (Medium) → P3 (Nice-to-have)

## 1. Core Infrastructure Setup (P0 - Week 1)

### 1.1 Dependencies
- [ ] 1.1.1 Add langgraph-supervisor==0.0.31 to pyproject.toml
- [ ] 1.1.2 Add deepagents>=0.1.0 to pyproject.toml
- [ ] 1.1.3 Add langgraph[checkpoint-postgres] to pyproject.toml
- [ ] 1.1.4 Verify dependency compatibility with existing packages
- [ ] 1.1.5 Update requirements.txt with pinned versions

### 1.2 Database Migrations
- [ ] 1.2.1 Create alembic migration 008_add_agent_audit_logs.py
- [ ] 1.2.2 Define agent_audit_logs table schema with partitioning
- [ ] 1.2.3 Create alembic migration 009_add_agent_todos.py
- [ ] 1.2.4 Define agent_todos table schema
- [ ] 1.2.5 Create alembic migration 010_add_agent_checkpoints.py
- [ ] 1.2.6 Define agent_checkpoints table schema
- [ ] 1.2.7 Create alembic migration 011_add_agent_interventions.py
- [ ] 1.2.8 Define agent_interventions table schema
- [ ] 1.2.9 Run alembic upgrade head and verify tables
- [ ] 1.2.10 Create indexes for common query patterns

### 1.3 Directory Structure
- [ ] 1.3.1 Create shared/agent/ root directory
- [ ] 1.3.2 Create shared/agent/supervisor/ directory
- [ ] 1.3.3 Create shared/agent/supervisor/__init__.py
- [ ] 1.3.4 Create shared/agent/loop_closure/ directory
- [ ] 1.3.5 Create shared/agent/loop_closure/__init__.py
- [ ] 1.3.6 Create shared/agent/tools/ directory
- [ ] 1.3.7 Create shared/agent/tools/__init__.py
- [ ] 1.3.8 Create shared/agent/prompts/ directory
- [ ] 1.3.9 Create shared/agent/models/ directory for Pydantic models
- [ ] 1.3.10 Create shared/agent/config/ directory

## 2. Loop Closure Mechanisms (P0 - Week 2)

### 2.1 TodoList Implementation
- [ ] 2.1.1 Create shared/agent/loop_closure/todo_list.py
- [ ] 2.1.2 Implement TodoItem Pydantic model with status enum
- [ ] 2.1.3 Implement AgentTodoList class
- [ ] 2.1.4 Implement write_todos() method for bulk creation
- [ ] 2.1.5 Implement update_todo() method with status transition validation
- [ ] 2.1.6 Implement get_progress() returning completed/total ratio
- [ ] 2.1.7 Implement add_todo() for dynamic task addition
- [ ] 2.1.8 Implement get_blocked_todos() for dependency tracking
- [ ] 2.1.9 Implement to_dict() for serialization
- [ ] 2.1.10 Write unit tests for TodoList class (test_todo_list.py)

### 2.2 Result Validation
- [ ] 2.2.1 Create shared/agent/loop_closure/validator.py
- [ ] 2.2.2 Implement ResultValidator class
- [ ] 2.2.3 Implement check_completeness() for required fields
- [ ] 2.2.4 Implement check_consistency() for numerical data
- [ ] 2.2.5 Implement check_confidence() with threshold
- [ ] 2.2.6 Implement check_schema() for JSON schema validation
- [ ] 2.2.7 Implement validate() combining all checks
- [ ] 2.2.8 Create ValidationError with detailed error messages
- [ ] 2.2.9 Write unit tests for ResultValidator (test_validator.py)

### 2.3 Cycle Detection
- [ ] 2.3.1 Create shared/agent/loop_closure/cycle_detector.py
- [ ] 2.3.2 Implement CycleDetector class
- [ ] 2.3.3 Implement check_and_record() for call tracking
- [ ] 2.3.4 Implement _has_direct_cycle() for A→B→A detection
- [ ] 2.3.5 Implement _has_repeated_call() with threshold
- [ ] 2.3.6 Implement _check_max_depth() with configurable limit
- [ ] 2.3.7 Implement reset() for counter cleanup
- [ ] 2.3.8 Create CycleDetectedError exception
- [ ] 2.3.9 Write unit tests for CycleDetector (test_cycle_detector.py)

### 2.4 Timeout and Retry
- [ ] 2.4.1 Create shared/agent/loop_closure/executor.py
- [ ] 2.4.2 Implement AgentExecutor class
- [ ] 2.4.3 Implement execute_with_timeout() using asyncio
- [ ] 2.4.4 Implement retry_with_backoff() with exponential delays
- [ ] 2.4.5 Implement graceful_cancel() for timeout handling
- [ ] 2.4.6 Implement CircuitBreaker class for failure tracking
- [ ] 2.4.7 Configure per-agent timeout settings
- [ ] 2.4.8 Write unit tests for AgentExecutor (test_executor.py)

### 2.5 Audit Logging
- [ ] 2.5.1 Create shared/agent/loop_closure/audit_logger.py
- [ ] 2.5.2 Implement AuditLogger class
- [ ] 2.5.3 Implement log_agent_call() with trace propagation
- [ ] 2.5.4 Implement truncate_summary() for input/output (500 chars)
- [ ] 2.5.5 Implement mask_sensitive_data() for PII protection
- [ ] 2.5.6 Implement query_by_session() for audit retrieval
- [ ] 2.5.7 Implement query_by_trace() for call chain analysis
- [ ] 2.5.8 Create AuditLogRepository for database operations
- [ ] 2.5.9 Write unit tests for AuditLogger (test_audit_logger.py)

### 2.6 State Checkpointing
- [ ] 2.6.1 Create shared/agent/loop_closure/checkpointer.py
- [ ] 2.6.2 Configure LangGraph PostgresSaver connection
- [ ] 2.6.3 Implement create_checkpoint() wrapper
- [ ] 2.6.4 Implement resume_from_checkpoint() wrapper
- [ ] 2.6.5 Implement list_checkpoints() for session
- [ ] 2.6.6 Implement cleanup_old_checkpoints() for maintenance
- [ ] 2.6.7 Write unit tests for checkpointer (test_checkpointer.py)

## 3. Human Intervention System (P0 - Week 2)

### 3.1 Intervention Decider
- [ ] 3.1.1 Create shared/agent/loop_closure/intervention.py
- [ ] 3.1.2 Define CRITICAL_OPERATIONS keyword list (停电, 倒闸, 跳闸, etc.)
- [ ] 3.1.3 Implement HumanInterventionDecider class
- [ ] 3.1.4 Implement _check_critical_operations() method
- [ ] 3.1.5 Implement _check_low_confidence() with threshold 0.7
- [ ] 3.1.6 Implement _check_failure_count() with threshold 2
- [ ] 3.1.7 Implement _check_user_explicit_request() method
- [ ] 3.1.8 Implement _check_llm_suggestion() for metadata flags
- [ ] 3.1.9 Implement should_involve_human() combining all checks
- [ ] 3.1.10 Write unit tests for HumanInterventionDecider (test_intervention.py)

### 3.2 Intervention Models
- [ ] 3.2.1 Create shared/agent/models/intervention.py
- [ ] 3.2.2 Define InterventionTriggerType enum
- [ ] 3.2.3 Define InterventionRequest Pydantic model
- [ ] 3.2.4 Define InterventionOption model with label and description
- [ ] 3.2.5 Define InterventionResponse Pydantic model
- [ ] 3.2.6 Define InterventionRecord model for database storage
- [ ] 3.2.7 Create InterventionRepository for database operations
- [ ] 3.2.8 Write unit tests for intervention models

## 4. Supervisor Agent Implementation (P0 - Week 3)

### 4.1 Supervisor Core
- [ ] 4.1.1 Create shared/agent/supervisor/supervisor_agent.py
- [ ] 4.1.2 Import create_supervisor from langgraph-supervisor
- [ ] 4.1.3 Implement SupervisorAgent class
- [ ] 4.1.4 Implement __init__() with agent registration
- [ ] 4.1.5 Configure create_supervisor with agents list
- [ ] 4.1.6 Set output_mode="full_history"
- [ ] 4.1.7 Set add_handoff_messages=True
- [ ] 4.1.8 Configure checkpointer for state persistence
- [ ] 4.1.9 Implement invoke() method for synchronous calls
- [ ] 4.1.10 Implement stream() method for async streaming

### 4.2 Routing Logic
- [ ] 4.2.1 Create shared/agent/supervisor/router.py
- [ ] 4.2.2 Implement IntentClassifier for intent detection
- [ ] 4.2.3 Implement DomainDetector for domain classification
- [ ] 4.2.4 Implement ComplexityScorer for task complexity assessment
- [ ] 4.2.5 Implement TaskRouter combining all classifiers
- [ ] 4.2.6 Define routing rules mapping intent→agent
- [ ] 4.2.7 Implement confidence threshold check (0.7)
- [ ] 4.2.8 Write unit tests for routing logic (test_router.py)

### 4.3 Supervisor Prompt
- [ ] 4.3.1 Create prompts/agents/supervisor_prompt.md
- [ ] 4.3.2 Define role and responsibilities section
- [ ] 4.3.3 Define available agents and their capabilities
- [ ] 4.3.4 Define routing rules with examples
- [ ] 4.3.5 Define multi-agent collaboration guidelines
- [ ] 4.3.6 Define error handling instructions
- [ ] 4.3.7 Review and iterate on prompt quality

### 4.4 Handoff Tools
- [ ] 4.4.1 Create shared/agent/tools/handoff_tools.py
- [ ] 4.4.2 Implement create_handoff_tool() factory function
- [ ] 4.4.3 Create handoff_to_deep_research tool
- [ ] 4.4.4 Create handoff_to_knowledge tool
- [ ] 4.4.5 Create handoff_to_brainstorm tool
- [ ] 4.4.6 Implement handoff message formatting
- [ ] 4.4.7 Write unit tests for handoff tools

### 4.5 State Management
- [ ] 4.5.1 Create shared/agent/supervisor/state.py
- [ ] 4.5.2 Define SupervisorState TypedDict
- [ ] 4.5.3 Define AgentState TypedDict for sub-agents
- [ ] 4.5.4 Implement GlobalStateManager class
- [ ] 4.5.5 Implement update_active_agents() method
- [ ] 4.5.6 Implement update_progress() method
- [ ] 4.5.7 Implement merge_context() for result aggregation
- [ ] 4.5.8 Implement get_state_snapshot() for frontend
- [ ] 4.5.9 Write unit tests for state management

## 5. Deep Research Agent Implementation (P1 - Week 3-4)

### 5.1 Agent Core
- [ ] 5.1.1 Create shared/agent/agents/deep_research.py
- [ ] 5.1.2 Import create_deep_agent from deepagents
- [ ] 5.1.3 Implement DeepResearchAgent class
- [ ] 5.1.4 Configure TodoListMiddleware
- [ ] 5.1.5 Configure FilesystemMiddleware with session path template
- [ ] 5.1.6 Configure SubAgentMiddleware with depth limit
- [ ] 5.1.7 Set max_iterations=5
- [ ] 5.1.8 Set timeout_per_step=60
- [ ] 5.1.9 Implement invoke() and stream() methods
- [ ] 5.1.10 Write unit tests for DeepResearchAgent

### 5.2 Research Tools
- [ ] 5.2.1 Create shared/agent/tools/research_tools.py
- [ ] 5.2.2 Implement web_search_tool with domain filtering
- [ ] 5.2.3 Implement call_knowledge_agent handoff
- [ ] 5.2.4 Implement call_diagnosis_service for fault analysis
- [ ] 5.2.5 Implement call_topology_service for grid topology
- [ ] 5.2.6 Implement call_digital_twin for simulation
- [ ] 5.2.7 Implement save_to_filesystem for context storage
- [ ] 5.2.8 Implement read_from_filesystem for context retrieval
- [ ] 5.2.9 Write unit tests for research tools

### 5.3 Research Prompt
- [ ] 5.3.1 Create prompts/agents/deep_research_prompt.md
- [ ] 5.3.2 Define research methodology section
- [ ] 5.3.3 Define TodoList usage guidelines
- [ ] 5.3.4 Define iteration and refinement rules
- [ ] 5.3.5 Define output format specification
- [ ] 5.3.6 Include grid domain examples

## 6. Knowledge Retrieval Agent Implementation (P1 - Week 4)

### 6.1 Agent Core
- [ ] 6.1.1 Create shared/agent/agents/knowledge_retrieval.py
- [ ] 6.1.2 Import create_react_agent from LangGraph
- [ ] 6.1.3 Implement KnowledgeRetrievalAgent class
- [ ] 6.1.4 Configure tools list
- [ ] 6.1.5 Set max_iterations=3
- [ ] 6.1.6 Set timeout=30
- [ ] 6.1.7 Implement semantic router for source selection
- [ ] 6.1.8 Write unit tests for KnowledgeRetrievalAgent

### 6.2 Knowledge Tools
- [ ] 6.2.1 Create shared/agent/tools/knowledge_tools.py
- [ ] 6.2.2 Implement query_knowledge_graph for Neo4j
- [ ] 6.2.3 Implement vector_similarity_search for Milvus
- [ ] 6.2.4 Implement search_regulations tool
- [ ] 6.2.5 Implement search_cases tool
- [ ] 6.2.6 Implement search_papers tool
- [ ] 6.2.7 Implement search_standards tool
- [ ] 6.2.8 Implement web_search_fallback tool
- [ ] 6.2.9 Implement result_fusion for combining sources
- [ ] 6.2.10 Write unit tests for knowledge tools

### 6.3 Knowledge Prompt
- [ ] 6.3.1 Create prompts/agents/knowledge_retrieval_prompt.md
- [ ] 6.3.2 Define retrieval strategy section
- [ ] 6.3.3 Define source prioritization rules
- [ ] 6.3.4 Define output format with citations
- [ ] 6.3.5 Include grid domain examples

## 7. Brainstorm Agent Implementation (P1 - Week 4-5)

### 7.1 Agent Core
- [ ] 7.1.1 Create shared/agent/agents/brainstorm.py
- [ ] 7.1.2 Import create_react_agent from LangGraph
- [ ] 7.1.3 Implement BrainstormAgent class
- [ ] 7.1.4 Configure four-phase workflow
- [ ] 7.1.5 Set max_iterations=4 (one per phase)
- [ ] 7.1.6 Set timeout=90
- [ ] 7.1.7 Implement phase transition logic
- [ ] 7.1.8 Write unit tests for BrainstormAgent

### 7.2 Brainstorm Tools
- [ ] 7.2.1 Create shared/agent/tools/brainstorm_tools.py
- [ ] 7.2.2 Implement generate_ideas tool
- [ ] 7.2.3 Implement critique_idea tool
- [ ] 7.2.4 Implement refine_solution tool
- [ ] 7.2.5 Implement synthesize_options tool
- [ ] 7.2.6 Implement call_scheduling_service tool
- [ ] 7.2.7 Implement call_decision_service tool
- [ ] 7.2.8 Implement call_risk_check tool
- [ ] 7.2.9 Write unit tests for brainstorm tools

### 7.3 Brainstorm Prompt
- [ ] 7.3.1 Create prompts/agents/brainstorm_prompt.md
- [ ] 7.3.2 Define four-phase workflow section
- [ ] 7.3.3 Define evaluation criteria and weights
- [ ] 7.3.4 Define output format for solutions
- [ ] 7.3.5 Include grid domain examples

## 8. Backend API Implementation (P0 - Week 5)

### 8.1 Route Setup
- [ ] 8.1.1 Create services/isdp/chat/api/v1/agent_routes.py
- [ ] 8.1.2 Create APIRouter with /agent prefix
- [ ] 8.1.3 Add routes to main app router
- [ ] 8.1.4 Configure authentication middleware

### 8.2 Run Endpoint
- [ ] 8.2.1 Implement POST /api/v1/agent/run endpoint
- [ ] 8.2.2 Create AgentRunRequest Pydantic model
- [ ] 8.2.3 Create AgentRunResponse Pydantic model
- [ ] 8.2.4 Implement request validation
- [ ] 8.2.5 Implement timeout handling (120s)
- [ ] 8.2.6 Write integration tests for run endpoint

### 8.3 Stream Endpoint
- [ ] 8.3.1 Implement WebSocket /api/v1/agent/stream endpoint
- [ ] 8.3.2 Implement JWT authentication for WebSocket
- [ ] 8.3.3 Implement event streaming format
- [ ] 8.3.4 Implement bidirectional message handling
- [ ] 8.3.5 Implement heartbeat mechanism (30s)
- [ ] 8.3.6 Implement connection cleanup on disconnect
- [ ] 8.3.7 Write integration tests for stream endpoint

### 8.4 State Endpoint
- [ ] 8.4.1 Implement GET /api/v1/agent/state/{session_id}
- [ ] 8.4.2 Create AgentStateResponse Pydantic model
- [ ] 8.4.3 Implement state aggregation logic
- [ ] 8.4.4 Write integration tests

### 8.5 Intervention Endpoint
- [ ] 8.5.1 Implement POST /api/v1/agent/intervention/{session_id}/resolve
- [ ] 8.5.2 Create InterventionResolveRequest model
- [ ] 8.5.3 Implement response validation
- [ ] 8.5.4 Implement agent resume logic
- [ ] 8.5.5 Write integration tests

### 8.6 Audit Endpoint
- [ ] 8.6.1 Implement GET /api/v1/agent/audit/{session_id}
- [ ] 8.6.2 Implement pagination support
- [ ] 8.6.3 Implement filtering by trace_id
- [ ] 8.6.4 Write integration tests

### 8.7 Orchestrator Service
- [ ] 8.7.1 Create services/isdp/chat/services/agent_orchestrator.py
- [ ] 8.7.2 Implement AgentOrchestrator class
- [ ] 8.7.3 Implement run_agent() method
- [ ] 8.7.4 Implement stream_agent() method
- [ ] 8.7.5 Implement cancel_agent() method
- [ ] 8.7.6 Implement get_session_state() method
- [ ] 8.7.7 Write unit tests for orchestrator

## 9. Frontend Dependency Installation (P1 - Week 5)

- [ ] 9.1 Add @langchain/langgraph-sdk@^0.2.0 to package.json
- [ ] 9.2 Add @copilotkit/react-core@^1.0.0 to package.json
- [ ] 9.3 Add @copilotkit/react-ui@^1.0.0 to package.json
- [ ] 9.4 Add react-force-graph@^2.0.0 for KnowledgeGraph
- [ ] 9.5 Run npm install and verify dependency tree
- [ ] 9.6 Check for peer dependency warnings
- [ ] 9.7 Update tsconfig.json if needed

## 10. Frontend Hook Implementation (P1 - Week 5-6)

### 10.1 useAgentStream Hook
- [ ] 10.1.1 Create frontend/src/hooks/useAgentStream.ts
- [ ] 10.1.2 Import useStream from @langchain/langgraph-sdk/react
- [ ] 10.1.3 Implement connection state management
- [ ] 10.1.4 Implement message buffering
- [ ] 10.1.5 Implement event type handlers (text, tool_call, ui, etc.)
- [ ] 10.1.6 Implement error handling
- [ ] 10.1.7 Implement reconnection with exponential backoff
- [ ] 10.1.8 Implement stream cancellation
- [ ] 10.1.9 Write unit tests for useAgentStream

### 10.2 useAgentIntervention Hook
- [ ] 10.2.1 Create frontend/src/hooks/useAgentIntervention.ts
- [ ] 10.2.2 Implement intervention state management
- [ ] 10.2.3 Implement submitResponse() method
- [ ] 10.2.4 Implement timeout tracking
- [ ] 10.2.5 Write unit tests

## 11. Frontend State Store (P1 - Week 6)

### 11.1 Agent Store
- [ ] 11.1.1 Create frontend/src/stores/agentStore.ts
- [ ] 11.1.2 Define AgentStoreState interface
- [ ] 11.1.3 Implement supervisor state slice
- [ ] 11.1.4 Implement agents state slice (map by agent type)
- [ ] 11.1.5 Implement intervention state slice
- [ ] 11.1.6 Implement connection state slice
- [ ] 11.1.7 Implement updateAgentState action
- [ ] 11.1.8 Implement setHumanIntervention action
- [ ] 11.1.9 Implement resolveIntervention action
- [ ] 11.1.10 Implement reset action
- [ ] 11.1.11 Add sessionStorage persistence for critical state
- [ ] 11.1.12 Write unit tests for agentStore

## 12. Frontend Generative UI Components (P1 - Week 6-7)

### 12.1 Component Registry
- [ ] 12.1.1 Create frontend/src/components/GenerativeUI/index.ts
- [ ] 12.1.2 Define UI_COMPONENTS registry map
- [ ] 12.1.3 Implement AgentUIRenderer component
- [ ] 12.1.4 Implement fallback rendering for unknown types
- [ ] 12.1.5 Implement component props validation

### 12.2 DiagnosisCard
- [ ] 12.2.1 Create frontend/src/components/GenerativeUI/DiagnosisCard.tsx
- [ ] 12.2.2 Define DiagnosisCardProps interface
- [ ] 12.2.3 Implement summary section
- [ ] 12.2.4 Implement confidence indicator with colors
- [ ] 12.2.5 Implement evidence list (expandable)
- [ ] 12.2.6 Implement equipment highlight on hover
- [ ] 12.2.7 Write unit tests

### 12.3 SolutionComparison
- [ ] 12.3.1 Create frontend/src/components/GenerativeUI/SolutionComparison.tsx
- [ ] 12.3.2 Define SolutionComparisonProps interface
- [ ] 12.3.3 Implement comparison table
- [ ] 12.3.4 Implement best score highlighting
- [ ] 12.3.5 Implement solution selection interaction
- [ ] 12.3.6 Implement sorting by criteria
- [ ] 12.3.7 Implement detail modal
- [ ] 12.3.8 Write unit tests

### 12.4 KnowledgeGraph
- [ ] 12.4.1 Create frontend/src/components/GenerativeUI/KnowledgeGraph.tsx
- [ ] 12.4.2 Define KnowledgeGraphProps interface
- [ ] 12.4.3 Integrate react-force-graph
- [ ] 12.4.4 Implement node click handler
- [ ] 12.4.5 Implement edge labels
- [ ] 12.4.6 Implement zoom/pan controls
- [ ] 12.4.7 Implement path highlighting
- [ ] 12.4.8 Write unit tests

### 12.5 HumanConfirmation
- [ ] 12.5.1 Create frontend/src/components/GenerativeUI/HumanConfirmation.tsx
- [ ] 12.5.2 Define HumanConfirmationProps interface
- [ ] 12.5.3 Implement AlertDialog structure
- [ ] 12.5.4 Implement options rendering
- [ ] 12.5.5 Implement custom input for "Other"
- [ ] 12.5.6 Implement timeout countdown
- [ ] 12.5.7 Write unit tests

### 12.6 Additional Components
- [ ] 12.6.1 Create ProgressTracker component
- [ ] 12.6.2 Create TodoListView component
- [ ] 12.6.3 Create AgentTimeline component

## 13. Frontend Agent Integration (P1 - Week 7)

### 13.1 Provider Setup
- [ ] 13.1.1 Create frontend/src/providers/AgentProvider.tsx
- [ ] 13.1.2 Import and configure CopilotKit
- [ ] 13.1.3 Implement agent state sync via AG-UI protocol
- [ ] 13.1.4 Integrate with existing providers

### 13.2 Status Components
- [ ] 13.2.1 Create AgentStatusPanel component
- [ ] 13.2.2 Create AgentProgressBar component
- [ ] 13.2.3 Create TodoListProgress component
- [ ] 13.2.4 Create ConnectionStatusIndicator component
- [ ] 13.2.5 Write unit tests for status components

### 13.3 Intervention Modal
- [ ] 13.3.1 Create HumanInterventionModal component
- [ ] 13.3.2 Implement modal accessibility (focus trap)
- [ ] 13.3.3 Implement keyboard navigation
- [ ] 13.3.4 Implement urgency indicators
- [ ] 13.3.5 Write unit tests

### 13.4 Chat Integration
- [ ] 13.4.1 Integrate AgentProvider into ChatWorkspace
- [ ] 13.4.2 Add AgentStatusPanel to ChatBody
- [ ] 13.4.3 Position and style agent components
- [ ] 13.4.4 Test integration with existing chat features

## 14. Frontend Chat Extension (P1 - Week 7-8)

### 14.1 Chat Provider Extension
- [ ] 14.1.1 Extend ChatProvider with agent mode state
- [ ] 14.1.2 Implement switchToAgentMode() method
- [ ] 14.1.3 Implement switchToRegularMode() method
- [ ] 14.1.4 Persist mode preference in localStorage

### 14.2 Message List Extension
- [ ] 14.2.1 Extend ChatMessageList for Generative UI
- [ ] 14.2.2 Implement AgentUIRenderer integration
- [ ] 14.2.3 Implement agent message styling
- [ ] 14.2.4 Implement tool call display (collapsible)

### 14.3 Input Extension
- [ ] 14.3.1 Add agent mode toggle to ChatInput
- [ ] 14.3.2 Update placeholder text for agent mode
- [ ] 14.3.3 Implement keyboard shortcut for mode toggle

### 14.4 Header Extension
- [ ] 14.4.1 Add agent status indicator to ChatHeader
- [ ] 14.4.2 Add connection status indicator
- [ ] 14.4.3 Style indicators appropriately

## 15. Testing and Quality Assurance (P2 - Week 8)

### 15.1 Unit Tests
- [ ] 15.1.1 Achieve 80% coverage for shared/agent/loop_closure/
- [ ] 15.1.2 Achieve 80% coverage for shared/agent/supervisor/
- [ ] 15.1.3 Achieve 80% coverage for shared/agent/agents/
- [ ] 15.1.4 Achieve 80% coverage for shared/agent/tools/
- [ ] 15.1.5 Achieve 80% coverage for frontend hooks
- [ ] 15.1.6 Achieve 80% coverage for frontend stores
- [ ] 15.1.7 Achieve 80% coverage for Generative UI components

### 15.2 Integration Tests
- [ ] 15.2.1 Test Supervisor → Deep Research → Knowledge flow
- [ ] 15.2.2 Test Supervisor → Brainstorm → Scheduling flow
- [ ] 15.2.3 Test human intervention trigger and resolution
- [ ] 15.2.4 Test WebSocket stream end-to-end
- [ ] 15.2.5 Test checkpoint and resume functionality

### 15.3 E2E Tests
- [ ] 15.3.1 Create E2E test for research workflow
- [ ] 15.3.2 Create E2E test for brainstorm workflow
- [ ] 15.3.3 Create E2E test for intervention workflow
- [ ] 15.3.4 Create E2E test for error recovery

### 15.4 Performance Tests
- [ ] 15.4.1 Benchmark agent response latency
- [ ] 15.4.2 Benchmark WebSocket throughput
- [ ] 15.4.3 Test with concurrent users (10, 50, 100)

## 16. Documentation and Configuration (P2 - Week 8)

### 16.1 Prompt Files
- [ ] 16.1.1 Finalize prompts/agents/supervisor_prompt.md
- [ ] 16.1.2 Finalize prompts/agents/deep_research_prompt.md
- [ ] 16.1.3 Finalize prompts/agents/knowledge_retrieval_prompt.md
- [ ] 16.1.4 Finalize prompts/agents/brainstorm_prompt.md

### 16.2 Config Files
- [ ] 16.2.1 Create configs/agents/supervisor_config.yaml
- [ ] 16.2.2 Create configs/agents/deep_research_config.yaml
- [ ] 16.2.3 Create configs/agents/knowledge_config.yaml
- [ ] 16.2.4 Create configs/agents/brainstorm_config.yaml

### 16.3 Documentation
- [ ] 16.3.1 Update CLAUDE.md with agent system section
- [ ] 16.3.2 Create docs/api/agent-api.md
- [ ] 16.3.3 Create docs/guides/agent-development.md
- [ ] 16.3.4 Create docs/guides/frontend-agent-integration.md
- [ ] 16.3.5 Update README.md with agent features

---

## Task Dependencies

```
1.1 Dependencies ──┬──▶ 1.2 Migrations ──▶ 2.* Loop Closure
                   │
                   └──▶ 1.3 Directory ──▶ 4.* Supervisor ──┬──▶ 5.* Deep Research
                                                           │
                                                           ├──▶ 6.* Knowledge
                                                           │
                                                           └──▶ 7.* Brainstorm

3.* Intervention ──┬──▶ 8.* Backend API ──▶ 10.* Frontend Hooks
                   │
                   └──▶ 13.5 Intervention Modal

9.* Frontend Deps ──▶ 10.* Hooks ──▶ 11.* Store ──▶ 12.* Generative UI ──▶ 13.* Integration ──▶ 14.* Chat Extension

All ──▶ 15.* Testing ──▶ 16.* Documentation
```

## Weekly Milestones

| Week | Milestone | Deliverables |
|------|-----------|--------------|
| 1 | Infrastructure Ready | Dependencies installed, DB migrated, directories created |
| 2 | Loop Closure Complete | TodoList, Validator, CycleDetector, Executor, AuditLogger working |
| 3 | Supervisor Operational | Supervisor agent routing tasks, handoff tools working |
| 4 | All Agents Implemented | Deep Research, Knowledge, Brainstorm agents functional |
| 5 | Backend API Live | All agent endpoints working, WebSocket streaming |
| 6 | Frontend Hooks Ready | useAgentStream, agentStore, basic integration |
| 7 | Generative UI Complete | All components rendered, intervention modal working |
| 8 | Production Ready | Tests passing, documentation complete, deployed |
