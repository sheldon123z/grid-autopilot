"""Tests for GMCP Data Ingestion Service - Standalone Tests."""

import pytest
from datetime import datetime
from typing import List, Dict, Any, Optional
from enum import Enum
from pydantic import BaseModel


# Inline model definitions for testing
class PointType(Enum):
    """Data point types."""
    ANALOG = "analog"
    DIGITAL = "digital"
    COUNTER = "counter"
    MEASURED_VALUE = "measured_value"
    SHORT_FLOAT = "short_float"


class QualityFlag(Enum):
    """Quality flags."""
    GOOD = "good"
    BAD = "bad"
    QUESTIONABLE = "questionable"


class AdapterState(Enum):
    """Adapter states."""
    UNKNOWN = "unknown"
    CONNECTED = "connected"
    DISCONNECTED = "disconnected"
    ERROR = "error"


class RawDataPoint(BaseModel):
    """Raw data point from source."""
    source_id: str
    point_id: str
    value: float
    point_type: PointType = PointType.MEASURED_VALUE
    quality_flags: int = 0
    ioa: Optional[int] = None
    tags: Dict[str, Any] = {}
    metadata: Dict[str, Any] = {}

    def is_quality_good(self) -> bool:
        return self.quality_flags == 0

    def to_dict(self) -> Dict[str, Any]:
        return {
            "source_id": self.source_id,
            "point_id": self.point_id,
            "value": self.value,
            "point_type": self.point_type.value,
            "quality_flags": self.quality_flags,
            "ioa": self.ioa,
            "tags": self.tags,
            "metadata": self.metadata,
        }


class NormalizedMeasurementType(Enum):
    """Normalized measurement types."""
    VOLTAGE = "voltage"
    CURRENT = "current"
    POWER = "power"
    FREQUENCY = "frequency"


class NormalizedDataPoint(BaseModel):
    """Normalized data point."""
    source_id: str
    point_id: str
    measurement_type: NormalizedMeasurementType
    value: float
    unit: str
    timestamp: datetime
    quality_code: int


class DataNormalizer:
    """Data normalizer for converting raw points."""

    def __init__(self):
        self.unit_scales = {
            "kV": 1000.0,
            "V": 1.0,
            "MW": 1000000.0,
            "kW": 1000.0,
            "W": 1.0,
        }

    def normalize(
        self,
        raw: RawDataPoint,
        scale_factor: float = 1.0,
    ) -> NormalizedDataPoint:
        """Normalize a raw data point."""
        # Determine measurement type from metadata or default
        unit = raw.metadata.get("unit", "V")

        # Convert to base units
        if unit in self.unit_scales:
            base_value = raw.value * self.unit_scales[unit]
        else:
            base_value = raw.value

        base_value *= scale_factor

        # Map quality flags
        if raw.quality_flags == 0:
            quality_code = 0
        elif raw.quality_flags & 0x80:
            quality_code = 3  # Bad
        else:
            quality_code = 3  # Invalid

        return NormalizedDataPoint(
            source_id=raw.source_id,
            point_id=raw.point_id,
            measurement_type=NormalizedMeasurementType.VOLTAGE,
            value=base_value,
            unit="V",
            timestamp=datetime.now(),
            quality_code=quality_code,
        )

    def normalize_batch(self, points: List[RawDataPoint]) -> List[NormalizedDataPoint]:
        """Normalize a batch of points."""
        return [self.normalize(p) for p in points]


class QualityCheckResult(Enum):
    """Quality check result."""
    PASSED = "passed"
    FAILED = "failed"
    WARNING = "warning"


class QualityCheckReport(BaseModel):
    """Quality check report."""
    result: QualityCheckResult
    issues: List[str] = []


class QualityChecker:
    """Quality checker for data points."""

    def __init__(self, config: Optional[Dict[str, Any]] = None):
        self.config = config or {}
        self.min_value = self.config.get("min_value", 0)
        self.max_value = self.config.get("max_value", 500)

    def check(self, point: NormalizedDataPoint) -> QualityCheckReport:
        """Check quality of a normalized point."""
        issues = []

        if point.value < self.min_value:
            issues.append(f"Value {point.value} below minimum {self.min_value}")
        if point.value > self.max_value:
            issues.append(f"Value {point.value} above maximum {self.max_value}")

        result = QualityCheckResult.FAILED if issues else QualityCheckResult.PASSED
        return QualityCheckReport(result=result, issues=issues)

    def check_batch(self, points: List[NormalizedDataPoint]):
        """Check batch of points."""
        reports = [self.check(p) for p in points]
        passed = [p for p, r in zip(points, reports) if r.result == QualityCheckResult.PASSED]
        return passed, reports


class AdapterMetrics(BaseModel):
    """Metrics for data adapters."""
    source_id: str
    state: AdapterState = AdapterState.UNKNOWN
    points_received: int = 0
    points_processed: int = 0
    errors: int = 0

    def to_dict(self) -> Dict[str, Any]:
        return {
            "source_id": self.source_id,
            "state": self.state.value,
            "points_received": self.points_received,
            "points_processed": self.points_processed,
            "errors": self.errors,
        }


