"""
Audit trail for learning updates.

Records all learning updates with full traceability.
"""

import logging
import uuid
from datetime import datetime
from enum import Enum
from typing import Any, Optional

from pydantic import BaseModel, Field

logger = logging.getLogger(__name__)


class AuditAction(str, Enum):
    """Types of audit actions."""

    # Feedback actions
    FEEDBACK_COLLECTED = "feedback_collected"
    FEEDBACK_PROCESSED = "feedback_processed"
    FEEDBACK_AGGREGATED = "feedback_aggregated"

    # Prompt actions
    PROMPT_VERSION_CREATED = "prompt_version_created"
    PROMPT_VERSION_ACTIVATED = "prompt_version_activated"
    PROMPT_VERSION_ROLLED_BACK = "prompt_version_rolled_back"
    PROMPT_AB_TEST_STARTED = "prompt_ab_test_started"
    PROMPT_AB_TEST_COMPLETED = "prompt_ab_test_completed"

    # Knowledge actions
    KNOWLEDGE_SYNC_STARTED = "knowledge_sync_started"
    KNOWLEDGE_SYNC_COMPLETED = "knowledge_sync_completed"
    KNOWLEDGE_SYNC_FAILED = "knowledge_sync_failed"
    RULE_UPDATED = "rule_updated"
    CASE_INGESTED = "case_ingested"
    CASE_APPROVED = "case_approved"
    CASE_REJECTED = "case_rejected"

    # Approval actions
    APPROVAL_REQUESTED = "approval_requested"
    APPROVAL_GRANTED = "approval_granted"
    APPROVAL_REJECTED = "approval_rejected"
    APPROVAL_EXPIRED = "approval_expired"

    # System actions
    ROLLBACK_EXECUTED = "rollback_executed"
    REEVALUATION_TRIGGERED = "reevaluation_triggered"


class AuditEntry(BaseModel):
    """An entry in the audit trail."""

    entry_id: str
    action: AuditAction
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    actor: str  # User or system that performed action
    entity_type: str  # Type of entity affected (prompt, rule, case, etc.)
    entity_id: str  # ID of affected entity
    description: str
    before_state: Optional[dict[str, Any]] = None
    after_state: Optional[dict[str, Any]] = None
    source_feedback: Optional[list[str]] = None  # Feedback IDs if applicable
    approval_id: Optional[str] = None  # Approval request ID if applicable
    metadata: dict[str, Any] = Field(default_factory=dict)


class AuditConfig(BaseModel):
    """Configuration for audit logging."""

    retention_days: int = Field(365, description="Days to retain audit entries")
    enable_detailed_logging: bool = Field(True, description="Log before/after states")
    enable_source_tracking: bool = Field(True, description="Track source feedback")
    log_to_file: bool = Field(True, description="Write to audit log file")
    log_file_path: Optional[str] = Field(None, description="Path to audit log file")


