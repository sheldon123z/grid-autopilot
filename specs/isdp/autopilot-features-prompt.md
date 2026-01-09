# Grid Autonomous Cruise System - Feature Planning & Implementation Guide

> Feature integration assessment and optimized task descriptions based on the existing Grid AutoPilot framework

## I. Existing Framework Capabilities Overview

### Completed Core Capabilities

| Capability | Service | Integration Level |
|------------|---------|-------------------|
| Unified Multi-LLM Provider Interface | `shared/llm` | ✅ Complete |
| Session Management & Persistence | `isdp-chat` | ✅ Complete |
| SSE Streaming Response | `isdp-chat` | ✅ Complete |
| Prompt Template Management | `isdp-llm-engine` | ✅ Complete |
| Scheduling Agent State Machine | `isdp-scheduling` | ✅ Basic |
| Tool Registration & Invocation | `isdp-scheduling/agent/tools` | ✅ Basic |
| RAG Retrieval Augmentation | `isdp-retrieval` | ✅ Complete |
| Risk Assessment Calculation | `isdp-risk-check` | ✅ Basic |
| Ticket Generation Templates | `isdp-ticket-gen` | ✅ Basic |
| Frontend Chat UI | `human-ai/frontend` | ✅ Complete |
| Digital Twin 3D | `gmcp-digital-twin` | ✅ Frontend Complete |

### Key Capabilities Under Development

| Capability | Service | Status |
|------------|---------|--------|
| Task Graph DAG | `isdp-task-graph` | 📝 Planning |
| Autonomous Cruise Engine | `isdp-autopilot` | 📝 Planning |
| Multi-Agent Collaboration | `isdp-autopilot` | 📝 Planning |

---

## II. Feature Assessment & Integration Solutions

### 1. Conversation as Task (Intent-to-Task)

**Integration Assessment: ⭐⭐⭐⭐⭐ Very High**

The existing framework already has complete Chat service and LLM integration, allowing direct extension of intent recognition capabilities.

**Integration Solution:**
```
User Input → IntentParser(LLM) → TaskExtractor → TaskCard Rendering
                ↓
         Identify task type, scope, time period, priority
                ↓
         Generate structured TaskDefinition
```

**Required Additions:**
- `isdp-chat/services/intent_parser.py` - Intent parser
- `isdp-chat/services/task_extractor.py` - Task extractor
- `isdp-chat/models/task_definition.py` - Task definition model
- Frontend `TaskCard` component

**Optimized Task Description:**
```yaml
task: autopilot-intent-to-task
description: Natural language task recognition and structuring
scope:
  - Extend existing ChatService with intent parsing chain
  - Define TaskDefinition data model (type/scope/time period/priority/risk level)
  - Implement task card generation logic (objectives/steps/data dependencies/expected outputs)
  - Frontend TaskCard component (expandable details, edit confirmation)
integration_points:
  - isdp-chat: Message processing pipeline
  - isdp-llm-engine: Prompt templates
  - human-ai/frontend: Card components
priority: P0
effort: 3-5 files
```

---

### 2. Planning & Decomposition (Plan in Chat)

**Integration Assessment: ⭐⭐⭐⭐ High**

The existing `SchedulingAgent` has implemented StateGraph state machine; needs extension for dynamic planning and interaction capabilities.

**Integration Solution:**
```
TaskDefinition
     ↓
PlanGenerator(extends SchedulingAgent)
     ↓
┌────────────────────────────────────┐
│ Plan Steps (Interactive):          │
│ 1. Data Fetch [Confirm/Skip]       │
│ 2. Diagnostic Analysis [Confirm/   │
│    Modify Constraints]             │
│ 3. Root Cause Hypothesis [Confirm/ │
│    Add Conditions]                 │
│ 4. Validation Execution [Confirm]  │
│ 5. Disposal Recommendations        │
│    [Confirm]                       │
│ 6. Review & Documentation [Confirm]│
└────────────────────────────────────┘
     ↓
User Feedback → Replan (Dynamic Replanning)
```

