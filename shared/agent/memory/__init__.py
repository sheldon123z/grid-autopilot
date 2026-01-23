"""Memory system for Grid AutoPilot agents.

This module provides:
- Memory: Base class for all memory types
- ConversationMemory: Stores conversation history
- WorkingMemory: Short-term working memory for current task
- GridPostgresCheckpointer: PostgreSQL checkpointer for LangGraph state persistence
- GridAsyncPostgresCheckpointer: Async PostgreSQL checkpointer for LangGraph

Example:
    from shared.agent.memory import ConversationMemory, WorkingMemory

    conv_memory = ConversationMemory(max_messages=100)
    conv_memory.add_message("user", "Hello")
    conv_memory.add_message("assistant", "Hi there!")

    work_memory = WorkingMemory()
    work_memory.store("current_task", {"id": "123", "status": "running"})
    task = work_memory.retrieve("current_task")

Checkpointer Example:
    from shared.agent.memory import create_checkpointer, CheckpointerConfig

    # From environment variables
    with create_checkpointer() as cp:
        graph = builder.compile(checkpointer=cp.saver)

    # Custom configuration
    config = CheckpointerConfig(
        host="localhost",
        port=5432,
        database="grid_autopilot",
    )
    with create_checkpointer(config) as cp:
        graph = builder.compile(checkpointer=cp.saver)
"""

from shared.agent.memory.base import Memory
from shared.agent.memory.checkpointers import (
    CheckpointerConfig,
    GridAsyncPostgresCheckpointer,
    GridPostgresCheckpointer,
    async_checkpointer_context,
    checkpointer_context,
    close_default_async_checkpointer,
    close_default_checkpointer,
    create_checkpointer,
    get_default_async_checkpointer,
    get_default_checkpointer,
)
from shared.agent.memory.conversation import (
    ConversationMemory,
    Message,
    MessageRole,
)
from shared.agent.memory.working import (
    WorkingMemory,
    WorkingMemoryItem,
)

__all__ = [
    # Base memory
    "Memory",
    # Conversation memory
    "ConversationMemory",
    "Message",
    "MessageRole",
    # Working memory
    "WorkingMemory",
    "WorkingMemoryItem",
    # PostgreSQL Checkpointers
    "CheckpointerConfig",
    "GridPostgresCheckpointer",
    "GridAsyncPostgresCheckpointer",
    # Factory functions
    "create_checkpointer",
    "get_default_checkpointer",
    "get_default_async_checkpointer",
    "close_default_checkpointer",
    "close_default_async_checkpointer",
    # Context managers
    "checkpointer_context",
    "async_checkpointer_context",
]
