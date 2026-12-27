"""Unit tests for observability module."""

import tempfile
from datetime import datetime, timedelta
from pathlib import Path

import pytest

from shared.observability.audit import (AuditEvent, AuditEventType,
                                        AuditLogger, AuditSeverity)
from shared.observability.metrics import (init_metrics, record_agent_request,
                                          record_llm_tokens, record_tool_call)
from shared.observability.tracing import (AgentSpan, Tracer, _mask_pii,
                                          get_tracer, init_tracing,
                                          trace_agent_execution,
                                          trace_llm_call, trace_tool_call)


class TestTracing:
    """Tests for tracing module."""

    def test_init_tracing(self):
        """Test tracer initialization."""
        tracer = init_tracing(service_name="test-service")

        assert isinstance(tracer, Tracer)
        assert tracer.service_name == "test-service"

    def test_get_tracer(self):
        """Test getting global tracer."""
        tracer = get_tracer()

        assert isinstance(tracer, Tracer)

    def test_start_span(self):
        """Test creating a span."""
        tracer = get_tracer()

        with tracer.start_span("test-span", attributes={"key": "value"}) as span:
            assert isinstance(span, AgentSpan)
            assert span.name == "test-span"
            assert span.attributes["key"] == "value"
            assert span.end_time is None

        assert span.end_time is not None

    def test_nested_spans(self):
        """Test nested span hierarchy."""
        tracer = get_tracer()

        with tracer.start_span("parent") as parent, tracer.start_span("child") as child:
            assert child.context.parent_span_id == parent.context.span_id
            assert child.context.trace_id == parent.context.trace_id

    def test_span_error_handling(self):
        """Test span captures errors."""
        tracer = get_tracer()

        with pytest.raises(ValueError), tracer.start_span("error-span") as span:
            raise ValueError("Test error")

        assert span.status == "ERROR"

    def test_span_add_event(self):
        """Test adding events to span."""
        tracer = get_tracer()

        with tracer.start_span("event-span") as span:
            span.add_event("test-event", {"detail": "info"})

        assert len(span.events) == 1
        assert span.events[0]["name"] == "test-event"

    def test_span_set_attribute(self):
        """Test setting span attributes."""
        tracer = get_tracer()

        with tracer.start_span("attr-span") as span:
            span.set_attribute("new_key", "new_value")

        assert span.attributes["new_key"] == "new_value"

    def test_mask_pii(self):
        """Test PII masking."""
        text = "Contact user@example.com or call 123-456-7890 from IP 192.168.1.1"
        masked = _mask_pii(text)

        assert "[EMAIL]" in masked
        assert "[PHONE]" in masked
        assert "[IP]" in masked
        assert "user@example.com" not in masked


class TestTracingDecorators:
    """Tests for tracing decorators."""

    @pytest.mark.asyncio
    async def test_trace_agent_execution(self):
        """Test agent execution tracing decorator."""

        @trace_agent_execution(phase="test", agent_id="agent-1")
        async def mock_agent_func():
            return {"result": "success"}

        result = await mock_agent_func()

        assert result == {"result": "success"}

    @pytest.mark.asyncio
    async def test_trace_llm_call(self):
        """Test LLM call tracing decorator."""

        @trace_llm_call(model_name="test-model")
        async def mock_llm_call(prompt: str):
            return "response text"

        result = await mock_llm_call(prompt="test prompt")

        assert result == "response text"

    @pytest.mark.asyncio
    async def test_trace_tool_call(self):
        """Test tool call tracing decorator."""

        @trace_tool_call(tool_name="test-tool")
        async def mock_tool():
            return {"data": "value"}

        result = await mock_tool()

        assert result == {"data": "value"}


class TestMetrics:
    """Tests for metrics module."""

    def test_init_metrics(self):
        """Test metrics initialization."""
        # Should not raise
        init_metrics()

    def test_record_agent_request(self):
        """Test recording agent request."""
        # Should not raise
        record_agent_request(
            agent_type="chat",
            task_type="query",
            status="success",
            duration_seconds=1.5,
        )

    def test_record_llm_tokens(self):
        """Test recording LLM token usage."""
        # Should not raise
        record_llm_tokens(
            model="qwen2.5-72b",
            input_tokens=100,
            output_tokens=50,
        )

    def test_record_tool_call(self):
        """Test recording tool call."""
        # Should not raise
        record_tool_call(
            tool_name="fetch_alarms",
            status="success",
        )