**Required Extensions:**
- `isdp-scheduling/agent/plan_generator.py` - Plan generator
- `isdp-scheduling/agent/replan_handler.py` - Dynamic replanning
- `isdp-scheduling/models/plan_step.py` - Plan step model
- Frontend `PlanCard` component (with interactive buttons)

**Optimized Task Description:**
```yaml
task: autopilot-plan-in-chat
description: Conversational plan generation and dynamic replanning
scope:
  - Extend SchedulingAgent to implement phased plan output
  - Plan step interaction model (confirm/modify/skip/add constraints)
  - Replan trigger mechanism (user feedback → replanning)
  - Plan card frontend component (step list, status indicators, action buttons)
integration_points:
  - isdp-scheduling/agent: StateGraph extension
  - isdp-chat: Message stream embedding
  - human-ai/frontend: PlanCard component
priority: P0
effort: 4-6 files
depends_on: [autopilot-intent-to-task]
```

---

### 3. Tool Calling & Observable Execution (Tool-Calling + Streaming)

**Integration Assessment: ⭐⭐⭐⭐ High**

The existing `ToolRegistry` has implemented tool registration and invocation; needs enhanced execution tracking and observability.

**Integration Solution:**
```
Plan Step Execution
     ↓
ToolExecutor(wraps existing ToolRegistry)
     ↓
┌─────────────────────────────────────────┐
│ Execution Panel (Real-time Stream):     │
│ [10:32:15] Call: query_alarm_platform   │
│            Input: {region: "XX", ...}   │
│            Status: Executing... ████░░  │
│ [10:32:18] Output: Found 12 alarms      │
│ [10:32:19] Call: query_topology         │
│            ...                          │
└─────────────────────────────────────────┘
```

**Required Additions/Extensions:**
- `isdp-scheduling/agent/tool_executor.py` - Execution wrapper (tracking + retry)
- `isdp-scheduling/agent/execution_trace.py` - Execution trace model
- Tool adapters: Alarm platform, ticket system, time series DB, asset registry, topology service, log service
- Frontend `ExecutionPanel` component

**Optimized Task Description:**
```yaml
task: autopilot-tool-execution
description: Observable tool execution framework
scope:
  - ToolExecutor wrapper (I/O summary, duration stats, failure retry)
  - ExecutionTrace data model (step ID/tool name/input/output/status/duration)
  - External system tool adapters:
    - AlarmPlatformTool: Alarm platform queries
    - TicketSystemTool: Ticket system operations
    - TimeSeriesDBTool: Time series database queries
    - AssetRegistryTool: Asset registry queries
    - TopologyServiceTool: Topology service queries
    - LogServiceTool: Log retrieval
    - KnowledgeBaseTool: Knowledge base Q&A
  - SSE execution status streaming
  - Frontend ExecutionPanel component (real-time logs, progress bar, error display)
integration_points:
  - isdp-scheduling/agent/tools: Tool registration
  - isdp-chat: SSE stream extension
  - human-ai/frontend: ExecutionPanel
  - External system API adapters
priority: P0
effort: 10-15 files
depends_on: [autopilot-plan-in-chat]
```

---

### 4. Business Capability Pluginization (Skill Plugins)

**Integration Assessment: ⭐⭐⭐ Medium**

The existing tool system can be extended to a plugin architecture; requires defining plugin specifications and management mechanisms.

**Integration Solution:**
```
SkillPluginRegistry
     │
     ├── CruiseOrchestrationSkill (Cruise Orchestration)
     │      - Template management
     │      - Policy configuration
     │      - Frequency/scope/thresholds
     │
     ├── DiagnosisSkill (Diagnosis)
     │      - Multi-source evidence fusion
     │      - Topology localization
     │      - Time series anomaly detection
     │
     ├── DisposalSkill (Disposal)
     │      - Ticket generation
     │      - Linked notifications
     │      - Risk alerts
     │
     ├── KnowledgeSkill (Knowledge)
     │      - Knowledge base Q&A
     │      - Evidence citation
     │
     └── ReviewSkill (Review)
            - Report generation
            - Timeline
            - Experience documentation
```

