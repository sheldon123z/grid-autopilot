"""
Alarm Correlator for FCDS Alarm Fusion Service.

Handles alarm correlation including:
- Temporal correlation (time-based)
- Spatial correlation (topology-based)
- Causal correlation (root cause analysis)
- Correlation group management
"""

import asyncio
from abc import ABC, abstractmethod
from collections import defaultdict
from datetime import datetime, timedelta
from enum import Enum
from typing import Any, Optional

from pydantic import BaseModel, Field

from shared.models import generate_uuid

from .alarm_processor import AlarmEvent


class CorrelationType(str, Enum):
    """Types of alarm correlation."""
    TEMPORAL = "temporal"
    SPATIAL = "spatial"
    CAUSAL = "causal"
    TOPOLOGICAL = "topological"


class CorrelationConfidence(str, Enum):
    """Correlation confidence levels."""
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


class CorrelationResult(BaseModel):
    """Result of alarm correlation analysis."""

    correlation_id: str = Field(
        default_factory=generate_uuid,
        description="Unique correlation group ID"
    )
    correlation_type: CorrelationType = Field(
        ...,
        description="Type of correlation identified"
    )
    confidence: CorrelationConfidence = Field(
        default=CorrelationConfidence.MEDIUM,
        description="Confidence level of the correlation"
    )
    confidence_score: float = Field(
        default=0.5,
        ge=0.0,
        le=1.0,
        description="Numeric confidence score"
    )

    # Alarm references
    alarm_ids: list[str] = Field(
        default_factory=list,
        description="IDs of correlated alarms"
    )
    root_cause_alarm_id: Optional[str] = Field(
        default=None,
        description="ID of the identified root cause alarm"
    )
    symptom_alarm_ids: list[str] = Field(
        default_factory=list,
        description="IDs of symptom alarms"
    )

    # Timing
    created_at: datetime = Field(
        default_factory=datetime.now,
        description="When the correlation was identified"
    )
    time_span_seconds: float = Field(
        default=0.0,
        description="Time span of correlated alarms"
    )

    # Context
    rule_id: Optional[str] = Field(
        default=None,
        description="ID of the rule that matched"
    )
    rule_name: Optional[str] = Field(
        default=None,
        description="Name of the rule that matched"
    )
    explanation: str = Field(
        default="",
        description="Human-readable explanation of the correlation"
    )

    # Additional data
    properties: dict[str, Any] = Field(
        default_factory=dict,
        description="Additional correlation properties"
    )


class CorrelationRule(ABC):
    """
    Abstract base class for correlation rules.

    Subclasses implement specific correlation logic for different
    types of correlations (temporal, spatial, etc.).
    """

    def __init__(
        self,
        rule_id: str,
        name: str,
        enabled: bool = True,
        time_window_seconds: int = 30,
    ):
        """
        Initialize the correlation rule.

        Args:
            rule_id: Unique rule identifier
            name: Human-readable rule name
            enabled: Whether the rule is active
            time_window_seconds: Time window for correlation
        """
        self.rule_id = rule_id
        self.name = name
        self.enabled = enabled
        self.time_window_seconds = time_window_seconds

    @abstractmethod
    async def correlate(
        self, alarm: AlarmEvent, historical_alarms: list[AlarmEvent]
    ) -> Optional[CorrelationResult]:
        """
        Attempt to correlate an alarm with historical alarms.

        Args:
            alarm: The new alarm to correlate
            historical_alarms: List of recent historical alarms

        Returns:
            CorrelationResult if correlation found, None otherwise
        """
        pass

    def filter_by_time_window(
        self, alarm: AlarmEvent, historical_alarms: list[AlarmEvent]
    ) -> list[AlarmEvent]:
        """Filter historical alarms to those within the time window."""
        cutoff = alarm.timestamp - timedelta(seconds=self.time_window_seconds)
        return [
            a for a in historical_alarms
            if a.timestamp >= cutoff and a.alarm_id != alarm.alarm_id
        ]


