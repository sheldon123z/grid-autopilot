## Context

- Chat-driven agent execution is currently streamed via SSE in `/api/v1/agent/executions/execute`.
- Execution state is held in memory and tied to the streaming lifecycle.
- Users need to start a task, leave the chat UI, and still observe progress and completion later.

## Goals / Non-Goals

- Goals:
  - Decouple execution runtime from live streaming connections.
- Provide queryable status, history, and event replay for background tasks.
- Add frontend interfaces for monitoring executions outside chat.
- Keep the execution UI scalable to multiple sources with minimal rewrites.
- Non-Goals:
  - Browser/system notifications in this iteration.
- Durable persistence across service restarts (optional future enhancement).
- Cross-device sync beyond existing session identity.

## Decisions

- Decision: Add an async execution start endpoint that immediately returns `execution_id` and runs tasks in a background coroutine.
  - Rationale: Enables task continuation after chat disconnects without blocking on SSE.
- Decision: Introduce an `ExecutionStore` abstraction with an in-memory implementation, TTL retention, and a bounded event buffer.
  - Rationale: Keeps scalability options open while keeping the initial implementation small.
- Decision: Retention windows and concurrency limits are set via configuration files under `configs/`, not hard-coded defaults.
  - Rationale: Allows operations to tune scale and resource usage without code changes.
- Decision: Add execution list/status endpoints plus event replay using a cursor or timestamp.
  - Rationale: Allows UI recovery after navigation and supports in-app notifications.
- Decision: Include an autopilot execution adapter that maps `/api/v1/autopilot/tasks` into the unified execution model for a prototype view, with detailed progress and step telemetry.
  - Rationale: Delivers a unified experience now while allowing later optimization.
- Decision: Frontend uses an `ExecutionAdapter` interface to map each execution source into a unified UI model.
  - Rationale: Supports future sources (autopilot/tasks, task-graph) without redesigning UI components.
- Decision: Notifications are implemented as an in-app channel integrated into the existing header panel.
  - Rationale: Minimal surface now, extensible to system notifications later.

## Risks / Trade-offs

- In-memory storage does not survive service restarts; mitigate with TTL cleanup and documented limits.
- Background executions can accumulate; mitigate with configurable limits and retention windows.
- Event buffers can grow; mitigate with bounded size and summary fallbacks.

## Migration Plan

- Add async endpoints alongside existing SSE execution flow; keep current chat behavior unchanged.
- Introduce execution center UI and notifications without breaking existing pages.
- Optional feature flag to enable background execution start in chat.

## Open Questions

- Notification severity mapping for failures vs. completions.
