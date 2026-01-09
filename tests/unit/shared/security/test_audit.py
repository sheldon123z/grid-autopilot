"""
Tests for audit logger module.
"""

import pytest
from datetime import datetime, timedelta

import sys
sys.path.insert(0, '/Users/zhengxiaodong/exps/grid-autopilot/shared')

from security.audit import (
    AuditAction,
    AuditLog,
    AuditQueryParams,
    AuditLogger,
)


class TestAuditAction:
    """Tests for AuditAction enum."""

    def test_action_values(self):
        """Test audit action values."""
        assert AuditAction.TOOL_INVOKE.value == "tool_invoke"
        assert AuditAction.DECISION_MADE.value == "decision_made"
        assert AuditAction.DISPOSAL_EXECUTE.value == "disposal_execute"

    def test_action_categories(self):
        """Test that actions cover all categories."""
        # Tool actions
        assert AuditAction.TOOL_INVOKE is not None
        assert AuditAction.TOOL_SUCCESS is not None
        assert AuditAction.TOOL_FAILURE is not None

        # Decision actions
        assert AuditAction.DECISION_MADE is not None
        assert AuditAction.APPROVAL_GRANTED is not None

        # Disposal actions
        assert AuditAction.DISPOSAL_RECOMMEND is not None
        assert AuditAction.DISPOSAL_EXECUTE is not None

        # Data actions
        assert AuditAction.DATA_READ is not None
        assert AuditAction.DATA_WRITE is not None


class TestAuditLog:
    """Tests for AuditLog model."""

    def test_create_audit_log(self):
        """Test creating an audit log entry."""
        log = AuditLog(
            action=AuditAction.TOOL_INVOKE,
            user_id="user-001",
        )

        assert log.id is not None
        assert log.timestamp is not None
        assert log.action == AuditAction.TOOL_INVOKE
        assert log.user_id == "user-001"
        assert log.success is True

    def test_audit_log_with_all_fields(self):
        """Test audit log with all fields."""
        log = AuditLog(
            action=AuditAction.TOOL_SUCCESS,
            user_id="user-001",
            session_id="session-001",
            resource_type="tool",
            resource_id="alarm_platform",
            details={"params": {"region": "A"}},
            rationale="Querying alarms for region A",
            result="5 alarms found",
            success=True,
            duration_ms=150,
        )

        assert log.session_id == "session-001"
        assert log.resource_type == "tool"
        assert log.resource_id == "alarm_platform"
        assert log.duration_ms == 150

    def test_audit_log_failure(self):
        """Test audit log for failure."""
        log = AuditLog(
            action=AuditAction.TOOL_FAILURE,
            user_id="user-001",
            success=False,
        )

        assert log.success is False


class TestAuditQueryParams:
    """Tests for AuditQueryParams model."""

    def test_default_params(self):
        """Test default query parameters."""
        params = AuditQueryParams()

        assert params.limit == 100
        assert params.offset == 0
        assert params.user_id is None

    def test_custom_params(self):
        """Test custom query parameters."""
        params = AuditQueryParams(
            user_id="user-001",
            action=AuditAction.TOOL_SUCCESS,
            limit=50,
            offset=10,
        )

        assert params.user_id == "user-001"
        assert params.action == AuditAction.TOOL_SUCCESS
        assert params.limit == 50
        assert params.offset == 10


class TestAuditLogger:
    """Tests for AuditLogger service."""

    @pytest.fixture
    def logger(self):
        """Create an audit logger."""
        return AuditLogger(enable_console_log=False)

    @pytest.mark.asyncio
    async def test_log_basic(self, logger):
        """Test basic logging."""
        entry = await logger.log(
            action=AuditAction.TOOL_INVOKE,
            user_id="user-001",
        )

        assert entry is not None
        assert entry.action == AuditAction.TOOL_INVOKE
        assert entry.user_id == "user-001"

    @pytest.mark.asyncio
    async def test_log_with_details(self, logger):
        """Test logging with details."""
        entry = await logger.log(
            action=AuditAction.TOOL_SUCCESS,
            user_id="user-001",
            session_id="session-001",
            resource_type="tool",
            resource_id="alarm_platform",
            details={"params": {"region": "A"}},
            duration_ms=100,
        )

        assert entry.session_id == "session-001"
        assert entry.resource_type == "tool"
        assert entry.details["params"]["region"] == "A"

    @pytest.mark.asyncio
    async def test_log_tool_invocation_success(self, logger):
        """Test logging successful tool invocation."""
        entry = await logger.log_tool_invocation(
            tool_name="alarm_platform",
            user_id="user-001",
            session_id="session-001",
            input_params={"region": "A"},
            output={"alarms": [1, 2, 3]},
            duration_ms=100,
        )

        assert entry.action == AuditAction.TOOL_SUCCESS
        assert entry.resource_id == "alarm_platform"
        assert entry.success is True

    @pytest.mark.asyncio
    async def test_log_tool_invocation_failure(self, logger):
        """Test logging failed tool invocation."""
        entry = await logger.log_tool_invocation(
            tool_name="alarm_platform",
            user_id="user-001",
            session_id="session-001",
            input_params={"region": "A"},
            error="Connection timeout",
            duration_ms=30000,
        )

        assert entry.action == AuditAction.TOOL_FAILURE
        assert entry.success is False
        assert "Connection timeout" in entry.details["error"]

    @pytest.mark.asyncio
    async def test_log_decision(self, logger):
        """Test logging a decision."""
        entry = await logger.log_decision(
            decision_type="diagnosis",
            user_id="user-001",
            session_id="session-001",
            decision="Transformer insulation failure",
            rationale="Based on alarm patterns and historical data",
            alternatives=["Overheating", "Normal operation"],
            confidence=0.85,
        )

        assert entry.action == AuditAction.DECISION_MADE
        assert entry.resource_id == "diagnosis"
        assert entry.rationale == "Based on alarm patterns and historical data"
        assert entry.details["confidence"] == 0.85

    @pytest.mark.asyncio
    async def test_log_disposal_action(self, logger):
        """Test logging disposal action."""
        entry = await logger.log_disposal_action(
            action_type="execute",
            user_id="user-001",
            session_id="session-001",
            ticket_id="TK-001",
            details={"equipment": "TX-001"},
            rationale="Approved by supervisor",
        )

        assert entry.action == AuditAction.DISPOSAL_EXECUTE
        assert entry.resource_id == "TK-001"


