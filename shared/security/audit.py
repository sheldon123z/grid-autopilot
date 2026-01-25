"""
Audit Logger Service

Provides comprehensive audit logging for tool invocations,
decisions, and system operations.
"""

import logging
import uuid
from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field

logger = logging.getLogger(__name__)


class AuditAction(str, Enum):
    """Types of auditable actions."""

    # Tool invocations
    TOOL_INVOKE = "tool_invoke"
    TOOL_SUCCESS = "tool_success"
    TOOL_FAILURE = "tool_failure"

    # Decision actions
    DECISION_MADE = "decision_made"
    DECISION_OVERRIDE = "decision_override"
    APPROVAL_REQUESTED = "approval_requested"
    APPROVAL_GRANTED = "approval_granted"
    APPROVAL_DENIED = "approval_denied"

    # Disposal actions
    DISPOSAL_RECOMMEND = "disposal_recommend"
    DISPOSAL_EXECUTE = "disposal_execute"
    DISPOSAL_CANCEL = "disposal_cancel"

    # Data access
    DATA_READ = "data_read"
    DATA_WRITE = "data_write"
    DATA_DELETE = "data_delete"

    # Configuration
    CONFIG_CHANGE = "config_change"
    PERMISSION_CHANGE = "permission_change"

    # System events
    SESSION_START = "session_start"
    SESSION_END = "session_end"
    ERROR_OCCURRED = "error_occurred"


class AuditLog(BaseModel):
    """Audit log entry."""

    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    action: AuditAction
    user_id: str
    session_id: Optional[str] = None
    resource_type: Optional[str] = None
    resource_id: Optional[str] = None
    details: Dict[str, Any] = Field(default_factory=dict)
    rationale: Optional[str] = None
    result: Optional[str] = None
    success: bool = True
    duration_ms: Optional[int] = None
    ip_address: Optional[str] = None
    user_agent: Optional[str] = None
    parent_audit_id: Optional[str] = None
    metadata: Dict[str, Any] = Field(default_factory=dict)


class AuditQueryParams(BaseModel):
    """Parameters for querying audit logs."""

    user_id: Optional[str] = None
    session_id: Optional[str] = None
    action: Optional[AuditAction] = None
    actions: Optional[List[AuditAction]] = None
    resource_type: Optional[str] = None
    resource_id: Optional[str] = None
    start_time: Optional[datetime] = None
    end_time: Optional[datetime] = None
    success: Optional[bool] = None
    limit: int = 100
    offset: int = 0


