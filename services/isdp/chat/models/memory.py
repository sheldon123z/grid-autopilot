"""
Memory Models for Autopilot System

Defines data models for session-level and project-level memory management.
"""

from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class MemoryType(str, Enum):
    """Types of memory entries."""
    SESSION = "session"
    PROJECT = "project"


class MemoryCategory(str, Enum):
    """Categories of memory content."""
    OBJECTIVE = "objective"           # Current cruise objectives
    CONSTRAINT = "constraint"         # Operating constraints
    CONCLUSION = "conclusion"         # Key conclusions reached
    TODO = "todo"                     # Todo items
    PREFERENCE = "preference"         # User/site preferences
    POLICY = "policy"                 # Threshold policies
    FAULT_PATTERN = "fault_pattern"   # Common fault patterns
    FALSE_POSITIVE = "false_positive" # False positive rules
    CONTEXT = "context"               # General context information


class MemoryEntry(BaseModel):
    """A single memory entry."""

    id: str = Field(..., description="Unique identifier for the memory entry")
    memory_type: MemoryType = Field(..., description="Type of memory (session/project)")
    category: MemoryCategory = Field(..., description="Category of memory content")
    key: str = Field(..., description="Memory key for retrieval")
    value: Any = Field(..., description="Memory value (can be any JSON-serializable type)")
    source: str = Field(default="system", description="Source of the memory (system/user/agent)")
    session_id: Optional[str] = Field(None, description="Session ID for session-level memory")
    project_id: Optional[str] = Field(None, description="Project ID for project-level memory")
    user_id: Optional[str] = Field(None, description="User ID who owns this memory")
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    expires_at: Optional[datetime] = Field(None, description="Expiration time for temporary memories")
    embedding: Optional[List[float]] = Field(None, description="Vector embedding for semantic search")
    metadata: Dict[str, Any] = Field(default_factory=dict, description="Additional metadata")


class SessionMemory(BaseModel):
    """Session-level memory container."""

    session_id: str
    user_id: str
    objectives: List[str] = Field(default_factory=list, description="Current cruise objectives")
    constraints: List[str] = Field(default_factory=list, description="Operating constraints")
    conclusions: List[str] = Field(default_factory=list, description="Key conclusions reached")
    todos: List[Dict[str, Any]] = Field(default_factory=list, description="Todo items")
    context_entries: List[MemoryEntry] = Field(default_factory=list, description="Context entries")
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)


class ProjectMemory(BaseModel):
    """Project-level memory container."""

    project_id: str
    name: str = Field(default="", description="Project name")
    preferences: Dict[str, Any] = Field(
        default_factory=dict,
        description="Site/region preferences"
    )
    policies: Dict[str, Any] = Field(
        default_factory=dict,
        description="Threshold policies and configurations"
    )
    fault_patterns: List[Dict[str, Any]] = Field(
        default_factory=list,
        description="Common fault patterns for this project"
    )
    false_positive_rules: List[Dict[str, Any]] = Field(
        default_factory=list,
        description="Rules for identifying false positives"
    )
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)


class MemorySearchResult(BaseModel):
    """Result from memory search."""

    entry: MemoryEntry
    score: float = Field(..., description="Relevance score (0-1)")
    source: str = Field(..., description="Source type (session/project)")


class ContextWindow(BaseModel):
    """Assembled context window for LLM."""

    session_id: str
    messages: List[Dict[str, Any]] = Field(
        default_factory=list,
        description="Recent conversation messages"
    )
    session_memories: List[MemoryEntry] = Field(
        default_factory=list,
        description="Relevant session memories"
    )
    project_memories: List[MemoryEntry] = Field(
        default_factory=list,
        description="Relevant project memories"
    )
    total_tokens: int = Field(default=0, description="Estimated token count")
    truncated: bool = Field(default=False, description="Whether context was truncated")
    metadata: Dict[str, Any] = Field(default_factory=dict)


class MemoryOperationLog(BaseModel):
    """Log entry for memory operations."""

    id: str
    operation: str = Field(..., description="Operation type (create/read/update/delete)")
    memory_type: MemoryType
    memory_id: str
    user_id: str
    session_id: Optional[str] = None
    project_id: Optional[str] = None
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    details: Dict[str, Any] = Field(default_factory=dict)
    sensitive_masked: bool = Field(
        default=False,
        description="Whether sensitive info was masked"
    )