class TemporalRule(CorrelationRule):
    """
    Temporal correlation rule.

    Correlates alarms based on time proximity and matching criteria.
    """

    def __init__(
        self,
        rule_id: str,
        name: str,
        time_window_seconds: int = 30,
        match_fields: Optional[list[str]] = None,
        min_alarm_count: int = 2,
        enabled: bool = True,
    ):
        """
        Initialize temporal correlation rule.

        Args:
            rule_id: Unique rule identifier
            name: Human-readable rule name
            time_window_seconds: Time window for correlation
            match_fields: Fields that must match for correlation
            min_alarm_count: Minimum alarms to form a correlation
            enabled: Whether the rule is active
        """
        super().__init__(rule_id, name, enabled, time_window_seconds)
        self.match_fields = match_fields or ["alarm_type"]
        self.min_alarm_count = min_alarm_count

    async def correlate(
        self, alarm: AlarmEvent, historical_alarms: list[AlarmEvent]
    ) -> Optional[CorrelationResult]:
        """
        Correlate alarms based on temporal proximity.

        Args:
            alarm: The new alarm to correlate
            historical_alarms: List of recent historical alarms

        Returns:
            CorrelationResult if correlation found, None otherwise
        """
        if not self.enabled:
            return None

        # Filter by time window
        candidates = self.filter_by_time_window(alarm, historical_alarms)
        if not candidates:
            return None

        # Find matching alarms
        matching_alarms = [alarm]
        for candidate in candidates:
            if self._matches_criteria(alarm, candidate):
                matching_alarms.append(candidate)

        # Check if we have enough alarms
        if len(matching_alarms) < self.min_alarm_count:
            return None

        # Sort by timestamp and determine root cause
        matching_alarms.sort(key=lambda a: a.timestamp)
        root_cause = matching_alarms[0]  # Earliest alarm is likely root cause
        symptoms = matching_alarms[1:]

        # Calculate confidence based on time clustering
        time_span = (
            matching_alarms[-1].timestamp - matching_alarms[0].timestamp
        ).total_seconds()
        confidence_score = self._calculate_confidence(matching_alarms, time_span)

        return CorrelationResult(
            correlation_type=CorrelationType.TEMPORAL,
            confidence=self._score_to_level(confidence_score),
            confidence_score=confidence_score,
            alarm_ids=[a.alarm_id for a in matching_alarms],
            root_cause_alarm_id=root_cause.alarm_id,
            symptom_alarm_ids=[a.alarm_id for a in symptoms],
            time_span_seconds=time_span,
            rule_id=self.rule_id,
            rule_name=self.name,
            explanation=f"Temporal correlation: {len(matching_alarms)} alarms "
                       f"within {time_span:.1f}s matching on {self.match_fields}",
        )

    def _matches_criteria(
        self, alarm1: AlarmEvent, alarm2: AlarmEvent
    ) -> bool:
        """Check if two alarms match the correlation criteria."""
        for field in self.match_fields:
            val1 = getattr(alarm1, field, None)
            val2 = getattr(alarm2, field, None)
            if val1 != val2:
                return False
        return True

    def _calculate_confidence(
        self, alarms: list[AlarmEvent], time_span: float
    ) -> float:
        """Calculate confidence score based on alarm clustering."""
        # More alarms in a shorter time = higher confidence
        alarm_density = len(alarms) / max(time_span, 1.0)
        base_confidence = min(0.5 + (alarm_density * 0.1), 0.95)

        # Adjust for severity - if multiple critical alarms, higher confidence
        critical_count = sum(
            1 for a in alarms if a.severity_value() <= 2
        )
        if critical_count > 1:
            base_confidence = min(base_confidence + 0.1, 0.98)

        return base_confidence

    def _score_to_level(self, score: float) -> CorrelationConfidence:
        """Convert numeric score to confidence level."""
        if score >= 0.8:
            return CorrelationConfidence.HIGH
        elif score >= 0.5:
            return CorrelationConfidence.MEDIUM
        else:
            return CorrelationConfidence.LOW


