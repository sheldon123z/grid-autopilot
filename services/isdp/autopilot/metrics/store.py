"""
Metrics Store

Provides time-series storage for metrics using TimescaleDB.
"""

import logging
from datetime import datetime, timedelta
from enum import Enum
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field

logger = logging.getLogger(__name__)


class AggregationType(str, Enum):
    """Types of metric aggregation."""

    SUM = "sum"
    AVG = "avg"
    MIN = "min"
    MAX = "max"
    COUNT = "count"
    P50 = "p50"
    P95 = "p95"
    P99 = "p99"


class MetricPoint(BaseModel):
    """A single metric data point."""

    metric_name: str
    value: float
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    tags: Dict[str, str] = Field(default_factory=dict)
    labels: Dict[str, str] = Field(default_factory=dict)


class MetricSeries(BaseModel):
    """A time series of metric points."""

    metric_name: str
    points: List[MetricPoint] = Field(default_factory=list)
    start_time: datetime
    end_time: datetime
    resolution: str = "1m"  # 1m, 5m, 1h, 1d


class AggregatedMetric(BaseModel):
    """Aggregated metric value."""

    metric_name: str
    aggregation: AggregationType
    value: float
    count: int
    start_time: datetime
    end_time: datetime
    tags: Dict[str, str] = Field(default_factory=dict)


