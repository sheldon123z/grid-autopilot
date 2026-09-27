"""Project workspace data models."""

import uuid
from datetime import datetime
from enum import Enum, StrEnum
from typing import Any, Optional

from pydantic import BaseModel, Field


class ProcessingStatus(StrEnum):
    """Document processing status."""

    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


class ContentStrategy(StrEnum):
    """Document content injection strategy."""

    FULL_TEXT = "full_text"
    SUMMARY = "summary"
    RAG = "rag"
    AUTO = "auto"


class MemoryType(StrEnum):
    """Project memory type."""

    FACT = "fact"
    PREFERENCE = "preference"
    INSTRUCTION = "instruction"
    CONTEXT = "context"
    ENTITY = "entity"


class ProjectSettings(BaseModel):
    """Project workspace settings."""

    context_strategy: ContentStrategy = ContentStrategy.AUTO
    auto_summary: bool = True
    rag_enabled: bool = True
    max_context_tokens: int = 4000
    embedding_model: str = "text-embedding-3-small"


class Project(BaseModel):
    """Project workspace."""

    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    user_id: str
    name: str
    description: str | None = None
    icon: str = "📁"
    settings: ProjectSettings = Field(default_factory=ProjectSettings)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    archived_at: datetime | None = None


class ProjectCreate(BaseModel):
    """Project creation request."""

    name: str
    description: str | None = None
    icon: str = "📁"
    settings: ProjectSettings | None = None


class ProjectUpdate(BaseModel):
    """Project update request."""

    name: str | None = None
    description: str | None = None
    icon: str | None = None
    settings: ProjectSettings | None = None


class DocumentMetadata(BaseModel):
    """Document metadata."""

    page_count: int | None = None
    word_count: int | None = None
    language: str | None = None
    encoding: str = "utf-8"
    mime_type: str | None = None
    extra: dict[str, Any] = Field(default_factory=dict)


class ProjectDocument(BaseModel):
    """Project document."""

    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    project_id: str
    filename: str
    file_type: str
    file_size: int
    storage_path: str
    processing_status: ProcessingStatus = ProcessingStatus.PENDING
    content_strategy: ContentStrategy = ContentStrategy.AUTO
    full_text: str | None = None
    summary: str | None = None
    chunk_count: int = 0
    metadata: DocumentMetadata = Field(default_factory=DocumentMetadata)
    error_message: str | None = None
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)


class DocumentUpload(BaseModel):
    """Document upload request metadata."""

    filename: str
    file_type: str
    file_size: int
    content_strategy: ContentStrategy = ContentStrategy.AUTO


class DocumentChunk(BaseModel):
    """Document chunk for RAG."""

    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    document_id: str
    chunk_index: int
    content: str
    embedding: list[float] | None = None
    token_count: int | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)
    created_at: datetime = Field(default_factory=datetime.utcnow)


class ChunkSearchResult(BaseModel):
    """Document chunk search result."""

    chunk_id: str
    document_id: str
    content: str
    similarity: float
    filename: str


class ProjectMemory(BaseModel):
    """Project memory extracted from conversations."""

    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    project_id: str
    memory_type: MemoryType
    content: str
    source_message_id: str | None = None
    confidence: float = 1.0
    created_at: datetime = Field(default_factory=datetime.utcnow)
    expires_at: datetime | None = None


class MemoryCreate(BaseModel):
    """Memory creation request."""

    memory_type: MemoryType
    content: str
    source_message_id: str | None = None
    confidence: float = 1.0
    expires_at: datetime | None = None


class ProjectSummary(BaseModel):
    """Project summary for listing."""

    id: str
    name: str
    description: str | None
    icon: str
    session_count: int = 0
    document_count: int = 0
    memory_count: int = 0
    created_at: datetime
    updated_at: datetime
    archived_at: datetime | None = None


class ProjectContext(BaseModel):
    """Project context for chat."""

    project_id: str
    project_name: str
    memories: list[ProjectMemory] = Field(default_factory=list)
    documents_summary: str = ""
    rag_context: str = ""
    total_tokens: int = 0
