"""Execution store implementations."""

from __future__ import annotations

import threading
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Optional

from .config import ExecutionConfig
from .models import (
    ExecutionDetail,
    ExecutionEventRecord,
    ExecutionProgress,
    ExecutionSource,
    ExecutionSummary,
)


class ExecutionLimitError(RuntimeError):
    """Raised when execution limits are exceeded."""


ACTIVE_STATUSES = {
    "idle",
    "routing",
    "routed",
    "planning",
    "planned",
    "executing",
    "observing",
    "confirming",
    "awaiting_confirmation",
    "formatting",
    "delivering",
    "retrying",
    "step_complete",
    "execution_complete",
    "paused",
    "running",
}

TERMINAL_STATUSES = {"completed", "failed", "cancelled"}


@dataclass
class ExecutionRecord:
    summary: ExecutionSummary
    events: list[ExecutionEventRecord] = field(default_factory=list)
    cards: list[dict] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)
    final_response: Optional[str] = None
    next_cursor: int = 1


class InMemoryExecutionStore:
    """In-memory execution store with retention and event buffering."""

    def __init__(self, config: ExecutionConfig):
        self.config = config
        self._executions: dict[str, ExecutionRecord] = {}
        self._lock = threading.RLock()

    def _now(self) -> datetime:
        return datetime.now()

    def _parse_ts(self, value: Optional[str]) -> Optional[datetime]:
        if not value:
            return None
        try:
            return datetime.fromisoformat(value)
        except ValueError:
            return None

    def _is_terminal(self, status: str) -> bool:
        return status in TERMINAL_STATUSES

    def _is_active(self, status: str) -> bool:
        if status in TERMINAL_STATUSES:
            return False
        return status in ACTIVE_STATUSES

    def _cleanup_expired(self) -> None:
        if self.config.retention_hours <= 0:
            return
        cutoff = self._now() - timedelta(hours=self.config.retention_hours)
        expired = []
        for exec_id, record in self._executions.items():
            completed_at = record.summary.completed_at
            completed_time = self._parse_ts(completed_at) if completed_at else None
            if completed_time and completed_time < cutoff:
                expired.append(exec_id)
        for exec_id in expired:
            self._executions.pop(exec_id, None)

    def _check_limits(self, user_id: str, session_id: str) -> None:
        active_user = 0
        active_session = 0
        for record in self._executions.values():
            if not self._is_active(record.summary.status):
                continue
            if record.summary.user_id == user_id:
                active_user += 1
            if record.summary.session_id == session_id:
                active_session += 1
        if active_user >= self.config.max_concurrent_per_user:
            raise ExecutionLimitError("User execution limit exceeded")
        if active_session >= self.config.max_concurrent_per_session:
            raise ExecutionLimitError("Session execution limit exceeded")

    def ensure_can_start(self, user_id: str, session_id: str) -> None:
        """Ensure execution limits allow a new execution to start."""
        with self._lock:
            self._cleanup_expired()
            self._check_limits(user_id, session_id)

    def create(self, summary: ExecutionSummary) -> ExecutionSummary:
        with self._lock:
            self._cleanup_expired()
            self._check_limits(summary.user_id, summary.session_id)
            self._executions[summary.execution_id] = ExecutionRecord(summary=summary)
            return summary

    def list(
        self,
        session_id: Optional[str] = None,
        status: Optional[str] = None,
        limit: int = 20,
    ) -> list[ExecutionSummary]:
        with self._lock:
            self._cleanup_expired()
            records = list(self._executions.values())
            if session_id:
                records = [r for r in records if r.summary.session_id == session_id]
            if status:
                records = [r for r in records if r.summary.status == status]
            records.sort(key=lambda r: r.summary.updated_at, reverse=True)
            return [r.summary for r in records[:limit]]

    def get(self, execution_id: str) -> Optional[ExecutionSummary]:
        with self._lock:
            self._cleanup_expired()
            record = self._executions.get(execution_id)
            return record.summary if record else None

    def get_detail(self, execution_id: str) -> Optional[ExecutionDetail]:
        with self._lock:
            self._cleanup_expired()
            record = self._executions.get(execution_id)
            if not record:
                return None
            return ExecutionDetail(
                summary=record.summary,
                cards=record.cards,
                errors=record.errors,
                final_response=record.final_response,
            )

    def update(self, execution_id: str, **updates) -> Optional[ExecutionSummary]:
        with self._lock:
            record = self._executions.get(execution_id)
            if not record:
                return None

            status = updates.get("status")
            if hasattr(status, "value"):
                updates["status"] = status.value

            summary = record.summary.model_copy(update=updates)
            if summary.status and self._is_terminal(summary.status):
                if not summary.completed_at:
                    summary = summary.model_copy(update={"completed_at": summary.updated_at})
            record.summary = summary
            return summary

    def update_progress(
        self,
        execution_id: str,
        progress: ExecutionProgress,
        status: Optional[str] = None,
        updated_at: Optional[str] = None,
    ) -> Optional[ExecutionSummary]:
        updates = {"progress": progress}
        if status:
            updates["status"] = status
        if updated_at:
            updates["updated_at"] = updated_at
        return self.update(execution_id, **updates)

    def append_event(
        self,
        execution_id: str,
        event_type: str,
        timestamp: str,
        data: dict,
    ) -> Optional[ExecutionEventRecord]:
        with self._lock:
            record = self._executions.get(execution_id)
            if not record:
                return None
            event = ExecutionEventRecord(
                cursor=record.next_cursor,
                event_type=event_type,
                timestamp=timestamp,
                data=data,
            )
            record.next_cursor += 1
            record.events.append(event)
            if len(record.events) > self.config.event_buffer_size:
                record.events = record.events[-self.config.event_buffer_size :]
            return event

    def get_events(
        self,
        execution_id: str,
        after_cursor: int = 0,
        limit: int = 100,
    ) -> tuple[list[ExecutionEventRecord], int]:
        with self._lock:
            self._cleanup_expired()
            record = self._executions.get(execution_id)
            if not record:
                return [], 0
            events = [e for e in record.events if e.cursor > after_cursor]
            events = events[:limit]
            next_cursor = events[-1].cursor if events else after_cursor
            return events, next_cursor

    def update_result(
        self,
        execution_id: str,
        cards: Optional[list[dict]] = None,
        errors: Optional[list[str]] = None,
        final_response: Optional[str] = None,
    ) -> None:
        with self._lock:
            record = self._executions.get(execution_id)
            if not record:
                return
            if cards is not None:
                record.cards = cards
            if errors is not None:
                record.errors = errors
            if final_response is not None:
                record.final_response = final_response

    def update_source(
        self, execution_id: str, source: ExecutionSource, source_ref: Optional[str]
    ) -> None:
        self.update(execution_id, source=source, source_ref=source_ref)
