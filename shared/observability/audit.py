"""
Audit logging for compliance and traceability.

Records all significant agent operations for regulatory compliance
and decision traceability.
"""

import json
import logging
from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import Any, Optional

from pydantic import BaseModel, Field

logger = logging.getLogger(__name__)


class AuditEventType(str, Enum):
    """Types of audit events."""

    AGENT_EXECUTION = "agent_execution"
    LLM_CALL = "llm_call"
    TOOL_INVOCATION = "tool_invocation"
    DECISION_MADE = "decision_made"
    USER_INTERACTION = "user_interaction"
    VERIFICATION_CHECK = "verification_check"
    FEEDBACK_RECEIVED = "feedback_received"
    KNOWLEDGE_UPDATE = "knowledge_update"
    CONFIG_CHANGE = "config_change"


class AuditSeverity(str, Enum):
    """Severity levels for audit events."""

    INFO = "info"
    WARNING = "warning"
    CRITICAL = "critical"


class AuditEvent(BaseModel):
    """Represents an audit event."""

    event_id: str = Field(..., description="Unique event identifier")
    event_type: AuditEventType = Field(..., description="Type of event")
    severity: AuditSeverity = Field(AuditSeverity.INFO, description="Event severity")
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    session_id: Optional[str] = Field(None, description="Session identifier")
    user_id: Optional[str] = Field(None, description="User identifier")
    agent_id: Optional[str] = Field(None, description="Agent identifier")
    trace_id: Optional[str] = Field(None, description="Trace ID for correlation")
    action: str = Field(..., description="Action performed")
    details: dict[str, Any] = Field(default_factory=dict, description="Event details")
    outcome: Optional[str] = Field(None, description="Outcome of the action")
    duration_ms: Optional[float] = Field(None, description="Duration in milliseconds")

    class Config:
        json_encoders = {datetime: lambda v: v.isoformat()}


