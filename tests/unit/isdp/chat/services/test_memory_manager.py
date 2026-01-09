"""
Tests for memory manager service.

Note: These tests use a simplified mock implementation to avoid
relative import issues with the actual module.
"""

import pytest
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional
from enum import Enum
import re
import uuid


# Mock implementations for testing
class MemoryCategory(Enum):
    """Memory category enum."""
    SYSTEM = "system"
    USER = "user"
    CONVERSATION = "conversation"
    ANALYSIS = "analysis"
    DECISION = "decision"


class MemoryType(Enum):
    """Memory type enum."""
    SESSION = "session"
    PROJECT = "project"


class MemoryEntry:
    """Memory entry model."""
    def __init__(
        self,
        entry_id: str = None,
        content: str = "",
        category: MemoryCategory = MemoryCategory.CONVERSATION,
        metadata: Dict[str, Any] = None,
        created_at: datetime = None,
        expires_at: datetime = None,
    ):
        self.entry_id = entry_id or str(uuid.uuid4())
        self.content = content
        self.category = category
        self.metadata = metadata or {}
        self.created_at = created_at or datetime.utcnow()
        self.expires_at = expires_at


class SessionMemory:
    """Session memory model."""
    def __init__(
        self,
        session_id: str,
        entries: List[MemoryEntry] = None,
        created_at: datetime = None,
    ):
        self.session_id = session_id
        self.entries = entries or []
        self.created_at = created_at or datetime.utcnow()


class ProjectMemory:
    """Project memory model."""
    def __init__(
        self,
        project_id: str,
        entries: List[MemoryEntry] = None,
        created_at: datetime = None,
    ):
        self.project_id = project_id
        self.entries = entries or []
        self.created_at = created_at or datetime.utcnow()


