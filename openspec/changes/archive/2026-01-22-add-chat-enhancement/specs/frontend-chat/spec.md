# Frontend Chat Specification Delta

## ADDED Requirements

### Requirement: Card Plugin System
The system SHALL provide a unified card plugin architecture supporting both JSON Schema and React component modes.

#### Scenario: Register JSON Schema card plugin
- **WHEN** a JSON schema card plugin is registered with id, schema, and template
- **THEN** the plugin is available in CardPluginRegistry
- **AND** cards of this type render using the specified template

#### Scenario: Register React component card plugin
- **WHEN** a React component card plugin is registered with id and component
- **THEN** the plugin is available in CardPluginRegistry
- **AND** cards of this type render using the React component

#### Scenario: Render card by type
- **WHEN** CardRenderer receives a card with card_type
- **THEN** it looks up the plugin in CardPluginRegistry
- **AND** renders using the appropriate mode (JSON template or React component)
- **AND** falls back to GenericCard if type not found

### Requirement: Card Plugin Props Interface
The system SHALL provide a unified CardPluginProps interface for all card plugins.

#### Scenario: Card receives standard props
- **WHEN** a card plugin component is rendered
- **THEN** it receives cardId, data, actions, and onAction callback
- **AND** optionally receives onArtifactOpen callback

#### Scenario: Card action triggers agent
- **WHEN** user clicks a card action button with agentAction defined
- **THEN** onAction is called with actionId and payload
- **AND** the parent component triggers the specified agent action

### Requirement: Artifact Pane Component
The system SHALL provide an ArtifactPane component for displaying artifacts alongside the chat.

#### Scenario: Open artifact pane
- **WHEN** a card or message triggers onArtifactOpen
- **THEN** ArtifactPane slides in from the right
- **AND** displays the artifact with Code and Preview tabs

#### Scenario: Close artifact pane
- **WHEN** user clicks close button or outside the pane
- **THEN** ArtifactPane slides out
- **AND** active artifact is cleared

#### Scenario: Switch between Code and Preview
- **WHEN** user clicks Code or Preview tab
- **THEN** the corresponding view is displayed
- **AND** Code shows raw content with syntax highlighting
- **AND** Preview shows rendered output

### Requirement: Chart Renderer with Bidirectional Linking
The system SHALL provide a ChartRenderer component using ECharts with action buttons for agent interaction.

#### Scenario: Render ECharts chart
- **WHEN** an artifact of type 'chart' is opened
- **THEN** ChartRenderer parses the ECharts option from content
- **AND** renders the chart with full interactivity

#### Scenario: Chart action button triggers agent
- **WHEN** user clicks an action button below the chart
- **THEN** the action's agentPrompt template is rendered with chart data
- **AND** onAction is called to trigger the agent

#### Scenario: Chart click with action defined
- **WHEN** user clicks a chart element with matching action trigger
- **THEN** the action's agentPrompt is rendered with clicked data
- **AND** onAction is called with the prompt and source data

### Requirement: Topology Renderer
The system SHALL provide a TopologyRenderer component for displaying electrical grid topology.

#### Scenario: Render topology graph
- **WHEN** an artifact of type 'topology' is opened
- **THEN** TopologyRenderer renders the grid topology
- **AND** supports zoom, pan, and node selection

#### Scenario: Topology node action
- **WHEN** user clicks an action button for a selected node
- **THEN** onAction is called with the node data
- **AND** can trigger agent analysis for the node

### Requirement: Sandpack Code Preview
The system SHALL provide a SandpackRenderer component for React/HTML code preview.

#### Scenario: Render React component preview
- **WHEN** an artifact of type 'react' is opened
- **THEN** SandpackRenderer renders a sandboxed preview
- **AND** the React component runs in an isolated iframe

#### Scenario: Render HTML page preview
- **WHEN** an artifact of type 'html' is opened
- **THEN** SandpackRenderer renders the HTML in a sandboxed iframe
- **AND** supports inline CSS and JavaScript

### Requirement: Project Sidebar
The system SHALL provide a ProjectSidebar component for project workspace navigation.

#### Scenario: Display project list
- **WHEN** user views the sidebar
- **THEN** all user's projects are listed
- **AND** the current project is highlighted

#### Scenario: Create new project
- **WHEN** user clicks "New Project" button
- **THEN** a project creation dialog appears
- **AND** on submit, the project is created and selected

#### Scenario: Switch project
- **WHEN** user clicks a different project
- **THEN** the project becomes current
- **AND** the chat area shows project's sessions

#### Scenario: View project documents
- **WHEN** user expands project's document section
- **THEN** all uploaded documents are listed
- **AND** document processing status is shown

### Requirement: File Upload Zone
The system SHALL provide a FileUploadZone component supporting drag-drop, paste, and click upload.

#### Scenario: Drag and drop files
- **WHEN** user drags files into the upload zone
- **THEN** the zone highlights
- **AND** on drop, files are uploaded

#### Scenario: Paste image from clipboard
- **WHEN** user pastes image data
- **THEN** the image is captured as a file
- **AND** upload begins automatically

#### Scenario: Click to select files
- **WHEN** user clicks the upload zone
- **THEN** file picker dialog opens
- **AND** selected files are uploaded

#### Scenario: Validate file type and size
- **WHEN** files are selected for upload
- **THEN** invalid file types are rejected with error message
- **AND** files exceeding size limit are rejected

### Requirement: Artifact Store
The system SHALL provide a Zustand store for managing artifact state.

#### Scenario: Set active artifact
- **WHEN** an artifact is opened
- **THEN** activeArtifact is set in the store
- **AND** ArtifactPane reacts to the change

#### Scenario: Add artifact to history
- **WHEN** a new artifact is created
- **THEN** it is added to the artifacts array
- **AND** becomes the active artifact

#### Scenario: Update artifact content
- **WHEN** user edits artifact in Code view
- **THEN** the artifact content is updated
- **AND** Preview reflects the change

### Requirement: Project Store
The system SHALL provide a Zustand store for managing project state.

#### Scenario: Fetch projects
- **WHEN** user opens the app
- **THEN** projects are fetched from API
- **AND** stored in the projects array

#### Scenario: Create project
- **WHEN** user creates a new project
- **THEN** the project is added to projects array
- **AND** becomes the current project

#### Scenario: Upload document to project
- **WHEN** user uploads a file to a project
- **THEN** the document is added to the project's documents
- **AND** processing status is tracked

## MODIFIED Requirements

### Requirement: Chat Body Component
The ChatBody component SHALL integrate with CardPluginSystem and support Artifact opening.

#### Scenario: Render message with cards
- **WHEN** a message contains cards
- **THEN** each card is rendered using CardRenderer
- **AND** card actions can trigger agent or open artifacts

#### Scenario: Open artifact from card
- **WHEN** a card action has openArtifact flag
- **THEN** onArtifactOpen is called with artifact data
- **AND** ArtifactPane displays the artifact

### Requirement: Chat Input Component
The ChatInput component SHALL support file attachment.

#### Scenario: Attach files to message
- **WHEN** user attaches files via upload button
- **THEN** files are displayed as attachments
- **AND** sent with the message on submit

#### Scenario: Remove attached file
- **WHEN** user clicks remove on an attachment
- **THEN** the file is removed from attachments
- **AND** upload is cancelled if in progress