class SpatialRule(CorrelationRule):
    """
    Spatial correlation rule.

    Correlates alarms based on topology/electrical proximity.
    """

    def __init__(
        self,
        rule_id: str,
        name: str,
        time_window_seconds: int = 60,
        max_hop_distance: int = 2,
        topology_provider: Optional[Any] = None,
        enabled: bool = True,
    ):
        """
        Initialize spatial correlation rule.

        Args:
            rule_id: Unique rule identifier
            name: Human-readable rule name
            time_window_seconds: Time window for correlation
            max_hop_distance: Maximum topology hops for correlation
            topology_provider: Service to query topology relationships
            enabled: Whether the rule is active
        """
        super().__init__(rule_id, name, enabled, time_window_seconds)
        self.max_hop_distance = max_hop_distance
        self.topology_provider = topology_provider

        # Cache for topology relationships
        self._topology_cache: dict[str, set[str]] = {}

    async def correlate(
        self, alarm: AlarmEvent, historical_alarms: list[AlarmEvent]
    ) -> Optional[CorrelationResult]:
        """
        Correlate alarms based on spatial/topological proximity.

        Args:
            alarm: The new alarm to correlate
            historical_alarms: List of recent historical alarms

        Returns:
            CorrelationResult if correlation found, None otherwise
        """
        if not self.enabled:
            return None

        # Filter by time window
        candidates = self.filter_by_time_window(alarm, historical_alarms)
        if not candidates:
            return None

        # Get neighboring devices
        neighbors = await self._get_neighboring_devices(alarm.device_id)
        if not neighbors:
            return None

        # Find alarms from neighboring devices
        spatial_alarms = [alarm]
        for candidate in candidates:
            if candidate.device_id in neighbors:
                spatial_alarms.append(candidate)

        if len(spatial_alarms) < 2:
            return None

        # Sort by timestamp
        spatial_alarms.sort(key=lambda a: a.timestamp)

        # Root cause analysis - upstream device with earliest alarm
        root_cause = await self._identify_root_cause(spatial_alarms)
        root_cause_id = root_cause.alarm_id if root_cause else spatial_alarms[0].alarm_id

        time_span = (
            spatial_alarms[-1].timestamp - spatial_alarms[0].timestamp
        ).total_seconds()

        # Calculate confidence
        confidence_score = self._calculate_spatial_confidence(
            spatial_alarms, neighbors
        )

        return CorrelationResult(
            correlation_type=CorrelationType.SPATIAL,
            confidence=self._score_to_level(confidence_score),
            confidence_score=confidence_score,
            alarm_ids=[a.alarm_id for a in spatial_alarms],
            root_cause_alarm_id=root_cause_id,
            symptom_alarm_ids=[
                a.alarm_id for a in spatial_alarms
                if a.alarm_id != root_cause_id
            ],
            time_span_seconds=time_span,
            rule_id=self.rule_id,
            rule_name=self.name,
            explanation=f"Spatial correlation: {len(spatial_alarms)} alarms "
                       f"from topologically connected devices",
            properties={
                "device_ids": [a.device_id for a in spatial_alarms],
                "max_hop_distance": self.max_hop_distance,
            }
        )

    async def _get_neighboring_devices(self, device_id: str) -> set[str]:
        """
        Get devices within max_hop_distance of the given device.

        Uses topology provider if available, otherwise returns cached data.
        """
        if device_id in self._topology_cache:
            return self._topology_cache[device_id]

        neighbors: set[str] = set()

        if self.topology_provider:
            try:
                # Query topology service
                neighbors = await self.topology_provider.get_neighbors(
                    device_id, self.max_hop_distance
                )
            except Exception:
                # Fall back to mock data on error
                pass

        if not neighbors:
            # Mock implementation for testing
            # In production, this would query the topology service
            neighbors = self._mock_get_neighbors(device_id)

        self._topology_cache[device_id] = neighbors
        return neighbors

    def _mock_get_neighbors(self, device_id: str) -> set[str]:
        """Mock implementation for testing without topology service."""
        # Simple mock: extract substation prefix and find related devices
        parts = device_id.split("-")
        if len(parts) >= 2:
            prefix = parts[0]
            return {f"{prefix}-{i}" for i in range(1, 10)}
        return set()

    async def _identify_root_cause(
        self, alarms: list[AlarmEvent]
    ) -> Optional[AlarmEvent]:
        """
        Identify the root cause alarm from spatially correlated alarms.

        Uses topology position and timing to identify upstream root cause.
        """
        # Simple heuristic: earliest alarm with highest severity
        # In production, would use topology analysis
        sorted_alarms = sorted(
            alarms,
            key=lambda a: (a.timestamp, a.severity_value())
        )
        return sorted_alarms[0] if sorted_alarms else None

    def _calculate_spatial_confidence(
        self, alarms: list[AlarmEvent], neighbors: set[str]
    ) -> float:
        """Calculate confidence for spatial correlation."""
        # More devices involved = higher confidence
        unique_devices = len(set(a.device_id for a in alarms))
        device_ratio = unique_devices / max(len(neighbors), 1)

        # Base confidence
        confidence = 0.5 + (device_ratio * 0.3)

        # Adjust for severity alignment
        severities = [a.severity_value() for a in alarms]
        if len(set(severities)) == 1:
            # All same severity
            confidence += 0.1

        return min(confidence, 0.95)

    def _score_to_level(self, score: float) -> CorrelationConfidence:
        """Convert numeric score to confidence level."""
        if score >= 0.8:
            return CorrelationConfidence.HIGH
        elif score >= 0.5:
            return CorrelationConfidence.MEDIUM
        else:
            return CorrelationConfidence.LOW