class TestAuditLogger:
    """Tests for audit logger."""

    @pytest.fixture
    def temp_log_dir(self):
        """Create temporary log directory."""
        with tempfile.TemporaryDirectory() as tmpdir:
            yield Path(tmpdir)

    def test_log_event(self, temp_log_dir: Path):
        """Test logging an event."""
        logger = AuditLogger(log_dir=temp_log_dir)

        event = logger.log(
            event_type=AuditEventType.AGENT_EXECUTION,
            action="test_action",
            details={"key": "value"},
        )

        assert isinstance(event, AuditEvent)
        assert event.event_type == AuditEventType.AGENT_EXECUTION
        assert event.action == "test_action"

    def test_log_to_file(self, temp_log_dir: Path):
        """Test events are written to file."""
        logger = AuditLogger(log_dir=temp_log_dir)

        logger.log(
            event_type=AuditEventType.DECISION_MADE,
            action="decide",
            details={"decision": "approve"},
        )

        # Check log file exists
        log_files = list(temp_log_dir.glob("audit_*.jsonl"))
        assert len(log_files) == 1

        # Check content
        with open(log_files[0]) as f:
            content = f.read()
            assert "decide" in content

    def test_log_agent_execution(self, temp_log_dir: Path):
        """Test logging agent execution."""
        logger = AuditLogger(log_dir=temp_log_dir)

        event = logger.log_agent_execution(
            agent_id="agent-1",
            session_id="session-1",
            action="process_query",
            input_summary="User asked about fault",
            output_summary="Identified line fault",
            duration_ms=1500.0,
            success=True,
        )

        assert event.event_type == AuditEventType.AGENT_EXECUTION
        assert event.agent_id == "agent-1"
        assert event.outcome == "success"

    def test_log_decision(self, temp_log_dir: Path):
        """Test logging decision event."""
        logger = AuditLogger(log_dir=temp_log_dir)

        event = logger.log_decision(
            decision_type="fault_classification",
            decision="line_fault",
            justification="Based on protection action sequence",
            confidence=0.85,
            alternatives=["bus_fault", "transformer_fault"],
        )

        assert event.event_type == AuditEventType.DECISION_MADE
        assert event.severity == AuditSeverity.INFO
        assert event.details["confidence"] == 0.85

    def test_log_decision_low_confidence(self, temp_log_dir: Path):
        """Test decision with low confidence gets warning severity."""
        logger = AuditLogger(log_dir=temp_log_dir)

        event = logger.log_decision(
            decision_type="test",
            decision="uncertain",
            justification="Not enough data",
            confidence=0.4,
        )

        assert event.severity == AuditSeverity.WARNING

    def test_log_verification(self, temp_log_dir: Path):
        """Test logging verification event."""
        logger = AuditLogger(log_dir=temp_log_dir)

        event = logger.log_verification(
            verification_type="procedure_compliance",
            target="switching_order_001",
            result="fail",
            violations=["Step 3 violates safety rule"],
        )

        assert event.event_type == AuditEventType.VERIFICATION_CHECK
        assert event.outcome == "fail"
        assert len(event.details["violations"]) == 1

    def test_query_events(self, temp_log_dir: Path):
        """Test querying events from logs."""
        logger = AuditLogger(log_dir=temp_log_dir)

        # Create some events
        logger.log(event_type=AuditEventType.AGENT_EXECUTION, action="exec1", session_id="s1")
        logger.log(event_type=AuditEventType.DECISION_MADE, action="decide1", session_id="s1")
        logger.log(event_type=AuditEventType.AGENT_EXECUTION, action="exec2", session_id="s2")

        # Query by session
        events = logger.query_events(session_id="s1")
        assert len(events) == 2

        # Query by event type
        events = logger.query_events(event_types=[AuditEventType.AGENT_EXECUTION])
        assert len(events) == 2

    def test_query_with_time_range(self, temp_log_dir: Path):
        """Test querying with time range."""
        logger = AuditLogger(log_dir=temp_log_dir)

        logger.log(event_type=AuditEventType.AGENT_EXECUTION, action="test")

        # Query with future start time should return nothing
        future = datetime.utcnow() + timedelta(hours=1)
        events = logger.query_events(start_time=future)
        assert len(events) == 0

    def test_event_id_generation(self, temp_log_dir: Path):
        """Test unique event ID generation."""
        logger = AuditLogger(log_dir=temp_log_dir)

        event1 = logger.log(event_type=AuditEventType.AGENT_EXECUTION, action="a")
        event2 = logger.log(event_type=AuditEventType.AGENT_EXECUTION, action="b")

        assert event1.event_id != event2.event_id


class TestAuditEvent:
    """Tests for AuditEvent model."""

    def test_event_creation(self):
        """Test creating an audit event."""
        event = AuditEvent(
            event_id="test-001",
            event_type=AuditEventType.AGENT_EXECUTION,
            action="test_action",
        )

        assert event.event_id == "test-001"
        assert event.severity == AuditSeverity.INFO
        assert event.timestamp is not None

    def test_event_with_all_fields(self):
        """Test event with all fields populated."""
        event = AuditEvent(
            event_id="test-002",
            event_type=AuditEventType.DECISION_MADE,
            severity=AuditSeverity.WARNING,
            session_id="session-1",
            user_id="user-1",
            agent_id="agent-1",
            trace_id="trace-1",
            action="make_decision",
            details={"key": "value"},
            outcome="approved",
            duration_ms=500.0,
        )

        assert event.session_id == "session-1"
        assert event.duration_ms == 500.0
        assert event.details["key"] == "value"
