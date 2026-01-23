"""Base Memory class for Grid AutoPilot agents.

This module defines the abstract base class for all memory types.
"""

from abc import ABC, abstractmethod
from datetime import datetime
from typing import Any, Generic, Optional, TypeVar

from pydantic import BaseModel, Field

T = TypeVar("T")


class MemoryItem(BaseModel):
    """Base class for items stored in memory.

    Attributes:
        key: Unique identifier for the item.
        value: The stored value.
        created_at: When the item was created.
        accessed_at: When the item was last accessed.
        access_count: Number of times the item was accessed.
        metadata: Additional metadata.
    """

    key: str = Field(description="Unique identifier")
    value: Any = Field(description="Stored value")
    created_at: datetime = Field(
        default_factory=datetime.now,
        description="Creation timestamp"
    )
    accessed_at: datetime = Field(
        default_factory=datetime.now,
        description="Last access timestamp"
    )
    access_count: int = Field(
        default=0,
        description="Access count"
    )
    metadata: dict[str, Any] = Field(
        default_factory=dict,
        description="Additional metadata"
    )

    def touch(self) -> None:
        """Update access timestamp and count."""
        self.accessed_at = datetime.now()
        self.access_count += 1


class Memory(ABC, Generic[T]):
    """Abstract base class for agent memory.

    Memory provides a way for agents to store and retrieve
    information across steps and runs.

    Subclasses should implement:
    - store(): Save an item to memory
    - retrieve(): Get an item from memory
    - clear(): Clear all items

    Optionally override:
    - search(): Search for items
    - prune(): Remove old/unused items
    """

    def __init__(
        self,
        name: str = "memory",
        max_items: Optional[int] = None,
    ):
        """Initialize the memory.

        Args:
            name: Memory name for identification.
            max_items: Maximum number of items to store.
        """
        self.name = name
        self.max_items = max_items
        self._created_at = datetime.now()

    @abstractmethod
    def store(
        self,
        key: str,
        value: T,
        metadata: Optional[dict[str, Any]] = None
    ) -> None:
        """Store a value in memory.

        Args:
            key: Unique key for the value.
            value: Value to store.
            metadata: Optional metadata.
        """
        pass

    @abstractmethod
    def retrieve(self, key: str) -> Optional[T]:
        """Retrieve a value from memory.

        Args:
            key: Key to retrieve.

        Returns:
            The stored value, or None if not found.
        """
        pass

    @abstractmethod
    def clear(self) -> None:
        """Clear all items from memory."""
        pass

    def delete(self, key: str) -> bool:
        """Delete an item from memory.

        Args:
            key: Key to delete.

        Returns:
            True if item was deleted, False if not found.
        """
        raise NotImplementedError("Subclass must implement delete()")

    def exists(self, key: str) -> bool:
        """Check if a key exists in memory.

        Args:
            key: Key to check.

        Returns:
            True if key exists.
        """
        return self.retrieve(key) is not None

    def search(
        self,
        query: str,
        limit: int = 10
    ) -> list[T]:
        """Search for items in memory.

        Default implementation returns empty list.
        Override for semantic/vector search.

        Args:
            query: Search query.
            limit: Maximum results to return.

        Returns:
            List of matching items.
        """
        return []

    def prune(self, keep_count: Optional[int] = None) -> int:
        """Remove old or unused items.

        Default implementation does nothing.
        Override to implement pruning strategy.

        Args:
            keep_count: Number of items to keep.

        Returns:
            Number of items removed.
        """
        return 0

    @abstractmethod
    def size(self) -> int:
        """Get the number of items in memory.

        Returns:
            Number of stored items.
        """
        pass

    def to_dict(self) -> dict[str, Any]:
        """Convert memory to dictionary representation.

        Returns:
            Dictionary containing memory data.
        """
        return {
            "name": self.name,
            "size": self.size(),
            "max_items": self.max_items,
            "created_at": self._created_at.isoformat(),
        }

    def __len__(self) -> int:
        """Get the number of items in memory."""
        return self.size()

    def __contains__(self, key: str) -> bool:
        """Check if a key exists in memory."""
        return self.exists(key)
