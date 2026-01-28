# -*- coding: utf-8 -*-
"""
TodoList Implementation for Agent Task Tracking.

Provides structured task management with status tracking, dependency resolution,
and progress monitoring for multi-step agent workflows.
"""

from __future__ import annotations

import uuid
from datetime import datetime
from enum import Enum
from typing import Any, Optional

from pydantic import BaseModel, Field


class TodoItemStatus(str, Enum):
    """Status enumeration for todo items with valid transitions."""

    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    BLOCKED = "blocked"
    SKIPPED = "skipped"
    FAILED = "failed"

    @classmethod
    def valid_transitions(cls) -> dict[str, set[str]]:
        """Return valid state transitions."""
        return {
            cls.PENDING: {cls.IN_PROGRESS, cls.BLOCKED, cls.SKIPPED},
            cls.IN_PROGRESS: {cls.COMPLETED, cls.FAILED, cls.BLOCKED},
            cls.BLOCKED: {cls.PENDING, cls.IN_PROGRESS, cls.SKIPPED},
            cls.COMPLETED: set(),  # Terminal state
            cls.SKIPPED: set(),  # Terminal state
            cls.FAILED: {cls.PENDING, cls.IN_PROGRESS},  # Can retry
        }

    def can_transition_to(self, new_status: TodoItemStatus) -> bool:
        """Check if transition to new status is valid."""
        return new_status in self.valid_transitions().get(self, set())


class TodoItem(BaseModel):
    """
    Individual todo item with status tracking and dependencies.

    Attributes:
        id: Unique identifier for the todo item
        title: Short title describing the task
        description: Detailed description of what needs to be done
        status: Current status of the item
        priority: Priority level (1=highest, 5=lowest)
        depends_on: List of item IDs this task depends on
        metadata: Additional metadata for the task
        created_at: Timestamp when item was created
        updated_at: Timestamp when item was last updated
        completed_at: Timestamp when item was completed
        result: Result/output from completing this task
    """

    id: str = Field(default_factory=lambda: str(uuid.uuid4())[:8])
    title: str
    description: str = ""
    status: TodoItemStatus = TodoItemStatus.PENDING
    priority: int = Field(default=3, ge=1, le=5)
    depends_on: list[str] = Field(default_factory=list)
    metadata: dict[str, Any] = Field(default_factory=dict)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    completed_at: Optional[datetime] = None
    result: Optional[Any] = None

    def is_terminal(self) -> bool:
        """Check if item is in a terminal state."""
        return self.status in {
            TodoItemStatus.COMPLETED,
            TodoItemStatus.SKIPPED,
        }

    def is_actionable(self) -> bool:
        """Check if item can be worked on (not blocked, not terminal)."""
        return self.status in {
            TodoItemStatus.PENDING,
            TodoItemStatus.FAILED,
        }


