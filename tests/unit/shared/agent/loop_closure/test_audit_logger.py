# -*- coding: utf-8 -*-
"""
Unit tests for AuditLogger.

Tests cover:
- Call logging with trace propagation
- Input/output truncation
- PII masking
- Session and trace queries
"""

import pytest
import sys
from pathlib import Path

# Add shared module path
sys.path.insert(0, str((Path(__file__).parents[6] / "shared").resolve()))

from agent.loop_closure.audit_logger import (
    AuditLogger,
    AuditLogEntry,
)


class TestAuditLogEntry:
    """Tests for AuditLogEntry dataclass."""

    def test_default_values(self):
        """Should have sensible defaults."""
        entry = AuditLogEntry()
        assert entry.status == "started"
        assert entry.session_id == ""
        assert entry.ended_at is None

    def test_complete_success(self):
        """complete should set status and timestamps."""
        entry = AuditLogEntry(session_id="test", agent_name="supervisor")
        entry.complete(output={"result": "done"})

        assert entry.status == "completed"
        assert entry.ended_at is not None
        assert entry.duration_ms is not None
        assert entry.error_message is None

    def test_complete_failure(self):
        """complete should capture error details."""
        entry = AuditLogEntry(session_id="test", agent_name="supervisor")
        entry.complete(error=ValueError("Something failed"))

        assert entry.status == "failed"
        assert "Something failed" in entry.error_message

    def test_to_dict(self):
        """to_dict should serialize all fields."""
        entry = AuditLogEntry(
            session_id="sess-1",
            trace_id="trace-1",
            agent_name="deep_research",
            operation="invoke",
            input_summary="test input",
        )
        entry.complete(output="test output")

        data = entry.to_dict()

        assert data["session_id"] == "sess-1"
        assert data["trace_id"] == "trace-1"
        assert data["agent_name"] == "deep_research"
        assert data["status"] == "completed"
        assert data["duration_ms"] is not None


class TestTruncateSummary:
    """Tests for truncate_summary static method."""

    def test_short_text_unchanged(self):
        """Short text should not be truncated."""
        text = "Short text"
        result = AuditLogger.truncate_summary(text, max_length=500)
        assert result == text

    def test_long_text_truncated(self):
        """Long text should be truncated with ellipsis."""
        text = "A" * 600
        result = AuditLogger.truncate_summary(text, max_length=500)

        assert len(result) == 500
        assert result.endswith("...")

    def test_custom_max_length(self):
        """Should respect custom max length."""
        text = "A" * 100
        result = AuditLogger.truncate_summary(text, max_length=50)

        assert len(result) == 50


class TestMaskSensitiveData:
    """Tests for mask_sensitive_data static method."""

    def test_mask_phone_number(self):
        """Should mask Chinese phone numbers."""
        text = "Contact: 13812345678 for support"
        result = AuditLogger.mask_sensitive_data(text)

        assert "13812345678" not in result
        assert "[PHONE]" in result

    def test_mask_email(self):
        """Should mask email addresses."""
        text = "Send to user@example.com"
        result = AuditLogger.mask_sensitive_data(text)

        assert "user@example.com" not in result
        assert "[EMAIL]" in result

    def test_mask_jwt_token(self):
        """Should mask JWT tokens."""
        text = "Bearer eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiJ0ZXN0In0.dummysignature"
        result = AuditLogger.mask_sensitive_data(text)

        assert "eyJ" not in result
        assert "[JWT_TOKEN]" in result

    def test_mask_password_in_json(self):
        """Should mask password fields in JSON-like strings."""
        text = '{"username": "test", "password": "secret123"}'
        result = AuditLogger.mask_sensitive_data(text)

        assert "secret123" not in result
        assert "[MASKED]" in result

    def test_preserves_safe_text(self):
        """Should not modify text without sensitive data."""
        text = "This is a normal log message about system status"
        result = AuditLogger.mask_sensitive_data(text)

        assert result == text