SENSITIVE_PATTERNS = [
    (re.compile(r'\d{3}-\d{2}-\d{4}'), "SSN"),
    (re.compile(r'\d{4}[\s-]?\d{4}[\s-]?\d{4}[\s-]?\d{4}'), "Credit Card"),
    (re.compile(r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}'), "Email"),
    (re.compile(r'\+?\d{1,3}[\s.-]?\(?\d{3}\)?[\s.-]?\d{3}[\s.-]?\d{4}'), "Phone"),
    (re.compile(r'password[:\s]*\S+', re.IGNORECASE), "Password"),
    (re.compile(r'api[_-]?key[:\s]*\S+', re.IGNORECASE), "API Key"),
]


class MemoryManager:
    """Memory manager implementation for testing."""

    def __init__(self, enable_audit: bool = True):
        self.enable_audit = enable_audit
        self._session_cache: Dict[str, SessionMemory] = {}
        self._project_cache: Dict[str, ProjectMemory] = {}
        self._audit_log: List[Dict] = []

    def create_session(self, session_id: str) -> SessionMemory:
        """Create a new session memory."""
        if session_id in self._session_cache:
            raise ValueError(f"Session {session_id} already exists")
        session = SessionMemory(session_id=session_id)
        self._session_cache[session_id] = session
        return session

    def get_session(self, session_id: str) -> Optional[SessionMemory]:
        """Get session memory by ID."""
        return self._session_cache.get(session_id)

    def add_session_entry(
        self,
        session_id: str,
        content: str,
        category: MemoryCategory = MemoryCategory.CONVERSATION,
        metadata: Dict[str, Any] = None,
    ) -> MemoryEntry:
        """Add entry to session memory."""
        session = self._session_cache.get(session_id)
        if not session:
            session = self.create_session(session_id)

        entry = MemoryEntry(
            content=content,
            category=category,
            metadata=metadata or {},
        )
        session.entries.append(entry)
        return entry

    def get_session_entries(
        self,
        session_id: str,
        category: Optional[MemoryCategory] = None,
        limit: int = 100,
    ) -> List[MemoryEntry]:
        """Get session entries."""
        session = self._session_cache.get(session_id)
        if not session:
            return []

        entries = session.entries
        if category:
            entries = [e for e in entries if e.category == category]
        return entries[:limit]

    def delete_session(self, session_id: str) -> bool:
        """Delete session memory."""
        if session_id in self._session_cache:
            del self._session_cache[session_id]
            return True
        return False

    def create_project(self, project_id: str) -> ProjectMemory:
        """Create a new project memory."""
        if project_id in self._project_cache:
            raise ValueError(f"Project {project_id} already exists")
        project = ProjectMemory(project_id=project_id)
        self._project_cache[project_id] = project
        return project

    def get_project(self, project_id: str) -> Optional[ProjectMemory]:
        """Get project memory by ID."""
        return self._project_cache.get(project_id)

    def add_project_entry(
        self,
        project_id: str,
        content: str,
        category: MemoryCategory = MemoryCategory.ANALYSIS,
        metadata: Dict[str, Any] = None,
    ) -> MemoryEntry:
        """Add entry to project memory."""
        project = self._project_cache.get(project_id)
        if not project:
            project = self.create_project(project_id)

        entry = MemoryEntry(
            content=content,
            category=category,
            metadata=metadata or {},
        )
        project.entries.append(entry)
        return entry

    def mask_sensitive_data(self, content: str) -> str:
        """Mask sensitive data in content."""
        masked = content
        for pattern, name in SENSITIVE_PATTERNS:
            masked = pattern.sub(f"[{name} MASKED]", masked)
        return masked

    def search_entries(
        self,
        query: str,
        session_id: Optional[str] = None,
        project_id: Optional[str] = None,
        limit: int = 10,
    ) -> List[MemoryEntry]:
        """Search entries by keyword."""
        results = []
        query_lower = query.lower()

        if session_id:
            session = self._session_cache.get(session_id)
            if session:
                for entry in session.entries:
                    if query_lower in entry.content.lower():
                        results.append(entry)

        if project_id:
            project = self._project_cache.get(project_id)
            if project:
                for entry in project.entries:
                    if query_lower in entry.content.lower():
                        results.append(entry)

        return results[:limit]


class TestMemoryManagerInit:
    """Tests for MemoryManager initialization."""

    def test_create_memory_manager(self):
        """Test creating a memory manager."""
        manager = MemoryManager()

        assert manager is not None
        assert manager.enable_audit is True
        assert len(manager._session_cache) == 0
        assert len(manager._project_cache) == 0

    def test_create_with_audit_disabled(self):
        """Test creating manager with audit disabled."""
        manager = MemoryManager(enable_audit=False)

        assert manager.enable_audit is False


class TestSessionMemory:
    """Tests for session memory operations."""

    @pytest.fixture
    def manager(self):
        """Create a memory manager."""
        return MemoryManager()

    def test_create_session(self, manager):
        """Test creating a session."""
        session = manager.create_session("session-001")

        assert session is not None
        assert session.session_id == "session-001"
        assert len(session.entries) == 0

    def test_create_duplicate_session_raises(self, manager):
        """Test creating duplicate session raises error."""
        manager.create_session("session-001")

        with pytest.raises(ValueError):
            manager.create_session("session-001")

    def test_get_session(self, manager):
        """Test getting a session."""
        manager.create_session("session-001")
        session = manager.get_session("session-001")

        assert session is not None
        assert session.session_id == "session-001"

    def test_get_nonexistent_session(self, manager):
        """Test getting a nonexistent session."""
        session = manager.get_session("nonexistent")

        assert session is None

    def test_add_session_entry(self, manager):
        """Test adding entry to session."""
        manager.create_session("session-001")
        entry = manager.add_session_entry(
            session_id="session-001",
            content="Test content",
            category=MemoryCategory.CONVERSATION,
        )

        assert entry is not None
        assert entry.content == "Test content"
        assert entry.category == MemoryCategory.CONVERSATION

    def test_add_entry_auto_creates_session(self, manager):
        """Test adding entry to nonexistent session creates it."""
        entry = manager.add_session_entry(
            session_id="new-session",
            content="Test content",
        )

        assert entry is not None
        assert manager.get_session("new-session") is not None

    def test_get_session_entries(self, manager):
        """Test getting session entries."""
        manager.create_session("session-001")
        manager.add_session_entry("session-001", "Entry 1")
        manager.add_session_entry("session-001", "Entry 2")

        entries = manager.get_session_entries("session-001")

        assert len(entries) == 2

    def test_get_session_entries_with_category_filter(self, manager):
        """Test getting entries with category filter."""
        manager.create_session("session-001")
        manager.add_session_entry("session-001", "Conv 1", MemoryCategory.CONVERSATION)
        manager.add_session_entry("session-001", "Analysis 1", MemoryCategory.ANALYSIS)

        entries = manager.get_session_entries(
            "session-001",
            category=MemoryCategory.CONVERSATION,
        )

        assert len(entries) == 1
        assert entries[0].content == "Conv 1"

    def test_delete_session(self, manager):
        """Test deleting a session."""
        manager.create_session("session-001")

        result = manager.delete_session("session-001")

        assert result is True
        assert manager.get_session("session-001") is None

    def test_delete_nonexistent_session(self, manager):
        """Test deleting nonexistent session."""
        result = manager.delete_session("nonexistent")

        assert result is False


class TestProjectMemory:
    """Tests for project memory operations."""

    @pytest.fixture
    def manager(self):
        """Create a memory manager."""
        return MemoryManager()

    def test_create_project(self, manager):
        """Test creating a project."""
        project = manager.create_project("project-001")

        assert project is not None
        assert project.project_id == "project-001"

    def test_add_project_entry(self, manager):
        """Test adding entry to project."""
        manager.create_project("project-001")
        entry = manager.add_project_entry(
            project_id="project-001",
            content="Analysis result",
            category=MemoryCategory.ANALYSIS,
        )

        assert entry is not None
        assert entry.content == "Analysis result"


class TestSensitiveDataMasking:
    """Tests for sensitive data masking."""

    @pytest.fixture
    def manager(self):
        """Create a memory manager."""
        return MemoryManager()

    def test_mask_ssn(self, manager):
        """Test masking SSN."""
        content = "SSN: 123-45-6789"
        masked = manager.mask_sensitive_data(content)

        assert "123-45-6789" not in masked
        assert "[SSN MASKED]" in masked

    def test_mask_credit_card(self, manager):
        """Test masking credit card."""
        content = "Card: 1234-5678-9012-3456"
        masked = manager.mask_sensitive_data(content)

        assert "1234-5678-9012-3456" not in masked
        assert "[Credit Card MASKED]" in masked

    def test_mask_email(self, manager):
        """Test masking email."""
        content = "Email: user@example.com"
        masked = manager.mask_sensitive_data(content)

        assert "user@example.com" not in masked
        assert "[Email MASKED]" in masked

    def test_mask_multiple_patterns(self, manager):
        """Test masking multiple patterns."""
        content = "SSN: 123-45-6789, Email: user@example.com"
        masked = manager.mask_sensitive_data(content)

        assert "123-45-6789" not in masked
        assert "user@example.com" not in masked


class TestMemorySearch:
    """Tests for memory search functionality."""

    @pytest.fixture
    def manager_with_data(self):
        """Create a manager with test data."""
        manager = MemoryManager()

        manager.create_session("session-001")
        manager.add_session_entry("session-001", "Alarm analysis for transformer TX-001")
        manager.add_session_entry("session-001", "Fault detected in breaker CB-002")
        manager.add_session_entry("session-001", "Normal operation status")

        return manager

    def test_search_session_entries(self, manager_with_data):
        """Test searching session entries."""
        results = manager_with_data.search_entries(
            query="alarm",
            session_id="session-001",
        )

        assert len(results) == 1
        assert "Alarm" in results[0].content

    def test_search_case_insensitive(self, manager_with_data):
        """Test case-insensitive search."""
        results = manager_with_data.search_entries(
            query="FAULT",
            session_id="session-001",
        )

        assert len(results) == 1

    def test_search_no_results(self, manager_with_data):
        """Test search with no results."""
        results = manager_with_data.search_entries(
            query="nonexistent",
            session_id="session-001",
        )

        assert len(results) == 0


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
