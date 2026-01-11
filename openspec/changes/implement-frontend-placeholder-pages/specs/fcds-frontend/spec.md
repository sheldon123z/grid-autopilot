# FCDS Frontend Pages Specification

## Overview

Frontend page specifications for the FCDS (Fault Collaborative Decision System) subsystem.

---

## ADDED Requirements

### Requirement: DiagnosisPanel Page
The system SHALL provide a DiagnosisPanel page that shows fault diagnosis conclusions, location visualization, and history tracking.

#### Scenario: User views active diagnosis results

**Given** the user navigates to `/fcds/diagnosis`
**When** active fault diagnoses exist
**Then** result cards display: fault type, confidence score, affected scope
**And** cards are sorted by timestamp (newest first)
**And** critical faults are highlighted with red border

#### Scenario: User views diagnosis reasoning steps

**Given** a diagnosis card is displayed
**When** the user clicks "View Details"
**Then** the reasoning process expands showing step-by-step logic
**And** evidence items are listed with source references
**And** rule matches are shown with confidence weights

#### Scenario: User views fault location on topology

**Given** diagnosis detail is expanded
**When** the user views the "Location" tab
**Then** the topology overlay shows fault position markers
**And** affected equipment is highlighted
**And** fault propagation path animates if available

#### Scenario: User browses diagnosis history

**Given** the user opens the "History" tab
**When** historical diagnoses load
**Then** a timeline displays past diagnoses
**And** clicking a history item shows that diagnosis detail
**And** filters allow narrowing by date range and fault type

#### Scenario: User provides outcome feedback

**Given** a diagnosis detail is viewed
**When** the user clicks "Report Outcome"
**Then** a dialog allows marking: correct diagnosis, incorrect diagnosis, or partial
**And** notes can be added
**And** feedback is saved for model improvement

#### Scenario: User searches similar past faults

**Given** a diagnosis is displayed
**When** the user clicks "Find Similar"
**Then** the system retrieves historically similar faults
**And** results show similarity score and key matching factors
**And** clicking a result navigates to that historical diagnosis

---

### Requirement: SituationAwareness Page
The system SHALL provide a SituationAwareness page that displays overall grid status, predictions, and risk zones for operational awareness.

#### Scenario: User views situation overview dashboard

**Given** the user navigates to `/fcds/situation`
**When** the page loads
**Then** key metrics display as gauges (load level, frequency, voltage stability)
**And** a geographic topology map shows the grid layout
**And** status indicators show real-time health by region

#### Scenario: User monitors real-time updates

**Given** the situation dashboard is displayed
**When** WebSocket connection is active
**Then** metrics update in real-time without page refresh
**And** new alerts animate into view
**And** a data freshness indicator shows last update time

#### Scenario: User views ST-GNN predictions

**Given** the user opens the "Predictions" tab
**When** prediction data is available
**Then** trend curves show forecasted metrics for the next time horizon
**And** uncertainty bands indicate prediction confidence
**And** predicted anomaly points are marked on the timeline

#### Scenario: User explores risk zone heatmap

**Given** the situation awareness map is displayed
**When** the user enables "Risk Zones"
**Then** a heatmap overlay shows risk levels across regions
**And** color gradient indicates risk severity (green to red)
**And** clicking a high-risk zone shows contributing factors

#### Scenario: User drills into region details

**Given** the geographic map is displayed
**When** the user clicks on a region
**Then** a detail panel shows region-specific metrics
**And** substations in the region are listed with status
**And** historical trend mini-charts are displayed

#### Scenario: User configures alert thresholds

**Given** the user opens "Settings"
**When** alert threshold configuration is displayed
**Then** the user can set warning/critical levels for each metric
**And** changes take effect immediately for real-time alerts
**And** configuration is persisted per user

---

### Requirement: DecisionCenter Page
The system SHALL provide a DecisionCenter page that shows AI-generated decisions, explanations, and execution monitoring for fault handling.

#### Scenario: User views pending decisions

**Given** the user navigates to `/fcds/decision`
**When** pending decisions exist
**Then** decision cards display: situation summary, recommended action, confidence
**And** cards can be sorted by urgency or timestamp
**And** each card shows affected equipment count

#### Scenario: User views decision tree visualization

**Given** a decision card is selected
**When** the user opens "Decision Tree" view
**Then** a tree diagram shows the decision process
**And** nodes represent decision points with conditions
**And** the selected path is highlighted

#### Scenario: User reads decision explanation

**Given** a decision detail is viewed
**When** the user opens the "Explanation" tab
**Then** the rationale is presented in natural language
**And** key factors are listed with importance weights
**And** evidence items link to source data

#### Scenario: User explores counterfactual reasoning

**Given** decision explanation is displayed
**When** the user clicks "What If?"
**Then** a dialog allows modifying input conditions
**And** the system shows how the decision would change
**And** sensitivity analysis highlights key factors

#### Scenario: User compares multiple decision plans

**Given** multiple decision options are available
**When** the user selects plans for comparison
**Then** a side-by-side comparison view shows differences
**And** pros and cons are highlighted for each plan
**And** simulation results show predicted outcomes

#### Scenario: User monitors decision execution

**Given** a decision has been approved for execution
**When** the user views "Execution" tab
**Then** a progress tracker shows step completion status
**And** real-time feedback shows measured effects
**And** deviation alerts appear if execution diverges from plan

#### Scenario: User approves or rejects decision

**Given** a pending decision is displayed
**When** the user clicks "Approve" or "Reject"
**Then** a confirmation dialog requests reason/notes
**And** the decision status updates
**And** notifications are sent to relevant parties
**And** an audit log entry is created
