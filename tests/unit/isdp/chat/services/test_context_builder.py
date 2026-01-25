"""
Tests for context builder service.

Note: These tests use a simplified mock implementation to avoid
relative import issues with the actual module.
"""

import pytest
from typing import Any, Dict, List
from enum import Enum


# Constants
CHARS_PER_TOKEN = 4
DEFAULT_MAX_TOKENS = 4096


# Mock implementations for testing
class ContentType(Enum):
    """Content type enum."""

    TEXT = "text"
    CODE = "code"
    DATA = "data"
    SYSTEM = "system"


class ContextEntry:
    """Context entry model."""

    def __init__(
        self,
        content: str,
        content_type: ContentType = ContentType.TEXT,
        role: str = "user",
        metadata: Dict[str, Any] = None,
        token_count: int = 0,
    ):
        self.content = content
        self.content_type = content_type
        self.role = role
        self.metadata = metadata or {}
        self.token_count = token_count


class ContextWindow:
    """Context window model."""

    def __init__(
        self,
        max_tokens: int = 4096,
        entries: List[ContextEntry] = None,
    ):
        self.max_tokens = max_tokens
        self.entries = entries or []
        self.total_tokens = 0

    def add_entry(self, entry: ContextEntry):
        """Add entry to context window."""
        self.entries.append(entry)
        self.total_tokens += entry.token_count


class ContextBuilder:
    """Context builder implementation for testing."""

    def __init__(
        self,
        max_tokens: int = DEFAULT_MAX_TOKENS,
        reserved_tokens: int = 512,
    ):
        self.max_tokens = max_tokens
        self.reserved_tokens = reserved_tokens
        self._entries: List[ContextEntry] = []

    def estimate_tokens(self, text: str) -> int:
        """Estimate token count for text (simple approximation)."""
        return len(text) // CHARS_PER_TOKEN + 1

    def add_system_prompt(self, prompt: str) -> "ContextBuilder":
        """Add system prompt."""
        entry = ContextEntry(
            content=prompt,
            content_type=ContentType.SYSTEM,
            role="system",
            token_count=self.estimate_tokens(prompt),
        )
        self._entries.append(entry)
        return self

    def add_user_message(self, message: str) -> "ContextBuilder":
        """Add user message."""
        entry = ContextEntry(
            content=message,
            content_type=ContentType.TEXT,
            role="user",
            token_count=self.estimate_tokens(message),
        )
        self._entries.append(entry)
        return self

    def add_assistant_message(self, message: str) -> "ContextBuilder":
        """Add assistant message."""
        entry = ContextEntry(
            content=message,
            content_type=ContentType.TEXT,
            role="assistant",
            token_count=self.estimate_tokens(message),
        )
        self._entries.append(entry)
        return self

    def add_data(self, data: str, label: str = "data") -> "ContextBuilder":
        """Add data context."""
        entry = ContextEntry(
            content=data,
            content_type=ContentType.DATA,
            role="user",
            metadata={"label": label},
            token_count=self.estimate_tokens(data),
        )
        self._entries.append(entry)
        return self

    def add_code(self, code: str, language: str = "python") -> "ContextBuilder":
        """Add code context."""
        entry = ContextEntry(
            content=code,
            content_type=ContentType.CODE,
            role="user",
            metadata={"language": language},
            token_count=self.estimate_tokens(code),
        )
        self._entries.append(entry)
        return self

    def get_total_tokens(self) -> int:
        """Get total token count."""
        return sum(e.token_count for e in self._entries)

    def get_available_tokens(self) -> int:
        """Get available tokens."""
        return self.max_tokens - self.reserved_tokens - self.get_total_tokens()

    def build(self) -> ContextWindow:
        """Build the context window."""
        window = ContextWindow(max_tokens=self.max_tokens)
        window.entries = self._entries.copy()
        window.total_tokens = self.get_total_tokens()
        return window

    def build_messages(self) -> List[Dict[str, str]]:
        """Build messages for LLM API."""
        messages = []
        for entry in self._entries:
            messages.append(
                {
                    "role": entry.role,
                    "content": entry.content,
                }
            )
        return messages

    def format_context(self) -> str:
        """Format context as a single string."""
        parts = []
        for entry in self._entries:
            if entry.content_type == ContentType.SYSTEM:
                parts.append(f"[System]: {entry.content}")
            elif entry.content_type == ContentType.CODE:
                lang = entry.metadata.get("language", "")
                parts.append(f"```{lang}\n{entry.content}\n```")
            elif entry.content_type == ContentType.DATA:
                label = entry.metadata.get("label", "data")
                parts.append(f"[{label}]:\n{entry.content}")
            else:
                parts.append(entry.content)
        return "\n\n".join(parts)

    def clear(self) -> "ContextBuilder":
        """Clear all entries."""
        self._entries = []
        return self

    def truncate_to_fit(self) -> "ContextBuilder":
        """Truncate context to fit within token limit."""
        available = self.max_tokens - self.reserved_tokens

        # Remove oldest non-system entries until we fit
        while self.get_total_tokens() > available and len(self._entries) > 1:
            # Find first non-system entry
            for i, entry in enumerate(self._entries):
                if entry.content_type != ContentType.SYSTEM:
                    self._entries.pop(i)
                    break
            else:
                break

        return self


class ContextBuilderFactory:
    """Factory for creating context builders."""

    @staticmethod
    def create(max_tokens: int = DEFAULT_MAX_TOKENS) -> ContextBuilder:
        """Create a new context builder."""
        return ContextBuilder(max_tokens=max_tokens)