class AuditLogger:
    """Logger for audit events with multiple output destinations."""

    def __init__(
        self,
        service_name: str = "grid-autopilot",
        log_dir: Optional[Path] = None,
        enable_file_logging: bool = True,
        enable_console_logging: bool = False,
    ):
        """Initialize audit logger.

        Args:
            service_name: Name of the service
            log_dir: Directory for audit logs
            enable_file_logging: Enable file-based logging
            enable_console_logging: Enable console logging
        """
        self.service_name = service_name
        self.log_dir = log_dir or Path("logs/audit")
        self.enable_file_logging = enable_file_logging
        self.enable_console_logging = enable_console_logging
        self._event_counter = 0

        if enable_file_logging:
            self.log_dir.mkdir(parents=True, exist_ok=True)

    def _generate_event_id(self) -> str:
        """Generate unique event ID."""
        self._event_counter += 1
        timestamp = datetime.utcnow().strftime("%Y%m%d%H%M%S")
        return f"audit_{timestamp}_{self._event_counter:06d}"

    def _get_log_file(self) -> Path:
        """Get the current log file path."""
        date_str = datetime.utcnow().strftime("%Y-%m-%d")
        return self.log_dir / f"audit_{date_str}.jsonl"

    def log(
        self,
        event_type: AuditEventType,
        action: str,
        details: Optional[dict[str, Any]] = None,
        severity: AuditSeverity = AuditSeverity.INFO,
        session_id: Optional[str] = None,
        user_id: Optional[str] = None,
        agent_id: Optional[str] = None,
        trace_id: Optional[str] = None,
        outcome: Optional[str] = None,
        duration_ms: Optional[float] = None,
    ) -> AuditEvent:
        """Log an audit event.

        Args:
            event_type: Type of event
            action: Action performed
            details: Additional event details
            severity: Event severity
            session_id: Session identifier
            user_id: User identifier
            agent_id: Agent identifier
            trace_id: Trace ID for correlation
            outcome: Outcome of the action
            duration_ms: Duration in milliseconds

        Returns:
            The created audit event
        """
        event = AuditEvent(
            event_id=self._generate_event_id(),
            event_type=event_type,
            severity=severity,
            session_id=session_id,
            user_id=user_id,
            agent_id=agent_id,
            trace_id=trace_id,
            action=action,
            details=details or {},
            outcome=outcome,
            duration_ms=duration_ms,
        )

        # Write to file
        if self.enable_file_logging:
            self._write_to_file(event)

        # Log to console
        if self.enable_console_logging:
            self._log_to_console(event)

        return event

    def _write_to_file(self, event: AuditEvent) -> None:
        """Write event to log file."""
        log_file = self._get_log_file()
        try:
            with open(log_file, "a") as f:
                f.write(json.dumps(event.model_dump(), default=str) + "\n")
        except Exception as e:
            logger.error(f"Failed to write audit event: {e}")

    def _log_to_console(self, event: AuditEvent) -> None:
        """Log event to console."""
        log_level = {
            AuditSeverity.INFO: logging.INFO,
            AuditSeverity.WARNING: logging.WARNING,
            AuditSeverity.CRITICAL: logging.CRITICAL,
        }.get(event.severity, logging.INFO)

        logger.log(
            log_level,
            f"[AUDIT] {event.event_type.value}: {event.action} - {event.outcome or 'N/A'}",
        )

    def log_agent_execution(
        self,
        agent_id: str,
        session_id: str,
        action: str,
        input_summary: str,
        output_summary: str,
        duration_ms: float,
        success: bool,
        trace_id: Optional[str] = None,
    ) -> AuditEvent:
        """Log an agent execution event.

        Args:
            agent_id: Agent identifier
            session_id: Session identifier
            action: Action performed
            input_summary: Summary of input
            output_summary: Summary of output
            duration_ms: Execution duration
            success: Whether execution succeeded
            trace_id: Trace ID for correlation

        Returns:
            The audit event
        """
        return self.log(
            event_type=AuditEventType.AGENT_EXECUTION,
            action=action,
            details={
                "input_summary": input_summary,
                "output_summary": output_summary,
            },
            severity=AuditSeverity.INFO if success else AuditSeverity.WARNING,
            session_id=session_id,
            agent_id=agent_id,
            trace_id=trace_id,
            outcome="success" if success else "failure",
            duration_ms=duration_ms,
        )

    def log_decision(
        self,
        decision_type: str,
        decision: str,
        justification: str,
        confidence: float,
        session_id: Optional[str] = None,
        agent_id: Optional[str] = None,
        alternatives: Optional[list[str]] = None,
    ) -> AuditEvent:
        """Log a decision event.

        Args:
            decision_type: Type of decision
            decision: The decision made
            justification: Reason for the decision
            confidence: Confidence level (0-1)
            session_id: Session identifier
            agent_id: Agent identifier
            alternatives: Alternative options considered

        Returns:
            The audit event
        """
        severity = AuditSeverity.INFO
        if confidence < 0.5:
            severity = AuditSeverity.WARNING
        if confidence < 0.3:
            severity = AuditSeverity.CRITICAL

        return self.log(
            event_type=AuditEventType.DECISION_MADE,
            action=f"decision:{decision_type}",
            details={
                "decision": decision,
                "justification": justification,
                "confidence": confidence,
                "alternatives": alternatives or [],
            },
            severity=severity,
            session_id=session_id,
            agent_id=agent_id,
            outcome=decision,
        )

    def log_verification(
        self,
        verification_type: str,
        target: str,
        result: str,
        violations: Optional[list[str]] = None,
        session_id: Optional[str] = None,
    ) -> AuditEvent:
        """Log a verification event.

        Args:
            verification_type: Type of verification
            target: What was verified
            result: Verification result (pass/fail)
            violations: List of violations found
            session_id: Session identifier

        Returns:
            The audit event
        """
        severity = AuditSeverity.INFO
        if result != "pass":
            severity = AuditSeverity.WARNING if not violations else AuditSeverity.CRITICAL

        return self.log(
            event_type=AuditEventType.VERIFICATION_CHECK,
            action=f"verify:{verification_type}",
            details={
                "target": target,
                "violations": violations or [],
            },
            severity=severity,
            session_id=session_id,
            outcome=result,
        )

    def query_events(
        self,
        start_time: Optional[datetime] = None,
        end_time: Optional[datetime] = None,
        event_types: Optional[list[AuditEventType]] = None,
        session_id: Optional[str] = None,
        limit: int = 100,
    ) -> list[AuditEvent]:
        """Query audit events from log files.

        Args:
            start_time: Start of time range
            end_time: End of time range
            event_types: Filter by event types
            session_id: Filter by session
            limit: Maximum events to return

        Returns:
            List of matching audit events
        """
        events: list[AuditEvent] = []

        if not self.log_dir.exists():
            return events

        # Read from log files
        for log_file in sorted(self.log_dir.glob("audit_*.jsonl"), reverse=True):
            if len(events) >= limit:
                break

            try:
                with open(log_file) as f:
                    for line in f:
                        if len(events) >= limit:
                            break

                        try:
                            data = json.loads(line)
                            event = AuditEvent(**data)

                            # Apply filters
                            if start_time and event.timestamp < start_time:
                                continue
                            if end_time and event.timestamp > end_time:
                                continue
                            if event_types and event.event_type not in event_types:
                                continue
                            if session_id and event.session_id != session_id:
                                continue

                            events.append(event)
                        except (json.JSONDecodeError, ValueError):
                            continue
            except Exception as e:
                logger.error(f"Error reading audit log {log_file}: {e}")

        return events


# Global audit logger instance
_audit_logger: Optional[AuditLogger] = None


def get_audit_logger() -> AuditLogger:
    """Get the global audit logger, initializing if needed."""
    global _audit_logger
    if _audit_logger is None:
        _audit_logger = AuditLogger()
    return _audit_logger
