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

### 2. Python-Based Prompt Management with Hierarchical Architecture

**Decision**: Five-level prompt hierarchy (Global → Router → Module → Playbook → Formatter) managed in Python code

**Rationale**:
- Separation of concerns: safety constraints in global, domain logic in module
- Reusability: Playbooks can be composed across modules
- Maintainability: Changes to one level don't affect others
- **Type safety**: Prompt parameters validated with Pydantic models
- **Dynamic composition**: Runtime variable interpolation and conditional logic
- **Version control**: Prompts integrated with code, easier testing and CI/CD
- **DRY principle**: Shared prompt fragments via Python functions

**Structure**:
```python
prompts/
├── __init__.py              # Prompt registry and exports
├── templates.py             # Prompt content definitions
│   ├── SYSTEM_GLOBAL       # Safety, permissions, output format
│   ├── ROUTER_INTENT       # Module and task classification
│   ├── MODULE_GMCP         # GMCP-specific context
│   ├── MODULE_ISDP         # ISDP-specific context
│   ├── MODULE_FCDS         # FCDS-specific context
│   ├── PLAYBOOK_*          # Reusable task patterns
│   └── FORMATTER_CARD      # Result → UI card conversion
└── manager.py               # Prompt loading and composition logic
```

**Example**:
```python
# templates.py
ROUTER_INTENT = """
You are a routing agent for Grid AutoPilot. Classify user intent:
- GMCP: {gmcp_capabilities}
- ISDP: {isdp_capabilities}
- FCDS: {fcds_capabilities}
"""

# manager.py
def get_router_prompt(available_modules: list[str]) -> str:
    capabilities = {mod: get_module_tools(mod) for mod in available_modules}
    return ROUTER_INTENT.format(**capabilities)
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

### 4. SSE + HTTP Control for Real-time Updates

**Decision**: Use SSE for chat streaming and execution monitoring, with HTTP POST for control commands

**Rationale**:
- SSE is simpler and sufficient for unidirectional updates (chat responses, execution progress)
- HTTP POST provides reliable control commands (pause/resume/cancel) without WebSocket complexity
- Avoids WebSocket connection management overhead and reconnection logic
- Existing chat service uses SSE, minimizes breaking changes
- Already proven architecture in production chat services

**Flow**:
```
Chat Input → SSE Stream (thinking, partial response)
Execution Start → SSE Stream (tool progress, status updates)
Control Commands → HTTP POST (pause/resume/cancel)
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
