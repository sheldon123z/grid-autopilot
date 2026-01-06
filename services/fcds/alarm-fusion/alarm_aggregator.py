"""
Alarm Aggregator for FCDS Alarm Fusion Service.

Handles alarm aggregation including:
- Alarm grouping by various criteria
- Aggregation strategies (count, max severity, root cause)
- Storm detection and handling
- Alarm suppression during storms
"""

import asyncio
from collections import defaultdict
from datetime import datetime, timedelta
from enum import Enum
from typing import Any, Optional

from pydantic import BaseModel, Field

from shared.models import AlarmSeverity, generate_uuid

from .alarm_processor import AlarmEvent


class AggregationStrategy(str, Enum):
    """Alarm aggregation strategies."""
    COUNT = "count"
    MAX_SEVERITY = "max_severity"
    ROOT_CAUSE = "root_cause"
    TIME_BUCKET = "time_bucket"
    SUPPRESS = "suppress"


class StormStatus(str, Enum):
    """Alarm storm status."""
    NORMAL = "normal"
    WARNING = "warning"
    STORM = "storm"
    RECOVERY = "recovery"


class AlarmGroup(BaseModel):
    """
    Represents a group of aggregated alarms.
    """

    group_id: str = Field(
        default_factory=generate_uuid,
        description="Unique group identifier"
    )
    group_key: str = Field(
        ...,
        description="Key used for grouping"
    )

    # Timing
    created_at: datetime = Field(
        default_factory=datetime.now,
        description="When the group was created"
    )
    updated_at: datetime = Field(
        default_factory=datetime.now,
        description="When the group was last updated"
    )
    first_alarm_at: Optional[datetime] = Field(
        default=None,
        description="Timestamp of first alarm in group"
    )
    last_alarm_at: Optional[datetime] = Field(
        default=None,
        description="Timestamp of last alarm in group"
    )

    # Aggregation
    strategy: AggregationStrategy = Field(
        default=AggregationStrategy.COUNT,
        description="Aggregation strategy used"
    )
    alarm_count: int = Field(
        default=0,
        description="Total number of alarms in group"
    )
    alarm_ids: list[str] = Field(
        default_factory=list,
        description="IDs of alarms in group (may be sampled)"
    )

    # Representative alarm
    representative_alarm_id: Optional[str] = Field(
        default=None,
        description="ID of the representative alarm"
    )
    max_severity: Optional[AlarmSeverity] = Field(
        default=None,
        description="Maximum severity in the group"
    )
    root_cause_alarm_id: Optional[str] = Field(
        default=None,
        description="ID of identified root cause alarm"
    )

    # Grouping criteria
    device_id: Optional[str] = Field(
        default=None,
        description="Device ID if grouped by device"
    )
    alarm_type: Optional[str] = Field(
        default=None,
        description="Alarm type if grouped by type"
    )
    substation_id: Optional[str] = Field(
        default=None,
        description="Substation ID if grouped by substation"
    )

    # Storm info
    is_storm: bool = Field(
        default=False,
        description="Whether this group is part of a storm"
    )
    storm_id: Optional[str] = Field(
        default=None,
        description="Associated storm ID"
    )

    # Status
    active: bool = Field(
        default=True,
        description="Whether the group is still active"
    )
    suppressed: bool = Field(
        default=False,
        description="Whether alarms are suppressed"
    )

    # Additional properties
    properties: dict[str, Any] = Field(
        default_factory=dict,
        description="Additional group properties"
    )

    def add_alarm(self, alarm: AlarmEvent) -> None:
        """Add an alarm to the group."""
        self.alarm_count += 1
        self.updated_at = datetime.now()

        # Track alarm IDs (limit to prevent memory issues)
        if len(self.alarm_ids) < 100:
            self.alarm_ids.append(alarm.alarm_id)

        # Update timestamps
        if self.first_alarm_at is None or alarm.timestamp < self.first_alarm_at:
            self.first_alarm_at = alarm.timestamp
        if self.last_alarm_at is None or alarm.timestamp > self.last_alarm_at:
            self.last_alarm_at = alarm.timestamp

        # Update max severity
        if (
            self.max_severity is None
            or alarm.severity_value() < self._severity_value(self.max_severity)
        ):
            self.max_severity = alarm.severity
            self.representative_alarm_id = alarm.alarm_id

    def _severity_value(self, severity: AlarmSeverity) -> int:
        """Get numeric severity value."""
        severity_map = {
            AlarmSeverity.CRITICAL: 1,
            AlarmSeverity.MAJOR: 2,
            AlarmSeverity.MINOR: 3,
            AlarmSeverity.WARNING: 4,
            AlarmSeverity.INFO: 5,
        }
        return severity_map.get(severity, 5)

    def duration_seconds(self) -> float:
        """Get duration of the alarm group."""
        if self.first_alarm_at and self.last_alarm_at:
            return (self.last_alarm_at - self.first_alarm_at).total_seconds()
        return 0.0


