"""Project workspace data models."""

from datetime import datetime
from enum import Enum
from typing import Any, Optional
import uuid

from pydantic import BaseModel, Field


class ProcessingStatus(str, Enum):
    """Document processing status."""

    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


class ContentStrategy(str, Enum):
    """Document content injection strategy."""

    FULL_TEXT = "full_text"
    SUMMARY = "summary"
    RAG = "rag"
    AUTO = "auto"


class MemoryType(str, Enum):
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
    description: Optional[str] = None
    icon: str = "📁"
    settings: ProjectSettings = Field(default_factory=ProjectSettings)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    archived_at: Optional[datetime] = None


class ProjectCreate(BaseModel):
    """Project creation request."""

    name: str
    description: Optional[str] = None
    icon: str = "📁"
    settings: Optional[ProjectSettings] = None


class ProjectUpdate(BaseModel):
    """Project update request."""

    name: Optional[str] = None
    description: Optional[str] = None
    icon: Optional[str] = None
    settings: Optional[ProjectSettings] = None


class DocumentMetadata(BaseModel):
    """Document metadata."""

    page_count: Optional[int] = None
    word_count: Optional[int] = None
    language: Optional[str] = None
    encoding: str = "utf-8"
    mime_type: Optional[str] = None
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
    full_text: Optional[str] = None
    summary: Optional[str] = None
    chunk_count: int = 0
    metadata: DocumentMetadata = Field(default_factory=DocumentMetadata)
    error_message: Optional[str] = None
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
    embedding: Optional[list[float]] = None
    token_count: Optional[int] = None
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
    source_message_id: Optional[str] = None
    confidence: float = 1.0
    created_at: datetime = Field(default_factory=datetime.utcnow)
    expires_at: Optional[datetime] = None


class MemoryCreate(BaseModel):
    """Memory creation request."""

    memory_type: MemoryType
    content: str
    source_message_id: Optional[str] = None
    confidence: float = 1.0
    expires_at: Optional[datetime] = None


class ProjectSummary(BaseModel):
    """Project summary for listing."""

    id: str
    name: str
    description: Optional[str]
    icon: str
    session_count: int = 0
    document_count: int = 0
    memory_count: int = 0
    created_at: datetime
    updated_at: datetime
    archived_at: Optional[datetime] = None


class ProjectContext(BaseModel):
    """Project context for chat."""

    project_id: str
    project_name: str
    memories: list[ProjectMemory] = Field(default_factory=list)
    documents_summary: str = ""
    rag_context: str = ""
    total_tokens: int = 0
