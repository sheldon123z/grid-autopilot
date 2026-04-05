"""
Tests for metrics store module.
"""

import sys
from datetime import datetime, timedelta

import pytest

sys.path.insert(0, "/Users/zhengxiaodong/exps/grid-autopilot/services/isdp/autopilot")

from metrics.store import (AggregatedMetric, AggregationType, MetricPoint,
                           MetricSeries, MetricsStore)


class TestAggregationType:
    """Tests for AggregationType enum."""

    def test_aggregation_values(self):
        """Test aggregation type values."""
        assert AggregationType.SUM.value == "sum"
        assert AggregationType.AVG.value == "avg"
        assert AggregationType.MIN.value == "min"
        assert AggregationType.MAX.value == "max"
        assert AggregationType.P95.value == "p95"


class TestMetricPoint:
    """Tests for MetricPoint model."""

    def test_create_metric_point(self):
        """Test creating a metric point."""
        point = MetricPoint(
            metric_name="cpu_usage",
            value=75.5,
        )

        assert point.metric_name == "cpu_usage"
        assert point.value == 75.5
        assert point.timestamp is not None

    def test_metric_point_with_tags(self):
        """Test metric point with tags."""
        point = MetricPoint(
            metric_name="cpu_usage",
            value=75.5,
            tags={"host": "server-1", "region": "us-east"},
        )

        assert point.tags["host"] == "server-1"
        assert point.tags["region"] == "us-east"


class TestMetricSeries:
    """Tests for MetricSeries model."""

    def test_create_metric_series(self):
        """Test creating a metric series."""
        now = datetime.utcnow()
        series = MetricSeries(
            metric_name="cpu_usage",
            start_time=now - timedelta(hours=1),
            end_time=now,
        )

        assert series.metric_name == "cpu_usage"
        assert series.resolution == "1m"
        assert len(series.points) == 0


class TestAggregatedMetric:
    """Tests for AggregatedMetric model."""

    def test_create_aggregated_metric(self):
        """Test creating an aggregated metric."""
        now = datetime.utcnow()
        metric = AggregatedMetric(
            metric_name="cpu_usage",
            aggregation=AggregationType.AVG,
            value=75.5,
            count=100,
            start_time=now - timedelta(hours=1),
            end_time=now,
        )

        assert metric.metric_name == "cpu_usage"
        assert metric.aggregation == AggregationType.AVG
        assert metric.value == 75.5
        assert metric.count == 100


class TestMetricsStore:
    """Tests for MetricsStore service."""

    @pytest.fixture
    def store(self):
        """Create a metrics store."""
        return MetricsStore()

    @pytest.mark.asyncio
    async def test_write_point(self, store):
        """Test writing a single point."""
        await store.write_point(
            metric_name="cpu_usage",
            value=75.5,
        )

        assert "cpu_usage" in store._metrics
        assert len(store._metrics["cpu_usage"]) == 1

    @pytest.mark.asyncio
    async def test_write_point_with_tags(self, store):
        """Test writing point with tags."""
        await store.write_point(
            metric_name="cpu_usage",
            value=75.5,
            tags={"host": "server-1"},
        )

        point = store._metrics["cpu_usage"][0]
        assert point.tags["host"] == "server-1"

    @pytest.mark.asyncio
    async def test_write_points_batch(self, store):
        """Test writing multiple points."""
        points = [
            MetricPoint(metric_name="cpu_usage", value=75.0),
            MetricPoint(metric_name="cpu_usage", value=80.0),
            MetricPoint(metric_name="memory_usage", value=60.0),
        ]

        await store.write_points(points)

        assert len(store._metrics["cpu_usage"]) == 2
        assert len(store._metrics["memory_usage"]) == 1


class TestMetricsStoreQuery:
    """Tests for metrics querying."""

    @pytest.fixture
    async def store_with_data(self):
        """Create a store with test data."""
        store = MetricsStore()
        now = datetime.utcnow()

        # Add some test data
        for i in range(10):
            await store.write_point(
                metric_name="cpu_usage",
                value=70.0 + i,
                timestamp=now - timedelta(minutes=10 - i),
                tags={"host": "server-1"},
            )

        for i in range(5):
            await store.write_point(
                metric_name="cpu_usage",
                value=50.0 + i,
                timestamp=now - timedelta(minutes=10 - i),
                tags={"host": "server-2"},
            )

        return store

    @pytest.mark.asyncio
    async def test_query_all(self, store_with_data):
        """Test querying all points."""
        results = await store_with_data.query(
            metric_name="cpu_usage",
            start_time=datetime.utcnow() - timedelta(hours=1),
        )

        assert len(results) == 15

    @pytest.mark.asyncio
    async def test_query_with_time_range(self, store_with_data):
        """Test querying with time range."""
        now = datetime.utcnow()

        results = await store_with_data.query(
            metric_name="cpu_usage",
            start_time=now - timedelta(minutes=5),
            end_time=now,
        )

        # Should return points within the last 5 minutes
        assert len(results) < 15

    @pytest.mark.asyncio
    async def test_query_with_tags(self, store_with_data):
        """Test querying with tag filter."""
        results = await store_with_data.query(
            metric_name="cpu_usage",
            start_time=datetime.utcnow() - timedelta(hours=1),
            tags={"host": "server-1"},
        )

        assert len(results) == 10
        assert all(p.tags["host"] == "server-1" for p in results)

    @pytest.mark.asyncio
    async def test_query_with_limit(self, store_with_data):
        """Test querying with limit."""
        results = await store_with_data.query(
            metric_name="cpu_usage",
            start_time=datetime.utcnow() - timedelta(hours=1),
            limit=5,
        )

        assert len(results) == 5