**Required Additions:**
- `isdp-autopilot/plugins/base.py` - Plugin base class and interface
- `isdp-autopilot/plugins/registry.py` - Plugin registry
- Business plugin implementations
- Frontend plugin configuration interface

**Optimized Task Description:**
```yaml
task: autopilot-skill-plugins
description: Business capability pluginization framework
scope:
  - Define SkillPlugin base class interface:
    - name, description, version
    - async execute(context: SkillContext) -> SkillResult
    - get_config_schema() -> JSONSchema
  - SkillPluginRegistry implementation (register/discover/assemble)
  - Core business plugins:
    1. CruiseOrchestrationSkill:
       - Cruise template CRUD
       - Policy configuration (frequency/scope/thresholds/whitelist/blacklist)
       - Parameterized template execution
    2. DiagnosisSkill:
       - Multi-source evidence fusion (alarms + time series + logs)
       - Topology correlation localization
       - Time series anomaly detection (connects to time-series service)
    3. DisposalSkill:
       - Ticket draft generation (connects to ticket-gen)
       - Linked notification push
       - Parameter suggestions and risk alerts
    4. KnowledgeSkill:
       - Knowledge base RAG Q&A (connects to retrieval)
       - Evidence citation annotation
       - Version management
    5. ReviewSkill:
       - Cruise report generation
       - Key event timeline
       - Experience documentation to knowledge base
  - Plugin configuration frontend interface (enable/disable/parameter configuration)
integration_points:
  - isdp-scheduling/agent: Agent plugin invocation
  - isdp-retrieval: Knowledge base
  - isdp-ticket-gen: Ticket templates
  - gmcp-time-series: Time series analysis
  - gmcp-topology: Topology service
priority: P1
effort: 15-20 files
depends_on: [autopilot-tool-execution]
```

---

### 5. Result Presentation & Interactive Components (Chat UI Cards)

**Integration Assessment: ⭐⭐⭐⭐⭐ Very High**

The frontend already has complete Chat UI and component library, allowing direct extension of structured cards.

**Integration Solution:**
```
LLM Response → ResponseParser → CardRenderer
                              │
                              ├── TaskCard (Task Card)
                              ├── PlanCard (Plan Card)
                              ├── ExecutionLogCard (Execution Log Card)
                              ├── AlarmClusterCard (Alarm Cluster Card)
                              ├── TopologyLocateCard (Topology Locate Card)
                              ├── TicketDraftCard (Ticket Draft Card)
                              ├── RiskAssessmentCard (Risk Assessment Card)
                              └── CruiseReportCard (Cruise Report Card)
```

**Required Additions:**
- `human-ai/frontend/src/components/chat/cards/` - Card components directory
- Various card component implementations
- In-card quick action handling

**Optimized Task Description:**
```yaml
task: autopilot-chat-ui-cards
description: Chat structured card component library
scope:
  - Card base architecture:
    - CardBase component (expand/collapse/action bar)
    - CardRegistry (type registration and dynamic rendering)
    - CardAction type definitions
  - Business card components:
    1. TaskCard: Task definition display
       - Actions: Confirm execution/Modify parameters/Cancel
    2. PlanCard: Plan steps display
       - Actions: Confirm/Skip/Replan
    3. ExecutionLogCard: Execution trace display
       - Real-time stream updates, progress bar
    4. AlarmClusterCard: Alarm cluster display
       - Group by severity/region
       - Actions: Expand details/Mark false positive/Add to whitelist
    5. TopologyLocateCard: Topology localization display
       - Simplified topology SVG/Canvas
       - Highlight fault nodes
    6. TicketDraftCard: Ticket draft display
       - Preview ticket content
       - Actions: One-click ticket generation/Edit/Export
    7. RiskAssessmentCard: Risk assessment display
       - Risk level, impact scope
       - Recommended measures
    8. CruiseReportCard: Cruise report display
       - Summary statistics
       - Actions: Export PDF/Create template
  - Quick action API integration
integration_points:
  - human-ai/frontend: Component library
  - isdp-chat: Card data format
  - isdp-ticket-gen: Ticket generation API
priority: P1
effort: 12-15 files (frontend)
depends_on: [autopilot-intent-to-task, autopilot-plan-in-chat]
```

