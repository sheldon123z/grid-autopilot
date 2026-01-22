# File Upload Specification

## ADDED Requirements

### Requirement: Supported File Types
The system SHALL support uploading files of specific types for the power grid domain.

#### Scenario: Upload image files
- **WHEN** user uploads jpg, jpeg, png, gif, or webp file
- **THEN** file is accepted
- **AND** max size is 20MB

#### Scenario: Upload document files
- **WHEN** user uploads pdf, docx, doc, or txt file
- **THEN** file is accepted
- **AND** max size is 50MB

#### Scenario: Upload spreadsheet files
- **WHEN** user uploads xlsx, xls, or csv file
- **THEN** file is accepted
- **AND** max size is 30MB

#### Scenario: Upload CAD files
- **WHEN** user uploads dwg or dxf file
- **THEN** file is accepted
- **AND** max size is 100MB

#### Scenario: Upload vector files
- **WHEN** user uploads svg file
- **THEN** file is accepted
- **AND** max size is 10MB

#### Scenario: Upload data files
- **WHEN** user uploads json or xml file
- **THEN** file is accepted
- **AND** max size is 20MB

#### Scenario: Reject unsupported file type
- **WHEN** user uploads file with unsupported extension
- **THEN** file is rejected
- **AND** error message indicates supported types

#### Scenario: Reject oversized file
- **WHEN** user uploads file exceeding size limit
- **THEN** file is rejected
- **AND** error message indicates max size

### Requirement: Upload Methods
The system SHALL support multiple upload methods.

#### Scenario: Drag and drop upload
- **WHEN** user drags files over upload zone
- **THEN** zone highlights to indicate drop target
- **AND** files are uploaded on drop

#### Scenario: Click to upload
- **WHEN** user clicks upload zone
- **THEN** file picker dialog opens
- **AND** selected files are uploaded

#### Scenario: Paste image upload
- **WHEN** user pastes image from clipboard
- **THEN** image is captured as file
- **AND** uploaded automatically

#### Scenario: Multiple file upload
- **WHEN** user selects multiple files
- **THEN** all files are uploaded in parallel
- **AND** progress shown for each file

### Requirement: Upload Progress
The system SHALL display upload progress for each file.

#### Scenario: Show upload progress
- **WHEN** file upload is in progress
- **THEN** progress bar shows percentage
- **AND** updates in real-time

#### Scenario: Show upload success
- **WHEN** file upload completes
- **THEN** success indicator is shown
- **AND** file appears in attachment list

#### Scenario: Show upload error
- **WHEN** file upload fails
- **THEN** error indicator is shown
- **AND** error message is displayed

#### Scenario: Cancel upload
- **WHEN** user clicks cancel during upload
- **THEN** upload is aborted
- **AND** partial file is not saved

### Requirement: File Processing
The system SHALL process uploaded files based on context.

#### Scenario: Process project document
- **WHEN** file is uploaded to a project
- **THEN** file is stored persistently
- **AND** text extraction triggered asynchronously

#### Scenario: Process chat attachment
- **WHEN** file is uploaded as chat attachment
- **THEN** file is stored temporarily
- **AND** available for current message

#### Scenario: Process image for multimodal
- **WHEN** image is uploaded for chat
- **THEN** image is converted to base64
- **AND** sent to multimodal LLM

### Requirement: Text Extraction
The system SHALL extract text from uploaded documents.

#### Scenario: Extract PDF text
- **WHEN** PDF document is processed
- **THEN** text is extracted from all pages
- **AND** layout is preserved where possible

#### Scenario: Extract DOCX text
- **WHEN** DOCX document is processed
- **THEN** text is extracted including headings and paragraphs
- **AND** tables are converted to text

#### Scenario: Extract XLSX/CSV data
- **WHEN** spreadsheet is processed
- **THEN** data is extracted as structured text
- **AND** includes headers and rows

#### Scenario: Extract JSON data
- **WHEN** JSON file is processed
- **THEN** content is parsed
- **AND** structure is preserved

#### Scenario: Extract CAD metadata
- **WHEN** DWG/DXF file is processed
- **THEN** metadata is extracted (layers, blocks, etc.)
- **AND** geometry summary is generated

#### Scenario: Extract SVG content
- **WHEN** SVG file is processed
- **THEN** text elements are extracted
- **AND** structure is summarized

### Requirement: File Storage
The system SHALL store uploaded files securely.

#### Scenario: Store file locally
- **WHEN** file is uploaded and local storage is configured
- **THEN** file is saved to local filesystem
- **AND** path is recorded in database

#### Scenario: Store file in object storage
- **WHEN** file is uploaded and object storage is configured
- **THEN** file is uploaded to MinIO/S3
- **AND** URL is recorded in database

#### Scenario: Delete file
- **WHEN** document is deleted
- **THEN** file is removed from storage
- **AND** database record is deleted

### Requirement: File API Endpoints
The system SHALL provide REST API endpoints for file operations.

#### Scenario: Upload file API
- **WHEN** POST /api/v1/files/upload is called with file
- **THEN** file is saved to storage
- **AND** returns file metadata

#### Scenario: Get file API
- **WHEN** GET /api/v1/files/{id} is called
- **THEN** file content is returned
- **AND** appropriate content-type header set

#### Scenario: Process image API
- **WHEN** POST /api/v1/files/{id}/process-image is called
- **THEN** image is converted to base64
- **AND** returns base64 data URL

#### Scenario: Delete file API
- **WHEN** DELETE /api/v1/files/{id} is called
- **THEN** file is deleted from storage
- **AND** returns success status
