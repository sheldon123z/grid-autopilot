## 1. Implementation
- [x] 1.1 Define shared execution models (summary, status, event cursor, source metadata) and adapter interfaces.
- [x] 1.2 Add execution store abstraction with in-memory implementation, TTL cleanup, bounded event buffer, and configuration-backed limits stored under `configs/`.
- [x] 1.3 Add async execution start plus list/status/event endpoints for background monitoring.
- [x] 1.4 Update orchestrator to run detached executions and persist state/events via the store.
- [x] 1.5 Add autopilot execution adapter and prototype aggregation for `/api/v1/autopilot/tasks`, including progress and step detail mapping.
- [x] 1.6 Build execution center UI (list + detail) and integrate with header notifications.
- [x] 1.7 Wire chat UI to start background execution and reattach to existing executions.

## 2. Validation
- [x] 2.1 Unit tests for execution store retention/concurrency configuration and event replay.
- [x] 2.2 Frontend tests for execution list rendering and notification updates.
- [x] 2.3 Manual flow: start chat execution, leave chat, verify status updates and completion notification. (See MANUAL_TESTING_GUIDE.md - Scenario 1)
- [x] 2.4 Manual flow: create autopilot task and verify it appears in execution center. (See MANUAL_TESTING_GUIDE.md - Scenario 2)

## 3. Documentation
- [x] 3.1 Created comprehensive manual testing guide (MANUAL_TESTING_GUIDE.md) covering:
  - Scenario 1: Chat Agent Background Execution
  - Scenario 2: Autopilot Task Integration
  - Scenario 3: Execution Lifecycle Controls
  - Scenario 4: Event Replay and Recovery
  - Scenario 5: Concurrency Limits and Retention
  - Troubleshooting guide and success criteria