---

### 6. Memory & Context Governance (Memory & Context)

**Integration Assessment: ⭐⭐⭐ Medium**

Based on existing session storage, requires extension of project-level persistent memory and context management.

**Integration Solution:**
```
MemoryManager
     │
     ├── SessionMemory (Session Level)
     │      - Current cruise objectives
     │      - Key conclusions
     │      - Todo items
     │      └── Storage: Redis/PostgreSQL
     │
     ├── ProjectMemory (Project Level)
     │      - Site/region preferences
     │      - Threshold policies
     │      - Common fault patterns
     │      - False positive rules
     │      └── Storage: PostgreSQL
     │
     └── ContextBuilder
            - Dynamic context window construction
            - Related memory retrieval
            - Length truncation strategy
```

**Required Additions:**
- `isdp-chat/services/memory_manager.py` - Memory manager
- `isdp-chat/models/memory.py` - Memory data model
- Database table extensions
- Frontend memory management interface

**Optimized Task Description:**
```yaml
task: autopilot-memory-context
description: Multi-level memory and context governance system
scope:
  - Memory data models:
    - SessionMemory: Session level (objectives/constraints/conclusions/todos)
    - ProjectMemory: Project level (preferences/policies/fault patterns/false positive rules)
    - MemoryEntry: Memory entry (key/value/source/timestamp/expires)
  - MemoryManager service:
    - save_session_memory(session_id, key, value)
    - get_session_memory(session_id, key)
    - save_project_memory(project_id, key, value)
    - get_project_memory(project_id, key)
    - search_related_memory(query) -> Vector search for related memories
  - ContextBuilder service:
    - build_context(session_id, query) -> Assemble context
    - Strategy: Last N messages + related memories + project preferences
    - Truncation: Intelligent truncation by token limit
  - Database schema extensions:
    - session_memories table
    - project_memories table
    - memory_embeddings table (vector index)
  - User-controllable features:
    - View/edit/delete memory API
    - Memory management frontend interface
    - Permission isolation (users can only manage their own memories)
  - Compliance auditing:
    - Memory operation logs
    - Sensitive information detection and masking
integration_points:
  - isdp-chat: Session management
  - isdp-retrieval: Vector retrieval
  - human-ai/frontend: Memory management UI
priority: P1
effort: 8-10 files
depends_on: []
```

---

### 7. Reliability & Security Compliance (Reliability & Security)

**Integration Assessment: ⭐⭐ New Addition Required**

Requires new permission control, audit tracking, and fallback strategy capabilities.

**Integration Solution:**
```
SecurityLayer
     │
     ├── PermissionChecker
     │      - Data source access permissions
     │      - Disposal action permissions
     │      - Role-resource mapping
     │
     ├── AuditLogger
     │      - Tool invocation logs
     │      - Decision rationale records
     │      - Disposal recommendation traceability
     │
     ├── FallbackHandler
     │      - Tool unavailability fallback
     │      - Alternative path selection
     │      - User notifications
     │
     └── RiskController
            - High-risk operation identification
            - Secondary confirmation triggers
            - Sensitive information masking
```

**Required Additions:**
- `shared/security/` - Security module
- Permission configuration table
- Audit log table
- Frontend confirmation dialog component