class StormInfo(BaseModel):
    """Information about an alarm storm."""

    storm_id: str = Field(
        default_factory=generate_uuid,
        description="Unique storm identifier"
    )
    status: StormStatus = Field(
        default=StormStatus.NORMAL,
        description="Current storm status"
    )

    # Timing
    started_at: Optional[datetime] = Field(
        default=None,
        description="When the storm started"
    )
    peaked_at: Optional[datetime] = Field(
        default=None,
        description="When the storm reached peak"
    )
    ended_at: Optional[datetime] = Field(
        default=None,
        description="When the storm ended"
    )

    # Metrics
    total_alarms: int = Field(
        default=0,
        description="Total alarms during storm"
    )
    peak_rate_per_minute: float = Field(
        default=0.0,
        description="Peak alarm rate per minute"
    )
    current_rate_per_minute: float = Field(
        default=0.0,
        description="Current alarm rate per minute"
    )

    # Affected scope
    affected_devices: list[str] = Field(
        default_factory=list,
        description="IDs of affected devices"
    )
    affected_substations: list[str] = Field(
        default_factory=list,
        description="IDs of affected substations"
    )

    # Aggregation
    group_ids: list[str] = Field(
        default_factory=list,
        description="IDs of alarm groups in storm"
    )


class AggregationResult(BaseModel):
    """Result of alarm aggregation."""

    alarm: AlarmEvent
    group: Optional[AlarmGroup] = None
    was_aggregated: bool = False
    was_suppressed: bool = False
    storm_info: Optional[StormInfo] = None