class TestMetricsStoreAggregation:
    """Tests for metrics aggregation."""

    @pytest.fixture
    async def store_with_data(self):
        """Create a store with test data."""
        store = MetricsStore()
        now = datetime.utcnow()

        values = [10.0, 20.0, 30.0, 40.0, 50.0]
        for i, v in enumerate(values):
            await store.write_point(
                metric_name="test_metric",
                value=v,
                timestamp=now - timedelta(minutes=5 - i),
            )

        return store

    @pytest.mark.asyncio
    async def test_aggregate_sum(self, store_with_data):
        """Test SUM aggregation."""
        results = await store_with_data.aggregate(
            metric_name="test_metric",
            aggregation=AggregationType.SUM,
            start_time=datetime.utcnow() - timedelta(hours=1),
        )

        assert len(results) == 1
        assert results[0].value == 150.0  # 10+20+30+40+50

    @pytest.mark.asyncio
    async def test_aggregate_avg(self, store_with_data):
        """Test AVG aggregation."""
        results = await store_with_data.aggregate(
            metric_name="test_metric",
            aggregation=AggregationType.AVG,
            start_time=datetime.utcnow() - timedelta(hours=1),
        )

        assert results[0].value == 30.0  # Average of 10,20,30,40,50

    @pytest.mark.asyncio
    async def test_aggregate_min(self, store_with_data):
        """Test MIN aggregation."""
        results = await store_with_data.aggregate(
            metric_name="test_metric",
            aggregation=AggregationType.MIN,
            start_time=datetime.utcnow() - timedelta(hours=1),
        )

        assert results[0].value == 10.0

    @pytest.mark.asyncio
    async def test_aggregate_max(self, store_with_data):
        """Test MAX aggregation."""
        results = await store_with_data.aggregate(
            metric_name="test_metric",
            aggregation=AggregationType.MAX,
            start_time=datetime.utcnow() - timedelta(hours=1),
        )

        assert results[0].value == 50.0

    @pytest.mark.asyncio
    async def test_aggregate_count(self, store_with_data):
        """Test COUNT aggregation."""
        results = await store_with_data.aggregate(
            metric_name="test_metric",
            aggregation=AggregationType.COUNT,
            start_time=datetime.utcnow() - timedelta(hours=1),
        )

        assert results[0].value == 5.0


class TestMetricsStoreSeries:
    """Tests for time series functionality."""

    @pytest.fixture
    async def store_with_data(self):
        """Create a store with test data."""
        store = MetricsStore()
        now = datetime.utcnow()

        # Add data points every minute for the last 10 minutes
        for i in range(10):
            await store.write_point(
                metric_name="cpu_usage",
                value=70.0 + i,
                timestamp=now - timedelta(minutes=10 - i),
            )

        return store

    @pytest.mark.asyncio
    async def test_get_series(self, store_with_data):
        """Test getting a time series."""
        series = await store_with_data.get_series(
            metric_name="cpu_usage",
            start_time=datetime.utcnow() - timedelta(hours=1),
            resolution="1m",
        )

        assert series.metric_name == "cpu_usage"
        assert series.resolution == "1m"
        assert len(series.points) > 0

    def test_parse_resolution(self):
        """Test resolution parsing."""
        store = MetricsStore()

        assert store._parse_resolution("1s") == 1
        assert store._parse_resolution("5m") == 300
        assert store._parse_resolution("1h") == 3600
        assert store._parse_resolution("1d") == 86400


class TestMetricsStoreCleanup:
    """Tests for data cleanup."""

    @pytest.fixture
    async def store_with_old_data(self):
        """Create a store with old data."""
        store = MetricsStore()
        now = datetime.utcnow()

        # Add recent data
        await store.write_point(
            metric_name="test_metric",
            value=100.0,
            timestamp=now,
        )

        # Add old data (100 days ago)
        await store.write_point(
            metric_name="test_metric",
            value=50.0,
            timestamp=now - timedelta(days=100),
        )

        return store

    @pytest.mark.asyncio
    async def test_cleanup_old_data(self, store_with_old_data):
        """Test cleaning up old data."""
        removed = await store_with_old_data.cleanup_old_data(retention_days=90)

        assert removed == 1
        assert len(store_with_old_data._metrics["test_metric"]) == 1


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