class TestAuditLogger:
    """Tests for AuditLogger class."""

    @pytest.fixture
    def logger(self):
        """Create an audit logger without repository."""
        return AuditLogger(repository=None, mask_pii=True)

    @pytest.mark.asyncio
    async def test_log_agent_call(self, logger):
        """Should create audit entry for agent call."""
        entry = await logger.log_agent_call(
            session_id="sess-1",
            agent_name="supervisor",
            operation="invoke",
            input_data={"message": "Test input"},
        )

        assert entry.session_id == "sess-1"
        assert entry.agent_name == "supervisor"
        assert entry.operation == "invoke"
        assert entry.status == "started"
        assert entry.trace_id  # Should be auto-generated

    @pytest.mark.asyncio
    async def test_log_agent_call_with_trace(self, logger):
        """Should use provided trace ID."""
        entry = await logger.log_agent_call(
            session_id="sess-1",
            agent_name="supervisor",
            trace_id="custom-trace-123",
        )

        assert entry.trace_id == "custom-trace-123"

    @pytest.mark.asyncio
    async def test_complete_call(self, logger):
        """Should complete audit entry with output."""
        entry = await logger.log_agent_call(
            session_id="sess-1",
            agent_name="supervisor",
        )

        completed = await logger.complete_call(
            entry_id=entry.id,
            output_data={"result": "Success"},
        )

        assert completed.status == "completed"
        assert "Success" in completed.output_summary

    @pytest.mark.asyncio
    async def test_complete_call_with_error(self, logger):
        """Should complete audit entry with error."""
        entry = await logger.log_agent_call(
            session_id="sess-1",
            agent_name="supervisor",
        )

        completed = await logger.complete_call(
            entry_id=entry.id,
            error=ValueError("Test error"),
        )

        assert completed.status == "failed"
        assert "Test error" in completed.error_message

    @pytest.mark.asyncio
    async def test_complete_call_not_found(self, logger):
        """Should return None for unknown entry ID."""
        result = await logger.complete_call(
            entry_id="nonexistent-id",
            output_data={"result": "test"},
        )

        assert result is None

    @pytest.mark.asyncio
    async def test_query_by_session(self, logger):
        """Should query entries by session ID."""
        # Create entries for different sessions
        await logger.log_agent_call(session_id="sess-1", agent_name="a")
        await logger.log_agent_call(session_id="sess-1", agent_name="b")
        await logger.log_agent_call(session_id="sess-2", agent_name="c")

        entries = await logger.query_by_session("sess-1")

        assert len(entries) == 2
        assert all(e.session_id == "sess-1" for e in entries)

    @pytest.mark.asyncio
    async def test_query_by_trace(self, logger):
        """Should query entries by trace ID."""
        trace_id = "shared-trace-123"

        await logger.log_agent_call(
            session_id="sess-1",
            agent_name="supervisor",
            trace_id=trace_id,
        )
        await logger.log_agent_call(
            session_id="sess-1",
            agent_name="deep_research",
            trace_id=trace_id,
            parent_span_id="parent-span",
        )

        entries = await logger.query_by_trace(trace_id)

        assert len(entries) == 2
        assert all(e.trace_id == trace_id for e in entries)

    @pytest.mark.asyncio
    async def test_get_call_chain(self, logger):
        """Should build call chain tree."""
        trace_id = "chain-trace"

        root = await logger.log_agent_call(
            session_id="sess-1",
            agent_name="supervisor",
            trace_id=trace_id,
        )

        await logger.log_agent_call(
            session_id="sess-1",
            agent_name="deep_research",
            trace_id=trace_id,
            parent_span_id=root.span_id,
        )

        chain = await logger.get_call_chain(trace_id)

        assert len(chain) >= 1  # At least the root

    @pytest.mark.asyncio
    async def test_pii_masking_in_input(self, logger):
        """Should mask PII in input summary."""
        entry = await logger.log_agent_call(
            session_id="sess-1",
            agent_name="supervisor",
            input_data={"phone": "13812345678", "email": "test@example.com"},
        )

        assert "13812345678" not in entry.input_summary
        assert "test@example.com" not in entry.input_summary

    @pytest.mark.asyncio
    async def test_pii_masking_disabled(self):
        """Should not mask PII when disabled."""
        logger = AuditLogger(repository=None, mask_pii=False)

        entry = await logger.log_agent_call(
            session_id="sess-1",
            agent_name="supervisor",
            input_data={"phone": "13812345678"},
        )

        assert "13812345678" in entry.input_summary

    @pytest.mark.asyncio
    async def test_input_truncation(self, logger):
        """Should truncate long input summaries."""
        long_input = "A" * 1000
        entry = await logger.log_agent_call(
            session_id="sess-1",
            agent_name="supervisor",
            input_data=long_input,
        )

        assert len(entry.input_summary) <= 500