class AlarmAggregator:
    """
    Main alarm aggregation engine.

    Groups alarms by specified criteria and applies
    aggregation strategies.
    """

    def __init__(
        self,
        group_by_fields: Optional[list[str]] = None,
        strategy: AggregationStrategy = AggregationStrategy.COUNT,
        time_window_seconds: int = 60,
        min_group_size: int = 3,
        storm_threshold: int = 100,
        storm_window_seconds: int = 60,
        suppression_enabled: bool = True,
    ):
        """
        Initialize the alarm aggregator.

        Args:
            group_by_fields: Fields to group alarms by
            strategy: Aggregation strategy to use
            time_window_seconds: Time window for aggregation
            min_group_size: Minimum alarms to form a group
            storm_threshold: Alarms per window to trigger storm
            storm_window_seconds: Time window for storm detection
            suppression_enabled: Enable suppression during storms
        """
        self.group_by_fields = group_by_fields or ["device_id", "alarm_type"]
        self.strategy = strategy
        self.time_window_seconds = time_window_seconds
        self.min_group_size = min_group_size
        self.storm_threshold = storm_threshold
        self.storm_window_seconds = storm_window_seconds
        self.suppression_enabled = suppression_enabled

        # State
        self._groups: dict[str, AlarmGroup] = {}
        self._recent_alarms: list[tuple[datetime, AlarmEvent]] = []
        self._current_storm: Optional[StormInfo] = None
        self._lock = asyncio.Lock()

        # Metrics
        self._metrics = {
            "total_processed": 0,
            "groups_created": 0,
            "alarms_aggregated": 0,
            "alarms_suppressed": 0,
            "storms_detected": 0,
        }

    async def aggregate(self, alarm: AlarmEvent) -> AggregationResult:
        """
        Aggregate an alarm into existing groups or create new group.

        Args:
            alarm: The alarm to aggregate

        Returns:
            AggregationResult with group and status info
        """
        self._metrics["total_processed"] += 1

        async with self._lock:
            # Track recent alarms for storm detection
            self._recent_alarms.append((datetime.now(), alarm))

            # Clean old alarms
            await self._clean_recent_alarms()

            # Check for storm condition
            storm_info = await self._check_storm()

            # Handle storm suppression
            if storm_info and storm_info.status == StormStatus.STORM:
                if self.suppression_enabled:
                    self._metrics["alarms_suppressed"] += 1
                    return AggregationResult(
                        alarm=alarm,
                        was_suppressed=True,
                        storm_info=storm_info,
                    )

            # Generate group key
            group_key = self._generate_group_key(alarm)

            # Find or create group
            group = await self._get_or_create_group(group_key, alarm)

            # Add alarm to group
            group.add_alarm(alarm)

            # Check if group should be reported
            was_aggregated = group.alarm_count >= self.min_group_size

            if was_aggregated:
                self._metrics["alarms_aggregated"] += 1

            return AggregationResult(
                alarm=alarm,
                group=group,
                was_aggregated=was_aggregated,
                storm_info=storm_info,
            )

    async def aggregate_batch(
        self, alarms: list[AlarmEvent]
    ) -> list[AggregationResult]:
        """
        Aggregate a batch of alarms.

        Args:
            alarms: List of alarms to aggregate

        Returns:
            List of aggregation results
        """
        results = []
        for alarm in alarms:
            result = await self.aggregate(alarm)
            results.append(result)
        return results

    def _generate_group_key(self, alarm: AlarmEvent) -> str:
        """Generate aggregation group key from alarm fields."""
        key_parts = []
        for field in sorted(self.group_by_fields):
            value = getattr(alarm, field, None)
            if value is not None:
                if hasattr(value, "value"):
                    key_parts.append(f"{field}={value.value}")
                else:
                    key_parts.append(f"{field}={value}")
            else:
                key_parts.append(f"{field}=null")
        return "|".join(key_parts)

    async def _get_or_create_group(
        self, group_key: str, alarm: AlarmEvent
    ) -> AlarmGroup:
        """Get existing group or create new one."""
        # Check if group exists and is still active
        if group_key in self._groups:
            group = self._groups[group_key]
            # Check if group is within time window
            if group.last_alarm_at:
                elapsed = (datetime.now() - group.last_alarm_at).total_seconds()
                if elapsed <= self.time_window_seconds:
                    return group

        # Create new group
        group = AlarmGroup(
            group_key=group_key,
            strategy=self.strategy,
            device_id=alarm.device_id,
            alarm_type=alarm.alarm_type.value if alarm.alarm_type else None,
            substation_id=alarm.substation_id,
        )

        self._groups[group_key] = group
        self._metrics["groups_created"] += 1

        return group

    async def _clean_recent_alarms(self) -> None:
        """Remove old alarms from recent list."""
        cutoff = datetime.now() - timedelta(seconds=self.storm_window_seconds)
        self._recent_alarms = [
            (ts, alarm) for ts, alarm in self._recent_alarms
            if ts >= cutoff
        ]

    async def _check_storm(self) -> Optional[StormInfo]:
        """Check if alarm storm condition exists."""
        alarm_count = len(self._recent_alarms)
        rate_per_minute = alarm_count * (60.0 / self.storm_window_seconds)

        if alarm_count >= self.storm_threshold:
            # Storm detected
            if self._current_storm is None:
                # New storm
                self._current_storm = StormInfo(
                    status=StormStatus.STORM,
                    started_at=datetime.now(),
                    total_alarms=alarm_count,
                    peak_rate_per_minute=rate_per_minute,
                    current_rate_per_minute=rate_per_minute,
                )
                self._metrics["storms_detected"] += 1

                # Collect affected devices
                affected = set()
                for _, alarm in self._recent_alarms:
                    affected.add(alarm.device_id)
                self._current_storm.affected_devices = list(affected)[:100]
            else:
                # Update existing storm
                self._current_storm.total_alarms += 1
                self._current_storm.current_rate_per_minute = rate_per_minute
                if rate_per_minute > self._current_storm.peak_rate_per_minute:
                    self._current_storm.peak_rate_per_minute = rate_per_minute
                    self._current_storm.peaked_at = datetime.now()

            return self._current_storm

        elif alarm_count >= self.storm_threshold * 0.5:
            # Warning level
            if self._current_storm and self._current_storm.status == StormStatus.STORM:
                self._current_storm.status = StormStatus.RECOVERY
                self._current_storm.current_rate_per_minute = rate_per_minute
            elif self._current_storm is None:
                self._current_storm = StormInfo(
                    status=StormStatus.WARNING,
                    current_rate_per_minute=rate_per_minute,
                )
            return self._current_storm

        else:
            # Normal level
            if self._current_storm and self._current_storm.status == StormStatus.RECOVERY:
                self._current_storm.status = StormStatus.NORMAL
                self._current_storm.ended_at = datetime.now()
                storm_info = self._current_storm
                self._current_storm = None
                return storm_info

            return None

    def get_active_groups(self) -> list[AlarmGroup]:
        """Get all active alarm groups."""
        return [g for g in self._groups.values() if g.active]

    def get_group(self, group_id: str) -> Optional[AlarmGroup]:
        """Get a specific alarm group."""
        for group in self._groups.values():
            if group.group_id == group_id:
                return group
        return None

    def get_groups_by_device(self, device_id: str) -> list[AlarmGroup]:
        """Get all groups for a specific device."""
        return [
            g for g in self._groups.values()
            if g.device_id == device_id and g.active
        ]

    def get_aggregated_alarms(
        self,
        min_count: int = 1,
        include_inactive: bool = False,
    ) -> list[AlarmGroup]:
        """
        Get aggregated alarm groups.

        Args:
            min_count: Minimum alarm count to include
            include_inactive: Whether to include inactive groups

        Returns:
            List of alarm groups meeting criteria
        """
        groups = []
        for group in self._groups.values():
            if not include_inactive and not group.active:
                continue
            if group.alarm_count >= min_count:
                groups.append(group)

        # Sort by alarm count descending
        return sorted(groups, key=lambda g: g.alarm_count, reverse=True)

    def get_current_storm(self) -> Optional[StormInfo]:
        """Get current storm information if any."""
        return self._current_storm

    def get_metrics(self) -> dict[str, Any]:
        """Get aggregator metrics."""
        return {
            **self._metrics,
            "active_groups": len([g for g in self._groups.values() if g.active]),
            "total_groups": len(self._groups),
            "recent_alarm_count": len(self._recent_alarms),
            "storm_status": (
                self._current_storm.status.value
                if self._current_storm
                else StormStatus.NORMAL.value
            ),
        }

    async def expire_groups(self) -> int:
        """
        Expire old groups and mark them inactive.

        Returns:
            Number of groups expired
        """
        expired = 0
        cutoff = datetime.now() - timedelta(seconds=self.time_window_seconds * 2)

        async with self._lock:
            for group in self._groups.values():
                if group.active and group.last_alarm_at:
                    if group.last_alarm_at < cutoff:
                        group.active = False
                        expired += 1

        return expired

    async def clear(self) -> None:
        """Clear all groups and state."""
        async with self._lock:
            self._groups.clear()
            self._recent_alarms.clear()
            self._current_storm = None