class AgentTodoList:
    """
    Task list manager for agent workflows.

    Provides methods for creating, updating, and tracking todo items
    with dependency resolution and progress monitoring.

    Attributes:
        session_id: Session this todo list belongs to
        agent_id: Agent that owns this todo list
        items: Dictionary of todo items by ID
        created_at: When the list was created
    """

    def __init__(
        self,
        session_id: str,
        agent_id: str,
        items: Optional[list[TodoItem]] = None,
    ):
        """
        Initialize a new todo list.

        Args:
            session_id: Session identifier
            agent_id: Agent identifier
            items: Optional initial list of items
        """
        self.session_id = session_id
        self.agent_id = agent_id
        self.items: dict[str, TodoItem] = {}
        self.created_at = datetime.utcnow()

        if items:
            for item in items:
                self.items[item.id] = item

    def write_todos(
        self,
        todos: list[dict[str, Any]],
        replace: bool = False,
    ) -> list[TodoItem]:
        """
        Bulk create todo items.

        Args:
            todos: List of todo item dictionaries with at minimum 'title' key
            replace: If True, replace existing items; otherwise append

        Returns:
            List of created TodoItem objects
        """
        if replace:
            self.items.clear()

        created_items = []
        for todo_dict in todos:
            item = TodoItem(
                title=todo_dict.get("title", "Untitled"),
                description=todo_dict.get("description", ""),
                priority=todo_dict.get("priority", 3),
                depends_on=todo_dict.get("depends_on", []),
                metadata=todo_dict.get("metadata", {}),
            )
            self.items[item.id] = item
            created_items.append(item)

        return created_items

    def add_todo(
        self,
        title: str,
        description: str = "",
        priority: int = 3,
        depends_on: Optional[list[str]] = None,
        metadata: Optional[dict[str, Any]] = None,
    ) -> TodoItem:
        """
        Add a single todo item dynamically.

        Args:
            title: Task title
            description: Task description
            priority: Priority level (1-5)
            depends_on: List of dependency item IDs
            metadata: Additional metadata

        Returns:
            The created TodoItem
        """
        item = TodoItem(
            title=title,
            description=description,
            priority=priority,
            depends_on=depends_on or [],
            metadata=metadata or {},
        )
        self.items[item.id] = item
        return item

    def update_todo(
        self,
        item_id: str,
        status: Optional[TodoItemStatus] = None,
        result: Optional[Any] = None,
        metadata_update: Optional[dict[str, Any]] = None,
    ) -> TodoItem:
        """
        Update a todo item with status transition validation.

        Args:
            item_id: ID of the item to update
            status: New status (must be a valid transition)
            result: Result/output from completing the task
            metadata_update: Additional metadata to merge

        Returns:
            The updated TodoItem

        Raises:
            KeyError: If item_id not found
            ValueError: If status transition is invalid
        """
        if item_id not in self.items:
            raise KeyError(f"Todo item {item_id} not found")

        item = self.items[item_id]

        # Validate status transition
        if status is not None and status != item.status:
            if not item.status.can_transition_to(status):
                raise ValueError(
                    f"Invalid status transition: {item.status} -> {status}"
                )
            item.status = status

            if status == TodoItemStatus.COMPLETED:
                item.completed_at = datetime.utcnow()

        # Update result if provided
        if result is not None:
            item.result = result

        # Merge metadata
        if metadata_update:
            item.metadata.update(metadata_update)

        item.updated_at = datetime.utcnow()
        return item

    def get_progress(self) -> dict[str, Any]:
        """
        Get progress summary for the todo list.

        Returns:
            Dictionary with:
            - total: Total number of items
            - completed: Number of completed items
            - in_progress: Number of in-progress items
            - pending: Number of pending items
            - blocked: Number of blocked items
            - failed: Number of failed items
            - skipped: Number of skipped items
            - progress_ratio: Completed / Total as float (0.0 - 1.0)
            - terminal_ratio: (Completed + Skipped) / Total
        """
        total = len(self.items)
        if total == 0:
            return {
                "total": 0,
                "completed": 0,
                "in_progress": 0,
                "pending": 0,
                "blocked": 0,
                "failed": 0,
                "skipped": 0,
                "progress_ratio": 1.0,
                "terminal_ratio": 1.0,
            }

        counts = {status: 0 for status in TodoItemStatus}
        for item in self.items.values():
            counts[item.status] += 1

        completed = counts[TodoItemStatus.COMPLETED]
        skipped = counts[TodoItemStatus.SKIPPED]

        return {
            "total": total,
            "completed": completed,
            "in_progress": counts[TodoItemStatus.IN_PROGRESS],
            "pending": counts[TodoItemStatus.PENDING],
            "blocked": counts[TodoItemStatus.BLOCKED],
            "failed": counts[TodoItemStatus.FAILED],
            "skipped": skipped,
            "progress_ratio": completed / total,
            "terminal_ratio": (completed + skipped) / total,
        }

    def get_blocked_todos(self) -> list[TodoItem]:
        """
        Get all blocked items with their unmet dependencies.

        Returns:
            List of TodoItem objects that are currently blocked
        """
        blocked = []
        for item in self.items.values():
            if item.status == TodoItemStatus.BLOCKED:
                blocked.append(item)
            elif item.status == TodoItemStatus.PENDING and item.depends_on:
                # Check if dependencies are complete
                unmet = [
                    dep_id
                    for dep_id in item.depends_on
                    if dep_id in self.items
                    and not self.items[dep_id].is_terminal()
                ]
                if unmet:
                    blocked.append(item)

        return blocked

    def get_next_actionable(self) -> Optional[TodoItem]:
        """
        Get the next actionable item based on priority and dependencies.

        Returns:
            The highest priority actionable TodoItem, or None if none available
        """
        actionable = []

        for item in self.items.values():
            if not item.is_actionable():
                continue

            # Check if all dependencies are completed
            if item.depends_on:
                all_deps_complete = all(
                    self.items.get(dep_id, TodoItem(title="")).status
                    == TodoItemStatus.COMPLETED
                    for dep_id in item.depends_on
                )
                if not all_deps_complete:
                    continue

            actionable.append(item)

        if not actionable:
            return None

        # Sort by priority (lower = higher priority) then by created_at
        actionable.sort(key=lambda x: (x.priority, x.created_at))
        return actionable[0]

    def get_items_by_status(self, status: TodoItemStatus) -> list[TodoItem]:
        """
        Get all items with a specific status.

        Args:
            status: The status to filter by

        Returns:
            List of TodoItem objects with the specified status
        """
        return [item for item in self.items.values() if item.status == status]

    def to_dict(self) -> dict[str, Any]:
        """
        Serialize the todo list to a dictionary.

        Returns:
            Dictionary representation suitable for JSON serialization
        """
        return {
            "session_id": self.session_id,
            "agent_id": self.agent_id,
            "created_at": self.created_at.isoformat(),
            "items": [item.model_dump() for item in self.items.values()],
            "progress": self.get_progress(),
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> AgentTodoList:
        """
        Deserialize a todo list from a dictionary.

        Args:
            data: Dictionary with session_id, agent_id, and items

        Returns:
            AgentTodoList instance
        """
        items = [TodoItem(**item_dict) for item_dict in data.get("items", [])]
        todo_list = cls(
            session_id=data["session_id"],
            agent_id=data["agent_id"],
            items=items,
        )
        if "created_at" in data:
            todo_list.created_at = datetime.fromisoformat(data["created_at"])
        return todo_list

    def __len__(self) -> int:
        """Return number of items in the list."""
        return len(self.items)

    def __contains__(self, item_id: str) -> bool:
        """Check if item ID exists in the list."""
        return item_id in self.items

    def __getitem__(self, item_id: str) -> TodoItem:
        """Get item by ID."""
        return self.items[item_id]
