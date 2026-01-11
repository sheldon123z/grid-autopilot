# Frontend Execution Interfaces Capability

## ADDED Requirements

### Requirement: Execution Center List

The frontend SHALL provide an execution center view showing active and recent executions outside the chat interface.

#### Scenario: View running tasks after leaving chat
- **WHEN** a user navigates away while an execution is running
- **THEN** the execution center shows the running task with status and last update time

#### Scenario: Show autopilot tasks in execution list
- **WHEN** an autopilot task is created in the system
- **THEN** the execution center lists it with source metadata and current status

### Requirement: Execution Detail and Controls

The frontend SHALL allow users to open an execution detail view with progress, cards/logs, and lifecycle actions.

#### Scenario: Resume monitoring a running execution
- **WHEN** a user selects an execution from the list
- **THEN** the detail view renders progress, cards/logs, and available actions (pause/resume/cancel)

#### Scenario: Open autopilot task detail
- **WHEN** a user selects an autopilot execution from the list
- **THEN** the detail view renders status, progress percentage, current step, timeline, and alerts

### Requirement: In-App Execution Notifications

The frontend SHALL surface in-app notifications for execution completion, failure, and confirmation-required events.

#### Scenario: Notify completion
- **WHEN** an execution finishes while the user is outside chat
- **THEN** the notification center shows a completion message with a link to the execution detail

### Requirement: Multi-Source Labeling

The frontend SHALL display the execution source to support future sources without UI changes.

#### Scenario: Show source label
- **WHEN** execution summaries are rendered
- **THEN** each item includes a source label for the originating system
