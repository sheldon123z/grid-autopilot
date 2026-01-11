"""
Regulation update notification system.

Tracks version changes and provides notifications for downstream review.
"""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field


class RegulationUpdate(BaseModel):
    """Represents a regulation update notification."""

    update_id: str
    regulation_id: str
    previous_version: Optional[str] = None
    new_version: str
    effective_date: Optional[str] = None
    notes: Optional[str] = None
    affected_rules: list[str] = Field(default_factory=list)
    created_at: str = Field(default_factory=lambda: datetime.utcnow().isoformat())
    acknowledged: bool = False


class RegulationUpdateNotifier:
    """Tracks regulation versions and emits update notifications."""

    def __init__(self):
        self._updates: list[RegulationUpdate] = []
        self._versions: dict[str, str] = {}

    def record_update(
        self,
        regulation_id: str,
        new_version: str,
        effective_date: Optional[str] = None,
        notes: Optional[str] = None,
        affected_rules: Optional[list[str]] = None,
    ) -> RegulationUpdate:
        """Record a regulation update and return the notification."""
        prev_version = self._versions.get(regulation_id)
        self._versions[regulation_id] = new_version

        update = RegulationUpdate(
            update_id=f"reg_update_{len(self._updates) + 1}",
            regulation_id=regulation_id,
            previous_version=prev_version,
            new_version=new_version,
            effective_date=effective_date,
            notes=notes,
            affected_rules=affected_rules or [],
        )
        self._updates.append(update)
        return update

    def list_updates(self, include_acknowledged: bool = False) -> list[RegulationUpdate]:
        """List regulation update notifications."""
        if include_acknowledged:
            return list(self._updates)
        return [u for u in self._updates if not u.acknowledged]

    def acknowledge(self, update_id: str) -> Optional[RegulationUpdate]:
        """Mark an update as acknowledged."""
        for update in self._updates:
            if update.update_id == update_id:
                update.acknowledged = True
                return update
        return None
