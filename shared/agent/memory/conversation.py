"""Conversation Memory for Grid AutoPilot agents.

This module provides conversation history management
for multi-turn agent interactions.
"""

from datetime import datetime
from enum import Enum
from typing import Any, Iterator, Optional

from pydantic import BaseModel, Field

from shared.agent.memory.base import Memory


class MessageRole(str, Enum):
    """Role of a message in conversation."""

    SYSTEM = "system"
    USER = "user"
    ASSISTANT = "assistant"
    TOOL = "tool"
    FUNCTION = "function"


class Message(BaseModel):
    """A message in the conversation.

    Attributes:
        role: Role of the message sender.
        content: Message content.
        name: Optional name (for tool/function messages).
        tool_call_id: Optional tool call ID.
        tool_calls: Optional list of tool calls.
        metadata: Additional metadata.
        created_at: Message timestamp.
    """

    role: MessageRole = Field(description="Message role")
    content: str = Field(description="Message content")
    name: Optional[str] = Field(default=None, description="Sender name")
    tool_call_id: Optional[str] = Field(
        default=None,
        description="Tool call ID for tool responses"
    )
    tool_calls: Optional[list[dict[str, Any]]] = Field(
        default=None,
        description="Tool calls made by assistant"
    )
    metadata: dict[str, Any] = Field(
        default_factory=dict,
        description="Additional metadata"
    )
    created_at: datetime = Field(
        default_factory=datetime.now,
        description="Message timestamp"
    )

    def to_openai_format(self) -> dict[str, Any]:
        """Convert to OpenAI message format.

        Returns:
            Dictionary in OpenAI API format.
        """
        msg: dict[str, Any] = {
            "role": self.role.value,
            "content": self.content,
        }

        if self.name:
            msg["name"] = self.name

        if self.tool_call_id:
            msg["tool_call_id"] = self.tool_call_id

        if self.tool_calls:
            msg["tool_calls"] = self.tool_calls

        return msg

    def to_anthropic_format(self) -> dict[str, Any]:
        """Convert to Anthropic message format.

        Returns:
            Dictionary in Anthropic API format.
        """
        # Anthropic uses "user" and "assistant" roles
        role = self.role.value
        if role == "system":
            # System messages handled separately in Anthropic
            role = "user"
        elif role in ["tool", "function"]:
            role = "user"

        return {
            "role": role,
            "content": self.content,
        }


