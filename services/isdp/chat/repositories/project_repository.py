"""Project repository for database operations."""

from datetime import datetime
from typing import Optional
import json

import asyncpg

from ..database.connection import get_pool
from ..models.project import (
    Project,
    ProjectCreate,
    ProjectUpdate,
    ProjectDocument,
    DocumentChunk,
    ProjectMemory,
    MemoryCreate,
    ProjectSummary,
    ProcessingStatus,
    ContentStrategy,
    MemoryType,
    ProjectSettings,
    DocumentMetadata,
    ChunkSearchResult,
)


class ProjectRepository:
    """Repository for project operations."""

    # ==================== Projects ====================

    async def create_project(self, user_id: str, data: ProjectCreate) -> Project:
        """Create a new project."""
        pool = get_pool()
        settings = data.settings or ProjectSettings()

        async with pool.acquire() as conn:
            row = await conn.fetchrow(
                """
                INSERT INTO projects (user_id, name, description, icon, settings)
                VALUES ($1, $2, $3, $4, $5)
                RETURNING *
                """,
                user_id,
                data.name,
                data.description,
                data.icon,
                settings.model_dump(),
            )
            return self._row_to_project(row)

    async def get_project(self, project_id: str) -> Optional[Project]:
        """Get a project by ID."""
        pool = get_pool()
        async with pool.acquire() as conn:
            row = await conn.fetchrow(
                "SELECT * FROM projects WHERE id = $1",
                project_id,
            )
            return self._row_to_project(row) if row else None

    async def list_projects(
        self,
        user_id: str,
        include_archived: bool = False,
        limit: int = 50,
        offset: int = 0,
    ) -> list[ProjectSummary]:
        """List projects for a user with summary info."""
        pool = get_pool()
        async with pool.acquire() as conn:
            archived_filter = "" if include_archived else "AND p.archived_at IS NULL"
            rows = await conn.fetch(
                f"""
                SELECT
                    p.*,
                    COALESCE(s.session_count, 0) as session_count,
                    COALESCE(d.document_count, 0) as document_count,
                    COALESCE(m.memory_count, 0) as memory_count
                FROM projects p
                LEFT JOIN (
                    SELECT project_id, COUNT(*) as session_count
                    FROM chat_sessions
                    GROUP BY project_id
                ) s ON p.id = s.project_id
                LEFT JOIN (
                    SELECT project_id, COUNT(*) as document_count
                    FROM project_documents
                    GROUP BY project_id
                ) d ON p.id = d.project_id
                LEFT JOIN (
                    SELECT project_id, COUNT(*) as memory_count
                    FROM project_memories
                    GROUP BY project_id
                ) m ON p.id = m.project_id
                WHERE p.user_id = $1 {archived_filter}
                ORDER BY p.updated_at DESC
                LIMIT $2 OFFSET $3
                """,
                user_id,
                limit,
                offset,
            )
            return [self._row_to_project_summary(row) for row in rows]

    async def update_project(
        self, project_id: str, data: ProjectUpdate
    ) -> Optional[Project]:
        """Update a project."""
        pool = get_pool()
        updates = []
        values = []
        idx = 1

        if data.name is not None:
            updates.append(f"name = ${idx}")
            values.append(data.name)
            idx += 1
        if data.description is not None:
            updates.append(f"description = ${idx}")
            values.append(data.description)
            idx += 1
        if data.icon is not None:
            updates.append(f"icon = ${idx}")
            values.append(data.icon)
            idx += 1
        if data.settings is not None:
            updates.append(f"settings = ${idx}")
            values.append(data.settings.model_dump())
            idx += 1

        if not updates:
            return await self.get_project(project_id)

        values.append(project_id)
        async with pool.acquire() as conn:
            row = await conn.fetchrow(
                f"""
                UPDATE projects
                SET {", ".join(updates)}
                WHERE id = ${idx}
                RETURNING *
                """,
                *values,
            )
            return self._row_to_project(row) if row else None

    async def archive_project(self, project_id: str) -> bool:
        """Archive a project."""
        pool = get_pool()
        async with pool.acquire() as conn:
            result = await conn.execute(
                """
                UPDATE projects
                SET archived_at = NOW()
                WHERE id = $1 AND archived_at IS NULL
                """,
                project_id,
            )
            return result == "UPDATE 1"

    async def delete_project(self, project_id: str) -> bool:
        """Permanently delete a project."""
        pool = get_pool()
        async with pool.acquire() as conn:
            result = await conn.execute(
                "DELETE FROM projects WHERE id = $1",
                project_id,
            )
            return result == "DELETE 1"

    # ==================== Documents ====================

    async def create_document(
        self,
        project_id: str,
        filename: str,
        file_type: str,
        file_size: int,
        storage_path: str,
        content_strategy: ContentStrategy = ContentStrategy.AUTO,
    ) -> ProjectDocument:
        """Create a new document record."""
        pool = get_pool()
        async with pool.acquire() as conn:
            row = await conn.fetchrow(
                """
                INSERT INTO project_documents
                    (project_id, filename, file_type, file_size, storage_path, content_strategy)
                VALUES ($1, $2, $3, $4, $5, $6)
                RETURNING *
                """,
                project_id,
                filename,
                file_type,
                file_size,
                storage_path,
                content_strategy.value,
            )
            return self._row_to_document(row)

    async def get_document(self, document_id: str) -> Optional[ProjectDocument]:
        """Get a document by ID."""
        pool = get_pool()
        async with pool.acquire() as conn:
            row = await conn.fetchrow(
                "SELECT * FROM project_documents WHERE id = $1",
                document_id,
            )
            return self._row_to_document(row) if row else None

    async def list_documents(
        self,
        project_id: str,
        status: Optional[ProcessingStatus] = None,
    ) -> list[ProjectDocument]:
        """List documents for a project."""
        pool = get_pool()
        async with pool.acquire() as conn:
            if status:
                rows = await conn.fetch(
                    """
                    SELECT * FROM project_documents
                    WHERE project_id = $1 AND processing_status = $2
                    ORDER BY created_at DESC
                    """,
                    project_id,
                    status.value,
                )
            else:
                rows = await conn.fetch(
                    """
                    SELECT * FROM project_documents
                    WHERE project_id = $1
                    ORDER BY created_at DESC
                    """,
                    project_id,
                )
            return [self._row_to_document(row) for row in rows]

    async def update_document_status(
        self,
        document_id: str,
        status: ProcessingStatus,
        error_message: Optional[str] = None,
    ) -> bool:
        """Update document processing status."""
        pool = get_pool()
        async with pool.acquire() as conn:
            result = await conn.execute(
                """
                UPDATE project_documents
                SET processing_status = $1, error_message = $2
                WHERE id = $3
                """,
                status.value,
                error_message,
                document_id,
            )
            return "UPDATE 1" in result

    async def update_document_content(
        self,
        document_id: str,
        full_text: Optional[str] = None,
        summary: Optional[str] = None,
        chunk_count: int = 0,
        metadata: Optional[dict] = None,
    ) -> bool:
        """Update document content after processing."""
        pool = get_pool()
        async with pool.acquire() as conn:
            result = await conn.execute(
                """
                UPDATE project_documents
                SET full_text = $1, summary = $2, chunk_count = $3,
                    metadata = COALESCE($4, metadata),
                    processing_status = 'completed'
                WHERE id = $5
                """,
                full_text,
                summary,
                chunk_count,
                metadata,
                document_id,
            )
            return "UPDATE 1" in result

    async def delete_document(self, document_id: str) -> bool:
        """Delete a document."""
        pool = get_pool()
        async with pool.acquire() as conn:
            result = await conn.execute(
                "DELETE FROM project_documents WHERE id = $1",
                document_id,
            )
            return result == "DELETE 1"

    # ==================== Document Chunks ====================

    async def create_chunks(self, chunks: list[DocumentChunk]) -> int:
        """Batch insert document chunks."""
        if not chunks:
            return 0

        pool = get_pool()
        async with pool.acquire() as conn:
            # Use copy for bulk insert
            result = await conn.executemany(
                """
                INSERT INTO document_chunks
                    (id, document_id, chunk_index, content, embedding, token_count, metadata)
                VALUES ($1, $2, $3, $4, $5, $6, $7)
                """,
                [
                    (
                        chunk.id,
                        chunk.document_id,
                        chunk.chunk_index,
                        chunk.content,
                        chunk.embedding,
                        chunk.token_count,
                        chunk.metadata,
                    )
                    for chunk in chunks
                ],
            )
            return len(chunks)

    async def search_chunks(
        self,
        project_id: str,
        query_embedding: list[float],
        limit: int = 5,
        similarity_threshold: float = 0.7,
    ) -> list[ChunkSearchResult]:
        """Search document chunks by vector similarity."""
        pool = get_pool()
        async with pool.acquire() as conn:
            # Convert embedding to pgvector format
            embedding_str = "[" + ",".join(map(str, query_embedding)) + "]"
            rows = await conn.fetch(
                """
                SELECT * FROM search_document_chunks($1, $2::vector, $3, $4)
                """,
                project_id,
                embedding_str,
                limit,
                similarity_threshold,
            )
            return [
                ChunkSearchResult(
                    chunk_id=str(row["chunk_id"]),
                    document_id=str(row["document_id"]),
                    content=row["content"],
                    similarity=row["similarity"],
                    filename=row["filename"],
                )
                for row in rows
            ]

    async def delete_chunks_by_document(self, document_id: str) -> int:
        """Delete all chunks for a document."""
        pool = get_pool()
        async with pool.acquire() as conn:
            result = await conn.execute(
                "DELETE FROM document_chunks WHERE document_id = $1",
                document_id,
            )
            count = int(result.split()[-1]) if result else 0
            return count

    # ==================== Memories ====================

    async def create_memory(
        self, project_id: str, data: MemoryCreate
    ) -> ProjectMemory:
        """Create a new memory."""
        pool = get_pool()
        async with pool.acquire() as conn:
            row = await conn.fetchrow(
                """
                INSERT INTO project_memories
                    (project_id, memory_type, content, source_message_id, confidence, expires_at)
                VALUES ($1, $2, $3, $4, $5, $6)
                RETURNING *
                """,
                project_id,
                data.memory_type.value,
                data.content,
                data.source_message_id,
                data.confidence,
                data.expires_at,
            )
            return self._row_to_memory(row)

    async def list_memories(
        self,
        project_id: str,
        memory_type: Optional[MemoryType] = None,
        include_expired: bool = False,
    ) -> list[ProjectMemory]:
        """List memories for a project."""
        pool = get_pool()
        async with pool.acquire() as conn:
            filters = ["project_id = $1"]
            values = [project_id]
            idx = 2

            if memory_type:
                filters.append(f"memory_type = ${idx}")
                values.append(memory_type.value)
                idx += 1

            if not include_expired:
                filters.append("(expires_at IS NULL OR expires_at > NOW())")

            rows = await conn.fetch(
                f"""
                SELECT * FROM project_memories
                WHERE {" AND ".join(filters)}
                ORDER BY created_at DESC
                """,
                *values,
            )
            return [self._row_to_memory(row) for row in rows]

    async def delete_memory(self, memory_id: str) -> bool:
        """Delete a memory."""
        pool = get_pool()
        async with pool.acquire() as conn:
            result = await conn.execute(
                "DELETE FROM project_memories WHERE id = $1",
                memory_id,
            )
            return result == "DELETE 1"

    async def delete_expired_memories(self, project_id: str) -> int:
        """Delete expired memories for a project."""
        pool = get_pool()
        async with pool.acquire() as conn:
            result = await conn.execute(
                """
                DELETE FROM project_memories
                WHERE project_id = $1 AND expires_at IS NOT NULL AND expires_at < NOW()
                """,
                project_id,
            )
            count = int(result.split()[-1]) if result else 0
            return count

    # ==================== Session Association ====================

    async def associate_session(self, session_id: str, project_id: str) -> bool:
        """Associate a chat session with a project."""
        pool = get_pool()
        async with pool.acquire() as conn:
            result = await conn.execute(
                """
                UPDATE chat_sessions
                SET project_id = $1
                WHERE id = $2
                """,
                project_id,
                session_id,
            )
            return "UPDATE 1" in result

    async def get_project_sessions(
        self, project_id: str, limit: int = 20
    ) -> list[dict]:
        """Get chat sessions for a project."""
        pool = get_pool()
        async with pool.acquire() as conn:
            rows = await conn.fetch(
                """
                SELECT id, title, created_at, updated_at
                FROM chat_sessions
                WHERE project_id = $1
                ORDER BY updated_at DESC
                LIMIT $2
                """,
                project_id,
                limit,
            )
            return [dict(row) for row in rows]

    # ==================== Helper Methods ====================

    def _row_to_project(self, row: asyncpg.Record) -> Project:
        """Convert database row to Project model."""
        settings_data = row["settings"] or {}
        return Project(
            id=str(row["id"]),
            user_id=row["user_id"],
            name=row["name"],
            description=row["description"],
            icon=row["icon"],
            settings=ProjectSettings(**settings_data),
            created_at=row["created_at"],
            updated_at=row["updated_at"],
            archived_at=row["archived_at"],
        )

    def _row_to_project_summary(self, row: asyncpg.Record) -> ProjectSummary:
        """Convert database row to ProjectSummary model."""
        return ProjectSummary(
            id=str(row["id"]),
            name=row["name"],
            description=row["description"],
            icon=row["icon"],
            session_count=row["session_count"],
            document_count=row["document_count"],
            memory_count=row["memory_count"],
            created_at=row["created_at"],
            updated_at=row["updated_at"],
            archived_at=row["archived_at"],
        )

    def _row_to_document(self, row: asyncpg.Record) -> ProjectDocument:
        """Convert database row to ProjectDocument model."""
        metadata_data = row["metadata"] or {}
        return ProjectDocument(
            id=str(row["id"]),
            project_id=str(row["project_id"]),
            filename=row["filename"],
            file_type=row["file_type"],
            file_size=row["file_size"],
            storage_path=row["storage_path"],
            processing_status=ProcessingStatus(row["processing_status"]),
            content_strategy=ContentStrategy(row["content_strategy"]),
            full_text=row["full_text"],
            summary=row["summary"],
            chunk_count=row["chunk_count"],
            metadata=DocumentMetadata(**metadata_data),
            error_message=row["error_message"],
            created_at=row["created_at"],
            updated_at=row["updated_at"],
        )

    def _row_to_memory(self, row: asyncpg.Record) -> ProjectMemory:
        """Convert database row to ProjectMemory model."""
        return ProjectMemory(
            id=str(row["id"]),
            project_id=str(row["project_id"]),
            memory_type=MemoryType(row["memory_type"]),
            content=row["content"],
            source_message_id=str(row["source_message_id"]) if row["source_message_id"] else None,
            confidence=row["confidence"],
            created_at=row["created_at"],
            expires_at=row["expires_at"],
        )


# Singleton instance
project_repository = ProjectRepository()