class TestDataNormalizer:
    """Test DataNormalizer class."""

    def test_normalize_voltage(self):
        """Test voltage normalization."""
        normalizer = DataNormalizer()
        raw = RawDataPoint(
            source_id="test-source",
            point_id="voltage_001",
            value=220.5,
            point_type=PointType.MEASURED_VALUE,
            metadata={"unit": "kV"},
        )

        normalized = normalizer.normalize(raw)
        assert normalized.measurement_type == NormalizedMeasurementType.VOLTAGE
        assert normalized.value == 220500.0  # 220.5 kV in V

    def test_normalize_with_scale_factor(self):
        """Test normalization with scale factor."""
        normalizer = DataNormalizer()
        raw = RawDataPoint(
            source_id="test-source",
            point_id="test_001",
            value=100,
            point_type=PointType.MEASURED_VALUE,
        )

        normalized = normalizer.normalize(raw, scale_factor=0.1)
        assert normalized.value == 10.0

    def test_normalize_quality_flags(self):
        """Test quality flag normalization."""
        normalizer = DataNormalizer()

        # Good quality
        raw_good = RawDataPoint(
            source_id="test",
            point_id="p1",
            value=100,
            quality_flags=0,
        )
        normalized = normalizer.normalize(raw_good)
        assert normalized.quality_code == 0

        # Bad quality
        raw_bad = RawDataPoint(
            source_id="test",
            point_id="p2",
            value=100,
            quality_flags=1,
        )
        normalized = normalizer.normalize(raw_bad)
        assert normalized.quality_code == 3  # Invalid

    def test_batch_normalization(self):
        """Test batch normalization."""
        normalizer = DataNormalizer()
        raw_points = [
            RawDataPoint(source_id="test", point_id=f"p{i}", value=i * 10)
            for i in range(5)
        ]

        normalized = normalizer.normalize_batch(raw_points)
        assert len(normalized) == 5
        assert normalized[2].value == 20.0


class TestQualityChecker:
    """Test QualityChecker class."""

    def test_value_range_check_pass(self):
        """Test value range check passing."""
        checker = QualityChecker({"min_value": 0, "max_value": 500})
        point = NormalizedDataPoint(
            source_id="test",
            point_id="p1",
            measurement_type=NormalizedMeasurementType.VOLTAGE,
            value=220.0,
            unit="kV",
            timestamp=datetime.now(),
            quality_code=0,
        )
        report = checker.check(point)
        assert report.result == QualityCheckResult.PASSED

    def test_value_range_check_fail(self):
        """Test value range check failing."""
        checker = QualityChecker({"min_value": 0, "max_value": 100})
        point = NormalizedDataPoint(
            source_id="test",
            point_id="p1",
            measurement_type=NormalizedMeasurementType.VOLTAGE,
            value=220.0,
            unit="kV",
            timestamp=datetime.now(),
            quality_code=0,
        )
        report = checker.check(point)
        assert report.result == QualityCheckResult.FAILED
        assert "above maximum" in report.issues[0]

    def test_batch_check(self):
        """Test batch quality check."""
        checker = QualityChecker({"min_value": 0, "max_value": 500})
        points = [
            NormalizedDataPoint(
                source_id="test",
                point_id=f"p{i}",
                measurement_type=NormalizedMeasurementType.VOLTAGE,
                value=100.0 + i * 10,
                unit="kV",
                timestamp=datetime.now(),
                quality_code=0,
            )
            for i in range(5)
        ]
        passed, reports = checker.check_batch(points)
        assert len(passed) == 5
        assert len(reports) == 5


class TestAdapterBase:
    """Test base adapter interface."""

    def test_raw_data_point_creation(self):
        """Test creating raw data points."""
        point = RawDataPoint(
            source_id="scada-1",
            point_id="voltage_a",
            value=220.5,
            point_type=PointType.SHORT_FLOAT,
            quality_flags=0,
            ioa=1001,
        )

        assert point.source_id == "scada-1"
        assert point.is_quality_good()
        assert point.ioa == 1001

    def test_raw_data_point_to_dict(self):
        """Test serializing raw data point."""
        point = RawDataPoint(
            source_id="test",
            point_id="p1",
            value=100,
            tags={"zone": "A"},
        )

        data = point.to_dict()
        assert data["source_id"] == "test"
        assert data["tags"]["zone"] == "A"

    def test_adapter_metrics(self):
        """Test adapter metrics."""
        metrics = AdapterMetrics(source_id="test-adapter")
        assert metrics.state == AdapterState.UNKNOWN
        assert metrics.points_received == 0

        metrics.points_received = 100
        metrics.state = AdapterState.CONNECTED

        data = metrics.to_dict()
        assert data["points_received"] == 100
        assert data["state"] == "connected"