class ConversationMemory(Memory[Message]):
    """Memory for storing conversation history.

    Manages a list of messages with support for:
    - Adding messages with different roles
    - Retrieving conversation history
    - Truncating to fit token limits
    - Searching conversation history

    Example:
        memory = ConversationMemory(max_messages=100)
        memory.add_message("user", "What's the weather?")
        memory.add_message("assistant", "I'll check that for you.")
        memory.add_tool_message("weather", "Sunny, 72F")

        # Get recent messages
        recent = memory.get_messages(limit=10)

        # Format for LLM API
        openai_messages = memory.to_openai_messages()
    """

    def __init__(
        self,
        max_messages: Optional[int] = None,
        system_message: Optional[str] = None,
    ):
        """Initialize conversation memory.

        Args:
            max_messages: Maximum messages to store.
            system_message: Optional system message to prepend.
        """
        super().__init__(name="conversation", max_items=max_messages)
        self._messages: list[Message] = []
        self._system_message = system_message

        if system_message:
            self.add_message(MessageRole.SYSTEM, system_message)

    def store(
        self,
        key: str,
        value: Message,
        metadata: Optional[dict[str, Any]] = None
    ) -> None:
        """Store a message (key is ignored, uses append).

        Args:
            key: Ignored for conversation memory.
            value: Message to store.
            metadata: Optional metadata (merged with message metadata).
        """
        if metadata:
            value.metadata.update(metadata)
        self._messages.append(value)
        self._enforce_limit()

    def retrieve(self, key: str) -> Optional[Message]:
        """Retrieve a message by index or tool_call_id.

        Args:
            key: Message index (as string) or tool_call_id.

        Returns:
            Message if found, None otherwise.
        """
        # Try as index
        try:
            idx = int(key)
            if 0 <= idx < len(self._messages):
                return self._messages[idx]
        except ValueError:
            pass

        # Try as tool_call_id
        for msg in self._messages:
            if msg.tool_call_id == key:
                return msg

        return None

    def clear(self) -> None:
        """Clear all messages except system message."""
        if self._system_message:
            self._messages = [self._messages[0]] if self._messages else []
        else:
            self._messages = []

    def delete(self, key: str) -> bool:
        """Delete a message by index.

        Args:
            key: Message index as string.

        Returns:
            True if deleted, False otherwise.
        """
        try:
            idx = int(key)
            if 0 <= idx < len(self._messages):
                del self._messages[idx]
                return True
        except ValueError:
            pass
        return False

    def size(self) -> int:
        """Get the number of messages."""
        return len(self._messages)

    def add_message(
        self,
        role: MessageRole | str,
        content: str,
        name: Optional[str] = None,
        tool_call_id: Optional[str] = None,
        tool_calls: Optional[list[dict[str, Any]]] = None,
        metadata: Optional[dict[str, Any]] = None,
    ) -> Message:
        """Add a message to the conversation.

        Args:
            role: Message role.
            content: Message content.
            name: Optional sender name.
            tool_call_id: Optional tool call ID.
            tool_calls: Optional tool calls.
            metadata: Optional metadata.

        Returns:
            The created message.
        """
        if isinstance(role, str):
            role = MessageRole(role)

        message = Message(
            role=role,
            content=content,
            name=name,
            tool_call_id=tool_call_id,
            tool_calls=tool_calls,
            metadata=metadata or {},
        )
        self._messages.append(message)
        self._enforce_limit()
        return message

    def add_user_message(
        self,
        content: str,
        metadata: Optional[dict[str, Any]] = None
    ) -> Message:
        """Add a user message.

        Args:
            content: Message content.
            metadata: Optional metadata.

        Returns:
            The created message.
        """
        return self.add_message(MessageRole.USER, content, metadata=metadata)

    def add_assistant_message(
        self,
        content: str,
        tool_calls: Optional[list[dict[str, Any]]] = None,
        metadata: Optional[dict[str, Any]] = None
    ) -> Message:
        """Add an assistant message.

        Args:
            content: Message content.
            tool_calls: Optional tool calls.
            metadata: Optional metadata.

        Returns:
            The created message.
        """
        return self.add_message(
            MessageRole.ASSISTANT,
            content,
            tool_calls=tool_calls,
            metadata=metadata
        )

    def add_tool_message(
        self,
        name: str,
        content: str,
        tool_call_id: Optional[str] = None,
        metadata: Optional[dict[str, Any]] = None
    ) -> Message:
        """Add a tool response message.

        Args:
            name: Tool name.
            content: Tool response content.
            tool_call_id: Tool call ID.
            metadata: Optional metadata.

        Returns:
            The created message.
        """
        return self.add_message(
            MessageRole.TOOL,
            content,
            name=name,
            tool_call_id=tool_call_id,
            metadata=metadata
        )

    def add_system_message(
        self,
        content: str,
        metadata: Optional[dict[str, Any]] = None
    ) -> Message:
        """Add a system message.

        Args:
            content: Message content.
            metadata: Optional metadata.

        Returns:
            The created message.
        """
        return self.add_message(MessageRole.SYSTEM, content, metadata=metadata)

    def get_messages(
        self,
        limit: Optional[int] = None,
        role: Optional[MessageRole] = None,
        include_system: bool = True,
    ) -> list[Message]:
        """Get messages from conversation.

        Args:
            limit: Maximum messages to return (from end).
            role: Filter by role.
            include_system: Whether to include system messages.

        Returns:
            List of messages.
        """
        messages = self._messages

        if not include_system:
            messages = [m for m in messages if m.role != MessageRole.SYSTEM]

        if role:
            messages = [m for m in messages if m.role == role]

        if limit and len(messages) > limit:
            # Keep system message if present
            if include_system and self._system_message and messages:
                system_msgs = [m for m in messages if m.role == MessageRole.SYSTEM]
                other_msgs = [m for m in messages if m.role != MessageRole.SYSTEM]
                return system_msgs + other_msgs[-(limit - len(system_msgs)):]
            return messages[-limit:]

        return messages

    def get_last_message(
        self,
        role: Optional[MessageRole] = None
    ) -> Optional[Message]:
        """Get the last message.

        Args:
            role: Optional role filter.

        Returns:
            Last message, or None if empty.
        """
        messages = self.get_messages(role=role)
        return messages[-1] if messages else None

    def to_openai_messages(
        self,
        limit: Optional[int] = None
    ) -> list[dict[str, Any]]:
        """Convert to OpenAI API message format.

        Args:
            limit: Maximum messages to include.

        Returns:
            List of messages in OpenAI format.
        """
        messages = self.get_messages(limit=limit)
        return [m.to_openai_format() for m in messages]

    def to_anthropic_messages(
        self,
        limit: Optional[int] = None
    ) -> tuple[Optional[str], list[dict[str, Any]]]:
        """Convert to Anthropic API message format.

        Args:
            limit: Maximum messages to include.

        Returns:
            Tuple of (system_message, messages).
        """
        messages = self.get_messages(limit=limit, include_system=False)
        return self._system_message, [m.to_anthropic_format() for m in messages]

    def search(self, query: str, limit: int = 10) -> list[Message]:
        """Search messages by content.

        Args:
            query: Search query (simple substring match).
            limit: Maximum results.

        Returns:
            Matching messages.
        """
        query_lower = query.lower()
        matches = [
            m for m in self._messages
            if query_lower in m.content.lower()
        ]
        return matches[:limit]

    def prune(self, keep_count: Optional[int] = None) -> int:
        """Remove old messages.

        Args:
            keep_count: Number of recent messages to keep.

        Returns:
            Number of messages removed.
        """
        if keep_count is None:
            keep_count = self.max_items or len(self._messages)

        original_count = len(self._messages)
        if len(self._messages) > keep_count:
            # Always keep system messages
            system_msgs = [m for m in self._messages if m.role == MessageRole.SYSTEM]
            other_msgs = [m for m in self._messages if m.role != MessageRole.SYSTEM]
            keep_other = keep_count - len(system_msgs)
            self._messages = system_msgs + other_msgs[-keep_other:]

        return original_count - len(self._messages)

    def _enforce_limit(self) -> None:
        """Enforce the max_messages limit."""
        if self.max_items and len(self._messages) > self.max_items:
            self.prune(self.max_items)

    def __iter__(self) -> Iterator[Message]:
        """Iterate over messages."""
        return iter(self._messages)

    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary representation."""
        base = super().to_dict()
        base["messages"] = [
            {
                "role": m.role.value,
                "content": m.content[:100] + "..." if len(m.content) > 100 else m.content,
                "created_at": m.created_at.isoformat(),
            }
            for m in self._messages
        ]
        return base
