"""Working Memory for Grid AutoPilot agents.

This module provides short-term working memory for agents
to store task-specific data during execution.
"""

from datetime import datetime, timedelta
from typing import Any, Optional, Iterator
from pydantic import BaseModel, Field

from shared.agent.memory.base import Memory, MemoryItem


class WorkingMemoryItem(MemoryItem):
    """An item in working memory.

    Extends MemoryItem with TTL and priority.

    Attributes:
        ttl_seconds: Time-to-live in seconds (None = no expiry).
        priority: Priority level (higher = more important).
        tags: Tags for categorization.
    """

    ttl_seconds: Optional[int] = Field(
        default=None,
        description="Time-to-live in seconds"
    )
    priority: int = Field(
        default=0,
        description="Priority level"
    )
    tags: list[str] = Field(
        default_factory=list,
        description="Tags for categorization"
    )

    @property
    def is_expired(self) -> bool:
        """Check if the item has expired."""
        if self.ttl_seconds is None:
            return False
        expiry = self.created_at + timedelta(seconds=self.ttl_seconds)
        return datetime.now() > expiry


class WorkingMemory(Memory[Any]):
    """Short-term working memory for agents.

    Stores task-specific data with:
    - TTL-based expiration
    - Priority levels
    - Tag-based organization
    - Automatic cleanup

    Example:
        memory = WorkingMemory()

        # Store with TTL
        memory.store("temp_result", data, ttl_seconds=300)

        # Store with priority
        memory.store("important", data, priority=10)

        # Store with tags
        memory.store("task_data", data, tags=["task", "current"])

        # Retrieve by tag
        task_items = memory.get_by_tag("task")

        # Cleanup expired
        memory.cleanup_expired()
    """

    def __init__(
        self,
        max_items: Optional[int] = 100,
        default_ttl_seconds: Optional[int] = None,
    ):
        """Initialize working memory.

        Args:
            max_items: Maximum items to store.
            default_ttl_seconds: Default TTL for items.
        """
        super().__init__(name="working", max_items=max_items)
        self._items: dict[str, WorkingMemoryItem] = {}
        self._default_ttl = default_ttl_seconds

    def store(
        self,
        key: str,
        value: Any,
        metadata: Optional[dict[str, Any]] = None,
        ttl_seconds: Optional[int] = None,
        priority: int = 0,
        tags: Optional[list[str]] = None,
    ) -> None:
        """Store a value in working memory.

        Args:
            key: Unique key for the value.
            value: Value to store.
            metadata: Optional metadata.
            ttl_seconds: Time-to-live (uses default if not specified).
            priority: Priority level.
            tags: Tags for categorization.
        """
        # Clean up expired items first
        self.cleanup_expired()

        # Enforce limit by removing lowest priority items
        if self.max_items and len(self._items) >= self.max_items:
            self._evict_lowest_priority()

        item = WorkingMemoryItem(
            key=key,
            value=value,
            metadata=metadata or {},
            ttl_seconds=ttl_seconds if ttl_seconds is not None else self._default_ttl,
            priority=priority,
            tags=tags or [],
        )
        self._items[key] = item

    def retrieve(self, key: str) -> Optional[Any]:
        """Retrieve a value from working memory.

        Args:
            key: Key to retrieve.

        Returns:
            The stored value, or None if not found or expired.
        """
        item = self._items.get(key)
        if item is None:
            return None

        if item.is_expired:
            del self._items[key]
            return None

        item.touch()
        return item.value

    def retrieve_item(self, key: str) -> Optional[WorkingMemoryItem]:
        """Retrieve the full item from working memory.

        Args:
            key: Key to retrieve.

        Returns:
            The stored item, or None if not found or expired.
        """
        item = self._items.get(key)
        if item is None:
            return None

        if item.is_expired:
            del self._items[key]
            return None

        item.touch()
        return item

    def delete(self, key: str) -> bool:
        """Delete an item from memory.

        Args:
            key: Key to delete.

        Returns:
            True if deleted, False if not found.
        """
        if key in self._items:
            del self._items[key]
            return True
        return False

    def clear(self) -> None:
        """Clear all items from memory."""
        self._items.clear()

    def size(self) -> int:
        """Get the number of items (excluding expired)."""
        self.cleanup_expired()
        return len(self._items)

    def get_by_tag(self, tag: str) -> list[Any]:
        """Get all values with a specific tag.

        Args:
            tag: Tag to filter by.

        Returns:
            List of values with the tag.
        """
        self.cleanup_expired()
        return [
            item.value for item in self._items.values()
            if tag in item.tags
        ]

    def get_by_priority(
        self,
        min_priority: int = 0,
        limit: Optional[int] = None
    ) -> list[Any]:
        """Get values with priority >= min_priority.

        Args:
            min_priority: Minimum priority level.
            limit: Maximum items to return.

        Returns:
            List of values sorted by priority (descending).
        """
        self.cleanup_expired()
        items = [
            item for item in self._items.values()
            if item.priority >= min_priority
        ]
        items.sort(key=lambda x: x.priority, reverse=True)

        if limit:
            items = items[:limit]

        return [item.value for item in items]

    def update_priority(self, key: str, priority: int) -> bool:
        """Update the priority of an item.

        Args:
            key: Key of the item.
            priority: New priority level.

        Returns:
            True if updated, False if not found.
        """
        item = self._items.get(key)
        if item and not item.is_expired:
            item.priority = priority
            return True
        return False

    def add_tag(self, key: str, tag: str) -> bool:
        """Add a tag to an item.

        Args:
            key: Key of the item.
            tag: Tag to add.

        Returns:
            True if added, False if not found.
        """
        item = self._items.get(key)
        if item and not item.is_expired:
            if tag not in item.tags:
                item.tags.append(tag)
            return True
        return False

    def remove_tag(self, key: str, tag: str) -> bool:
        """Remove a tag from an item.

        Args:
            key: Key of the item.
            tag: Tag to remove.

        Returns:
            True if removed, False if not found.
        """
        item = self._items.get(key)
        if item and not item.is_expired:
            if tag in item.tags:
                item.tags.remove(tag)
                return True
        return False

    def extend_ttl(self, key: str, additional_seconds: int) -> bool:
        """Extend the TTL of an item.

        Args:
            key: Key of the item.
            additional_seconds: Seconds to add.

        Returns:
            True if extended, False if not found.
        """
        item = self._items.get(key)
        if item and not item.is_expired:
            if item.ttl_seconds is not None:
                item.ttl_seconds += additional_seconds
            return True
        return False

    def cleanup_expired(self) -> int:
        """Remove all expired items.

        Returns:
            Number of items removed.
        """
        expired_keys = [
            key for key, item in self._items.items()
            if item.is_expired
        ]
        for key in expired_keys:
            del self._items[key]
        return len(expired_keys)

    def _evict_lowest_priority(self) -> None:
        """Evict the lowest priority item."""
        if not self._items:
            return

        # Find lowest priority, oldest item
        min_item = min(
            self._items.values(),
            key=lambda x: (x.priority, -x.access_count, x.created_at)
        )
        del self._items[min_item.key]

    def prune(self, keep_count: Optional[int] = None) -> int:
        """Remove low-priority items.

        Args:
            keep_count: Number of items to keep.

        Returns:
            Number of items removed.
        """
        if keep_count is None:
            keep_count = self.max_items or len(self._items)

        # First cleanup expired
        removed = self.cleanup_expired()

        # Then remove by priority if needed
        while len(self._items) > keep_count:
            self._evict_lowest_priority()
            removed += 1

        return removed

    def get_all_keys(self) -> list[str]:
        """Get all non-expired keys.

        Returns:
            List of keys.
        """
        self.cleanup_expired()
        return list(self._items.keys())

    def get_all_items(self) -> list[WorkingMemoryItem]:
        """Get all non-expired items.

        Returns:
            List of items.
        """
        self.cleanup_expired()
        return list(self._items.values())

    def __iter__(self) -> Iterator[str]:
        """Iterate over keys."""
        self.cleanup_expired()
        return iter(self._items.keys())

    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary representation."""
        base = super().to_dict()
        base["items"] = {
            key: {
                "value_type": type(item.value).__name__,
                "priority": item.priority,
                "tags": item.tags,
                "is_expired": item.is_expired,
            }
            for key, item in self._items.items()
        }
        return base
