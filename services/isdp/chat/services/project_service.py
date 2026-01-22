"""Project service for business logic."""

import logging
from pathlib import Path
from typing import Optional

from ..models.project import (
    Project,
    ProjectCreate,
    ProjectUpdate,
    ProjectDocument,
    ProjectMemory,
    MemoryCreate,
    ProjectSummary,
    ProcessingStatus,
    ContentStrategy,
    MemoryType,
)
from ..repositories.project_repository import project_repository

logger = logging.getLogger(__name__)


class ProjectService:
    """Service for project operations."""

    def __init__(self):
        self.repo = project_repository

    # ==================== Projects ====================

    async def create_project(self, user_id: str, data: ProjectCreate) -> Project:
        """Create a new project."""
        logger.info(f"Creating project '{data.name}' for user {user_id}")
        project = await self.repo.create_project(user_id, data)
        logger.info(f"Created project {project.id}")
        return project

    async def get_project(self, project_id: str, user_id: str) -> Optional[Project]:
        """Get a project by ID, verifying ownership."""
        project = await self.repo.get_project(project_id)
        if project and project.user_id == user_id:
            return project
        return None

    async def list_projects(
        self,
        user_id: str,
        include_archived: bool = False,
        limit: int = 50,
        offset: int = 0,
    ) -> list[ProjectSummary]:
        """List projects for a user."""
        return await self.repo.list_projects(
            user_id, include_archived, limit, offset
        )

    async def update_project(
        self,
        project_id: str,
        user_id: str,
        data: ProjectUpdate,
    ) -> Optional[Project]:
        """Update a project."""
        # Verify ownership
        project = await self.get_project(project_id, user_id)
        if not project:
            return None

        logger.info(f"Updating project {project_id}")
        return await self.repo.update_project(project_id, data)

    async def archive_project(self, project_id: str, user_id: str) -> bool:
        """Archive a project."""
        project = await self.get_project(project_id, user_id)
        if not project:
            return False

        logger.info(f"Archiving project {project_id}")
        return await self.repo.archive_project(project_id)

    async def delete_project(self, project_id: str, user_id: str) -> bool:
        """Permanently delete a project."""
        project = await self.get_project(project_id, user_id)
        if not project:
            return False

        logger.warning(f"Deleting project {project_id}")
        return await self.repo.delete_project(project_id)

    # ==================== Documents ====================

    async def upload_document(
        self,
        project_id: str,
        user_id: str,
        filename: str,
        file_content: bytes,
        content_strategy: ContentStrategy = ContentStrategy.AUTO,
    ) -> Optional[ProjectDocument]:
        """Upload a document to a project."""
        # Verify project ownership
        project = await self.get_project(project_id, user_id)
        if not project:
            return None

        # Determine file type
        file_ext = Path(filename).suffix.lower()
        file_type = self._get_file_type(file_ext)

        # Save file (in production, use cloud storage)
        storage_path = await self._save_file(project_id, filename, file_content)

        # Create document record
        document = await self.repo.create_document(
            project_id=project_id,
            filename=filename,
            file_type=file_type,
            file_size=len(file_content),
            storage_path=storage_path,
            content_strategy=content_strategy,
        )

        logger.info(f"Uploaded document {document.id}: {filename}")

        # Queue for processing (async)
        # In production, this would be sent to a task queue
        # await self._queue_document_processing(document.id)

        return document

    async def list_documents(
        self,
        project_id: str,
        user_id: str,
        status: Optional[ProcessingStatus] = None,
    ) -> list[ProjectDocument]:
        """List documents for a project."""
        project = await self.get_project(project_id, user_id)
        if not project:
            return []

        return await self.repo.list_documents(project_id, status)

    async def get_document(
        self, document_id: str, user_id: str
    ) -> Optional[ProjectDocument]:
        """Get a document by ID."""
        document = await self.repo.get_document(document_id)
        if not document:
            return None

        # Verify ownership via project
        project = await self.get_project(document.project_id, user_id)
        if not project:
            return None

        return document

    async def delete_document(self, document_id: str, user_id: str) -> bool:
        """Delete a document."""
        document = await self.get_document(document_id, user_id)
        if not document:
            return False

        # Delete chunks first
        await self.repo.delete_chunks_by_document(document_id)

        # Delete file from storage
        await self._delete_file(document.storage_path)

        # Delete record
        logger.info(f"Deleting document {document_id}")
        return await self.repo.delete_document(document_id)

    # ==================== Memories ====================

    async def add_memory(
        self,
        project_id: str,
        user_id: str,
        data: MemoryCreate,
    ) -> Optional[ProjectMemory]:
        """Add a memory to a project."""
        project = await self.get_project(project_id, user_id)
        if not project:
            return None

        logger.info(f"Adding {data.memory_type} memory to project {project_id}")
        return await self.repo.create_memory(project_id, data)

    async def list_memories(
        self,
        project_id: str,
        user_id: str,
        memory_type: Optional[MemoryType] = None,
    ) -> list[ProjectMemory]:
        """List memories for a project."""
        project = await self.get_project(project_id, user_id)
        if not project:
            return []

        return await self.repo.list_memories(project_id, memory_type)

    async def delete_memory(self, memory_id: str, user_id: str) -> bool:
        """Delete a memory."""
        # Get memory to find project
        pool = await self.repo.get_pool() if hasattr(self.repo, 'get_pool') else None
        # For now, directly delete (in production, add ownership check)
        logger.info(f"Deleting memory {memory_id}")
        return await self.repo.delete_memory(memory_id)

    async def cleanup_expired_memories(self, project_id: str, user_id: str) -> int:
        """Clean up expired memories."""
        project = await self.get_project(project_id, user_id)
        if not project:
            return 0

        count = await self.repo.delete_expired_memories(project_id)
        if count > 0:
            logger.info(f"Cleaned up {count} expired memories from project {project_id}")
        return count

    # ==================== Session Association ====================

    async def associate_session(
        self, session_id: str, project_id: str, user_id: str
    ) -> bool:
        """Associate a chat session with a project."""
        project = await self.get_project(project_id, user_id)
        if not project:
            return False

        logger.info(f"Associating session {session_id} with project {project_id}")
        return await self.repo.associate_session(session_id, project_id)

    async def get_project_sessions(
        self, project_id: str, user_id: str, limit: int = 20
    ) -> list[dict]:
        """Get chat sessions for a project."""
        project = await self.get_project(project_id, user_id)
        if not project:
            return []

        return await self.repo.get_project_sessions(project_id, limit)

    # ==================== Helper Methods ====================

    def _get_file_type(self, extension: str) -> str:
        """Get file type from extension."""
        type_map = {
            ".pdf": "pdf",
            ".doc": "doc",
            ".docx": "docx",
            ".xls": "xls",
            ".xlsx": "xlsx",
            ".csv": "csv",
            ".json": "json",
            ".txt": "txt",
            ".md": "markdown",
            ".dwg": "cad",
            ".dxf": "cad",
            ".svg": "svg",
            ".png": "image",
            ".jpg": "image",
            ".jpeg": "image",
            ".gif": "image",
        }
        return type_map.get(extension, "unknown")

    async def _save_file(
        self, project_id: str, filename: str, content: bytes
    ) -> str:
        """Save file to storage."""
        # In production, use cloud storage (S3, MinIO, etc.)
        # For now, save to local filesystem
        import uuid
        from pathlib import Path

        storage_dir = Path("data/documents") / project_id
        storage_dir.mkdir(parents=True, exist_ok=True)

        # Generate unique filename
        unique_name = f"{uuid.uuid4().hex[:8]}_{filename}"
        file_path = storage_dir / unique_name

        file_path.write_bytes(content)
        return str(file_path)

    async def _delete_file(self, storage_path: str) -> bool:
        """Delete file from storage."""
        try:
            Path(storage_path).unlink(missing_ok=True)
            return True
        except Exception as e:
            logger.error(f"Failed to delete file {storage_path}: {e}")
            return False


# Singleton instance
project_service = ProjectService()
