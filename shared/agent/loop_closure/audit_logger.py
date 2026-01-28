# -*- coding: utf-8 -*-
"""
Audit Logging for Agent Execution.

Provides comprehensive audit trail for agent calls including:
- Full call chain tracing
- Input/output summarization
- Sensitive data masking
- Session and trace-based queries
"""

from __future__ import annotations

import hashlib
import re
import uuid
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Optional

# PII patterns for masking
PII_PATTERNS = [
    # Phone numbers
    (r"\b1[3-9]\d{9}\b", "[PHONE]"),
    # Email addresses
    (r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b", "[EMAIL]"),
    # ID card numbers (China)
    (r"\b\d{15}|\d{18}|\d{17}X\b", "[ID_CARD]"),
    # Bank card numbers (16-19 digits)
    (r"\b\d{16,19}\b", "[BANK_CARD]"),
    # IP addresses
    (r"\b\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}\b", "[IP_ADDR]"),
    # JWT tokens
    (r"\beyJ[A-Za-z0-9_-]*\.[A-Za-z0-9_-]*\.[A-Za-z0-9_-]*\b", "[JWT_TOKEN]"),
    # API keys (common patterns)
    (r"\b[A-Za-z0-9]{32,64}\b", "[API_KEY]"),
    # Password fields in JSON
    (r'"password"\s*:\s*"[^"]*"', '"password": "[MASKED]"'),
    (r'"secret"\s*:\s*"[^"]*"', '"secret": "[MASKED]"'),
    (r'"token"\s*:\s*"[^"]*"', '"token": "[MASKED]"'),
]


@dataclass
class AuditLogEntry:
    """
    Single audit log entry for an agent call.

    Attributes:
        id: Unique identifier for this log entry
        session_id: Session this call belongs to
        trace_id: Trace ID for distributed tracing (links related calls)
        parent_span_id: Parent span for nested calls
        span_id: Unique span ID for this call
        agent_name: Name of the agent that was called
        caller_agent: Name of the calling agent (if any)
        operation: Operation type (invoke, stream, tool_call, etc.)
        input_summary: Summarized input (truncated, masked)
        output_summary: Summarized output (truncated, masked)
        status: Call status (started, completed, failed, timeout)
        error_message: Error message if failed
        started_at: When the call started
        ended_at: When the call ended
        duration_ms: Duration in milliseconds
        metadata: Additional metadata
    """

    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    session_id: str = ""
    trace_id: str = ""
    parent_span_id: Optional[str] = None
    span_id: str = field(default_factory=lambda: str(uuid.uuid4())[:16])
    agent_name: str = ""
    caller_agent: Optional[str] = None
    operation: str = "invoke"
    input_summary: str = ""
    output_summary: str = ""
    status: str = "started"
    error_message: Optional[str] = None
    started_at: datetime = field(default_factory=datetime.utcnow)
    ended_at: Optional[datetime] = None
    duration_ms: Optional[float] = None
    metadata: dict[str, Any] = field(default_factory=dict)

    def complete(
        self,
        output: Any = None,
        error: Optional[Exception] = None,
    ) -> None:
        """Mark the entry as complete with output or error."""
        self.ended_at = datetime.utcnow()
        self.duration_ms = (self.ended_at - self.started_at).total_seconds() * 1000

        if error:
            self.status = "failed"
            self.error_message = str(error)[:500]
        else:
            self.status = "completed"
            if output is not None:
                self.output_summary = AuditLogger.truncate_summary(str(output))

    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary for storage."""
        return {
            "id": self.id,
            "session_id": self.session_id,
            "trace_id": self.trace_id,
            "parent_span_id": self.parent_span_id,
            "span_id": self.span_id,
            "agent_name": self.agent_name,
            "caller_agent": self.caller_agent,
            "operation": self.operation,
            "input_summary": self.input_summary,
            "output_summary": self.output_summary,
            "status": self.status,
            "error_message": self.error_message,
            "started_at": self.started_at.isoformat(),
            "ended_at": self.ended_at.isoformat() if self.ended_at else None,
            "duration_ms": self.duration_ms,
            "metadata": self.metadata,
        }


class AuditLogger:
    """
    Audit logger for agent execution tracing.

    Features:
    - Automatic trace ID propagation
    - Input/output summarization (500 char limit)
    - PII masking for sensitive data
    - Session and trace-based queries

    Example:
        logger = AuditLogger(repository=db_repo)

        # Start logging a call
        entry = await logger.log_agent_call(
            session_id="sess-123",
            agent_name="deep_research",
            operation="invoke",
            input_data={"query": "..."},
            trace_id="trace-abc",
        )

        # ... agent executes ...

        # Complete the log
        await logger.complete_call(
            entry_id=entry.id,
            output_data={"result": "..."},
        )
    """

    MAX_SUMMARY_LENGTH = 500

    def __init__(
        self,
        repository: Optional[Any] = None,
        mask_pii: bool = True,
    ):
        """
        Initialize the audit logger.

        Args:
            repository: Optional repository for persistent storage
            mask_pii: Whether to mask PII in logs
        """
        self.repository = repository
        self.mask_pii = mask_pii

        # In-memory storage for when repository is not available
        self._entries: dict[str, AuditLogEntry] = {}

    async def log_agent_call(
        self,
        session_id: str,
        agent_name: str,
        operation: str = "invoke",
        input_data: Optional[Any] = None,
        trace_id: Optional[str] = None,
        parent_span_id: Optional[str] = None,
        caller_agent: Optional[str] = None,
        metadata: Optional[dict[str, Any]] = None,
    ) -> AuditLogEntry:
        """
        Log the start of an agent call.

        Args:
            session_id: Session identifier
            agent_name: Name of the agent being called
            operation: Type of operation (invoke, stream, tool_call)
            input_data: Input data to summarize
            trace_id: Trace ID for distributed tracing (auto-generated if None)
            parent_span_id: Parent span for nested calls
            caller_agent: Name of the calling agent
            metadata: Additional metadata

        Returns:
            AuditLogEntry that can be completed later
        """
        # Generate trace ID if not provided
        if trace_id is None:
            trace_id = str(uuid.uuid4())

        # Create input summary
        input_summary = ""
        if input_data is not None:
            input_str = str(input_data)
            if self.mask_pii:
                input_str = self.mask_sensitive_data(input_str)
            input_summary = self.truncate_summary(input_str)

        entry = AuditLogEntry(
            session_id=session_id,
            trace_id=trace_id,
            parent_span_id=parent_span_id,
            agent_name=agent_name,
            caller_agent=caller_agent,
            operation=operation,
            input_summary=input_summary,
            metadata=metadata or {},
        )

        # Store entry
        await self._store_entry(entry)

        return entry

    async def complete_call(
        self,
        entry_id: str,
        output_data: Optional[Any] = None,
        error: Optional[Exception] = None,
    ) -> Optional[AuditLogEntry]:
        """
        Complete a logged call with output or error.

        Args:
            entry_id: ID of the entry to complete
            output_data: Output data to summarize
            error: Exception if the call failed

        Returns:
            Updated AuditLogEntry or None if not found
        """
        entry = await self._get_entry(entry_id)
        if entry is None:
            return None

        # Create output summary
        output_summary = ""
        if output_data is not None:
            output_str = str(output_data)
            if self.mask_pii:
                output_str = self.mask_sensitive_data(output_str)
            output_summary = self.truncate_summary(output_str)
            entry.output_summary = output_summary

        entry.complete(output=output_data, error=error)

        # Update storage
        await self._update_entry(entry)

        return entry

    async def query_by_session(
        self,
        session_id: str,
        limit: int = 100,
        offset: int = 0,
    ) -> list[AuditLogEntry]:
        """
        Query audit logs by session ID.

        Args:
            session_id: Session to query
            limit: Maximum entries to return
            offset: Offset for pagination

        Returns:
            List of AuditLogEntry objects
        """
        if self.repository:
            # Use repository if available
            records = await self.repository.query_audit_logs_by_session(
                session_id=session_id,
                limit=limit,
                offset=offset,
            )
            return [self._record_to_entry(r) for r in records]
        else:
            # In-memory query
            entries = [
                e for e in self._entries.values() if e.session_id == session_id
            ]
            entries.sort(key=lambda x: x.started_at, reverse=True)
            return entries[offset : offset + limit]

    async def query_by_trace(
        self,
        trace_id: str,
    ) -> list[AuditLogEntry]:
        """
        Query audit logs by trace ID for call chain analysis.

        Args:
            trace_id: Trace ID to query

        Returns:
            List of AuditLogEntry objects in call order
        """
        if self.repository:
            records = await self.repository.query_audit_logs_by_trace(trace_id=trace_id)
            return [self._record_to_entry(r) for r in records]
        else:
            entries = [e for e in self._entries.values() if e.trace_id == trace_id]
            entries.sort(key=lambda x: x.started_at)
            return entries

    async def get_call_chain(
        self,
        trace_id: str,
    ) -> list[dict[str, Any]]:
        """
        Get the call chain for a trace as a tree structure.

        Args:
            trace_id: Trace ID to analyze

        Returns:
            List of call nodes with children
        """
        entries = await self.query_by_trace(trace_id)

        # Build tree structure
        nodes: dict[str, dict] = {}
        roots: list[dict] = []

        for entry in entries:
            node = {
                "span_id": entry.span_id,
                "agent": entry.agent_name,
                "operation": entry.operation,
                "status": entry.status,
                "duration_ms": entry.duration_ms,
                "children": [],
            }
            nodes[entry.span_id] = node

            if entry.parent_span_id and entry.parent_span_id in nodes:
                nodes[entry.parent_span_id]["children"].append(node)
            else:
                roots.append(node)

        return roots

    @staticmethod
    def truncate_summary(text: str, max_length: int = 500) -> str:
        """
        Truncate text to maximum length with ellipsis.

        Args:
            text: Text to truncate
            max_length: Maximum length (default 500)

        Returns:
            Truncated text
        """
        if len(text) <= max_length:
            return text
        return text[: max_length - 3] + "..."

    @staticmethod
    def mask_sensitive_data(text: str) -> str:
        """
        Mask PII and sensitive data in text.

        Args:
            text: Text to mask

        Returns:
            Text with sensitive data masked
        """
        result = text
        for pattern, replacement in PII_PATTERNS:
            result = re.sub(pattern, replacement, result, flags=re.IGNORECASE)
        return result

    async def _store_entry(self, entry: AuditLogEntry) -> None:
        """Store an entry (in-memory or repository)."""
        self._entries[entry.id] = entry

        if self.repository:
            await self.repository.insert_audit_log(entry.to_dict())

    async def _update_entry(self, entry: AuditLogEntry) -> None:
        """Update an entry (in-memory or repository)."""
        self._entries[entry.id] = entry

        if self.repository:
            await self.repository.update_audit_log(entry.id, entry.to_dict())

    async def _get_entry(self, entry_id: str) -> Optional[AuditLogEntry]:
        """Get an entry by ID."""
        if entry_id in self._entries:
            return self._entries[entry_id]

        if self.repository:
            record = await self.repository.get_audit_log(entry_id)
            if record:
                return self._record_to_entry(record)

        return None

    def _record_to_entry(self, record: dict[str, Any]) -> AuditLogEntry:
        """Convert a database record to AuditLogEntry."""
        entry = AuditLogEntry(
            id=record["id"],
            session_id=record["session_id"],
            trace_id=record["trace_id"],
            parent_span_id=record.get("parent_span_id"),
            span_id=record["span_id"],
            agent_name=record["agent_name"],
            caller_agent=record.get("caller_agent"),
            operation=record["operation"],
            input_summary=record.get("input_summary", ""),
            output_summary=record.get("output_summary", ""),
            status=record["status"],
            error_message=record.get("error_message"),
            metadata=record.get("metadata", {}),
        )

        if record.get("started_at"):
            if isinstance(record["started_at"], str):
                entry.started_at = datetime.fromisoformat(record["started_at"])
            else:
                entry.started_at = record["started_at"]

        if record.get("ended_at"):
            if isinstance(record["ended_at"], str):
                entry.ended_at = datetime.fromisoformat(record["ended_at"])
            else:
                entry.ended_at = record["ended_at"]

        entry.duration_ms = record.get("duration_ms")

        return entry