class LearningAudit:
    """Audit trail for learning pipeline.

    Records all learning updates with:
    - Update type and content
    - Source feedback or data
    - Approver if applicable
    - Effective timestamp
    - Before/after states for rollback support
    """

    def __init__(self, config: Optional[AuditConfig] = None):
        """Initialize audit trail.

        Args:
            config: Audit configuration
        """
        self.config = config or AuditConfig()
        self._entries: list[AuditEntry] = []
        self._file_handler = None

        if self.config.log_to_file and self.config.log_file_path:
            self._setup_file_logging()

    def record(
        self,
        action: AuditAction,
        actor: str,
        entity_type: str,
        entity_id: str,
        description: str,
        before_state: Optional[dict[str, Any]] = None,
        after_state: Optional[dict[str, Any]] = None,
        source_feedback: Optional[list[str]] = None,
        approval_id: Optional[str] = None,
        metadata: Optional[dict[str, Any]] = None,
    ) -> AuditEntry:
        """Record an audit entry.

        Args:
            action: Type of action
            actor: Who performed the action
            entity_type: Type of entity affected
            entity_id: ID of affected entity
            description: Human-readable description
            before_state: State before change
            after_state: State after change
            source_feedback: Related feedback IDs
            approval_id: Related approval ID
            metadata: Additional metadata

        Returns:
            Created audit entry
        """
        entry = AuditEntry(
            entry_id=f"audit_{uuid.uuid4().hex[:12]}",
            action=action,
            actor=actor,
            entity_type=entity_type,
            entity_id=entity_id,
            description=description,
            metadata=metadata or {},
        )

        if self.config.enable_detailed_logging:
            entry.before_state = before_state
            entry.after_state = after_state

        if self.config.enable_source_tracking:
            entry.source_feedback = source_feedback

        entry.approval_id = approval_id

        self._entries.append(entry)
        self._log_to_file(entry)

        logger.debug(f"Audit: {action.value} on {entity_type}/{entity_id} by {actor}")

        return entry

    def query(
        self,
        action: Optional[AuditAction] = None,
        entity_type: Optional[str] = None,
        entity_id: Optional[str] = None,
        actor: Optional[str] = None,
        start_time: Optional[datetime] = None,
        end_time: Optional[datetime] = None,
        limit: int = 100,
    ) -> list[AuditEntry]:
        """Query audit entries.

        Args:
            action: Filter by action type
            entity_type: Filter by entity type
            entity_id: Filter by entity ID
            actor: Filter by actor
            start_time: Filter by start time
            end_time: Filter by end time
            limit: Maximum entries to return

        Returns:
            List of matching audit entries
        """
        entries = self._entries.copy()

        if action:
            entries = [e for e in entries if e.action == action]

        if entity_type:
            entries = [e for e in entries if e.entity_type == entity_type]

        if entity_id:
            entries = [e for e in entries if e.entity_id == entity_id]

        if actor:
            entries = [e for e in entries if e.actor == actor]

        if start_time:
            entries = [e for e in entries if e.timestamp >= start_time]

        if end_time:
            entries = [e for e in entries if e.timestamp <= end_time]

        # Sort by timestamp descending
        entries.sort(key=lambda e: e.timestamp, reverse=True)

        return entries[:limit]

    def get_entity_history(
        self,
        entity_type: str,
        entity_id: str,
    ) -> list[AuditEntry]:
        """Get full history for an entity.

        Args:
            entity_type: Entity type
            entity_id: Entity ID

        Returns:
            All audit entries for the entity
        """
        return self.query(entity_type=entity_type, entity_id=entity_id, limit=1000)

    def get_actor_activity(
        self,
        actor: str,
        days: int = 30,
    ) -> list[AuditEntry]:
        """Get activity for an actor.

        Args:
            actor: Actor identifier
            days: Number of days to look back

        Returns:
            Audit entries for the actor
        """
        from datetime import timedelta

        start_time = datetime.utcnow() - timedelta(days=days)
        return self.query(actor=actor, start_time=start_time, limit=1000)

    def get_rollback_info(
        self,
        entity_type: str,
        entity_id: str,
        target_time: datetime,
    ) -> Optional[dict[str, Any]]:
        """Get state for rollback to a point in time.

        Args:
            entity_type: Entity type
            entity_id: Entity ID
            target_time: Time to rollback to

        Returns:
            State at that time or None
        """
        entries = self.get_entity_history(entity_type, entity_id)

        # Sort by timestamp ascending
        entries.sort(key=lambda e: e.timestamp)

        # Find the last entry before target time
        target_entry = None
        for entry in entries:
            if entry.timestamp <= target_time:
                target_entry = entry
            else:
                break

        if target_entry and target_entry.after_state:
            return {
                "entry_id": target_entry.entry_id,
                "timestamp": target_entry.timestamp.isoformat(),
                "state": target_entry.after_state,
            }

        return None

    def get_feedback_impact(
        self,
        feedback_ids: list[str],
    ) -> list[AuditEntry]:
        """Get audit entries related to specific feedback.

        Args:
            feedback_ids: Feedback IDs to trace

        Returns:
            Audit entries impacted by the feedback
        """
        impacted = []
        for entry in self._entries:
            if entry.source_feedback:
                if any(fid in entry.source_feedback for fid in feedback_ids):
                    impacted.append(entry)
        return impacted

    def get_statistics(
        self,
        days: int = 30,
    ) -> dict[str, Any]:
        """Get audit statistics.

        Args:
            days: Number of days to analyze

        Returns:
            Statistics dictionary
        """
        from datetime import timedelta

        cutoff = datetime.utcnow() - timedelta(days=days)

        recent = [e for e in self._entries if e.timestamp >= cutoff]

        # Count by action
        action_counts: dict[str, int] = {}
        for entry in recent:
            action = entry.action.value
            action_counts[action] = action_counts.get(action, 0) + 1

        # Count by actor
        actor_counts: dict[str, int] = {}
        for entry in recent:
            actor_counts[entry.actor] = actor_counts.get(entry.actor, 0) + 1

        # Count by entity type
        entity_counts: dict[str, int] = {}
        for entry in recent:
            entity_counts[entry.entity_type] = entity_counts.get(entry.entity_type, 0) + 1

        return {
            "total_entries": len(recent),
            "period_days": days,
            "action_distribution": action_counts,
            "actor_activity": actor_counts,
            "entity_types": entity_counts,
        }

    def cleanup_old_entries(self) -> int:
        """Remove entries older than retention period.

        Returns:
            Number of entries removed
        """
        from datetime import timedelta

        cutoff = datetime.utcnow() - timedelta(days=self.config.retention_days)

        old_count = len(self._entries)
        self._entries = [e for e in self._entries if e.timestamp >= cutoff]
        removed = old_count - len(self._entries)

        if removed:
            logger.info(
                f"Cleaned up {removed} audit entries older than {self.config.retention_days} days"
            )

        return removed

    def _setup_file_logging(self) -> None:
        """Set up file-based logging."""
        import os

        if self.config.log_file_path:
            os.makedirs(os.path.dirname(self.config.log_file_path), exist_ok=True)
            self._file_handler = logging.FileHandler(self.config.log_file_path)
            self._file_handler.setFormatter(logging.Formatter("%(asctime)s - %(message)s"))

    def _log_to_file(self, entry: AuditEntry) -> None:
        """Log entry to file."""
        if self._file_handler:
            record = logging.LogRecord(
                name="audit",
                level=logging.INFO,
                pathname="",
                lineno=0,
                msg=f"{entry.action.value}|{entry.actor}|{entry.entity_type}|{entry.entity_id}|{entry.description}",
                args=(),
                exc_info=None,
            )
            self._file_handler.emit(record)
