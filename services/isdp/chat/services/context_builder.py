"""
Context Builder Service

Dynamically constructs context windows for LLM calls by assembling
recent messages, session memories, and project preferences.
"""

import logging
from typing import Any, Dict, List, Optional

from ..models.memory import (
    ContextWindow,
    MemoryCategory,
    MemoryEntry,
    MemoryType,
)
from .memory_manager import MemoryManager

logger = logging.getLogger(__name__)


# Token estimation constants (rough estimates)
CHARS_PER_TOKEN = 4  # Average characters per token for Chinese/English mix
DEFAULT_MAX_TOKENS = 8000  # Default context window size


class ContextBuilder:
    """
    Builds optimized context windows for LLM inference.

    Features:
    - Last N messages inclusion
    - Related memory retrieval
    - Project preference injection
    - Intelligent truncation by token limit
    - Priority-based content selection
    """

    def __init__(
        self,
        memory_manager: MemoryManager,
        max_tokens: int = DEFAULT_MAX_TOKENS,
        message_history_limit: int = 20,
    ):
        """
        Initialize ContextBuilder.

        Args:
            memory_manager: MemoryManager instance for memory retrieval
            max_tokens: Maximum tokens for context window
            message_history_limit: Maximum number of recent messages to include
        """
        self.memory_manager = memory_manager
        self.max_tokens = max_tokens
        self.message_history_limit = message_history_limit

    def _estimate_tokens(self, text: str) -> int:
        """Estimate token count for text."""
        return len(text) // CHARS_PER_TOKEN + 1

    def _estimate_entry_tokens(self, entry: MemoryEntry) -> int:
        """Estimate tokens for a memory entry."""
        tokens = self._estimate_tokens(entry.key)
        if isinstance(entry.value, str):
            tokens += self._estimate_tokens(entry.value)
        elif isinstance(entry.value, dict):
            tokens += self._estimate_tokens(str(entry.value))
        return tokens

    def _estimate_message_tokens(self, message: Dict[str, Any]) -> int:
        """Estimate tokens for a chat message."""
        tokens = 4  # Message overhead
        if "content" in message:
            tokens += self._estimate_tokens(str(message["content"]))
        if "role" in message:
            tokens += 2
        return tokens

    async def build_context(
        self,
        session_id: str,
        user_id: str,
        query: str,
        messages: Optional[List[Dict[str, Any]]] = None,
        project_id: Optional[str] = None,
        include_memories: bool = True,
        memory_limit: int = 10,
    ) -> ContextWindow:
        """
        Build a context window for LLM inference.

        Strategy:
        1. Reserve space for query and system prompt
        2. Include most recent N messages
        3. Search and include related memories
        4. Include project preferences if available
        5. Truncate if exceeding token limit

        Args:
            session_id: Current session ID
            user_id: Current user ID
            query: Current user query
            messages: Recent conversation messages
            project_id: Optional project ID for project memories
            include_memories: Whether to include memory context
            memory_limit: Maximum memory entries to include

        Returns:
            Assembled context window
        """
        context = ContextWindow(session_id=session_id)
        token_budget = self.max_tokens
        truncated = False

        # Reserve space for query (estimate)
        query_tokens = self._estimate_tokens(query) + 10
        token_budget -= query_tokens

        # 1. Include recent messages (priority 1)
        if messages:
            included_messages = []
            for msg in messages[-self.message_history_limit :]:
                msg_tokens = self._estimate_message_tokens(msg)
                if token_budget >= msg_tokens:
                    included_messages.append(msg)
                    token_budget -= msg_tokens
                else:
                    truncated = True
                    break
            context.messages = included_messages

        if not include_memories:
            context.total_tokens = self.max_tokens - token_budget
            context.truncated = truncated
            return context

        # 2. Search related session memories (priority 2)
        session_memories = await self.memory_manager.search_related_memory(
            query=query,
            session_id=session_id,
            limit=memory_limit,
        )

        for result in session_memories:
            entry_tokens = self._estimate_entry_tokens(result.entry)
            if token_budget >= entry_tokens:
                context.session_memories.append(result.entry)
                token_budget -= entry_tokens
            else:
                truncated = True
                break

        # 3. Include project preferences (priority 3)
        if project_id:
            project = await self.memory_manager.get_project(project_id)
            if project:
                # Add preferences as memory entries
                for key, value in list(project.preferences.items())[:5]:
                    entry = MemoryEntry(
                        id=f"pref_{key}",
                        memory_type=MemoryType.PROJECT,
                        category=MemoryCategory.PREFERENCE,
                        key=key,
                        value=value,
                        project_id=project_id,
                    )
                    entry_tokens = self._estimate_entry_tokens(entry)
                    if token_budget >= entry_tokens:
                        context.project_memories.append(entry)
                        token_budget -= entry_tokens
                    else:
                        truncated = True
                        break

                # Add relevant policies
                for key, value in list(project.policies.items())[:3]:
                    entry = MemoryEntry(
                        id=f"policy_{key}",
                        memory_type=MemoryType.PROJECT,
                        category=MemoryCategory.POLICY,
                        key=key,
                        value=value,
                        project_id=project_id,
                    )
                    entry_tokens = self._estimate_entry_tokens(entry)
                    if token_budget >= entry_tokens:
                        context.project_memories.append(entry)
                        token_budget -= entry_tokens
                    else:
                        truncated = True
                        break

        context.total_tokens = self.max_tokens - token_budget
        context.truncated = truncated
        context.metadata = {
            "query": query,
            "message_count": len(context.messages),
            "session_memory_count": len(context.session_memories),
            "project_memory_count": len(context.project_memories),
        }

        return context

    def format_context_for_llm(
        self,
        context: ContextWindow,
        include_system_prefix: bool = True,
    ) -> str:
        """
        Format context window into a string for LLM prompt.

        Args:
            context: Assembled context window
            include_system_prefix: Whether to include system instruction prefix

        Returns:
            Formatted context string
        """
        parts = []

        # System prefix with context
        if include_system_prefix and (
            context.session_memories or context.project_memories
        ):
            parts.append("## Relevant Context\n")

            # Session memories
            if context.session_memories:
                parts.append("### Session Context")
                for entry in context.session_memories:
                    parts.append(f"- {entry.key}: {entry.value}")
                parts.append("")

            # Project memories
            if context.project_memories:
                parts.append("### Project Preferences")
                for entry in context.project_memories:
                    if entry.category == MemoryCategory.PREFERENCE:
                        parts.append(f"- {entry.key}: {entry.value}")
                parts.append("")

                policies = [
                    e for e in context.project_memories
                    if e.category == MemoryCategory.POLICY
                ]
                if policies:
                    parts.append("### Policies")
                    for entry in policies:
                        parts.append(f"- {entry.key}: {entry.value}")
                    parts.append("")

        return "\n".join(parts)

    async def build_and_format(
        self,
        session_id: str,
        user_id: str,
        query: str,
        messages: Optional[List[Dict[str, Any]]] = None,
        project_id: Optional[str] = None,
    ) -> tuple[ContextWindow, str]:
        """
        Build context and format it in one call.

        Returns:
            Tuple of (context_window, formatted_string)
        """
        context = await self.build_context(
            session_id=session_id,
            user_id=user_id,
            query=query,
            messages=messages,
            project_id=project_id,
        )
        formatted = self.format_context_for_llm(context)
        return context, formatted


class ContextBuilderFactory:
    """Factory for creating ContextBuilder instances with different configurations."""

    @staticmethod
    def create_for_cruise(memory_manager: MemoryManager) -> ContextBuilder:
        """Create context builder optimized for cruise operations."""
        return ContextBuilder(
            memory_manager=memory_manager,
            max_tokens=8000,
            message_history_limit=10,
        )

    @staticmethod
    def create_for_diagnosis(memory_manager: MemoryManager) -> ContextBuilder:
        """Create context builder optimized for diagnosis operations."""
        return ContextBuilder(
            memory_manager=memory_manager,
            max_tokens=12000,  # Larger context for diagnostic info
            message_history_limit=5,  # Less chat history, more diagnostic data
        )

    @staticmethod
    def create_for_chat(memory_manager: MemoryManager) -> ContextBuilder:
        """Create context builder for general chat interactions."""
        return ContextBuilder(
            memory_manager=memory_manager,
            max_tokens=6000,
            message_history_limit=20,  # More chat history for conversational context
        )
