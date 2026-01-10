# Design: Intelligent Agent Enhancement

## Context

Grid AutoPilot has completed Phases 1-7, providing a robust foundation for AI-driven power grid operations. The Chat-Driven Agent (Phase 7) enables users to interact with backend services through natural language. Phase 5 extends this foundation with advanced intelligent capabilities for:

1. Collaborative fault handling with multi-source reasoning
2. Multi-agent orchestration for complex tasks
3. Automated compliance verification
4. Quality assurance through evaluation and observability
5. Continuous improvement through feedback loops

### Stakeholders
- **Grid Operators**: Primary users who benefit from intelligent assistance
- **Safety Officers**: Require compliance verification and audit trails
- **AI Engineers**: Maintain and improve agent capabilities
- **Domain Experts**: Provide feedback and knowledge updates

### Constraints
- Must integrate with existing LangGraph-based agent framework
- Must maintain sub-second response for critical operations
- Must preserve full decision explainability
- Must support offline operation for core safety features

## Goals / Non-Goals

### Goals
- Enable multi-agent collaboration for complex fault scenarios
- Provide automated procedure compliance checking
- Establish evaluation benchmarks for agent quality
- Create feedback mechanisms for continuous improvement
- Maintain full audit trail for all AI decisions

### Non-Goals
- Replacing human decision-making for critical operations
- Real-time model fine-tuning (batch updates only)
- Fully autonomous operation without human oversight
- Cross-grid coordination (single grid scope only)

## Decisions

### Decision 1: Multi-Agent Architecture Pattern

**Choice**: Hierarchical Role-Based Architecture with LangGraph

**Rationale**:
- LangGraph already powers Phase 7 agent orchestration
- Role separation (Planner/Executor/Critic) enables specialized reasoning
- StateGraph provides natural checkpoint/resume capability
- Supports both synchronous coordination and async message passing

**Alternatives Considered**:
1. **Flat peer-to-peer agents**: Simpler but lacks coordination control
2. **Centralized controller**: Single point of failure, bottleneck
3. **Event-driven actors**: More complex, harder to debug

### Decision 2: Evaluation Framework Design

**Choice**: Scenario-Based Benchmark with LLM-as-Judge + Rule Metrics

**Rationale**:
- Scenario datasets capture real operational cases
- LLM-as-Judge handles semantic quality assessment
- Rule-based metrics ensure deterministic safety checks
- Regression comparison enables quality tracking over time

**Components**:
```
Evaluation Pipeline:
┌─────────────┐    ┌─────────────┐    ┌─────────────┐
│  Scenario   │───▶│   Agent     │───▶│  Evaluator  │
│  Dataset    │    │  Execution  │    │  (LLM+Rules)│
└─────────────┘    └─────────────┘    └─────────────┘
                                              │
                         ┌────────────────────┴────────────────────┐
                         ▼                                         ▼
                 ┌─────────────┐                           ┌─────────────┐
                 │  Semantic   │                           │   Safety    │
                 │  Quality    │                           │  Compliance │
                 └─────────────┘                           └─────────────┘
```

### Decision 3: Procedure Verification Approach

**Choice**: Hybrid LLM + Rule Engine

**Rationale**:
- Rule engine handles deterministic safety constraints
- LLM interprets context-dependent regulations
- Two-phase validation: fast rules first, then LLM for edge cases
- Allows regulation updates without code changes

**Verification Flow**:
```
Ticket/Plan Input
       │
       ▼
┌──────────────┐     Pass      ┌──────────────┐
│  Rule-Based  │──────────────▶│   LLM-Based  │
│  Validator   │               │  Interpreter │
└──────────────┘               └──────────────┘
       │ Fail                         │
       ▼                              ▼
┌──────────────┐               ┌──────────────┐
│   Violation  │               │   Context    │
│   Report     │               │  Assessment  │
└──────────────┘               └──────────────┘
```

### Decision 4: Feedback Collection Strategy

**Choice**: In-Context Feedback with Async Processing

**Rationale**:
- Minimal friction for operators (inline rating, optional correction)
- Async processing avoids blocking critical workflows
- Batch aggregation enables prompt optimization
- Privacy-preserving aggregation for sensitive data

**Feedback Types**:
| Type | Collection Point | Processing |
|------|-----------------|------------|
| Rating (1-5) | After agent response | Real-time aggregation |
| Correction | On user edit | Async queue |
| Rejection | Explicit action | Priority queue |
| Success | Implicit (completion) | Batch daily |

### Decision 5: Observability Stack

**Choice**: OpenTelemetry + Custom Span Attributes

**Rationale**:
- Industry standard for distributed tracing
- Native LangChain/LangGraph integration available
- Custom spans for agent-specific events (tool calls, prompts)
- Export to multiple backends (Jaeger, Grafana Tempo)

