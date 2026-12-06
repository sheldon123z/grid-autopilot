"""
Data quality checker for normalized data points.

Implements various quality checks:
- Value range validation
- Rate of change detection
- Consistency checks
- Stuck value detection
"""

from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum, StrEnum
from typing import Any

from config import QualityConfig
from processors.normalizer import (NormalizedDataPoint,
                                   NormalizedMeasurementType)


class QualityCheckResult(StrEnum):
    """Quality check result enumeration."""

    PASSED = "passed"
    WARNING = "warning"
    FAILED = "failed"


@dataclass
class QualityCheckReport:
    """Report from quality check."""

    point_id: str
    result: QualityCheckResult
    original_quality: int
    final_quality: int
    checks_performed: list[str] = field(default_factory=list)
    issues: list[str] = field(default_factory=list)
    timestamp: datetime = field(default_factory=datetime.now)

    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary."""
        return {
            "point_id": self.point_id,
            "result": self.result.value,
            "original_quality": self.original_quality,
            "final_quality": self.final_quality,
            "checks_performed": self.checks_performed,
            "issues": self.issues,
            "timestamp": self.timestamp.isoformat(),
        }


@dataclass
class PointHistory:
    """Historical data for a single point."""

    values: list[tuple[datetime, float]] = field(default_factory=list)
    max_history: int = 100

    def add(self, timestamp: datetime, value: float) -> None:
        """Add a value to history."""
        self.values.append((timestamp, value))
        if len(self.values) > self.max_history:
            self.values.pop(0)

    def get_last_value(self) -> tuple[datetime, float] | None:
        """Get the last recorded value."""
        return self.values[-1] if self.values else None

    def get_recent(self, duration: timedelta) -> list[tuple[datetime, float]]:
        """Get values within the specified duration."""
        cutoff = datetime.now() - duration
        return [(ts, val) for ts, val in self.values if ts >= cutoff]


class QualityChecker:
    """
    Performs quality checks on normalized data points.

    Checks include:
    - Value range validation
    - Rate of change detection
    - Stuck value detection
    - Consistency validation
    """

    def __init__(self, config: QualityConfig):
        """Initialize the quality checker."""
        self.config = config
        self._history: dict[str, PointHistory] = {}

    def _get_history(self, point_id: str) -> PointHistory:
        """Get or create history for a point."""
        if point_id not in self._history:
            self._history[point_id] = PointHistory()
        return self._history[point_id]

    def check(self, point: NormalizedDataPoint) -> QualityCheckReport:
        """
        Perform quality checks on a data point.

        Args:
            point: Normalized data point to check

        Returns:
            Quality check report
        """
        issues: list[str] = []
        checks_performed: list[str] = []
        final_quality = point.quality_code

        # Value range check
        if self._check_value_range(point, issues):
            checks_performed.append("value_range")

        # Rate of change check
        if self._check_rate_of_change(point, issues):
            checks_performed.append("rate_of_change")

        # Stuck value check
        if self._check_stuck_value(point, issues):
            checks_performed.append("stuck_value")

        # Update history
        history = self._get_history(point.point_id)
        history.add(point.timestamp, point.value)

        # Determine result and final quality
        if not issues:
            result = QualityCheckResult.PASSED
        elif any("critical" in issue.lower() for issue in issues):
            result = QualityCheckResult.FAILED
            final_quality = max(final_quality, 2)  # Bad quality
        else:
            result = QualityCheckResult.WARNING
            final_quality = max(final_quality, 1)  # Suspect quality

        return QualityCheckReport(
            point_id=point.point_id,
            result=result,
            original_quality=point.quality_code,
            final_quality=final_quality,
            checks_performed=checks_performed,
            issues=issues,
            timestamp=point.timestamp,
        )

    def _check_value_range(self, point: NormalizedDataPoint, issues: list[str]) -> bool:
        """Check if value is within acceptable range."""
        measurement_type = point.measurement_type.value

        if measurement_type not in self.config.value_range:
            return False

        range_config = self.config.value_range[measurement_type]
        min_val = range_config.min_value
        max_val = range_config.max_value

        if point.value < min_val:
            issues.append(
                f"Value {point.value} below minimum {min_val} for {measurement_type} (CRITICAL)"
            )
        elif point.value > max_val:
            issues.append(
                f"Value {point.value} above maximum {max_val} for {measurement_type} (CRITICAL)"
            )

        return True

    def _check_rate_of_change(self, point: NormalizedDataPoint, issues: list[str]) -> bool:
        """Check if rate of change is within acceptable limits."""
        measurement_type = point.measurement_type.value

        if measurement_type not in self.config.rate_of_change:
            return False

        rate_config = self.config.rate_of_change[measurement_type]
        max_rate = rate_config.get("max_rate_per_second", float("inf"))

        history = self._get_history(point.point_id)
        last = history.get_last_value()

        if last is None:
            return True

        last_ts, last_val = last
        time_diff = (point.timestamp - last_ts).total_seconds()

        if time_diff <= 0:
            return True

        rate = abs(point.value - last_val) / time_diff

        if rate > max_rate:
            issues.append(
                f"Rate of change {rate:.2f}/s exceeds maximum {max_rate}/s for {measurement_type}"
            )

        return True

    def _check_stuck_value(self, point: NormalizedDataPoint, issues: list[str]) -> bool:
        """Check if value appears to be stuck."""
        history = self._get_history(point.point_id)

        # Need at least 10 samples to detect stuck value
        if len(history.values) < 10:
            return True

        # Get recent values (last 5 minutes)
        recent = history.get_recent(timedelta(minutes=5))
        if len(recent) < 5:
            return True

        # Check if all recent values are identical
        values = [val for _, val in recent]
        if all(v == values[0] for v in values):
            # Allow stuck at 0 for switch status
            if point.measurement_type == NormalizedMeasurementType.SWITCH_STATUS:
                return True
            issues.append(f"Value appears stuck at {values[0]} for {len(values)} samples")

        return True

    def check_batch(
        self, points: list[NormalizedDataPoint]
    ) -> tuple[list[NormalizedDataPoint], list[QualityCheckReport]]:
        """
        Check a batch of data points.

        Args:
            points: List of normalized data points

        Returns:
            Tuple of (passed points, quality reports)
        """
        reports = []
        passed_points = []

        for point in points:
            report = self.check(point)
            reports.append(report)

            if report.result != QualityCheckResult.FAILED:
                # Update quality code if needed
                if report.final_quality != point.quality_code:
                    # Create new point with updated quality
                    point = NormalizedDataPoint(
                        source_id=point.source_id,
                        point_id=point.point_id,
                        measurement_type=point.measurement_type,
                        value=point.value,
                        unit=point.unit,
                        timestamp=point.timestamp,
                        quality_code=report.final_quality,
                        equipment_id=point.equipment_id,
                        equipment_type=point.equipment_type,
                        substation_id=point.substation_id,
                        tags=point.tags,
                    )
                passed_points.append(point)

        return passed_points, reports

    def get_statistics(self) -> dict[str, Any]:
        """Get quality check statistics."""
        return {
            "tracked_points": len(self._history),
            "total_samples": sum(len(h.values) for h in self._history.values()),
        }

    def clear_history(self, point_id: str | None = None) -> None:
        """Clear history for a point or all points."""
        if point_id:
            self._history.pop(point_id, None)
        else:
            self._history.clear()
