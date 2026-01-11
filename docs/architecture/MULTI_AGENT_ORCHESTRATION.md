# Multi-Agent Orchestration Architecture

This guide documents the Phase 5 multi-agent orchestration layer implemented in
`shared/agent/multi/`.

## Overview

The multi-agent orchestrator coordinates four roles:

| Role | Responsibility |
|------|----------------|
| Planner | Decompose intent into an execution plan |
| Executor | Invoke tools and services for each step |
| Critic | Validate outputs against constraints |
| Reviewer | Synthesize final recommendations |

The orchestrator maintains an `OrchestrationState` object that stores:

- Accumulated context, actions, and results
- Remaining goals and confidence scores
- Iteration counters and termination flags

## State Flow

```
Planner -> Executor -> Critic -> Reviewer -> END
```

Transitions are driven by role outputs. The critic can redirect the flow back to
the planner when a retry is required.

## Checkpoint & Resume

Checkpointing is enabled via `OrchestrationConfig.enable_checkpoints`. Each role
transition creates a checkpoint (`ckpt_<task_id>_<iteration>`), stored in-memory.

Key APIs:

- `list_checkpoints()` returns available checkpoint IDs
- `get_checkpoint(id)` returns a deep copy of the stored state
- `resume_from_checkpoint(id)` resumes execution from a checkpoint

## Decision Replay

The decision replay utility reconstructs a timeline of actions and results:

- `get_decision_replay(state)` merges action/result events into a time-ordered log
- Replay output includes confidence assessments and accumulated context

This supports audit trails and operator review of multi-agent decisions.

## Chat Agent Integration

The chat system integrates multi-agent orchestration through the
`multi_agent_orchestrate` tool (registered in `services/isdp/chat/tools`).

Routing heuristics add this tool when user prompts include multi-agent cues
(`multi-agent`, `多智能体`, `协同`). The tool can also be invoked explicitly by
planners or advanced users.

## Feature Flags

Set `FEATURE_MULTI_AGENT=false` to disable multi-agent orchestration at runtime.
The tool returns a structured error when the flag is disabled.
