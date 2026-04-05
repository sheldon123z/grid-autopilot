"""Project API routes."""

import logging
from typing import Optional

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile
from pydantic import BaseModel

from ...models.project import (ContentStrategy, MemoryCreate, MemoryType,
                               ProcessingStatus, Project, ProjectCreate,
                               ProjectDocument, ProjectMemory, ProjectSummary,
                               ProjectUpdate)
from ...services.project_service import project_service

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/projects", tags=["projects"])


# ==================== Request/Response Models ====================


class ProjectResponse(BaseModel):
    """Project response."""

    success: bool = True
    data: Project


class ProjectListResponse(BaseModel):
    """Project list response."""

    success: bool = True
    data: list[ProjectSummary]
    total: int


class DocumentResponse(BaseModel):
    """Document response."""

    success: bool = True
    data: ProjectDocument


class DocumentListResponse(BaseModel):
    """Document list response."""

    success: bool = True
    data: list[ProjectDocument]


class MemoryResponse(BaseModel):
    """Memory response."""

    success: bool = True
    data: ProjectMemory


class MemoryListResponse(BaseModel):
    """Memory list response."""

    success: bool = True
    data: list[ProjectMemory]


class SessionListResponse(BaseModel):
    """Session list response."""

    success: bool = True
    data: list[dict]


class SuccessResponse(BaseModel):
    """Generic success response."""

    success: bool = True
    message: str = "Operation completed successfully"


# ==================== Helper: Get User ID ====================


async def get_current_user_id() -> str:
    """Get current user ID from auth context.

    In production, this would extract user from JWT token.
    For development, return a default user.
    """
    # TODO: Implement proper auth
    return "default-user"


# ==================== Project Endpoints ====================


@router.post("", response_model=ProjectResponse)
async def create_project(
    data: ProjectCreate,
    user_id: str = Depends(get_current_user_id),
):
    """Create a new project."""
    project = await project_service.create_project(user_id, data)
    return ProjectResponse(data=project)


@router.get("", response_model=ProjectListResponse)
async def list_projects(
    include_archived: bool = Query(False, description="Include archived projects"),
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0),
    user_id: str = Depends(get_current_user_id),
):
    """List all projects for the current user."""
    projects = await project_service.list_projects(user_id, include_archived, limit, offset)
    return ProjectListResponse(data=projects, total=len(projects))