**Trace Structure**:
```
Agent Execution Trace
├── route_node (routing decision)
│   └── llm_call (intent classification)
├── plan_node (plan generation)
│   └── llm_call (plan creation)
├── execute_node (tool execution)
│   ├── tool_call: fetch_alarms
│   ├── tool_call: diagnose_fault
│   └── tool_call: generate_plan
├── observe_node (result validation)
│   └── llm_call (quality check)
└── format_node (response formatting)
    └── llm_call (card generation)
```

## Architecture Overview

```
┌─────────────────────────────────────────────────────────────────────────┐
│                         Phase 5 Architecture                            │
├─────────────────────────────────────────────────────────────────────────┤
│                                                                         │
│  ┌─────────────────────────────────────────────────────────────────┐   │
│  │                    Multi-Agent Orchestrator                      │   │
│  │  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌──────────┐        │   │
│  │  │ Planner  │  │ Executor │  │  Critic  │  │ Reviewer │        │   │
│  │  │  Agent   │──│  Agent   │──│  Agent   │──│  Agent   │        │   │
│  │  └──────────┘  └──────────┘  └──────────┘  └──────────┘        │   │
│  └─────────────────────────────────────────────────────────────────┘   │
│                              │                                          │
│         ┌───────────────────┼───────────────────┐                      │
│         ▼                   ▼                   ▼                      │
│  ┌─────────────┐    ┌─────────────┐    ┌─────────────┐                 │
│  │   Fault     │    │  Procedure  │    │  Feedback   │                 │
│  │  Assistant  │    │  Verifier   │    │  Collector  │                 │
│  └─────────────┘    └─────────────┘    └─────────────┘                 │
│         │                   │                   │                      │
│         └───────────────────┼───────────────────┘                      │
│                             ▼                                          │
│  ┌─────────────────────────────────────────────────────────────────┐   │
│  │                    Evaluation & Observability                    │   │
│  │  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌──────────┐        │   │
│  │  │Benchmark │  │  Scorer  │  │  Tracer  │  │  Audit   │        │   │
│  │  │ Runner   │  │(LLM+Rule)│  │  (OTel)  │  │  Logger  │        │   │
│  │  └──────────┘  └──────────┘  └──────────┘  └──────────┘        │   │
│  └─────────────────────────────────────────────────────────────────┘   │
│                                                                         │
└─────────────────────────────────────────────────────────────────────────┘
```

## Risks / Trade-offs

### Risk 1: Multi-Agent Coordination Latency
- **Risk**: Multiple LLM calls per request increase response time
- **Mitigation**:
  - Parallel execution where possible
  - Caching for repeated sub-tasks
  - Timeout limits with graceful degradation

### Risk 2: Evaluation Benchmark Bias
- **Risk**: Benchmark scenarios may not cover edge cases
- **Mitigation**:
  - Regular benchmark updates from production incidents
  - Cross-validation with domain experts
  - A/B testing for significant changes

### Risk 3: Feedback Data Quality
- **Risk**: User feedback may be sparse or biased
- **Mitigation**:
  - Implicit feedback signals (task completion)
  - Mandatory feedback for high-risk operations
  - Anomaly detection for feedback manipulation

### Risk 4: Regulation Synchronization Lag
- **Risk**: Rule updates may lag behind actual regulation changes
- **Mitigation**:
  - Version tracking for regulations
  - Alert on unverified operation types
  - Manual override with audit trail

## Migration Plan

### Phase 5.4 (Agent Evaluation) - Week 1-2
1. Create evaluation dataset structure
2. Implement benchmark runner
3. Add LLM-as-Judge scorer
4. Create baseline metrics

### Phase 5.3 (Procedure Verification) - Week 3-4
1. Define rule schema for operations
2. Implement rule engine
3. Add LLM interpreter
4. Integrate with ticket-gen service

### Phase 5.1 (Fault Assistant) - Week 5-6
1. Implement alarm semantic aggregator
2. Add evidence chain builder
3. Create recommendation generator
4. Integrate with fcds-diagnosis

### Phase 5.2 (Multi-Agent Orchestration) - Week 7-8
1. Define agent role interfaces
2. Implement Planner agent
3. Implement Executor/Critic agents
4. Add consensus mechanism

### Phase 5.5 (Feedback Learning) - Week 9-10
1. Add feedback UI components
2. Implement feedback processor
3. Create prompt optimization pipeline
4. Add knowledge base updater

### Rollback Strategy
- Feature flags for each sub-system
- Gradual rollout (10% → 50% → 100%)
- Fallback to single-agent mode if multi-agent fails
- Manual override for procedure verification

## Open Questions

1. **Benchmark Size**: How many scenarios are needed for statistically significant evaluation? (Proposed: 100+ per category)

2. **Feedback Threshold**: What minimum feedback volume triggers prompt optimization? (Proposed: 50 samples per prompt template)

3. **Regulation Source**: Is there an API for regulation updates, or manual ingestion required? (To be confirmed with domain experts)

4. **Agent Role Granularity**: Should Executor be further split by domain (GMCP/ISDP/FCDS)? (Proposed: Start unified, split if needed)