**Optimized Task Description:**
```yaml
task: autopilot-reliability-security
description: Reliability and security compliance framework
scope:
  - Permission verification module:
    - PermissionChecker service
    - Role definitions (operator/engineer/admin)
    - Resource permission mapping (data source read/write, disposal actions)
    - Decorator: @require_permission("alarm:read")
  - Audit tracking module:
    - AuditLogger service
    - Audit log model (who/what/when/why/result)
    - Automatic tool invocation recording
    - Decision rationale association
    - Audit query API
  - Fallback handling module:
    - FallbackHandler service
    - Tool health checks
    - Fallback strategy configuration (retry/skip/substitute)
    - User notification mechanism
  - Risk control module:
    - RiskController service
    - High-risk operation definitions (delete/modify config/execute disposal)
    - Secondary confirmation workflow
    - Sensitive information identification and masking (regex + NER)
  - Database tables:
    - permissions table
    - audit_logs table
    - risk_operations table
  - Frontend components:
    - ConfirmationDialog (secondary confirmation dialog)
    - AuditLogViewer (audit log viewer)
integration_points:
  - All services: Permission decorators
  - isdp-chat: Audit log writing
  - human-ai/frontend: Confirmation dialogs
priority: P1
effort: 10-12 files
depends_on: []
```

---

### 8. Metrics Closed Loop & Iteration (Metrics & Feedback Loop)

**Integration Assessment: ⭐⭐⭐ Medium**

Requires new metrics collection, storage, and display capabilities; can reuse existing TimescaleDB.

**Integration Solution:**
```
MetricsCollector
     │
     ├── CruiseMetrics
     │      - Cruise coverage rate
     │      - Alarm noise reduction rate
     │      - Average localization time
     │      - Recommendation adoption rate
     │      - Ticket closure time
     │      - False positive rate
     │
     ├── MetricsStore (TimescaleDB)
     │
     └── MetricsReporter
            - Current cruise effectiveness card
            - Comparison with previous improvements
            - One-click review generation
```

**Required Additions:**
- `isdp-autopilot/metrics/` - Metrics module
- Metrics collection point instrumentation
- Frontend metrics display components

**Optimized Task Description:**
```yaml
task: autopilot-metrics-feedback
description: End-to-end metrics closed loop and feedback iteration
scope:
  - Metrics definition models:
    - CruiseMetrics (Cruise Metrics)
      - coverage_rate: Cruise coverage rate
      - alarm_noise_reduction_rate: Alarm noise reduction rate
      - avg_locate_time_seconds: Average localization time
      - suggestion_adoption_rate: Recommendation adoption rate
      - ticket_close_time_hours: Ticket closure time
      - false_positive_rate: False positive rate
    - SessionMetrics (Session Metrics)
      - total_steps, successful_steps
      - tool_call_count, tool_error_count
      - total_duration_seconds
  - MetricsCollector service:
    - Instrumentation decorator: @collect_metrics("cruise.locate_time")
    - Automatic tool invocation duration collection
    - Automatic success/failure rate collection
  - MetricsStore (TimescaleDB):
    - cruise_metrics table (time series)
    - session_metrics table (time series)
    - Aggregation views (daily/weekly/monthly)
  - MetricsReporter service:
    - generate_cruise_summary(cruise_id) -> CruiseSummary
    - compare_with_previous(cruise_id) -> ImprovementReport
    - generate_review_report(cruise_id) -> ReviewReport
  - Frontend components:
    - CruiseSummaryCard: Current cruise effectiveness
    - ImprovementCard: Comparison improvements
    - MetricsDashboard: Metrics dashboard
    - One-click review generation button
integration_points:
  - isdp-autopilot: Metrics instrumentation
  - gmcp-time-series: TimescaleDB
  - human-ai/frontend: Metrics display
priority: P2
effort: 8-10 files
depends_on: [autopilot-tool-execution, autopilot-skill-plugins]
```

---

## III. Implementation Priority & Dependencies

