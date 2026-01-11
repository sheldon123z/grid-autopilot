# GMCP Frontend Pages Specification

## Overview

Frontend page specifications for the GMCP (Grid Multi-modal Cognition Platform) subsystem.

---

## ADDED Requirements

### Requirement: TimeSeriesAnalyzer Page
The system SHALL provide a TimeSeriesAnalyzer page for interactive visualization of time-series data from the grid, supporting anomaly detection and feature analysis.

#### Scenario: User views time-series data chart

**Given** the user navigates to `/gmcp/time-series`
**When** the page loads with default time range
**Then** the system displays a multi-variable line chart with the last 24 hours of data
**And** the chart supports zoom, pan, and cross-hair tooltip interactions

#### Scenario: User configures time range and variables

**Given** the TimeSeriesAnalyzer page is loaded
**When** the user selects a custom date range and chooses specific variables
**Then** the chart updates to show only the selected variables within the specified time range
**And** a loading indicator is shown during data fetch

#### Scenario: User views anomaly detection results

**Given** time-series data is displayed
**When** anomalies are detected in the data
**Then** anomaly points are highlighted with distinct markers on the chart
**And** hovering over an anomaly shows type (spike, drift, periodic), confidence score, and timestamp

#### Scenario: User views feature extraction analysis

**Given** time-series data is loaded
**When** the user opens the feature analysis panel
**Then** the system displays statistical features (mean, variance, RMS, peak-to-peak)
**And** an FFT spectrum chart is shown for frequency analysis
**And** a correlation matrix heatmap displays variable relationships

#### Scenario: User enables real-time data streaming

**Given** the user toggles "Real-time" mode
**When** WebSocket connection is established
**Then** the chart updates incrementally with new data points
**And** a "Live" indicator is shown
**And** the time window scrolls to follow latest data

#### Scenario: Backend service is unavailable

**Given** the gmcp-time-series service is not responding
**When** the page attempts to load data
**Then** a warning banner indicates "Backend unavailable. Showing sample data."
**And** mock time-series data is displayed for demonstration

---

### Requirement: TopologyViewer Page
The system SHALL provide a TopologyViewer page that renders the electrical grid topology as an interactive graph with GNN-based analysis features.

#### Scenario: User views grid topology graph

**Given** the user navigates to `/gmcp/topology`
**When** topology data is loaded from the backend
**Then** a graph is rendered with nodes representing grid equipment (substations, buses, transformers, breakers)
**And** edges represent electrical connections with power flow indicators
**And** node colors indicate equipment status (normal, warning, fault)

#### Scenario: User interacts with topology nodes

**Given** the topology graph is displayed
**When** the user clicks on a node
**Then** a detail panel shows node properties (ID, type, voltage, status, connected equipment)
**And** connected nodes are highlighted

#### Scenario: User explores GNN embeddings

**Given** the topology is loaded
**When** the user opens the "Embeddings" tab
**Then** a t-SNE/UMAP scatter plot shows node embeddings in 2D space
**And** nodes with similar embeddings are clustered
**And** clicking a point highlights the corresponding node in the topology

#### Scenario: User views link predictions

**Given** the topology graph is displayed
**When** the user enables "Show Predictions"
**Then** predicted potential connections appear as dashed lines
**And** each prediction shows confidence percentage
**And** a slider allows filtering predictions by confidence threshold

#### Scenario: User searches for specific nodes

**Given** the topology is displayed
**When** the user enters a node name or ID in the search box
**Then** matching nodes are highlighted and the view centers on the first match
**And** a list of matches is shown for selection

#### Scenario: User uses minimap navigation

**Given** a large topology graph is displayed
**When** the user views the minimap in the corner
**Then** the minimap shows the full graph with current viewport highlighted
**And** clicking/dragging on minimap pans the main view

---

### Requirement: KnowledgeGraphExplorer Page
The system SHALL provide a KnowledgeGraphExplorer page to browse, query, and edit the Neo4j-based knowledge graph.

#### Scenario: User browses knowledge graph

**Given** the user navigates to `/gmcp/knowledge`
**When** the page loads
**Then** a graph visualization shows sample entities and relationships
**And** entity nodes are styled by type (device, person, event, rule)
**And** relationship edges show labeled connections

#### Scenario: User expands node relationships

**Given** the knowledge graph is displayed
**When** the user double-clicks an entity node
**Then** adjacent nodes (1-hop neighbors) are fetched and rendered
**And** the view smoothly animates to accommodate new nodes

#### Scenario: User executes Cypher query

**Given** the Cypher query editor is visible
**When** the user enters a valid Cypher query and clicks "Execute"
**Then** the query results are displayed in the selected view mode
**And** query execution time is shown
**And** the query is added to history

#### Scenario: User views query results in different formats

**Given** a Cypher query has returned results
**When** the user switches between "Graph", "Table", and "JSON" view tabs
**Then** results are rendered in the corresponding format
**And** graph view shows nodes and relationships visually
**And** table view shows properties in rows/columns
**And** JSON view shows raw response data

#### Scenario: User gets Cypher autocomplete suggestions

**Given** the user is typing in the Cypher editor
**When** the user pauses after typing `MATCH (n:`
**Then** autocomplete suggests available node labels
**And** typing further filters suggestions
**And** pressing Tab or Enter inserts selected suggestion

#### Scenario: User creates new entity

**Given** the user clicks "Create Entity" button
**When** the entity creation dialog opens
**Then** the user can select entity type, enter properties, and submit
**And** the new entity appears in the graph
**And** a success notification is shown

#### Scenario: User creates new relationship

**Given** two entities are selected in the graph
**When** the user clicks "Create Relationship"
**Then** a dialog allows selecting relationship type and properties
**And** the new relationship edge appears connecting the entities

---

### Requirement: ConsistencyChecker Page
The system SHALL provide a ConsistencyChecker page that shows validation results comparing the digital model against real-time measurements.

#### Scenario: User views consistency check summary

**Given** the user navigates to `/gmcp/consistency`
**When** the page loads
**Then** a dashboard shows overall pass rate as a gauge
**And** discrepancy statistics are displayed (by type, by severity)
**And** recent check task list shows status and timestamps

#### Scenario: User views discrepancy details

**Given** consistency results are loaded
**When** the user views the discrepancy table
**Then** each row shows: node ID, discrepancy type, model value, actual value, difference
**And** rows can be sorted and filtered
**And** clicking a row highlights the node on the topology overlay

#### Scenario: User triggers manual consistency check

**Given** the ConsistencyChecker page is displayed
**When** the user clicks "Run Check Now"
**Then** a check task is initiated with progress indicator
**And** results update when the check completes
**And** a notification confirms completion with summary

#### Scenario: User exports discrepancy report

**Given** discrepancy results are displayed
**When** the user clicks "Export Report"
**Then** options for PDF and Excel formats are shown
**And** the selected format downloads with check results and timestamps