@router.get("/{project_id}", response_model=ProjectResponse)
async def get_project(
    project_id: str,
    user_id: str = Depends(get_current_user_id),
):
    """Get a project by ID."""
    project = await project_service.get_project(project_id, user_id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    return ProjectResponse(data=project)


@router.patch("/{project_id}", response_model=ProjectResponse)
async def update_project(
    project_id: str,
    data: ProjectUpdate,
    user_id: str = Depends(get_current_user_id),
):
    """Update a project."""
    project = await project_service.update_project(project_id, user_id, data)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    return ProjectResponse(data=project)


@router.post("/{project_id}/archive", response_model=SuccessResponse)
async def archive_project(
    project_id: str,
    user_id: str = Depends(get_current_user_id),
):
    """Archive a project."""
    success = await project_service.archive_project(project_id, user_id)
    if not success:
        raise HTTPException(status_code=404, detail="Project not found")
    return SuccessResponse(message="Project archived successfully")


@router.delete("/{project_id}", response_model=SuccessResponse)
async def delete_project(
    project_id: str,
    user_id: str = Depends(get_current_user_id),
):
    """Permanently delete a project."""
    success = await project_service.delete_project(project_id, user_id)
    if not success:
        raise HTTPException(status_code=404, detail="Project not found")
    return SuccessResponse(message="Project deleted successfully")


# ==================== Document Endpoints ====================


@router.post("/{project_id}/documents", response_model=DocumentResponse)
async def upload_document(
    project_id: str,
    file: UploadFile = File(...),
    content_strategy: ContentStrategy = Query(ContentStrategy.AUTO),
    user_id: str = Depends(get_current_user_id),
):
    """Upload a document to a project."""
    if not file.filename:
        raise HTTPException(status_code=400, detail="Filename is required")

    content = await file.read()
    if not content:
        raise HTTPException(status_code=400, detail="File is empty")

    # Check file size (max 50MB)
    if len(content) > 50 * 1024 * 1024:
        raise HTTPException(status_code=400, detail="File too large (max 50MB)")

    document = await project_service.upload_document(
        project_id, user_id, file.filename, content, content_strategy
    )
    if not document:
        raise HTTPException(status_code=404, detail="Project not found")

    return DocumentResponse(data=document)


@router.get("/{project_id}/documents", response_model=DocumentListResponse)
async def list_documents(
    project_id: str,
    status: ProcessingStatus | None = Query(None),
    user_id: str = Depends(get_current_user_id),
):
    """List documents for a project."""
    documents = await project_service.list_documents(project_id, user_id, status)
    return DocumentListResponse(data=documents)


@router.get("/{project_id}/documents/{document_id}", response_model=DocumentResponse)
async def get_document(
    project_id: str,
    document_id: str,
    user_id: str = Depends(get_current_user_id),
):
    """Get a document by ID."""
    document = await project_service.get_document(document_id, user_id)
    if not document or document.project_id != project_id:
        raise HTTPException(status_code=404, detail="Document not found")
    return DocumentResponse(data=document)


@router.delete("/{project_id}/documents/{document_id}", response_model=SuccessResponse)
async def delete_document(
    project_id: str,
    document_id: str,
    user_id: str = Depends(get_current_user_id),
):
    """Delete a document."""
    success = await project_service.delete_document(document_id, user_id)
    if not success:
        raise HTTPException(status_code=404, detail="Document not found")
    return SuccessResponse(message="Document deleted successfully")


# ==================== Memory Endpoints ====================


@router.post("/{project_id}/memories", response_model=MemoryResponse)
async def add_memory(
    project_id: str,
    data: MemoryCreate,
    user_id: str = Depends(get_current_user_id),
):
    """Add a memory to a project."""
    memory = await project_service.add_memory(project_id, user_id, data)
    if not memory:
        raise HTTPException(status_code=404, detail="Project not found")
    return MemoryResponse(data=memory)


@router.get("/{project_id}/memories", response_model=MemoryListResponse)
async def list_memories(
    project_id: str,
    memory_type: MemoryType | None = Query(None),
    user_id: str = Depends(get_current_user_id),
):
    """List memories for a project."""
    memories = await project_service.list_memories(project_id, user_id, memory_type)
    return MemoryListResponse(data=memories)


@router.delete("/{project_id}/memories/{memory_id}", response_model=SuccessResponse)
async def delete_memory(
    project_id: str,
    memory_id: str,
    user_id: str = Depends(get_current_user_id),
):
    """Delete a memory."""
    success = await project_service.delete_memory(memory_id, user_id)
    if not success:
        raise HTTPException(status_code=404, detail="Memory not found")
    return SuccessResponse(message="Memory deleted successfully")


@router.post("/{project_id}/memories/cleanup", response_model=SuccessResponse)
async def cleanup_expired_memories(
    project_id: str,
    user_id: str = Depends(get_current_user_id),
):
    """Clean up expired memories."""
    count = await project_service.cleanup_expired_memories(project_id, user_id)
    return SuccessResponse(message=f"Cleaned up {count} expired memories")


# ==================== Session Endpoints ====================


@router.get("/{project_id}/sessions", response_model=SessionListResponse)
async def list_project_sessions(
    project_id: str,
    limit: int = Query(20, ge=1, le=100),
    user_id: str = Depends(get_current_user_id),
):
    """List chat sessions for a project."""
    sessions = await project_service.get_project_sessions(project_id, user_id, limit)
    return SessionListResponse(data=sessions)


@router.post("/{project_id}/sessions/{session_id}", response_model=SuccessResponse)
async def associate_session(
    project_id: str,
    session_id: str,
    user_id: str = Depends(get_current_user_id),
):
    """Associate a chat session with a project."""
    success = await project_service.associate_session(session_id, project_id, user_id)
    if not success:
        raise HTTPException(status_code=404, detail="Project not found")
    return SuccessResponse(message="Session associated successfully")