```
┌─────────────────────────────────────────────────────────────────┐
│                     Phase 3A: Core Capabilities                  │
├─────────────────────────────────────────────────────────────────┤
│  P0: autopilot-intent-to-task (Conversation as Task)            │
│       ↓                                                         │
│  P0: autopilot-plan-in-chat (Planning & Decomposition)          │
│       ↓                                                         │
│  P0: autopilot-tool-execution (Tool Calling & Observable        │
│       Execution)                                                │
└─────────────────────────────────────────────────────────────────┘
                              ↓
┌─────────────────────────────────────────────────────────────────┐
│                    Phase 3B: Business Capabilities               │
├─────────────────────────────────────────────────────────────────┤
│  P1: autopilot-skill-plugins (Business Capability Plugins)      │
│  P1: autopilot-chat-ui-cards (Structured Card Components)       │
│  P1: autopilot-memory-context (Memory & Context)                │
│  P1: autopilot-reliability-security (Reliability & Security)    │
└─────────────────────────────────────────────────────────────────┘
                              ↓
┌─────────────────────────────────────────────────────────────────┐
│                   Phase 3C: Closed Loop Optimization             │
├─────────────────────────────────────────────────────────────────┤
│  P2: autopilot-metrics-feedback (Metrics Closed Loop &          │
│       Iteration)                                                │
└─────────────────────────────────────────────────────────────────┘
```

### Dependency Graph

```mermaid
graph TD
    A[autopilot-intent-to-task] --> B[autopilot-plan-in-chat]
    B --> C[autopilot-tool-execution]
    C --> D[autopilot-skill-plugins]
    A --> E[autopilot-chat-ui-cards]
    B --> E
    D --> F[autopilot-metrics-feedback]
    C --> F
    G[autopilot-memory-context] --> B
    H[autopilot-reliability-security] --> C
```

---

## IV. Technology Selection Recommendations

### Backend Extensions

| Capability | Technology Choice | Rationale |
|------------|-------------------|-----------|
| Intent Parsing | LLM + Few-shot | Leverages existing LLM integration |
| Plan Generation | LangGraph StateGraph | Existing foundation |
| Tool Execution | Extend ToolRegistry | Existing foundation |
| Plugin System | Python ABC + Dynamic Loading | Simple and flexible |
| Memory Storage | PostgreSQL + Milvus | Existing infrastructure |
| Metrics Storage | TimescaleDB | Existing infrastructure |
| Audit Logs | PostgreSQL | Structured queries |

### Frontend Extensions

| Capability | Technology Choice | Rationale |
|------------|-------------------|-----------|
| Card Components | React + shadcn/ui | Existing component library |
| Real-time Updates | SSE + Zustand | Existing patterns |
| Chart Display | Recharts | Lightweight |
| Topology Display | React Flow / D3 | Complex graph visualization |

---

## V. Effort Estimation

| Task | Backend Files | Frontend Files | Estimated Complexity |
|------|---------------|----------------|---------------------|
| autopilot-intent-to-task | 3-4 | 2-3 | Medium |
| autopilot-plan-in-chat | 4-5 | 2-3 | Medium |
| autopilot-tool-execution | 8-10 | 3-4 | High |
| autopilot-skill-plugins | 12-15 | 3-4 | High |
| autopilot-chat-ui-cards | 2-3 | 10-12 | Medium |
| autopilot-memory-context | 6-8 | 3-4 | Medium |
| autopilot-reliability-security | 8-10 | 2-3 | Medium |
| autopilot-metrics-feedback | 6-8 | 4-5 | Medium |
| **Total** | **~50-60** | **~30-35** | - |

---

## VI. Key Integration Points

### Integration with Existing Services