class MetricsStore:
    """
    Time-series storage for metrics.

    Supports:
    - Point writes with tags
    - Time-range queries
    - Aggregations (sum, avg, min, max, percentiles)
    - Downsampling for long-term storage
    """

    def __init__(self, db_client=None):
        """
        Initialize MetricsStore.

        Args:
            db_client: TimescaleDB/PostgreSQL client
        """
        self.db = db_client

        # In-memory storage for development/testing
        self._metrics: Dict[str, List[MetricPoint]] = {}

    async def write_point(
        self,
        metric_name: str,
        value: float,
        timestamp: Optional[datetime] = None,
        tags: Optional[Dict[str, str]] = None,
    ) -> None:
        """
        Write a single metric point.

        Args:
            metric_name: Name of the metric
            value: Metric value
            timestamp: Point timestamp (default: now)
            tags: Optional tags for filtering
        """
        point = MetricPoint(
            metric_name=metric_name,
            value=value,
            timestamp=timestamp or datetime.utcnow(),
            tags=tags or {},
        )

        if metric_name not in self._metrics:
            self._metrics[metric_name] = []
        self._metrics[metric_name].append(point)

        logger.debug(f"Wrote metric: {metric_name}={value}")

    async def write_points(self, points: List[MetricPoint]) -> None:
        """
        Write multiple metric points in batch.

        Args:
            points: List of metric points
        """
        for point in points:
            if point.metric_name not in self._metrics:
                self._metrics[point.metric_name] = []
            self._metrics[point.metric_name].append(point)

        logger.debug(f"Wrote {len(points)} metric points")

    async def query(
        self,
        metric_name: str,
        start_time: datetime,
        end_time: Optional[datetime] = None,
        tags: Optional[Dict[str, str]] = None,
        limit: int = 1000,
    ) -> List[MetricPoint]:
        """
        Query metric points in a time range.

        Args:
            metric_name: Name of the metric
            start_time: Start of time range
            end_time: End of time range (default: now)
            tags: Optional tag filters
            limit: Maximum points to return

        Returns:
            List of metric points
        """
        end_time = end_time or datetime.utcnow()

        if metric_name not in self._metrics:
            return []

        points = self._metrics[metric_name]

        # Filter by time range
        filtered = [
            p for p in points
            if start_time <= p.timestamp <= end_time
        ]

        # Filter by tags
        if tags:
            filtered = [
                p for p in filtered
                if all(p.tags.get(k) == v for k, v in tags.items())
            ]

        # Sort by timestamp and limit
        filtered.sort(key=lambda x: x.timestamp)
        return filtered[-limit:]

    async def aggregate(
        self,
        metric_name: str,
        aggregation: AggregationType,
        start_time: datetime,
        end_time: Optional[datetime] = None,
        tags: Optional[Dict[str, str]] = None,
        group_by: Optional[List[str]] = None,
    ) -> List[AggregatedMetric]:
        """
        Aggregate metric values over a time range.

        Args:
            metric_name: Name of the metric
            aggregation: Aggregation type
            start_time: Start of time range
            end_time: End of time range
            tags: Optional tag filters
            group_by: Optional tags to group by

        Returns:
            List of aggregated metrics
        """
        points = await self.query(
            metric_name=metric_name,
            start_time=start_time,
            end_time=end_time,
            tags=tags,
            limit=10000,
        )

        if not points:
            return []

        end_time = end_time or datetime.utcnow()

        # Group points if needed
        if group_by:
            groups: Dict[tuple, List[MetricPoint]] = {}
            for point in points:
                key = tuple(point.tags.get(g, "") for g in group_by)
                if key not in groups:
                    groups[key] = []
                groups[key].append(point)

            results = []
            for key, group_points in groups.items():
                value = self._calculate_aggregation(
                    [p.value for p in group_points],
                    aggregation,
                )
                group_tags = dict(zip(group_by, key))
                results.append(
                    AggregatedMetric(
                        metric_name=metric_name,
                        aggregation=aggregation,
                        value=value,
                        count=len(group_points),
                        start_time=start_time,
                        end_time=end_time,
                        tags=group_tags,
                    )
                )
            return results

        # Single aggregation
        values = [p.value for p in points]
        value = self._calculate_aggregation(values, aggregation)

        return [
            AggregatedMetric(
                metric_name=metric_name,
                aggregation=aggregation,
                value=value,
                count=len(points),
                start_time=start_time,
                end_time=end_time,
                tags=tags or {},
            )
        ]

    def _calculate_aggregation(
        self,
        values: List[float],
        aggregation: AggregationType,
    ) -> float:
        """Calculate aggregated value."""
        if not values:
            return 0.0

        if aggregation == AggregationType.SUM:
            return sum(values)
        elif aggregation == AggregationType.AVG:
            return sum(values) / len(values)
        elif aggregation == AggregationType.MIN:
            return min(values)
        elif aggregation == AggregationType.MAX:
            return max(values)
        elif aggregation == AggregationType.COUNT:
            return float(len(values))
        elif aggregation in (AggregationType.P50, AggregationType.P95, AggregationType.P99):
            sorted_values = sorted(values)
            percentile = {
                AggregationType.P50: 0.5,
                AggregationType.P95: 0.95,
                AggregationType.P99: 0.99,
            }[aggregation]
            idx = int(len(sorted_values) * percentile)
            return sorted_values[min(idx, len(sorted_values) - 1)]

        return 0.0

    async def get_series(
        self,
        metric_name: str,
        start_time: datetime,
        end_time: Optional[datetime] = None,
        resolution: str = "1m",
        aggregation: AggregationType = AggregationType.AVG,
        tags: Optional[Dict[str, str]] = None,
    ) -> MetricSeries:
        """
        Get a time series with specified resolution.

        Args:
            metric_name: Name of the metric
            start_time: Start of time range
            end_time: End of time range
            resolution: Time bucket size (1m, 5m, 1h, 1d)
            aggregation: Aggregation for each bucket
            tags: Optional tag filters

        Returns:
            Metric time series
        """
        end_time = end_time or datetime.utcnow()
        points = await self.query(
            metric_name=metric_name,
            start_time=start_time,
            end_time=end_time,
            tags=tags,
            limit=100000,
        )

        # Calculate bucket size
        bucket_seconds = self._parse_resolution(resolution)

        # Group into buckets
        buckets: Dict[datetime, List[float]] = {}
        for point in points:
            bucket_start = datetime.fromtimestamp(
                (point.timestamp.timestamp() // bucket_seconds) * bucket_seconds
            )
            if bucket_start not in buckets:
                buckets[bucket_start] = []
            buckets[bucket_start].append(point.value)

        # Aggregate each bucket
        aggregated_points = []
        for bucket_start, values in sorted(buckets.items()):
            agg_value = self._calculate_aggregation(values, aggregation)
            aggregated_points.append(
                MetricPoint(
                    metric_name=metric_name,
                    value=agg_value,
                    timestamp=bucket_start,
                    tags=tags or {},
                )
            )

        return MetricSeries(
            metric_name=metric_name,
            points=aggregated_points,
            start_time=start_time,
            end_time=end_time,
            resolution=resolution,
        )

    def _parse_resolution(self, resolution: str) -> int:
        """Parse resolution string to seconds."""
        unit = resolution[-1]
        value = int(resolution[:-1])

        multipliers = {
            "s": 1,
            "m": 60,
            "h": 3600,
            "d": 86400,
        }

        return value * multipliers.get(unit, 60)

    async def save_session_metrics(self, metrics) -> None:
        """
        Save session metrics to store.

        Args:
            metrics: SessionMetrics object
        """
        points = [
            MetricPoint(
                metric_name="session.total_steps",
                value=float(metrics.total_steps),
                timestamp=metrics.started_at,
                tags={"session_id": metrics.session_id},
            ),
            MetricPoint(
                metric_name="session.successful_steps",
                value=float(metrics.successful_steps),
                timestamp=metrics.started_at,
                tags={"session_id": metrics.session_id},
            ),
            MetricPoint(
                metric_name="session.tool_call_count",
                value=float(metrics.tool_call_count),
                timestamp=metrics.started_at,
                tags={"session_id": metrics.session_id},
            ),
            MetricPoint(
                metric_name="session.duration_seconds",
                value=metrics.total_duration_seconds,
                timestamp=metrics.started_at,
                tags={"session_id": metrics.session_id},
            ),
        ]

        await self.write_points(points)

    async def save_cruise_metrics(self, metrics) -> None:
        """
        Save cruise metrics to store.

        Args:
            metrics: CruiseMetrics object
        """
        points = [
            MetricPoint(
                metric_name="cruise.coverage_rate",
                value=metrics.coverage_rate,
                timestamp=metrics.timestamp,
                tags={"cruise_id": metrics.cruise_id},
            ),
            MetricPoint(
                metric_name="cruise.alarm_noise_reduction_rate",
                value=metrics.alarm_noise_reduction_rate,
                timestamp=metrics.timestamp,
                tags={"cruise_id": metrics.cruise_id},
            ),
            MetricPoint(
                metric_name="cruise.avg_locate_time_seconds",
                value=metrics.avg_locate_time_seconds,
                timestamp=metrics.timestamp,
                tags={"cruise_id": metrics.cruise_id},
            ),
            MetricPoint(
                metric_name="cruise.total_alarms_processed",
                value=float(metrics.total_alarms_processed),
                timestamp=metrics.timestamp,
                tags={"cruise_id": metrics.cruise_id},
            ),
        ]

        await self.write_points(points)

    async def cleanup_old_data(self, retention_days: int = 90) -> int:
        """
        Clean up data older than retention period.

        Args:
            retention_days: Number of days to retain

        Returns:
            Number of points removed
        """
        cutoff = datetime.utcnow() - timedelta(days=retention_days)
        removed = 0

        for metric_name, points in self._metrics.items():
            original_count = len(points)
            self._metrics[metric_name] = [
                p for p in points if p.timestamp > cutoff
            ]
            removed += original_count - len(self._metrics[metric_name])

        logger.info(f"Cleaned up {removed} old metric points")
        return removed