class AuditLogger:
    """
    Service for audit logging.

    Provides automatic recording of tool invocations, decisions,
    and system operations for compliance and traceability.
    """

    def __init__(
        self,
        storage_backend=None,
        enable_console_log: bool = True,
    ):
        """
        Initialize AuditLogger.

        Args:
            storage_backend: Backend for persistent storage (DB client)
            enable_console_log: Whether to also log to console
        """
        self.storage = storage_backend
        self.enable_console_log = enable_console_log

        # In-memory storage for development/testing
        self._logs: List[AuditLog] = []

    async def log(
        self,
        action: AuditAction,
        user_id: str,
        session_id: Optional[str] = None,
        resource_type: Optional[str] = None,
        resource_id: Optional[str] = None,
        details: Optional[Dict[str, Any]] = None,
        rationale: Optional[str] = None,
        result: Optional[str] = None,
        success: bool = True,
        duration_ms: Optional[int] = None,
        parent_audit_id: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> AuditLog:
        """
        Create an audit log entry.

        Args:
            action: Type of action being logged
            user_id: User performing the action
            session_id: Current session ID
            resource_type: Type of resource being acted upon
            resource_id: ID of resource being acted upon
            details: Additional details about the action
            rationale: Reasoning behind the action (for decisions)
            result: Result of the action
            success: Whether the action succeeded
            duration_ms: How long the action took
            parent_audit_id: ID of parent audit entry (for nested operations)
            metadata: Additional metadata

        Returns:
            Created audit log entry
        """
        entry = AuditLog(
            action=action,
            user_id=user_id,
            session_id=session_id,
            resource_type=resource_type,
            resource_id=resource_id,
            details=details or {},
            rationale=rationale,
            result=result,
            success=success,
            duration_ms=duration_ms,
            parent_audit_id=parent_audit_id,
            metadata=metadata or {},
        )

        # Store in memory
        self._logs.append(entry)

        # Console logging
        if self.enable_console_log:
            log_level = logging.INFO if success else logging.WARNING
            logger.log(
                log_level,
                f"AUDIT: {action.value} | user={user_id} | "
                f"resource={resource_type}/{resource_id} | success={success}",
            )

        # Persistent storage
        if self.storage:
            await self._persist_log(entry)

        return entry

    async def log_tool_invocation(
        self,
        tool_name: str,
        user_id: str,
        session_id: str,
        input_params: Dict[str, Any],
        output: Optional[Any] = None,
        error: Optional[str] = None,
        duration_ms: Optional[int] = None,
        parent_audit_id: Optional[str] = None,
    ) -> AuditLog:
        """
        Log a tool invocation.

        Args:
            tool_name: Name of the tool being invoked
            user_id: User invoking the tool
            session_id: Current session
            input_params: Input parameters to the tool
            output: Tool output (if successful)
            error: Error message (if failed)
            duration_ms: Execution duration

        Returns:
            Created audit entry
        """
        action = AuditAction.TOOL_SUCCESS if error is None else AuditAction.TOOL_FAILURE

        return await self.log(
            action=action,
            user_id=user_id,
            session_id=session_id,
            resource_type="tool",
            resource_id=tool_name,
            details={
                "input_params": self._sanitize_params(input_params),
                "output_summary": self._summarize_output(output) if output else None,
                "error": error,
            },
            success=error is None,
            duration_ms=duration_ms,
            parent_audit_id=parent_audit_id,
        )

    async def log_decision(
        self,
        decision_type: str,
        user_id: str,
        session_id: str,
        decision: str,
        rationale: str,
        alternatives: Optional[List[str]] = None,
        confidence: Optional[float] = None,
        parent_audit_id: Optional[str] = None,
    ) -> AuditLog:
        """
        Log a decision made by the system or user.

        Args:
            decision_type: Type of decision (e.g., "disposal", "diagnosis")
            user_id: User associated with the decision
            session_id: Current session
            decision: The decision made
            rationale: Reasoning behind the decision
            alternatives: Alternative options considered
            confidence: Confidence level (0-1)

        Returns:
            Created audit entry
        """
        return await self.log(
            action=AuditAction.DECISION_MADE,
            user_id=user_id,
            session_id=session_id,
            resource_type="decision",
            resource_id=decision_type,
            details={
                "decision": decision,
                "alternatives": alternatives or [],
                "confidence": confidence,
            },
            rationale=rationale,
            parent_audit_id=parent_audit_id,
        )

    async def log_disposal_action(
        self,
        action_type: str,
        user_id: str,
        session_id: str,
        ticket_id: str,
        details: Dict[str, Any],
        rationale: str,
        success: bool = True,
        parent_audit_id: Optional[str] = None,
    ) -> AuditLog:
        """
        Log a disposal action.

        Args:
            action_type: Type of disposal action
            user_id: User performing the action
            session_id: Current session
            ticket_id: Associated ticket ID
            details: Action details
            rationale: Reasoning for the action
            success: Whether action succeeded

        Returns:
            Created audit entry
        """
        action = {
            "recommend": AuditAction.DISPOSAL_RECOMMEND,
            "execute": AuditAction.DISPOSAL_EXECUTE,
            "cancel": AuditAction.DISPOSAL_CANCEL,
        }.get(action_type, AuditAction.DISPOSAL_RECOMMEND)

        return await self.log(
            action=action,
            user_id=user_id,
            session_id=session_id,
            resource_type="disposal",
            resource_id=ticket_id,
            details=details,
            rationale=rationale,
            success=success,
            parent_audit_id=parent_audit_id,
        )

    async def query(self, params: AuditQueryParams) -> List[AuditLog]:
        """
        Query audit logs.

        Args:
            params: Query parameters

        Returns:
            List of matching audit logs
        """
        logs = self._logs

        # Apply filters
        if params.user_id:
            logs = [log for log in logs if log.user_id == params.user_id]
        if params.session_id:
            logs = [log for log in logs if log.session_id == params.session_id]
        if params.action:
            logs = [log for log in logs if log.action == params.action]
        if params.actions:
            logs = [log for log in logs if log.action in params.actions]
        if params.resource_type:
            logs = [log for log in logs if log.resource_type == params.resource_type]
        if params.resource_id:
            logs = [log for log in logs if log.resource_id == params.resource_id]
        if params.start_time:
            logs = [log for log in logs if log.timestamp >= params.start_time]
        if params.end_time:
            logs = [log for log in logs if log.timestamp <= params.end_time]
        if params.success is not None:
            logs = [log for log in logs if log.success == params.success]

        # Sort by timestamp descending
        logs = sorted(logs, key=lambda x: x.timestamp, reverse=True)

        # Apply pagination
        return logs[params.offset : params.offset + params.limit]

    async def get_audit_trail(
        self,
        resource_type: str,
        resource_id: str,
        limit: int = 50,
    ) -> List[AuditLog]:
        """
        Get complete audit trail for a resource.

        Args:
            resource_type: Type of resource
            resource_id: ID of resource
            limit: Maximum entries to return

        Returns:
            List of audit entries for the resource
        """
        return await self.query(
            AuditQueryParams(
                resource_type=resource_type,
                resource_id=resource_id,
                limit=limit,
            )
        )

    async def get_decision_chain(self, audit_id: str) -> List[AuditLog]:
        """
        Get the chain of decisions leading to a specific audit entry.

        Args:
            audit_id: Starting audit entry ID

        Returns:
            List of related audit entries in chronological order
        """
        chain = []
        current_id = audit_id

        while current_id:
            entry = next((log for log in self._logs if log.id == current_id), None)
            if entry:
                chain.append(entry)
                current_id = entry.parent_audit_id
            else:
                break

        return list(reversed(chain))

    def _sanitize_params(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Sanitize parameters to remove sensitive information."""
        sensitive_keys = {"password", "token", "secret", "api_key", "credential"}
        sanitized = {}

        for key, value in params.items():
            if any(s in key.lower() for s in sensitive_keys):
                sanitized[key] = "[REDACTED]"
            elif isinstance(value, str) and len(value) > 1000:
                sanitized[key] = f"[TRUNCATED: {len(value)} chars]"
            else:
                sanitized[key] = value

        return sanitized

    def _summarize_output(self, output: Any) -> str:
        """Create a brief summary of tool output."""
        if output is None:
            return "None"
        if isinstance(output, str):
            return output[:200] + "..." if len(output) > 200 else output
        if isinstance(output, dict):
            return f"Dict with {len(output)} keys"
        if isinstance(output, list):
            return f"List with {len(output)} items"
        return str(type(output).__name__)

    async def _persist_log(self, entry: AuditLog) -> None:
        """Persist log entry to storage backend."""
        if self.storage:
            # Implementation depends on storage backend
            pass
