"""
Unit tests for AgentTodoList.

Tests cover:
- TodoItem creation and status management
- Status transition validation
- Bulk operations (write_todos)
- Dynamic task addition
- Progress tracking
- Dependency resolution
- Serialization
"""

import sys
from pathlib import Path

import pytest

# Add shared module path
sys.path.insert(0, str((Path(__file__).parents[6] / "shared").resolve()))

from agent.loop_closure.todo_list import (AgentTodoList, TodoItem,
                                          TodoItemStatus)


class TestTodoItemStatus:
    """Tests for TodoItemStatus enum."""

    def test_valid_transitions_from_pending(self):
        """Pending can transition to in_progress, blocked, or skipped."""
        status = TodoItemStatus.PENDING
        assert status.can_transition_to(TodoItemStatus.IN_PROGRESS)
        assert status.can_transition_to(TodoItemStatus.BLOCKED)
        assert status.can_transition_to(TodoItemStatus.SKIPPED)
        assert not status.can_transition_to(TodoItemStatus.COMPLETED)
        assert not status.can_transition_to(TodoItemStatus.FAILED)

    def test_valid_transitions_from_in_progress(self):
        """In progress can transition to completed, failed, or blocked."""
        status = TodoItemStatus.IN_PROGRESS
        assert status.can_transition_to(TodoItemStatus.COMPLETED)
        assert status.can_transition_to(TodoItemStatus.FAILED)
        assert status.can_transition_to(TodoItemStatus.BLOCKED)
        assert not status.can_transition_to(TodoItemStatus.PENDING)
        assert not status.can_transition_to(TodoItemStatus.SKIPPED)

    def test_completed_is_terminal(self):
        """Completed cannot transition to any state."""
        status = TodoItemStatus.COMPLETED
        for target in TodoItemStatus:
            assert not status.can_transition_to(target)

    def test_failed_can_retry(self):
        """Failed can transition back to pending or in_progress."""
        status = TodoItemStatus.FAILED
        assert status.can_transition_to(TodoItemStatus.PENDING)
        assert status.can_transition_to(TodoItemStatus.IN_PROGRESS)


class TestTodoItem:
    """Tests for TodoItem model."""

    def test_default_values(self):
        """TodoItem should have sensible defaults."""
        item = TodoItem(title="Test task")
        assert item.status == TodoItemStatus.PENDING
        assert item.priority == 3
        assert item.depends_on == []
        assert item.result is None

    def test_is_terminal(self):
        """Terminal states are completed and skipped."""
        completed = TodoItem(title="Done", status=TodoItemStatus.COMPLETED)
        skipped = TodoItem(title="Skip", status=TodoItemStatus.SKIPPED)
        pending = TodoItem(title="Pending")

        assert completed.is_terminal()
        assert skipped.is_terminal()
        assert not pending.is_terminal()

    def test_is_actionable(self):
        """Actionable items are pending or failed."""
        pending = TodoItem(title="Pending")
        failed = TodoItem(title="Failed", status=TodoItemStatus.FAILED)
        in_progress = TodoItem(title="Working", status=TodoItemStatus.IN_PROGRESS)
        blocked = TodoItem(title="Blocked", status=TodoItemStatus.BLOCKED)

        assert pending.is_actionable()
        assert failed.is_actionable()
        assert not in_progress.is_actionable()
        assert not blocked.is_actionable()