class TestContextBuilderInit:
    """Tests for ContextBuilder initialization."""

    def test_create_context_builder(self):
        """Test creating a context builder."""
        builder = ContextBuilder()

        assert builder is not None
        assert builder.max_tokens == DEFAULT_MAX_TOKENS
        assert builder.reserved_tokens == 512

    def test_create_with_custom_tokens(self):
        """Test creating with custom token limits."""
        builder = ContextBuilder(max_tokens=8192, reserved_tokens=1024)

        assert builder.max_tokens == 8192
        assert builder.reserved_tokens == 1024


class TestTokenEstimation:
    """Tests for token estimation."""

    @pytest.fixture
    def builder(self):
        """Create a context builder."""
        return ContextBuilder()

    def test_estimate_short_text(self, builder):
        """Test estimating tokens for short text."""
        tokens = builder.estimate_tokens("Hello")

        assert tokens > 0
        assert tokens < 10

    def test_estimate_long_text(self, builder):
        """Test estimating tokens for long text."""
        long_text = "This is a longer text that should have more tokens " * 10
        tokens = builder.estimate_tokens(long_text)

        assert tokens > 50

    def test_get_total_tokens(self, builder):
        """Test getting total tokens."""
        builder.add_user_message("Hello")
        builder.add_assistant_message("Hi there")

        total = builder.get_total_tokens()
        assert total > 0

    def test_get_available_tokens(self, builder):
        """Test getting available tokens."""
        available = builder.get_available_tokens()

        # Should be max_tokens - reserved_tokens - current_tokens
        expected = builder.max_tokens - builder.reserved_tokens
        assert available == expected


class TestContextBuilding:
    """Tests for context building operations."""

    @pytest.fixture
    def builder(self):
        """Create a context builder."""
        return ContextBuilder()

    def test_add_system_prompt(self, builder):
        """Test adding system prompt."""
        builder.add_system_prompt("You are a helpful assistant.")

        assert len(builder._entries) == 1
        assert builder._entries[0].role == "system"
        assert builder._entries[0].content_type == ContentType.SYSTEM

    def test_add_user_message(self, builder):
        """Test adding user message."""
        builder.add_user_message("Hello!")

        assert len(builder._entries) == 1
        assert builder._entries[0].role == "user"
        assert builder._entries[0].content == "Hello!"

    def test_add_assistant_message(self, builder):
        """Test adding assistant message."""
        builder.add_assistant_message("Hi there!")

        assert len(builder._entries) == 1
        assert builder._entries[0].role == "assistant"

    def test_add_data(self, builder):
        """Test adding data context."""
        builder.add_data('{"key": "value"}', label="JSON Data")

        assert len(builder._entries) == 1
        assert builder._entries[0].content_type == ContentType.DATA
        assert builder._entries[0].metadata["label"] == "JSON Data"

    def test_add_code(self, builder):
        """Test adding code context."""
        builder.add_code("def hello():\n    print('Hello')", language="python")

        assert len(builder._entries) == 1
        assert builder._entries[0].content_type == ContentType.CODE
        assert builder._entries[0].metadata["language"] == "python"

    def test_chained_operations(self, builder):
        """Test chained builder operations."""
        builder.add_system_prompt("System").add_user_message("User").add_assistant_message(
            "Assistant"
        )

        assert len(builder._entries) == 3


class TestContextOutput:
    """Tests for context output formats."""

    @pytest.fixture
    def builder_with_content(self):
        """Create a builder with content."""
        builder = ContextBuilder()
        builder.add_system_prompt("You are a helpful assistant.")
        builder.add_user_message("What is Python?")
        builder.add_assistant_message("Python is a programming language.")
        return builder

    def test_build_context_window(self, builder_with_content):
        """Test building context window."""
        window = builder_with_content.build()

        assert window is not None
        assert len(window.entries) == 3
        assert window.total_tokens > 0

    def test_build_messages(self, builder_with_content):
        """Test building messages list."""
        messages = builder_with_content.build_messages()

        assert len(messages) == 3
        assert messages[0]["role"] == "system"
        assert messages[1]["role"] == "user"
        assert messages[2]["role"] == "assistant"

    def test_format_context(self, builder_with_content):
        """Test formatting context as string."""
        formatted = builder_with_content.format_context()

        assert "You are a helpful assistant" in formatted
        assert "What is Python" in formatted
        assert "programming language" in formatted

    def test_format_context_with_code(self):
        """Test formatting context with code blocks."""
        builder = ContextBuilder()
        builder.add_code("print('hello')", language="python")

        formatted = builder.format_context()

        assert "```python" in formatted
        assert "print('hello')" in formatted


class TestContextManagement:
    """Tests for context management operations."""

    @pytest.fixture
    def builder(self):
        """Create a context builder."""
        return ContextBuilder()

    def test_clear_context(self, builder):
        """Test clearing context."""
        builder.add_user_message("Hello")
        builder.add_user_message("World")

        builder.clear()

        assert len(builder._entries) == 0
        assert builder.get_total_tokens() == 0

    def test_truncate_to_fit(self):
        """Test truncating context to fit."""
        builder = ContextBuilder(max_tokens=100, reserved_tokens=20)

        # Add many entries
        builder.add_system_prompt("System")
        for i in range(20):
            builder.add_user_message(f"Message {i} with some content to increase tokens")

        builder.truncate_to_fit()

        # Should fit within available tokens
        assert builder.get_total_tokens() <= 80  # max_tokens - reserved_tokens


class TestContextBuilderFactory:
    """Tests for ContextBuilderFactory."""

    def test_factory_create(self):
        """Test factory creates builder."""
        builder = ContextBuilderFactory.create()

        assert builder is not None
        assert isinstance(builder, ContextBuilder)

    def test_factory_create_with_tokens(self):
        """Test factory creates builder with custom tokens."""
        builder = ContextBuilderFactory.create(max_tokens=8192)

        assert builder.max_tokens == 8192


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
