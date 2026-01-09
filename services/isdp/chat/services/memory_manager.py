"""
Memory Manager Service

Manages session-level and project-level memory for the autopilot system.
Supports CRUD operations, vector search, and compliance auditing.
"""

import hashlib
import logging
import re
import uuid
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional

from ..models.memory import (
    ContextWindow,
    MemoryCategory,
    MemoryEntry,
    MemoryOperationLog,
    MemorySearchResult,
    MemoryType,
    ProjectMemory,
    SessionMemory,
)

logger = logging.getLogger(__name__)


# Patterns for sensitive information detection
SENSITIVE_PATTERNS = [
    (r"\b\d{15,19}\b", "[CARD_NUMBER]"),  # Credit card numbers
    (r"\b\d{3}-\d{2}-\d{4}\b", "[SSN]"),  # SSN
    (r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b", "[EMAIL]"),
    (r"\b(?:password|pwd|secret|token|api_key)\s*[:=]\s*\S+", "[CREDENTIAL]"),
    (r"\b1[3-9]\d{9}\b", "[PHONE]"),  # Chinese phone numbers
]


class MemoryManager:
    """
    Manages multi-level memory storage and retrieval.

    Features:
    - Session-level memory (temporary, tied to conversation)
    - Project-level memory (persistent, shared across sessions)
    - Vector search for semantic retrieval
    - Sensitive information detection and masking
    - Operation logging for compliance
    """

    def __init__(
        self,
        redis_client=None,
        pg_client=None,
        vector_client=None,
        enable_audit: bool = True,
    ):
        """
        Initialize MemoryManager.

        Args:
            redis_client: Redis client for session memory caching
            pg_client: PostgreSQL client for persistent storage
            vector_client: Milvus/vector DB client for semantic search
            enable_audit: Whether to log memory operations
        """
        self.redis = redis_client
        self.pg = pg_client
        self.vector = vector_client
        self.enable_audit = enable_audit

        # In-memory cache for development/testing
        self._session_cache: Dict[str, SessionMemory] = {}
        self._project_cache: Dict[str, ProjectMemory] = {}
        self._memory_entries: Dict[str, MemoryEntry] = {}
        self._operation_logs: List[MemoryOperationLog] = []

    def _generate_id(self) -> str:
        """Generate a unique ID."""
        return str(uuid.uuid4())

    def _mask_sensitive_info(self, text: str) -> tuple[str, bool]:
        """
        Detect and mask sensitive information.

        Returns:
            Tuple of (masked_text, was_masked)
        """
        masked = text
        was_masked = False

        for pattern, replacement in SENSITIVE_PATTERNS:
            if re.search(pattern, masked, re.IGNORECASE):
                masked = re.sub(pattern, replacement, masked, flags=re.IGNORECASE)
                was_masked = True

        return masked, was_masked

    def _log_operation(
        self,
        operation: str,
        memory_type: MemoryType,
        memory_id: str,
        user_id: str,
        session_id: Optional[str] = None,
        project_id: Optional[str] = None,
        details: Optional[Dict[str, Any]] = None,
        sensitive_masked: bool = False,
    ) -> None:
        """Log a memory operation for audit trail."""
        if not self.enable_audit:
            return

        log_entry = MemoryOperationLog(
            id=self._generate_id(),
            operation=operation,
            memory_type=memory_type,
            memory_id=memory_id,
            user_id=user_id,
            session_id=session_id,
            project_id=project_id,
            details=details or {},
            sensitive_masked=sensitive_masked,
        )

        self._operation_logs.append(log_entry)
        logger.info(
            f"Memory operation: {operation} on {memory_type.value}/{memory_id} "
            f"by user {user_id}"
        )

    async def save_session_memory(
        self,
        session_id: str,
        key: str,
        value: Any,
        user_id: str,
        category: MemoryCategory = MemoryCategory.CONTEXT,
        expires_in_hours: Optional[int] = 24,
    ) -> MemoryEntry:
        """
        Save a memory entry at session level.

        Args:
            session_id: Session identifier
            key: Memory key
            value: Memory value
            user_id: User who owns this memory
            category: Category of memory
            expires_in_hours: Optional expiration time

        Returns:
            Created memory entry
        """
        # Mask sensitive information if value is a string
        sensitive_masked = False
        if isinstance(value, str):
            value, sensitive_masked = self._mask_sensitive_info(value)

        entry = MemoryEntry(
            id=self._generate_id(),
            memory_type=MemoryType.SESSION,
            category=category,
            key=key,
            value=value,
            source="user",
            session_id=session_id,
            user_id=user_id,
            expires_at=datetime.utcnow() + timedelta(hours=expires_in_hours)
            if expires_in_hours
            else None,
        )

        # Store in cache
        self._memory_entries[entry.id] = entry

        # Update session memory container
        if session_id not in self._session_cache:
            self._session_cache[session_id] = SessionMemory(
                session_id=session_id,
                user_id=user_id,
            )
        self._session_cache[session_id].context_entries.append(entry)
        self._session_cache[session_id].updated_at = datetime.utcnow()

        # Log operation
        self._log_operation(
            operation="create",
            memory_type=MemoryType.SESSION,
            memory_id=entry.id,
            user_id=user_id,
            session_id=session_id,
            details={"key": key, "category": category.value},
            sensitive_masked=sensitive_masked,
        )

        return entry

    async def get_session_memory(
        self,
        session_id: str,
        key: str,
        user_id: str,
    ) -> Optional[MemoryEntry]:
        """
        Retrieve a session memory entry by key.

        Args:
            session_id: Session identifier
            key: Memory key to retrieve
            user_id: User requesting the memory

        Returns:
            Memory entry if found, None otherwise
        """
        if session_id not in self._session_cache:
            return None

        session = self._session_cache[session_id]

        # Verify user has access
        if session.user_id != user_id:
            logger.warning(
                f"User {user_id} attempted to access session {session_id} "
                f"owned by {session.user_id}"
            )
            return None

        # Find matching entry
        for entry in session.context_entries:
            if entry.key == key and (
                entry.expires_at is None or entry.expires_at > datetime.utcnow()
            ):
                self._log_operation(
                    operation="read",
                    memory_type=MemoryType.SESSION,
                    memory_id=entry.id,
                    user_id=user_id,
                    session_id=session_id,
                )
                return entry

        return None

    async def get_all_session_memories(
        self,
        session_id: str,
        user_id: str,
    ) -> List[MemoryEntry]:
        """Get all non-expired memories for a session."""
        if session_id not in self._session_cache:
            return []

        session = self._session_cache[session_id]

        if session.user_id != user_id:
            return []

        now = datetime.utcnow()
        return [
            entry
            for entry in session.context_entries
            if entry.expires_at is None or entry.expires_at > now
        ]

    async def save_project_memory(
        self,
        project_id: str,
        key: str,
        value: Any,
        user_id: str,
        category: MemoryCategory = MemoryCategory.PREFERENCE,
    ) -> MemoryEntry:
        """
        Save a memory entry at project level.

        Project memories are persistent and shared across sessions.

        Args:
            project_id: Project identifier
            key: Memory key
            value: Memory value
            user_id: User who owns this memory
            category: Category of memory

        Returns:
            Created memory entry
        """
        sensitive_masked = False
        if isinstance(value, str):
            value, sensitive_masked = self._mask_sensitive_info(value)

        entry = MemoryEntry(
            id=self._generate_id(),
            memory_type=MemoryType.PROJECT,
            category=category,
            key=key,
            value=value,
            source="user",
            project_id=project_id,
            user_id=user_id,
        )

        self._memory_entries[entry.id] = entry

        # Update project memory container
        if project_id not in self._project_cache:
            self._project_cache[project_id] = ProjectMemory(project_id=project_id)

        project = self._project_cache[project_id]
        project.updated_at = datetime.utcnow()

        # Store in appropriate category
        if category == MemoryCategory.PREFERENCE:
            project.preferences[key] = value
        elif category == MemoryCategory.POLICY:
            project.policies[key] = value
        elif category == MemoryCategory.FAULT_PATTERN:
            project.fault_patterns.append({"key": key, "value": value})
        elif category == MemoryCategory.FALSE_POSITIVE:
            project.false_positive_rules.append({"key": key, "value": value})

        self._log_operation(
            operation="create",
            memory_type=MemoryType.PROJECT,
            memory_id=entry.id,
            user_id=user_id,
            project_id=project_id,
            details={"key": key, "category": category.value},
            sensitive_masked=sensitive_masked,
        )

        return entry

    async def get_project_memory(
        self,
        project_id: str,
        key: str,
    ) -> Optional[Any]:
        """
        Retrieve a project memory value by key.

        Args:
            project_id: Project identifier
            key: Memory key to retrieve

        Returns:
            Memory value if found, None otherwise
        """
        if project_id not in self._project_cache:
            return None

        project = self._project_cache[project_id]

        # Check all categories
        if key in project.preferences:
            return project.preferences[key]
        if key in project.policies:
            return project.policies[key]

        return None

    async def get_project(self, project_id: str) -> Optional[ProjectMemory]:
        """Get the full project memory container."""
        return self._project_cache.get(project_id)

    async def search_related_memory(
        self,
        query: str,
        session_id: Optional[str] = None,
        project_id: Optional[str] = None,
        limit: int = 10,
    ) -> List[MemorySearchResult]:
        """
        Search for memories semantically related to the query.

        Uses vector similarity search when available, falls back to
        keyword matching otherwise.

        Args:
            query: Search query
            session_id: Optional session to search within
            project_id: Optional project to search within
            limit: Maximum results to return

        Returns:
            List of search results with relevance scores
        """
        results: List[MemorySearchResult] = []
        query_lower = query.lower()
        query_words = set(query_lower.split())

        # Search session memories
        if session_id and session_id in self._session_cache:
            session = self._session_cache[session_id]
            for entry in session.context_entries:
                if entry.expires_at and entry.expires_at <= datetime.utcnow():
                    continue

                score = self._calculate_relevance(entry, query_lower, query_words)
                if score > 0.1:
                    results.append(
                        MemorySearchResult(
                            entry=entry,
                            score=score,
                            source="session",
                        )
                    )

        # Search project memories
        if project_id and project_id in self._project_cache:
            project = self._project_cache[project_id]

            # Search preferences
            for key, value in project.preferences.items():
                entry = MemoryEntry(
                    id=f"pref_{key}",
                    memory_type=MemoryType.PROJECT,
                    category=MemoryCategory.PREFERENCE,
                    key=key,
                    value=value,
                    project_id=project_id,
                )
                score = self._calculate_relevance(entry, query_lower, query_words)
                if score > 0.1:
                    results.append(
                        MemorySearchResult(entry=entry, score=score, source="project")
                    )

            # Search fault patterns
            for pattern in project.fault_patterns:
                entry = MemoryEntry(
                    id=f"fault_{pattern.get('key', '')}",
                    memory_type=MemoryType.PROJECT,
                    category=MemoryCategory.FAULT_PATTERN,
                    key=pattern.get("key", ""),
                    value=pattern.get("value"),
                    project_id=project_id,
                )
                score = self._calculate_relevance(entry, query_lower, query_words)
                if score > 0.1:
                    results.append(
                        MemorySearchResult(entry=entry, score=score, source="project")
                    )

        # Sort by score and limit
        results.sort(key=lambda x: x.score, reverse=True)
        return results[:limit]

    def _calculate_relevance(
        self,
        entry: MemoryEntry,
        query_lower: str,
        query_words: set,
    ) -> float:
        """Calculate relevance score using keyword matching."""
        score = 0.0

        # Key matching
        key_lower = entry.key.lower()
        if query_lower in key_lower:
            score += 0.5
        key_words = set(key_lower.split("_"))
        key_overlap = len(query_words & key_words) / max(len(query_words), 1)
        score += key_overlap * 0.3

        # Value matching (if string)
        if isinstance(entry.value, str):
            value_lower = entry.value.lower()
            if query_lower in value_lower:
                score += 0.3
            value_words = set(value_lower.split())
            value_overlap = len(query_words & value_words) / max(len(query_words), 1)
            score += value_overlap * 0.2

        return min(score, 1.0)

    async def delete_memory(
        self,
        memory_id: str,
        user_id: str,
    ) -> bool:
        """
        Delete a memory entry.

        Args:
            memory_id: ID of memory to delete
            user_id: User requesting deletion

        Returns:
            True if deleted, False if not found or unauthorized
        """
        if memory_id not in self._memory_entries:
            return False

        entry = self._memory_entries[memory_id]

        # Verify ownership
        if entry.user_id and entry.user_id != user_id:
            logger.warning(
                f"User {user_id} attempted to delete memory {memory_id} "
                f"owned by {entry.user_id}"
            )
            return False

        # Remove from cache
        del self._memory_entries[memory_id]

        # Remove from containers
        if entry.session_id and entry.session_id in self._session_cache:
            session = self._session_cache[entry.session_id]
            session.context_entries = [
                e for e in session.context_entries if e.id != memory_id
            ]

        self._log_operation(
            operation="delete",
            memory_type=entry.memory_type,
            memory_id=memory_id,
            user_id=user_id,
            session_id=entry.session_id,
            project_id=entry.project_id,
        )

        return True

    async def update_memory(
        self,
        memory_id: str,
        value: Any,
        user_id: str,
    ) -> Optional[MemoryEntry]:
        """
        Update a memory entry's value.

        Args:
            memory_id: ID of memory to update
            value: New value
            user_id: User requesting update

        Returns:
            Updated entry if successful, None otherwise
        """
        if memory_id not in self._memory_entries:
            return None

        entry = self._memory_entries[memory_id]

        if entry.user_id and entry.user_id != user_id:
            return None

        sensitive_masked = False
        if isinstance(value, str):
            value, sensitive_masked = self._mask_sensitive_info(value)

        entry.value = value
        entry.updated_at = datetime.utcnow()

        self._log_operation(
            operation="update",
            memory_type=entry.memory_type,
            memory_id=memory_id,
            user_id=user_id,
            session_id=entry.session_id,
            project_id=entry.project_id,
            sensitive_masked=sensitive_masked,
        )

        return entry

    async def get_operation_logs(
        self,
        user_id: Optional[str] = None,
        session_id: Optional[str] = None,
        project_id: Optional[str] = None,
        limit: int = 100,
    ) -> List[MemoryOperationLog]:
        """Get memory operation logs for audit purposes."""
        logs = self._operation_logs

        if user_id:
            logs = [l for l in logs if l.user_id == user_id]
        if session_id:
            logs = [l for l in logs if l.session_id == session_id]
        if project_id:
            logs = [l for l in logs if l.project_id == project_id]

        return sorted(logs, key=lambda x: x.timestamp, reverse=True)[:limit]

    async def cleanup_expired(self) -> int:
        """
        Clean up expired session memories.

        Returns:
            Number of entries cleaned up
        """
        now = datetime.utcnow()
        cleaned = 0

        for session_id, session in list(self._session_cache.items()):
            original_count = len(session.context_entries)
            session.context_entries = [
                e for e in session.context_entries
                if e.expires_at is None or e.expires_at > now
            ]
            cleaned += original_count - len(session.context_entries)

            # Remove empty sessions
            if not session.context_entries:
                del self._session_cache[session_id]

        logger.info(f"Cleaned up {cleaned} expired memory entries")
        return cleaned
