# Technical Design: Chat-Driven Agent

## Context

Grid AutoPilot has mature backend services (GMCP for perception, ISDP for scheduling, FCDS for fault handling) but users interact with these services through separate UI panels. The Chat-Driven Agent unifies access through a conversational interface powered by LLMs.

**Stakeholders**: Dispatchers (end users), Frontend team, Backend service teams
**Constraints**:
- Must not modify existing service APIs
- Must support real-time execution feedback
- Must handle multi-step workflows with user confirmation gates

## Goals / Non-Goals

**Goals**:
- Unified conversational interface for all Grid AutoPilot services
- Tool-first architecture where LLM orchestrates backend API calls
- Transparent execution with real-time progress visibility
- Graceful degradation when services are unavailable

**Non-Goals**:
- Replacing existing UI panels (they remain for power users)
- Direct device control through chat (always via backend services)
- Training custom LLM models (use existing Qwen/GPT/Claude)

## Decisions

### 1. LangGraph as Orchestration Framework

**Decision**: Use LangGraph StateGraph for agent orchestration

**Rationale**:
- Already adopted in `shared/agent/` for autopilot service
- Native support for conditional edges, cycles, and human-in-the-loop
- Built-in checkpointing for resumable workflows
- Compatible with existing LangChain tool definitions

**Alternatives considered**:
- Custom state machine: More control but higher maintenance burden
- Semantic Kernel: Less Python ecosystem maturity
- AutoGen: More suited for multi-agent chat, not tool orchestration

### 2. Hierarchical Prompt Architecture

**Decision**: Five-level prompt hierarchy (Global → Router → Module → Playbook → Formatter)

**Rationale**:
- Separation of concerns: safety constraints in global, domain logic in module
- Reusability: Playbooks can be composed across modules
- Maintainability: Changes to one level don't affect others

**Structure**:
```
prompts/
├── system/global.md           # Safety, permissions, output format
├── router/intent_router.md    # Module and task classification
├── modules/
│   ├── gmcp/system.md        # GMCP-specific context
│   ├── isdp/system.md        # ISDP-specific context
│   └── fcds/system.md        # FCDS-specific context
├── playbooks/
│   ├── equipment_inspection.md
│   ├── fault_diagnosis.md
│   └── ...
└── formatter/card_formatter.md  # Result → UI card conversion
```

### 3. Tool Wrapper Pattern

**Decision**: Wrap each backend API as a typed LangGraph tool with schema validation

**Rationale**:
- Type safety at tool call boundaries
- Automatic parameter validation before HTTP calls
- Centralized retry and error handling
- Tool documentation embedded for LLM context

**Implementation**:
```python
@tool
def fetch_alarms(
    status: Literal["active", "acknowledged", "cleared"] = "active",
    level: Optional[Literal["warning", "minor", "major", "critical"]] = None,
    limit: int = 100
) -> list[AlarmRecord]:
    """Fetch alarms from FCDS alarm-fusion service.

    Use this tool to retrieve current or historical alarms.
    Returns structured alarm records with severity, equipment, and timestamps.
    """
    ...
```

### 4. SSE + WebSocket Hybrid for Real-time Updates

**Decision**: Use SSE for chat streaming, WebSocket for execution monitoring

**Rationale**:
- SSE is simpler for unidirectional text streaming (chat responses)
- WebSocket needed for bidirectional execution control (pause/resume/cancel)
- Existing chat service uses SSE, minimizes breaking changes

**Flow**:
```
Chat Input → SSE Stream (thinking, partial response)
Execution Start → WebSocket (tool progress, status updates)
Execution Complete → SSE Stream (final response with cards)
```

### 5. Card-Based Response Format

**Decision**: Structured JSON card types instead of free-form markdown

**Rationale**:
- Predictable UI rendering
- Action buttons with defined callbacks
- Consistent styling across response types
- Easier accessibility and i18n

**Card Types** (10 defined):
| Type | Use Case |
|------|----------|
| task | Task definition with scope and constraints |
| plan | Execution plan with steps and timeline |
| execution_log | Real-time execution progress |
| diagnosis | Fault diagnosis with evidence chain |
| risk_assessment | Risk factors and mitigation measures |
| ticket_draft | Operation/work ticket preview |
| alarm_cluster | Grouped alarms with root cause |
| topology_view | Graph visualization data |
| situation_overview | System health dashboard |
| disposal_plan | Fault recovery procedures |

### 6. Confirmation Gates for High-Risk Operations

**Decision**: Require explicit user confirmation before executing high-risk tools

**Rationale**:
- Power grid operations can have physical consequences
- Aligns with industry safety practices
- Provides audit trail for regulatory compliance

**Implementation**:
- Tools marked with `requires_confirmation=True` in registry
- LangGraph enters `confirm` node before `execute` node
- UI displays confirmation modal with operation details
- Execution proceeds only after user approval

## Risks / Trade-offs

| Risk | Impact | Mitigation |
|------|--------|------------|
| LLM hallucination in tool parameters | Medium - Invalid API calls | Schema validation, parameter constraints |
| Tool execution latency | Low - Slow response time | Async execution, progress streaming |
| Service unavailability | Medium - Partial functionality loss | Graceful degradation, cached fallbacks |
| Prompt injection attacks | High - Security breach | Input sanitization, output validation |
| Token limit exceeded | Medium - Truncated context | Sliding window, context summarization |

## Migration Plan

1. **Phase 1 (No migration)**: New capability, parallel to existing UI
2. **Phase 2 (Gradual adoption)**: Feature flags for early adopter groups
3. **Phase 3 (Default experience)**: Chat becomes primary interface, panels as advanced mode

**Rollback**: Disable chat agent via feature flag, existing UI continues working

## Open Questions

1. **Multi-turn context limit**: How many turns of history to include in each request?
   - Proposal: Last 10 turns + key context extraction

2. **Tool call batching**: Should we batch multiple independent tool calls?
   - Proposal: Yes, for GMCP read operations; No, for ISDP/FCDS write operations

3. **Offline mode**: How to handle when backend services are unavailable?
   - Proposal: Inform user, suggest retry, offer manual fallback instructions
