"""
Project Context Manager

Manages context injection for project-based conversations.
Supports full text, summary, and RAG-based context retrieval.
"""

import logging
from typing import Optional

from ..models.project import (
    Project,
    ProjectContext,
    ProjectMemory,
    ContentStrategy,
    MemoryType,
    ChunkSearchResult,
)
from ..repositories.project_repository import project_repository

logger = logging.getLogger(__name__)


class ProjectContextConfig:
    """Configuration for project context injection."""

    def __init__(
        self,
        max_context_tokens: int = 4000,
        max_memories: int = 20,
        max_rag_chunks: int = 5,
        rag_similarity_threshold: float = 0.7,
        include_full_text_threshold: int = 2000,
    ):
        self.max_context_tokens = max_context_tokens
        self.max_memories = max_memories
        self.max_rag_chunks = max_rag_chunks
        self.rag_similarity_threshold = rag_similarity_threshold
        self.include_full_text_threshold = include_full_text_threshold


class ProjectContextManager:
    """
    Manages project context for chat conversations.

    Provides:
    - Memory injection (facts, preferences, instructions)
    - Document context via full text, summaries, or RAG
    - Token budget management
    """

    def __init__(
        self,
        config: Optional[ProjectContextConfig] = None,
        embedding_client: Optional[object] = None,
    ):
        self.config = config or ProjectContextConfig()
        self._embedding_client = embedding_client
        self.repo = project_repository

    async def get_project_context(
        self,
        project_id: str,
        user_query: Optional[str] = None,
        strategy: Optional[ContentStrategy] = None,
    ) -> ProjectContext:
        """
        Build project context for injection into conversation.

        Args:
            project_id: Project ID
            user_query: User's current query (for RAG retrieval)
            strategy: Override content strategy

        Returns:
            ProjectContext with memories and document context
        """
        logger.info(f"Building context for project {project_id}")

        # Get project info
        project = await self.repo.get_project(project_id)
        if not project:
            return ProjectContext(
                project_id=project_id,
                project_name="Unknown",
            )

        # Determine strategy
        actual_strategy = strategy or project.settings.context_strategy

        # Get memories
        memories = await self._get_relevant_memories(project_id)

        # Get document context based on strategy
        documents_summary = ""
        rag_context = ""
        total_tokens = 0

        if actual_strategy == ContentStrategy.FULL_TEXT:
            documents_summary = await self._inject_full_text(project_id)
            total_tokens = len(documents_summary) // 3

        elif actual_strategy == ContentStrategy.SUMMARY:
            documents_summary = await self._inject_summaries(project_id)
            total_tokens = len(documents_summary) // 3

        elif actual_strategy == ContentStrategy.RAG:
            if user_query:
                rag_context = await self._query_rag(project_id, user_query)
                total_tokens = len(rag_context) // 3

        elif actual_strategy == ContentStrategy.AUTO:
            # Auto: try summaries first, then RAG if query provided
            documents_summary = await self._inject_summaries(project_id)
            total_tokens = len(documents_summary) // 3

            # Add RAG if query provided and budget allows
            if user_query and total_tokens < self.config.max_context_tokens // 2:
                rag_context = await self._query_rag(project_id, user_query)
                total_tokens += len(rag_context) // 3

        # Add memory tokens
        memory_text = self._format_memories(memories)
        total_tokens += len(memory_text) // 3

        return ProjectContext(
            project_id=project_id,
            project_name=project.name,
            memories=memories,
            documents_summary=documents_summary,
            rag_context=rag_context,
            total_tokens=total_tokens,
        )

    async def _get_relevant_memories(
        self, project_id: str
    ) -> list[ProjectMemory]:
        """Get relevant memories for context injection."""
        # Get all non-expired memories
        all_memories = await self.repo.list_memories(
            project_id, include_expired=False
        )

        # Prioritize by type
        type_priority = {
            MemoryType.INSTRUCTION: 0,
            MemoryType.PREFERENCE: 1,
            MemoryType.FACT: 2,
            MemoryType.ENTITY: 3,
            MemoryType.CONTEXT: 4,
        }

        sorted_memories = sorted(
            all_memories,
            key=lambda m: (type_priority.get(m.memory_type, 5), -m.confidence),
        )

        return sorted_memories[: self.config.max_memories]

    async def _inject_full_text(self, project_id: str) -> str:
        """Inject full text from all documents."""
        documents = await self.repo.list_documents(project_id)

        texts = []
        current_tokens = 0

        for doc in documents:
            if not doc.full_text:
                continue

            doc_tokens = len(doc.full_text) // 3
            if current_tokens + doc_tokens > self.config.max_context_tokens:
                # Truncate
                available_chars = (self.config.max_context_tokens - current_tokens) * 3
                if available_chars > 100:
                    texts.append(
                        f"## {doc.filename}\n{doc.full_text[:available_chars]}..."
                    )
                break

            texts.append(f"## {doc.filename}\n{doc.full_text}")
            current_tokens += doc_tokens

        if texts:
            return "# 项目文档\n\n" + "\n\n".join(texts)
        return ""

    async def _inject_summaries(self, project_id: str) -> str:
        """Inject summaries from all documents."""
        documents = await self.repo.list_documents(project_id)

        summaries = []
        for doc in documents:
            if doc.summary:
                summaries.append(f"- **{doc.filename}**: {doc.summary}")
            elif doc.full_text:
                # Create a brief excerpt
                excerpt = doc.full_text[:200].replace("\n", " ")
                if len(doc.full_text) > 200:
                    excerpt += "..."
                summaries.append(f"- **{doc.filename}**: {excerpt}")

        if summaries:
            return "# 项目文档摘要\n\n" + "\n".join(summaries)
        return ""

    async def _query_rag(
        self, project_id: str, query: str
    ) -> str:
        """Query RAG for relevant document chunks."""
        if not self._embedding_client:
            logger.warning("No embedding client for RAG")
            return ""

        try:
            # Get query embedding
            query_embedding = await self._embedding_client.embed(query)

            # Search chunks
            results = await self.repo.search_chunks(
                project_id=project_id,
                query_embedding=query_embedding,
                limit=self.config.max_rag_chunks,
                similarity_threshold=self.config.rag_similarity_threshold,
            )

            if not results:
                return ""

            # Format results
            chunks = []
            for result in results:
                chunks.append(
                    f"[来源: {result.filename}, 相似度: {result.similarity:.2f}]\n{result.content}"
                )

            return "# 相关文档内容\n\n" + "\n\n---\n\n".join(chunks)

        except Exception as e:
            logger.error(f"RAG query failed: {e}")
            return ""

    def _format_memories(self, memories: list[ProjectMemory]) -> str:
        """Format memories for context injection."""
        if not memories:
            return ""

        memory_sections = {
            MemoryType.INSTRUCTION: ("用户指令", []),
            MemoryType.PREFERENCE: ("用户偏好", []),
            MemoryType.FACT: ("已知事实", []),
            MemoryType.ENTITY: ("相关实体", []),
            MemoryType.CONTEXT: ("上下文信息", []),
        }

        for memory in memories:
            section = memory_sections.get(memory.memory_type)
            if section:
                section[1].append(f"- {memory.content}")

        formatted = []
        for title, items in memory_sections.values():
            if items:
                formatted.append(f"## {title}\n" + "\n".join(items))

        if formatted:
            return "# 项目记忆\n\n" + "\n\n".join(formatted)
        return ""

    def build_system_context(self, context: ProjectContext) -> str:
        """
        Build system context string for LLM injection.

        Returns a formatted string suitable for system message injection.
        """
        parts = []

        parts.append(f"当前项目: {context.project_name}")

        # Add memories
        if context.memories:
            memory_text = self._format_memories(context.memories)
            if memory_text:
                parts.append(memory_text)

        # Add document context
        if context.documents_summary:
            parts.append(context.documents_summary)

        if context.rag_context:
            parts.append(context.rag_context)

        if not parts:
            return ""

        return "\n\n".join(parts)

    async def extract_memory_from_message(
        self,
        project_id: str,
        message_content: str,
        message_id: Optional[str] = None,
    ) -> list[ProjectMemory]:
        """
        Extract memories from a conversation message.

        This is a placeholder for more sophisticated memory extraction
        using LLM or rule-based methods.
        """
        # Simple rule-based extraction
        memories = []

        # Look for explicit instructions
        instruction_patterns = [
            r"记住[：:]\s*(.+?)(?:[。！？\n]|$)",
            r"以后\s*(.+?)(?:[。！？\n]|$)",
            r"请注意[：:]\s*(.+?)(?:[。！？\n]|$)",
        ]

        import re

        for pattern in instruction_patterns:
            matches = re.findall(pattern, message_content)
            for match in matches:
                if len(match) > 10:  # Minimum content length
                    from ..models.project import MemoryCreate

                    memory_data = MemoryCreate(
                        memory_type=MemoryType.INSTRUCTION,
                        content=match.strip(),
                        source_message_id=message_id,
                        confidence=0.8,
                    )
                    memory = await self.repo.create_memory(project_id, memory_data)
                    memories.append(memory)

        return memories


# Singleton instance
project_context_manager = ProjectContextManager()
