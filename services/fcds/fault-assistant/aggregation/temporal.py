"""
Temporal alarm grouping.

Groups alarms based on temporal proximity and sequence patterns.
"""

import logging
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field

from ..models.alarm import AlarmCorrelation, AlarmGroup, RawAlarm

logger = logging.getLogger(__name__)


class TemporalConfig(BaseModel):
    """Configuration for temporal grouping."""

    window_seconds: float = Field(5.0, description="Time window for grouping in seconds")
    max_gap_seconds: float = Field(2.0, description="Maximum gap between related alarms")
    sequence_detection: bool = Field(True, description="Enable sequence pattern detection")


class TemporalGrouper:
    """Groups alarms based on temporal proximity."""

    def __init__(self, config: Optional[TemporalConfig] = None):
        """Initialize temporal grouper.

        Args:
            config: Grouping configuration
        """
        self.config = config or TemporalConfig()

    def group(self, alarms: list[RawAlarm]) -> list[AlarmGroup]:
        """Group alarms by temporal proximity.

        Args:
            alarms: List of raw alarms to group

        Returns:
            List of alarm groups
        """
        if not alarms:
            return []

        # Sort by timestamp
        sorted_alarms = sorted(alarms, key=lambda a: a.timestamp)

        groups: list[AlarmGroup] = []
        current_group_alarms: list[RawAlarm] = []
        group_counter = 0

        for alarm in sorted_alarms:
            if not current_group_alarms:
                current_group_alarms.append(alarm)
                continue

            # Check if alarm is within gap threshold
            last_alarm = current_group_alarms[-1]
            time_diff = (alarm.timestamp - last_alarm.timestamp).total_seconds()

            if time_diff <= self.config.max_gap_seconds:
                current_group_alarms.append(alarm)
            else:
                # Create group from current alarms
                if len(current_group_alarms) > 0:
                    group = self._create_group(current_group_alarms, group_counter)
                    groups.append(group)
                    group_counter += 1

                # Start new group
                current_group_alarms = [alarm]

        # Handle remaining alarms
        if current_group_alarms:
            group = self._create_group(current_group_alarms, group_counter)
            groups.append(group)

        return groups

    def _create_group(
        self,
        alarms: list[RawAlarm],
        group_id: int,
    ) -> AlarmGroup:
        """Create an alarm group from a list of alarms."""
        # Find primary alarm (usually first protection action or highest severity)
        primary = self._find_primary_alarm(alarms)

        # Create correlations
        correlations = self._create_temporal_correlations(alarms)

        # Extract affected equipment and substations
        affected_equipment = list(set(a.device_id for a in alarms))
        affected_substations = list(set(a.substation for a in alarms if a.substation))

        return AlarmGroup(
            group_id=f"temporal_{group_id}_{datetime.utcnow().strftime('%Y%m%d%H%M%S')}",
            primary_alarm_id=primary.id,
            alarm_ids=[a.id for a in alarms],
            correlations=correlations,
            time_span_start=min(a.timestamp for a in alarms),
            time_span_end=max(a.timestamp for a in alarms),
            affected_equipment=affected_equipment,
            affected_substations=affected_substations,
        )

    def _find_primary_alarm(self, alarms: list[RawAlarm]) -> RawAlarm:
        """Find the primary/root alarm in a group.

        Priority: protection actions > breaker trips > other alarms
        """
        from ..models.alarm import AlarmSeverity, AlarmType

        # Priority scoring
        priority_order = {
            AlarmType.PROTECTION_ACTION: 0,
            AlarmType.BREAKER_FAILURE: 1,
            AlarmType.BREAKER_TRIP: 2,
            AlarmType.GROUND_FAULT: 3,
            AlarmType.PHASE_FAULT: 4,
        }

        severity_order = {
            AlarmSeverity.CRITICAL: 0,
            AlarmSeverity.MAJOR: 1,
            AlarmSeverity.MINOR: 2,
            AlarmSeverity.WARNING: 3,
            AlarmSeverity.INFO: 4,
        }

        def score(alarm: RawAlarm) -> tuple:
            type_score = priority_order.get(alarm.type, 10)
            severity_score = severity_order.get(alarm.severity, 5)
            time_score = alarm.timestamp.timestamp()
            return (type_score, severity_score, time_score)

        return min(alarms, key=score)

    def _create_temporal_correlations(
        self,
        alarms: list[RawAlarm],
    ) -> list[AlarmCorrelation]:
        """Create temporal correlations between alarms."""
        correlations = []

        for i, alarm1 in enumerate(alarms):
            for alarm2 in alarms[i + 1 :]:
                time_diff = (alarm2.timestamp - alarm1.timestamp).total_seconds() * 1000

                # Only correlate alarms within the window
                if time_diff <= self.config.window_seconds * 1000:
                    # Calculate confidence based on time proximity
                    confidence = max(0.5, 1.0 - (time_diff / (self.config.window_seconds * 1000)))

                    correlations.append(
                        AlarmCorrelation(
                            alarm_id_1=alarm1.id,
                            alarm_id_2=alarm2.id,
                            correlation_type="temporal",
                            confidence=confidence,
                            time_delta_ms=time_diff,
                            explanation=f"Occurred within {time_diff:.0f}ms of each other",
                        )
                    )

        return correlations

    def detect_sequences(
        self,
        alarms: list[RawAlarm],
    ) -> list[dict]:
        """Detect known alarm sequence patterns.

        Args:
            alarms: List of alarms to analyze

        Returns:
            List of detected sequences with pattern names
        """
        if not self.config.sequence_detection:
            return []

        sequences = []
        sorted_alarms = sorted(alarms, key=lambda a: a.timestamp)

        # Known patterns
        patterns = [
            {
                "name": "protection_trip_sequence",
                "pattern": ["protection_action", "breaker_trip"],
                "description": "Protection action followed by breaker trip",
            },
            {
                "name": "breaker_failure_sequence",
                "pattern": ["protection_action", "breaker_failure", "breaker_trip"],
                "description": "Breaker failure protection sequence",
            },
            {
                "name": "auto_reclose_failure",
                "pattern": [
                    "protection_action",
                    "breaker_trip",
                    "auto_reclose",
                    "protection_action",
                ],
                "description": "Failed auto-reclose sequence",
            },
        ]

        for pattern in patterns:
            match = self._find_pattern(sorted_alarms, pattern["pattern"])
            if match:
                sequences.append(
                    {
                        "pattern_name": pattern["name"],
                        "description": pattern["description"],
                        "matched_alarms": match,
                        "confidence": 0.9,
                    }
                )

        return sequences

    def _find_pattern(
        self,
        alarms: list[RawAlarm],
        pattern: list[str],
    ) -> Optional[list[str]]:
        """Find a specific pattern in alarm sequence."""
        alarm_types = [a.type.value for a in alarms]

        # Simple substring matching
        for i in range(len(alarm_types) - len(pattern) + 1):
            if alarm_types[i : i + len(pattern)] == pattern:
                return [alarms[j].id for j in range(i, i + len(pattern))]

        return None
