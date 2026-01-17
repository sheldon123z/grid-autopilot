# ISDP Frontend Pages Specification

## Overview

Frontend page specifications for the ISDP (Intelligent Scheduling Decision Platform) subsystem.

---

## ADDED Requirements

### Requirement: SchedulingPanel Page
The system SHALL provide a SchedulingPanel page for task management, constraint validation, and AI-assisted plan creation.

#### Scenario: User views scheduling task list

**Given** the user navigates to `/isdp/scheduling`
**When** the page loads
**Then** a table displays scheduling tasks with columns: ID, name, type, status, priority, created date
**And** tasks can be filtered by status (pending, in_progress, completed, failed)
**And** pagination controls allow browsing large task lists

#### Scenario: User views task detail

**Given** the task list is displayed
**When** the user clicks on a task row
**Then** a detail panel shows task information, steps, and timeline
**And** a Gantt chart visualizes task steps and dependencies
**And** the current progress is highlighted

#### Scenario: User creates task with Agent assistance

**Given** the user clicks "Create with AI"
**When** the Agent chat interface opens
**Then** the user can describe the scheduling requirement in natural language
**And** the Agent generates a proposed plan with steps
**And** the user can review, modify, and confirm the plan

#### Scenario: User manually creates a task

**Given** the user clicks "Create Task"
**When** the task creation form opens
**Then** the user can enter task name, type, priority, and add steps
**And** each step can specify operation type, target, and parameters
**And** validation runs on form submission

#### Scenario: User views constraint validation results

**Given** a task is selected
**When** the user views the "Validation" tab
**Then** safety constraint check results are displayed (pass/fail)
**And** timing constraint status is shown
**And** resource conflict warnings are listed if any
**And** failed constraints show detailed explanations

#### Scenario: User reorders task steps

**Given** task detail with multiple steps is displayed
**When** the user drags a step to a new position
**Then** the step order updates
**And** dependency validation runs automatically
**And** warnings appear if dependencies are violated

---

### Requirement: RetrievalSearch Page
The system SHALL provide a RetrievalSearch page that enables semantic search and Q&A over the knowledge base using RAG.

#### Scenario: User performs semantic search

**Given** the user navigates to `/isdp/retrieval`
**When** the user enters a natural language query and clicks search
**Then** search results display as cards with title, snippet, and similarity score
**And** keywords matching the query are highlighted
**And** results are ranked by relevance

#### Scenario: User applies search filters

**Given** the search interface is displayed
**When** the user opens advanced filters
**Then** options include: document type, date range, similarity threshold
**And** applying filters updates the result list

#### Scenario: User asks a question via Q&A

**Given** the user switches to "Q&A" mode
**When** the user enters a question and submits
**Then** the answer streams in via SSE with typing effect
**And** source citations are shown with links to original documents
**And** the user can rate the answer (👍/👎)

#### Scenario: User views search history

**Given** the user has performed searches
**When** the user opens the "History" panel
**Then** recent queries are listed with timestamps
**And** clicking a history item re-executes that search
**And** history items can be deleted

#### Scenario: User saves result to favorites

**Given** search results are displayed
**When** the user clicks the bookmark icon on a result card
**Then** the result is saved to favorites
**And** a "Saved" indicator appears
**And** favorites are accessible from the sidebar

#### Scenario: User loads more results

**Given** search results are displayed
**When** the user scrolls to the bottom
**Then** additional results load automatically (infinite scroll)
**And** a loading indicator shows during fetch
**And** "No more results" appears when exhausted

---

### Requirement: RiskAssessment Page
The system SHALL provide a RiskAssessment page for power system risk analysis through flow diagrams and contingency analysis.

#### Scenario: User views power flow diagram

**Given** the user navigates to `/isdp/risk`
**When** the page loads with network data
**Then** a single-line diagram shows the grid topology
**And** node colors map to voltage levels (green=normal, yellow=low, red=critical)
**And** branch arrows indicate power flow direction and magnitude

#### Scenario: User identifies over-limit conditions

**Given** the power flow diagram is displayed
**When** branches exceed capacity limits
**Then** those branches are highlighted in red
**And** hovering shows: actual flow, limit, percentage loading
**And** a summary panel lists all over-limit elements

#### Scenario: User runs N-1 contingency analysis

**Given** the RiskAssessment page is loaded
**When** the user clicks "Run N-1 Analysis"
**Then** analysis runs for all single-element outages
**And** results display in a sortable table by severity
**And** each row shows: contingency element, violations count, max overload

#### Scenario: User views specific contingency result

**Given** N-1 analysis results are displayed
**When** the user clicks on a contingency row
**Then** the power flow diagram updates to show post-contingency state
**And** affected elements are highlighted
**And** violation details are shown in the detail panel

#### Scenario: User views risk heatmap

**Given** the user opens the "Heatmap" tab
**When** geographic data is available
**Then** a map displays risk levels by region with color gradient
**And** clicking a region shows risk metrics and contributing factors
**And** a time slider allows viewing risk evolution

#### Scenario: User generates risk assessment report

**Given** risk analysis data is loaded
**When** the user clicks "Generate Report"
**Then** a report preview shows risk score, key findings, and recommendations
**And** the user can export as PDF
**And** export includes charts and data tables

---

### Requirement: TicketManager Page
The system SHALL provide a TicketManager page that manages operational tickets with template-based generation and validation.

#### Scenario: User views ticket list

**Given** the user navigates to `/isdp/tickets`
**When** the page loads
**Then** a table shows tickets with: ID, title, type, status, creator, date
**And** tickets can be filtered by type (操作票, 工作票, 倒闸票)
**And** status badges show visual state (draft, pending, approved, executed)

#### Scenario: User creates ticket from template

**Given** the user clicks "Create Ticket"
**When** the template selection dialog opens
**Then** available templates are listed by category
**And** selecting a template shows preview
**And** clicking "Use Template" opens the editor with pre-filled content

#### Scenario: User edits ticket content

**Given** the ticket editor is open
**When** the user modifies fields
**Then** the preview panel updates in real-time
**And** template variables ({{variable}}) show as editable fields
**And** required fields are marked and validated

#### Scenario: User validates ticket

**Given** ticket content is entered
**When** the user clicks "Validate"
**Then** validation results display: syntax check, safety rules, logic check
**And** errors show with specific field references
**And** warnings show non-blocking issues
**And** a summary indicates pass/fail status

#### Scenario: User exports ticket as PDF

**Given** a ticket is validated successfully
**When** the user clicks "Export PDF"
**Then** the ticket renders in standard format
**And** PDF downloads with proper headers and formatting
**And** digital signature placeholder is included if configured

#### Scenario: User manages ticket templates

**Given** the user clicks "Manage Templates"
**When** the template management view opens
**Then** existing templates are listed with edit/delete options
**And** the user can create new templates with variable definitions
**And** template changes are saved with version history
