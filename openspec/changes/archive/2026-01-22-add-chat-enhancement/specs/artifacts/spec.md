# Artifacts Specification

## ADDED Requirements

### Requirement: Artifact Data Model
The system SHALL define a structured data model for artifacts.

#### Scenario: Create chart artifact
- **WHEN** agent generates a chart
- **THEN** artifact is created with type='chart'
- **AND** content contains ECharts option JSON

#### Scenario: Create topology artifact
- **WHEN** agent generates a topology view
- **THEN** artifact is created with type='topology'
- **AND** content contains graph data structure

#### Scenario: Create code artifact
- **WHEN** agent generates React or HTML code
- **THEN** artifact is created with type='react' or 'html'
- **AND** content contains source code string

#### Scenario: Create markdown artifact
- **WHEN** agent generates documentation
- **THEN** artifact is created with type='markdown'
- **AND** content contains markdown text

### Requirement: Artifact Types
The system SHALL support multiple artifact content types.

#### Scenario: Chart type
- **WHEN** artifact type is 'chart'
- **THEN** ChartRenderer is used
- **AND** supports ECharts configuration

#### Scenario: Topology type
- **WHEN** artifact type is 'topology'
- **THEN** TopologyRenderer is used
- **AND** supports grid topology visualization

#### Scenario: React type
- **WHEN** artifact type is 'react'
- **THEN** SandpackRenderer is used
- **AND** code runs in sandboxed environment

#### Scenario: HTML type
- **WHEN** artifact type is 'html'
- **THEN** SandpackRenderer is used
- **AND** page renders in sandboxed iframe

#### Scenario: SVG type
- **WHEN** artifact type is 'svg'
- **THEN** SvgRenderer is used
- **AND** SVG is rendered directly

#### Scenario: Markdown type
- **WHEN** artifact type is 'markdown'
- **THEN** MarkdownRenderer is used
- **AND** markdown is rendered to HTML

#### Scenario: JSON type
- **WHEN** artifact type is 'json'
- **THEN** JsonRenderer is used
- **AND** JSON is displayed with syntax highlighting and folding

#### Scenario: Image type
- **WHEN** artifact type is 'image'
- **THEN** ImageRenderer is used
- **AND** image is displayed with zoom support

### Requirement: Artifact Actions
The system SHALL support action buttons on artifacts for agent interaction.

#### Scenario: Define artifact action
- **WHEN** artifact has actions array
- **THEN** action buttons are rendered below content
- **AND** each action has id, label, and agentPrompt

#### Scenario: Action button click
- **WHEN** user clicks an action button
- **THEN** agentPrompt template is rendered with context data
- **AND** onAction callback is invoked

#### Scenario: Template variable substitution
- **WHEN** agentPrompt contains {{variable}} placeholders
- **THEN** placeholders are replaced with actual data
- **AND** resulting prompt is passed to agent

### Requirement: Artifact Metadata
The system SHALL track artifact metadata for context and history.

#### Scenario: Track creation time
- **WHEN** artifact is created
- **THEN** createdAt timestamp is recorded
- **AND** used for sorting and display

#### Scenario: Link to source message
- **WHEN** artifact is generated from a message
- **THEN** sourceMessageId is recorded
- **AND** can navigate back to source

#### Scenario: Mark as editable
- **WHEN** artifact content is editable
- **THEN** editable flag is true
- **AND** Code view allows editing

### Requirement: Artifact Rendering Pipeline
The system SHALL provide a rendering pipeline for artifacts.

#### Scenario: Render unknown type
- **WHEN** artifact has unknown type
- **THEN** fallback to raw text display
- **AND** log warning for debugging

#### Scenario: Handle render error
- **WHEN** renderer throws error
- **THEN** error boundary catches it
- **AND** displays friendly error message

#### Scenario: Lazy load renderer
- **WHEN** artifact pane opens
- **THEN** renderer is loaded on demand
- **AND** loading indicator shown during load

### Requirement: Artifact Code Editing
The system SHALL support editing artifact code with Monaco Editor.

#### Scenario: View code
- **WHEN** Code tab is selected
- **THEN** Monaco Editor displays the source
- **AND** syntax highlighting based on type

#### Scenario: Edit code
- **WHEN** artifact is editable and user modifies code
- **THEN** changes are tracked in editedContent
- **AND** Preview updates in real-time

#### Scenario: Reset changes
- **WHEN** user clicks reset
- **THEN** editedContent is cleared
- **AND** original content is restored