class TestAuditLoggerQuery:
    """Tests for audit log querying."""

    @pytest.fixture
    async def logger_with_data(self):
        """Create a logger with test data."""
        logger = AuditLogger(enable_console_log=False)

        # Add some test logs
        await logger.log(
            action=AuditAction.TOOL_SUCCESS,
            user_id="user-001",
            session_id="session-001",
            resource_type="tool",
            resource_id="alarm_platform",
        )
        await logger.log(
            action=AuditAction.TOOL_FAILURE,
            user_id="user-002",
            session_id="session-002",
            resource_type="tool",
            resource_id="time_series",
            success=False,
        )
        await logger.log(
            action=AuditAction.DECISION_MADE,
            user_id="user-001",
            session_id="session-001",
            resource_type="decision",
            resource_id="diagnosis",
        )

        return logger

    @pytest.mark.asyncio
    async def test_query_all(self, logger_with_data):
        """Test querying all logs."""
        results = await logger_with_data.query(AuditQueryParams())

        assert len(results) == 3

    @pytest.mark.asyncio
    async def test_query_by_user(self, logger_with_data):
        """Test querying by user ID."""
        results = await logger_with_data.query(
            AuditQueryParams(user_id="user-001")
        )

        assert len(results) == 2
        assert all(r.user_id == "user-001" for r in results)

    @pytest.mark.asyncio
    async def test_query_by_action(self, logger_with_data):
        """Test querying by action type."""
        results = await logger_with_data.query(
            AuditQueryParams(action=AuditAction.TOOL_SUCCESS)
        )

        assert len(results) == 1
        assert results[0].action == AuditAction.TOOL_SUCCESS

    @pytest.mark.asyncio
    async def test_query_by_success(self, logger_with_data):
        """Test querying by success status."""
        results = await logger_with_data.query(
            AuditQueryParams(success=False)
        )

        assert len(results) == 1
        assert results[0].success is False

    @pytest.mark.asyncio
    async def test_query_with_limit(self, logger_with_data):
        """Test querying with limit."""
        results = await logger_with_data.query(
            AuditQueryParams(limit=2)
        )

        assert len(results) == 2

    @pytest.mark.asyncio
    async def test_get_audit_trail(self, logger_with_data):
        """Test getting audit trail for resource."""
        results = await logger_with_data.get_audit_trail(
            resource_type="tool",
            resource_id="alarm_platform",
        )

        assert len(results) == 1
        assert results[0].resource_id == "alarm_platform"


class TestAuditLoggerDecisionChain:
    """Tests for decision chain tracking."""

    @pytest.fixture
    def logger(self):
        """Create an audit logger."""
        return AuditLogger(enable_console_log=False)

    @pytest.mark.asyncio
    async def test_get_decision_chain(self, logger):
        """Test getting decision chain."""
        # Create a chain of related audit entries
        entry1 = await logger.log(
            action=AuditAction.TOOL_SUCCESS,
            user_id="user-001",
        )

        entry2 = await logger.log(
            action=AuditAction.DECISION_MADE,
            user_id="user-001",
            parent_audit_id=entry1.id,
        )

        entry3 = await logger.log(
            action=AuditAction.DISPOSAL_RECOMMEND,
            user_id="user-001",
            parent_audit_id=entry2.id,
        )

        chain = await logger.get_decision_chain(entry3.id)

        assert len(chain) == 3
        assert chain[0].id == entry1.id
        assert chain[1].id == entry2.id
        assert chain[2].id == entry3.id


class TestAuditLoggerSanitization:
    """Tests for parameter sanitization."""

    @pytest.fixture
    def logger(self):
        """Create an audit logger."""
        return AuditLogger(enable_console_log=False)

    def test_sanitize_password(self, logger):
        """Test password sanitization."""
        params = {"username": "test", "password": "secret123"}
        sanitized = logger._sanitize_params(params)

        assert sanitized["username"] == "test"
        assert sanitized["password"] == "[REDACTED]"

    def test_sanitize_api_key(self, logger):
        """Test API key sanitization."""
        params = {"api_key": "sk-1234567890"}
        sanitized = logger._sanitize_params(params)

        assert sanitized["api_key"] == "[REDACTED]"

    def test_sanitize_long_value(self, logger):
        """Test truncation of long values."""
        params = {"content": "x" * 2000}
        sanitized = logger._sanitize_params(params)

        assert "TRUNCATED" in sanitized["content"]

    def test_summarize_output(self, logger):
        """Test output summarization."""
        assert logger._summarize_output(None) == "None"
        assert logger._summarize_output("short") == "short"
        assert "..." in logger._summarize_output("x" * 300)
        assert "Dict" in logger._summarize_output({"key": "value"})
        assert "List" in logger._summarize_output([1, 2, 3])


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
