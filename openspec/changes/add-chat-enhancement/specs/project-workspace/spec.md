# Project Workspace Specification

## ADDED Requirements

### Requirement: Project Data Model
The system SHALL provide a projects table for storing project workspaces.

#### Scenario: Create project
- **WHEN** a user creates a new project with name and optional description
- **THEN** a new project record is created with unique id
- **AND** project is associated with the user

#### Scenario: Archive project
- **WHEN** a user archives a project
- **THEN** archived_at timestamp is set
- **AND** project is hidden from active list but data retained

### Requirement: Project Documents
The system SHALL support uploading documents to projects with automatic processing.

#### Scenario: Upload small document (< 10KB)
- **WHEN** a document smaller than 10KB is uploaded
- **THEN** content_strategy is set to 'full_inject'
- **AND** full_text contains the extracted text

#### Scenario: Upload medium document (10KB - 100KB)
- **WHEN** a document between 10KB and 100KB is uploaded
- **THEN** content_strategy is set to 'rag'
- **AND** document is chunked and vectorized

#### Scenario: Upload large document (> 100KB)
- **WHEN** a document larger than 100KB is uploaded
- **THEN** content_strategy is set to 'rag'
- **AND** document is chunked, vectorized, and summarized

#### Scenario: Process different file types
- **WHEN** a document is uploaded
- **THEN** text is extracted based on file type
- **AND** supported types include: pdf, docx, xlsx, csv, json, dwg, dxf, svg

### Requirement: Project Memories
The system SHALL support storing learned facts and context within a project.

#### Scenario: Save project memory
- **WHEN** the agent learns a fact during conversation
- **THEN** a memory record is created with type, content, and source_message_id
- **AND** memory is associated with the project

#### Scenario: Query project memories
- **WHEN** the agent needs relevant context
- **THEN** memories are retrieved by type and recency
- **AND** injected into conversation context

#### Scenario: Delete project memory
- **WHEN** a user deletes a memory
- **THEN** the memory record is removed
- **AND** no longer included in context

### Requirement: Project-Session Association
The system SHALL associate chat sessions with projects.

#### Scenario: Create session in project
- **WHEN** a user starts a new chat in a project
- **THEN** session is created with project_id
- **AND** session inherits project context

#### Scenario: List project sessions
- **WHEN** user views a project
- **THEN** all sessions for that project are listed
- **AND** ordered by most recent activity

### Requirement: Document Chunks and Vector Search
The system SHALL support vector search over document chunks.

#### Scenario: Chunk document
- **WHEN** a document is processed with RAG strategy
- **THEN** text is split into overlapping chunks
- **AND** each chunk is stored with chunk_index

#### Scenario: Embed document chunks
- **WHEN** chunks are created
- **THEN** each chunk is embedded using configured model
- **AND** embedding vector is stored

#### Scenario: Search relevant chunks
- **WHEN** a query is made for project context
- **THEN** query is embedded
- **AND** most similar chunks are retrieved using cosine similarity

### Requirement: Project Context Injection
The system SHALL inject project context into conversations.

#### Scenario: Inject full-text documents
- **WHEN** preparing conversation context for a project
- **THEN** documents with 'full_inject' strategy are included
- **AND** prepended to system prompt

#### Scenario: Inject RAG results
- **WHEN** user message is processed in project context
- **THEN** relevant chunks are retrieved via vector search
- **AND** injected into conversation context

#### Scenario: Inject document summaries
- **WHEN** large documents have summaries
- **THEN** summaries are included in context
- **AND** provide high-level overview

### Requirement: Project API Endpoints
The system SHALL provide REST API endpoints for project management.

#### Scenario: Create project API
- **WHEN** POST /api/v1/projects is called
- **THEN** a new project is created
- **AND** returns project details

#### Scenario: List projects API
- **WHEN** GET /api/v1/projects is called
- **THEN** all user's non-archived projects are returned
- **AND** includes document and session counts

#### Scenario: Get project API
- **WHEN** GET /api/v1/projects/{id} is called
- **THEN** project details are returned
- **AND** includes documents and memory statistics

#### Scenario: Update project API
- **WHEN** PATCH /api/v1/projects/{id} is called
- **THEN** project is updated with provided fields
- **AND** returns updated project

#### Scenario: Archive project API
- **WHEN** DELETE /api/v1/projects/{id} is called
- **THEN** project is archived (soft delete)
- **AND** returns success status

#### Scenario: Upload document API
- **WHEN** POST /api/v1/projects/{id}/documents is called with file
- **THEN** file is saved to storage
- **AND** processing is triggered asynchronously
- **AND** returns document with 'processing' status

#### Scenario: List documents API
- **WHEN** GET /api/v1/projects/{id}/documents is called
- **THEN** all project documents are returned
- **AND** includes processing status

#### Scenario: Delete document API
- **WHEN** DELETE /api/v1/projects/{id}/documents/{doc_id} is called
- **THEN** document and its chunks are deleted
- **AND** file is removed from storage

#### Scenario: List memories API
- **WHEN** GET /api/v1/projects/{id}/memories is called
- **THEN** all project memories are returned
- **AND** can filter by memory_type

#### Scenario: Delete memory API
- **WHEN** DELETE /api/v1/projects/{id}/memories/{mem_id} is called
- **THEN** memory is deleted
- **AND** returns success status

### Requirement: LangGraph State Persistence
The system SHALL persist LangGraph agent state using PostgresCheckpointer.

#### Scenario: Save checkpoint
- **WHEN** agent completes a step
- **THEN** state is saved to PostgreSQL
- **AND** checkpoint is associated with thread_id

#### Scenario: Resume from checkpoint
- **WHEN** conversation is continued
- **THEN** previous state is loaded from checkpoint
- **AND** agent continues from saved state

#### Scenario: Clear checkpoints
- **WHEN** session is deleted
- **THEN** associated checkpoints are cleared
- **AND** state is no longer recoverable
