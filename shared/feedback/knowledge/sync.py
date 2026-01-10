"""
Knowledge base synchronization.

Handles synchronization of external updates to knowledge bases.
"""

import logging
import uuid
from datetime import datetime
from enum import Enum
from typing import Any, Optional

from pydantic import BaseModel, Field

logger = logging.getLogger(__name__)


class SyncType(str, Enum):
    """Types of synchronization."""

    REGULATION = "regulation"
    PROCEDURE = "procedure"
    CASE = "case"
    DEVICE_DATA = "device_data"


class SyncStatus(str, Enum):
    """Synchronization status."""

    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"
    REQUIRES_APPROVAL = "requires_approval"


class RuleChange(BaseModel):
    """A change to a rule."""

    rule_id: str
    change_type: str  # added, modified, removed
    old_value: Optional[str] = None
    new_value: Optional[str] = None
    affected_procedures: list[str] = Field(default_factory=list)


class SyncResult(BaseModel):
    """Result of a synchronization operation."""

    sync_id: str
    sync_type: SyncType
    status: SyncStatus
    started_at: datetime = Field(default_factory=datetime.utcnow)
    completed_at: Optional[datetime] = None
    source_url: Optional[str] = None
    source_version: Optional[str] = None
    changes_detected: int = 0
    changes_applied: int = 0
    rule_changes: list[RuleChange] = Field(default_factory=list)
    affected_decisions: list[str] = Field(default_factory=list)
    error: Optional[str] = None
    metadata: dict[str, Any] = Field(default_factory=dict)


class KnowledgeVersion(BaseModel):
    """A version of the knowledge base."""

    version_id: str
    created_at: datetime = Field(default_factory=datetime.utcnow)
    source: str
    sync_id: str
    description: Optional[str] = None
    is_active: bool = True


class SyncConfig(BaseModel):
    """Configuration for knowledge sync."""

    enable_auto_sync: bool = Field(True, description="Enable automatic synchronization")
    sync_interval_hours: int = Field(24, description="Hours between syncs")
    require_approval: bool = Field(True, description="Require approval for changes")
    backup_before_sync: bool = Field(True, description="Backup before syncing")
    max_versions: int = Field(10, description="Maximum versions to keep")