```yaml
isdp-chat:
  - Message processing pipeline extension (intent parsing, card rendering)
  - SSE stream extension (execution status push)
  - Memory management integration

isdp-llm-engine:
  - New prompt templates (intent recognition, plan generation, report generation)
  - Response parsing extension (card data extraction)

isdp-scheduling:
  - Agent framework extension (plan generation, replanning)
  - ToolRegistry extension (execution tracking, fallback handling)

isdp-retrieval:
  - Knowledge base Q&A integration
  - Memory vector retrieval

isdp-risk-check:
  - Risk assessment integration
  - High-risk operation identification

isdp-ticket-gen:
  - Ticket draft generation
  - Ticket template extension

gmcp-time-series:
  - Time series anomaly detection integration
  - Metrics storage

gmcp-topology:
  - Topology correlation localization
  - Fault impact analysis

human-ai/frontend:
  - Structured card component library
  - Memory management interface
  - Metrics dashboard
```

---

## VII. Next Steps

### Immediate Start (P0)

1. **Create Service Skeleton**
   ```bash
   mkdir -p services/isdp/autopilot/{core,plugins,metrics}
   ```

2. **Define Data Models**
   - TaskDefinition
   - PlanStep
   - ExecutionTrace
   - SkillPlugin interface

3. **Extend Existing Chat Service**
   - Integrate IntentParser
   - Extend message format (support cards)

### Short-term Goals (1-2 weeks)

- Complete autopilot-intent-to-task
- Complete autopilot-plan-in-chat
- Complete basic card components (TaskCard, PlanCard)

### Medium-term Goals (3-4 weeks)

- Complete autopilot-tool-execution
- Complete autopilot-skill-plugins core framework
- Complete main card components

### Long-term Goals (5-6 weeks)

- Complete all P1 tasks
- Complete autopilot-metrics-feedback
- End-to-end integration testing

---

## Appendix: Prompt Template Reference

### Intent Recognition Prompt

```
You are a grid autonomous cruise task parser. Extract structured task definitions from user natural language input.

Input: User's natural language task description
Output: TaskDefinition in JSON format

TaskDefinition structure:
{
  "task_type": "full_cruise|targeted_check|alarm_analysis|...",
  "scope": {
    "regions": ["Region1", "Region2"],
    "device_types": ["Main Transformer", "Circuit Breaker"],
    "time_range": {"start": "...", "end": "..."}
  },
  "priority": "high|medium|low",
  "risk_level": "high|medium|low",
  "focus_areas": ["Alarms", "Tickets", "Equipment Health", "Energy Management"],
  "expected_outputs": ["Report", "Ticket", "Recommendations"]
}

Example input: Perform a full-chain autonomous cruise on Region XX today, focusing on alarms, tickets, equipment health, and energy management anomalies.
Example output:
{
  "task_type": "full_cruise",
  "scope": {
    "regions": ["Region XX"],
    "time_range": {"start": "today 00:00", "end": "today 23:59"}
  },
  "priority": "medium",
  "focus_areas": ["Alarms", "Tickets", "Equipment Health", "Energy Management"],
  "expected_outputs": ["Report", "Recommendations"]
}
```

### Plan Generation Prompt

```
You are a grid autonomous cruise plan generator. Generate phased execution plans based on task definitions.

Input: TaskDefinition
Output: ExecutionPlan in JSON format

ExecutionPlan structure:
{
  "steps": [
    {
      "step_id": 1,
      "phase": "data_fetch|diagnosis|hypothesis|validation|disposal|review",
      "description": "Step description",
      "tools": ["tool_name"],
      "dependencies": [],
      "estimated_duration_seconds": 60,
      "can_skip": true|false
    }
  ],
  "total_estimated_duration_seconds": 300
}

Generation principles:
1. Follow: Data Fetch → Diagnosis → Root Cause Hypothesis → Validation → Disposal Recommendations → Review & Documentation
2. Explicitly specify required tools for each step
3. Annotate dependencies between steps
4. Estimate duration for each step
5. Mark which steps can be skipped
```

---

*Document Version: v1.0*
*Generated: 2026-01-09*
*Based on Grid AutoPilot Framework Version: Phase 6 Complete*