class TestAgentTodoList:
    """Tests for AgentTodoList class."""

    @pytest.fixture
    def empty_list(self):
        """Create an empty todo list."""
        return AgentTodoList(session_id="test-session", agent_id="test-agent")

    @pytest.fixture
    def populated_list(self):
        """Create a todo list with items."""
        todo_list = AgentTodoList(session_id="test-session", agent_id="test-agent")
        todo_list.write_todos(
            [
                {"title": "Task 1", "priority": 1},
                {"title": "Task 2", "priority": 2},
                {"title": "Task 3", "priority": 3, "depends_on": []},
            ]
        )
        return todo_list

    def test_write_todos_bulk(self, empty_list):
        """write_todos should create multiple items."""
        items = empty_list.write_todos(
            [
                {"title": "Task A", "description": "Do A"},
                {"title": "Task B", "description": "Do B"},
            ]
        )

        assert len(items) == 2
        assert len(empty_list) == 2
        assert items[0].title == "Task A"
        assert items[1].title == "Task B"

    def test_write_todos_replace(self, populated_list):
        """write_todos with replace=True should clear existing items."""
        populated_list.write_todos(
            [{"title": "New Task"}],
            replace=True,
        )

        assert len(populated_list) == 1
        items = list(populated_list.items.values())
        assert items[0].title == "New Task"

    def test_add_todo(self, empty_list):
        """add_todo should create a single item."""
        item = empty_list.add_todo(
            title="Dynamic task",
            description="Added dynamically",
            priority=1,
        )

        assert item.title == "Dynamic task"
        assert item.priority == 1
        assert item.id in empty_list

    def test_update_todo_valid_transition(self, empty_list):
        """update_todo should allow valid status transitions."""
        item = empty_list.add_todo(title="Task")

        # Pending -> In Progress (valid)
        updated = empty_list.update_todo(
            item_id=item.id,
            status=TodoItemStatus.IN_PROGRESS,
        )
        assert updated.status == TodoItemStatus.IN_PROGRESS

        # In Progress -> Completed (valid)
        updated = empty_list.update_todo(
            item_id=item.id,
            status=TodoItemStatus.COMPLETED,
            result={"output": "Done"},
        )
        assert updated.status == TodoItemStatus.COMPLETED
        assert updated.result == {"output": "Done"}
        assert updated.completed_at is not None

    def test_update_todo_invalid_transition(self, empty_list):
        """update_todo should reject invalid status transitions."""
        item = empty_list.add_todo(title="Task")

        with pytest.raises(ValueError, match="Invalid status transition"):
            empty_list.update_todo(
                item_id=item.id,
                status=TodoItemStatus.COMPLETED,  # Pending -> Completed is invalid
            )

    def test_update_todo_not_found(self, empty_list):
        """update_todo should raise KeyError for unknown items."""
        with pytest.raises(KeyError):
            empty_list.update_todo(
                item_id="nonexistent",
                status=TodoItemStatus.IN_PROGRESS,
            )

    def test_get_progress(self, empty_list):
        """get_progress should return accurate counts."""
        empty_list.write_todos(
            [
                {"title": "Task 1"},
                {"title": "Task 2"},
                {"title": "Task 3"},
                {"title": "Task 4"},
            ]
        )

        items = list(empty_list.items.values())

        # Complete one
        empty_list.update_todo(items[0].id, status=TodoItemStatus.IN_PROGRESS)
        empty_list.update_todo(items[0].id, status=TodoItemStatus.COMPLETED)

        # Skip one
        empty_list.update_todo(items[1].id, status=TodoItemStatus.SKIPPED)

        # Block one
        empty_list.update_todo(items[2].id, status=TodoItemStatus.BLOCKED)

        progress = empty_list.get_progress()

        assert progress["total"] == 4
        assert progress["completed"] == 1
        assert progress["skipped"] == 1
        assert progress["blocked"] == 1
        assert progress["pending"] == 1
        assert progress["progress_ratio"] == 0.25
        assert progress["terminal_ratio"] == 0.5

    def test_get_progress_empty(self, empty_list):
        """get_progress on empty list should return 100% progress."""
        progress = empty_list.get_progress()
        assert progress["total"] == 0
        assert progress["progress_ratio"] == 1.0
        assert progress["terminal_ratio"] == 1.0

    def test_get_blocked_todos(self, empty_list):
        """get_blocked_todos should return blocked and dependency-blocked items."""
        # Create items with dependencies
        task_a = empty_list.add_todo(title="Task A")
        task_b = empty_list.add_todo(title="Task B", depends_on=[task_a.id])
        task_c = empty_list.add_todo(title="Task C")
        # Transition: pending -> blocked
        empty_list.update_todo(task_c.id, status=TodoItemStatus.BLOCKED)

        blocked = empty_list.get_blocked_todos()

        # task_b is blocked by dependency, task_c is explicitly blocked
        assert len(blocked) == 2
        blocked_ids = {item.id for item in blocked}
        assert task_b.id in blocked_ids
        assert task_c.id in blocked_ids

    def test_get_next_actionable(self, empty_list):
        """get_next_actionable should return highest priority unblocked item."""
        task_low = empty_list.add_todo(title="Low priority", priority=5)
        task_high = empty_list.add_todo(title="High priority", priority=1)
        task_mid = empty_list.add_todo(title="Mid priority", priority=3)

        next_item = empty_list.get_next_actionable()

        assert next_item is not None
        assert next_item.id == task_high.id

    def test_get_next_actionable_respects_dependencies(self, empty_list):
        """get_next_actionable should skip items with unmet dependencies."""
        task_a = empty_list.add_todo(title="Task A", priority=2)
        task_b = empty_list.add_todo(title="Task B", priority=1, depends_on=[task_a.id])

        # Task B has higher priority but depends on Task A
        next_item = empty_list.get_next_actionable()
        assert next_item.id == task_a.id

        # Complete Task A
        empty_list.update_todo(task_a.id, status=TodoItemStatus.IN_PROGRESS)
        empty_list.update_todo(task_a.id, status=TodoItemStatus.COMPLETED)

        # Now Task B is actionable
        next_item = empty_list.get_next_actionable()
        assert next_item.id == task_b.id

    def test_get_next_actionable_none_available(self, empty_list):
        """get_next_actionable should return None when no items available."""
        task = empty_list.add_todo(title="Task")
        empty_list.update_todo(task.id, status=TodoItemStatus.IN_PROGRESS)
        empty_list.update_todo(task.id, status=TodoItemStatus.COMPLETED)

        next_item = empty_list.get_next_actionable()
        assert next_item is None

    def test_to_dict_and_from_dict(self, populated_list):
        """Serialization and deserialization should be symmetric."""
        # Mark one item as completed
        items = list(populated_list.items.values())
        populated_list.update_todo(items[0].id, status=TodoItemStatus.IN_PROGRESS)
        populated_list.update_todo(items[0].id, status=TodoItemStatus.COMPLETED)

        # Serialize
        data = populated_list.to_dict()

        # Deserialize
        restored = AgentTodoList.from_dict(data)

        assert restored.session_id == populated_list.session_id
        assert restored.agent_id == populated_list.agent_id
        assert len(restored) == len(populated_list)

        # Check that completed item state is preserved
        restored_items = list(restored.items.values())
        completed_items = [i for i in restored_items if i.status == TodoItemStatus.COMPLETED]
        assert len(completed_items) == 1

    def test_contains_operator(self, populated_list):
        """__contains__ should work with item IDs."""
        items = list(populated_list.items.values())
        assert items[0].id in populated_list
        assert "nonexistent" not in populated_list

    def test_getitem_operator(self, populated_list):
        """__getitem__ should return item by ID."""
        items = list(populated_list.items.values())
        retrieved = populated_list[items[0].id]
        assert retrieved.title == items[0].title