class KnowledgeSync:
    """Synchronizes knowledge bases with external sources.

    Handles:
    - Regulation document parsing
    - Rule change extraction
    - Verification rule base updates
    - Historical decision flagging
    """

    def __init__(
        self,
        config: Optional[SyncConfig] = None,
        rule_parser: Optional[Any] = None,
        vectorizer: Optional[Any] = None,
    ):
        """Initialize knowledge sync.

        Args:
            config: Sync configuration
            rule_parser: Parser for regulation documents
            vectorizer: Vectorizer for embedding generation
        """
        self.config = config or SyncConfig()
        self.rule_parser = rule_parser
        self.vectorizer = vectorizer
        self._versions: list[KnowledgeVersion] = []
        self._pending_syncs: list[SyncResult] = []

    async def sync_regulations(
        self,
        source_url: str,
        document_content: str,
        source_version: Optional[str] = None,
    ) -> SyncResult:
        """Synchronize regulation updates.

        Args:
            source_url: URL or path of the regulation source
            document_content: Content of the regulation document
            source_version: Version of the source document

        Returns:
            Synchronization result
        """
        sync_result = SyncResult(
            sync_id=f"sync_{uuid.uuid4().hex[:12]}",
            sync_type=SyncType.REGULATION,
            status=SyncStatus.IN_PROGRESS,
            source_url=source_url,
            source_version=source_version,
        )

        try:
            # Parse regulation document
            parsed_rules = await self._parse_regulation(document_content)

            # Extract rule changes
            rule_changes = await self._extract_changes(parsed_rules)
            sync_result.rule_changes = rule_changes
            sync_result.changes_detected = len(rule_changes)

            # Flag affected historical decisions
            if rule_changes:
                affected = await self._flag_affected_decisions(rule_changes)
                sync_result.affected_decisions = affected

            # Check if approval required
            if self.config.require_approval and rule_changes:
                sync_result.status = SyncStatus.REQUIRES_APPROVAL
                self._pending_syncs.append(sync_result)
            else:
                # Apply changes directly
                applied = await self._apply_rule_changes(rule_changes)
                sync_result.changes_applied = applied
                sync_result.status = SyncStatus.COMPLETED
                sync_result.completed_at = datetime.utcnow()

                # Create new version
                self._create_version(sync_result)

            logger.info(f"Regulation sync completed: {sync_result.sync_id}")
            return sync_result

        except Exception as e:
            logger.error(f"Regulation sync failed: {e}")
            sync_result.status = SyncStatus.FAILED
            sync_result.error = str(e)
            return sync_result

    async def sync_procedures(
        self,
        procedure_data: list[dict[str, Any]],
        source: str = "manual",
    ) -> SyncResult:
        """Synchronize procedure updates.

        Args:
            procedure_data: Procedure data to sync
            source: Source of the update

        Returns:
            Synchronization result
        """
        sync_result = SyncResult(
            sync_id=f"sync_{uuid.uuid4().hex[:12]}",
            sync_type=SyncType.PROCEDURE,
            status=SyncStatus.IN_PROGRESS,
            source_url=source,
        )

        try:
            # Process procedure updates
            changes = 0
            for procedure in procedure_data:
                # In production, this would update the procedure database
                changes += 1

            sync_result.changes_detected = changes
            sync_result.changes_applied = changes
            sync_result.status = SyncStatus.COMPLETED
            sync_result.completed_at = datetime.utcnow()

            logger.info(f"Procedure sync completed: {sync_result.sync_id}")
            return sync_result

        except Exception as e:
            logger.error(f"Procedure sync failed: {e}")
            sync_result.status = SyncStatus.FAILED
            sync_result.error = str(e)
            return sync_result

    async def approve_sync(self, sync_id: str, approver: str) -> bool:
        """Approve a pending synchronization.

        Args:
            sync_id: Sync to approve
            approver: Person approving

        Returns:
            True if approved and applied
        """
        pending = next(
            (s for s in self._pending_syncs if s.sync_id == sync_id),
            None,
        )

        if not pending:
            logger.warning(f"Sync {sync_id} not found in pending")
            return False

        try:
            # Apply the changes
            applied = await self._apply_rule_changes(pending.rule_changes)
            pending.changes_applied = applied
            pending.status = SyncStatus.COMPLETED
            pending.completed_at = datetime.utcnow()
            pending.metadata["approved_by"] = approver
            pending.metadata["approved_at"] = datetime.utcnow().isoformat()

            # Remove from pending
            self._pending_syncs.remove(pending)

            # Create version
            self._create_version(pending)

            logger.info(f"Sync {sync_id} approved by {approver}")
            return True

        except Exception as e:
            logger.error(f"Failed to apply approved sync: {e}")
            return False

    async def reject_sync(self, sync_id: str, rejector: str, reason: str) -> bool:
        """Reject a pending synchronization.

        Args:
            sync_id: Sync to reject
            rejector: Person rejecting
            reason: Rejection reason

        Returns:
            True if rejected
        """
        pending = next(
            (s for s in self._pending_syncs if s.sync_id == sync_id),
            None,
        )

        if not pending:
            return False

        pending.status = SyncStatus.FAILED
        pending.error = f"Rejected by {rejector}: {reason}"
        self._pending_syncs.remove(pending)

        logger.info(f"Sync {sync_id} rejected by {rejector}")
        return True

    def get_pending_syncs(self) -> list[SyncResult]:
        """Get all pending synchronizations.

        Returns:
            List of pending syncs
        """
        return self._pending_syncs.copy()

    def get_version_history(self) -> list[KnowledgeVersion]:
        """Get version history.

        Returns:
            List of versions
        """
        return sorted(self._versions, key=lambda v: v.created_at, reverse=True)

    def get_version_at_time(self, timestamp: datetime) -> Optional[KnowledgeVersion]:
        """Get version at a specific point in time.

        Args:
            timestamp: Point in time

        Returns:
            Version active at that time or None
        """
        versions = sorted(self._versions, key=lambda v: v.created_at, reverse=True)
        for version in versions:
            if version.created_at <= timestamp:
                return version
        return None

    async def rollback_to_version(self, version_id: str) -> bool:
        """Rollback to a previous version.

        Args:
            version_id: Version to rollback to

        Returns:
            True if successful
        """
        target = next(
            (v for v in self._versions if v.version_id == version_id),
            None,
        )

        if not target:
            return False

        # Deactivate current versions
        for version in self._versions:
            if version.is_active:
                version.is_active = False

        # Activate target version
        target.is_active = True

        logger.info(f"Rolled back to version {version_id}")
        return True

    async def _parse_regulation(self, content: str) -> list[dict[str, Any]]:
        """Parse regulation document."""
        # In production, this would use the rule parser
        # For now, return mock parsed rules
        return [
            {"rule_id": "R001", "text": "Rule content", "category": "safety"},
        ]

    async def _extract_changes(
        self,
        parsed_rules: list[dict[str, Any]],
    ) -> list[RuleChange]:
        """Extract rule changes from parsed rules."""
        # In production, this would compare against existing rules
        # For now, return empty list (no changes)
        return []

    async def _flag_affected_decisions(
        self,
        rule_changes: list[RuleChange],
    ) -> list[str]:
        """Flag historical decisions affected by rule changes."""
        # In production, this would query decision database
        # For now, return empty list
        return []

    async def _apply_rule_changes(
        self,
        rule_changes: list[RuleChange],
    ) -> int:
        """Apply rule changes to the knowledge base."""
        # In production, this would update the rule database
        return len(rule_changes)

    def _create_version(self, sync_result: SyncResult) -> KnowledgeVersion:
        """Create a new knowledge version."""
        version = KnowledgeVersion(
            version_id=f"kv_{uuid.uuid4().hex[:8]}",
            source=sync_result.source_url or "unknown",
            sync_id=sync_result.sync_id,
            description=f"Sync {sync_result.sync_type.value}: {sync_result.changes_applied} changes",
        )

        # Deactivate old versions
        for v in self._versions:
            v.is_active = False

        self._versions.append(version)

        # Cleanup old versions
        self._cleanup_versions()

        return version

    def _cleanup_versions(self) -> None:
        """Clean up old versions to stay within limit."""
        if len(self._versions) <= self.config.max_versions:
            return

        # Sort by created_at and keep newest
        sorted_versions = sorted(self._versions, key=lambda v: v.created_at)
        to_remove = len(sorted_versions) - self.config.max_versions
        self._versions = sorted_versions[to_remove:]