class AlarmCorrelator:
    """
    Main alarm correlation engine.

    Manages correlation rules and processes alarms through
    the correlation pipeline.
    """

    def __init__(
        self,
        rules: Optional[list[CorrelationRule]] = None,
        history_window_seconds: int = 300,
        max_history_size: int = 10000,
    ):
        """
        Initialize the alarm correlator.

        Args:
            rules: List of correlation rules to apply
            history_window_seconds: How long to keep alarms in history
            max_history_size: Maximum alarms to keep in history
        """
        self.rules = rules or []
        self.history_window_seconds = history_window_seconds
        self.max_history_size = max_history_size

        # Alarm history for correlation
        self._alarm_history: list[AlarmEvent] = []
        self._history_lock = asyncio.Lock()

        # Correlation results
        self._correlation_groups: dict[str, CorrelationResult] = {}

        # Metrics
        self._metrics = {
            "total_processed": 0,
            "correlations_found": 0,
            "correlations_by_type": defaultdict(int),
        }

    def add_rule(self, rule: CorrelationRule) -> None:
        """Add a correlation rule."""
        self.rules.append(rule)

    def remove_rule(self, rule_id: str) -> bool:
        """Remove a correlation rule by ID."""
        for i, rule in enumerate(self.rules):
            if rule.rule_id == rule_id:
                del self.rules[i]
                return True
        return False

    async def correlate(self, alarm: AlarmEvent) -> list[CorrelationResult]:
        """
        Correlate an alarm with historical alarms.

        Args:
            alarm: The alarm to correlate

        Returns:
            List of correlation results found
        """
        self._metrics["total_processed"] += 1
        results: list[CorrelationResult] = []

        async with self._history_lock:
            # Clean old history
            await self._clean_history()

            # Apply each rule
            for rule in self.rules:
                if not rule.enabled:
                    continue

                try:
                    result = await rule.correlate(alarm, self._alarm_history)
                    if result:
                        results.append(result)
                        self._correlation_groups[result.correlation_id] = result
                        self._metrics["correlations_found"] += 1
                        self._metrics["correlations_by_type"][
                            result.correlation_type.value
                        ] += 1

                        # Update alarm with correlation info
                        alarm.correlation_id = result.correlation_id
                        alarm.related_alarm_ids = result.alarm_ids
                        if result.root_cause_alarm_id == alarm.alarm_id:
                            alarm.is_root_cause = True
                            alarm.root_cause_confidence = result.confidence_score
                except Exception as e:
                    # Log error but continue with other rules
                    print(f"Correlation rule {rule.rule_id} failed: {e}")

            # Add alarm to history
            self._alarm_history.append(alarm)

        return results

    async def correlate_batch(
        self, alarms: list[AlarmEvent]
    ) -> dict[str, list[CorrelationResult]]:
        """
        Correlate a batch of alarms.

        Args:
            alarms: List of alarms to correlate

        Returns:
            Dictionary mapping alarm_id to correlation results
        """
        results: dict[str, list[CorrelationResult]] = {}
        for alarm in alarms:
            results[alarm.alarm_id] = await self.correlate(alarm)
        return results

    async def _clean_history(self) -> None:
        """Remove old alarms from history."""
        cutoff = datetime.now() - timedelta(seconds=self.history_window_seconds)
        self._alarm_history = [
            a for a in self._alarm_history
            if a.timestamp >= cutoff
        ]

        # Trim if exceeding max size
        if len(self._alarm_history) > self.max_history_size:
            self._alarm_history = self._alarm_history[-self.max_history_size:]

    def get_correlation(self, correlation_id: str) -> Optional[CorrelationResult]:
        """Get a correlation result by ID."""
        return self._correlation_groups.get(correlation_id)

    def get_correlations_for_alarm(
        self, alarm_id: str
    ) -> list[CorrelationResult]:
        """Get all correlations involving a specific alarm."""
        return [
            result for result in self._correlation_groups.values()
            if alarm_id in result.alarm_ids
        ]

    def get_metrics(self) -> dict[str, Any]:
        """Get correlator metrics."""
        return {
            **self._metrics,
            "history_size": len(self._alarm_history),
            "active_correlations": len(self._correlation_groups),
            "rules_count": len(self.rules),
            "enabled_rules": sum(1 for r in self.rules if r.enabled),
        }

    async def clear_history(self) -> None:
        """Clear alarm history."""
        async with self._history_lock:
            self._alarm_history.clear()
            self._correlation_groups.clear()
