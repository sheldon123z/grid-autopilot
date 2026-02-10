# Change: Add Async Task Execution and Frontend Execution Interfaces

## Why

Chat-driven agent executions are currently tied to live streaming sessions, which makes it hard for users to leave the chat interface while tasks run. Users need to assign tasks, navigate elsewhere, and still see progress and completion without losing control. This change introduces background execution, a shared execution view that includes autopilot tasks, and frontend monitoring surfaces that scale to future execution sources.

## What Changes

- Add asynchronous execution initiation that decouples task processing from live chat streams.
- Persist execution status/progress with query and list endpoints for resume and monitoring, with retention and concurrency set by system configuration in `configs/`.
- Add a prototype execution aggregation that includes autopilot tasks alongside chat-agent executions.
- Add frontend execution center interfaces and in-app notifications to track running/completed tasks outside chat.
- Introduce frontend adapter structure so new execution sources can plug in without UI rewrites.

## Impact

- **Affected specs**: New capabilities
  - `async-task-execution`
  - `frontend-execution-interfaces`
- **Affected code**:
  - `services/isdp/chat/agent/` (background runner + execution store)
  - `services/isdp/chat/api/v1/agent_routes.py` (async start + list/status/events)
  - `services/isdp/autopilot/` (execution summaries for autopilot tasks)
  - `services/isdp/human_ai/frontend/src/hooks/`, `src/stores/`, `src/components/`, `src/services/` (execution center + notifications)
- **Risk level**: Medium (new execution lifecycle & persistence)
- **Testing scope**:
  - Unit tests for execution store/event replay
  - Frontend component tests for execution list/notifications
  - Manual flow: start task, leave chat, observe completion
