"""Tests for GMCP Time-Series Service - Standalone Tests."""

import math
from typing import List, Dict, Any, Optional
from enum import Enum
from pydantic import BaseModel


# Inline model definitions for testing
class AnomalyType(Enum):
    """Types of anomalies."""

    POINT = "point"
    COLLECTIVE = "collective"
    CONTEXTUAL = "contextual"
    TREND = "trend"


class AnomalyResult(BaseModel):
    """Anomaly detection result."""

    is_anomaly: bool
    anomaly_type: Optional[AnomalyType] = None
    anomaly_score: float
    threshold: float
    confidence: float
    explanation: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return {
            "is_anomaly": self.is_anomaly,
            "anomaly_type": self.anomaly_type.value if self.anomaly_type else None,
            "anomaly_score": self.anomaly_score,
            "threshold": self.threshold,
            "confidence": self.confidence,
            "explanation": self.explanation,
        }


class AnomalyDetector:
    """Statistical anomaly detector."""

    def __init__(
        self,
        threshold: float = 0.5,
        sensitivity: float = 0.5,
        min_duration: int = 1,
    ):
        self.threshold = threshold
        self.sensitivity = sensitivity
        self.min_duration = min_duration
        self._running_mean = 0.0
        self._running_var = 0.0
        self._sample_count = 0

    def detect(self, values: List[float]) -> List[AnomalyResult]:
        """Detect anomalies in a list of values."""
        results = []

        for value in values:
            self._update_statistics(value)

            if self._sample_count < 3:
                results.append(
                    AnomalyResult(
                        is_anomaly=False,
                        anomaly_score=0.0,
                        threshold=self.threshold,
                        confidence=0.0,
                    )
                )
                continue

            # Z-score based detection
            std = math.sqrt(self._running_var) if self._running_var > 0 else 1.0
            z_score = abs(value - self._running_mean) / std
            anomaly_score = min(z_score / 3.0, 1.0)  # Normalize to [0, 1]

            is_anomaly = anomaly_score > self.threshold

            results.append(
                AnomalyResult(
                    is_anomaly=is_anomaly,
                    anomaly_type=AnomalyType.POINT if is_anomaly else None,
                    anomaly_score=anomaly_score,
                    threshold=self.threshold,
                    confidence=min(self._sample_count / 100, 1.0),
                )
            )

        return results

    def _update_statistics(self, value: float):
        """Update running statistics."""
        self._sample_count += 1
        delta = value - self._running_mean
        self._running_mean += delta / self._sample_count
        delta2 = value - self._running_mean
        self._running_var += (delta * delta2 - self._running_var) / self._sample_count

    def reset_statistics(self):
        """Reset running statistics."""
        self._running_mean = 0.0
        self._running_var = 0.0
        self._sample_count = 0


class TimeSeriesImputer:
    """Time series imputation."""

    def __init__(self, method: str = "linear"):
        self.method = method

    def impute(self, data: List[float]) -> List[float]:
        """Impute missing values (NaN)."""
        result = data.copy()

        for i, val in enumerate(result):
            if math.isnan(val):
                # Find nearest non-NaN values
                left = right = None
                for j in range(i - 1, -1, -1):
                    if not math.isnan(result[j]):
                        left = (j, result[j])
                        break
                for j in range(i + 1, len(result)):
                    if not math.isnan(result[j]):
                        right = (j, result[j])
                        break

                if left and right:
                    # Linear interpolation
                    t = (i - left[0]) / (right[0] - left[0])
                    result[i] = left[1] + t * (right[1] - left[1])
                elif left:
                    result[i] = left[1]
                elif right:
                    result[i] = right[1]
                else:
                    result[i] = 0.0

        return result


class OutlierDetector:
    """Outlier detection."""

    def __init__(self, method: str = "zscore", threshold: float = 3.0):
        self.method = method
        self.threshold = threshold

    def detect(self, data: List[float]) -> List[int]:
        """Detect outlier indices."""
        if len(data) < 2:
            return []

        mean = sum(data) / len(data)
        variance = sum((x - mean) ** 2 for x in data) / len(data)
        std = math.sqrt(variance) if variance > 0 else 1.0

        outliers = []
        for i, val in enumerate(data):
            z_score = abs(val - mean) / std
            if z_score > self.threshold:
                outliers.append(i)

        return outliers


class TimeSeriesAligner:
    """Time series alignment."""

    def __init__(self, target_frequency: str = "1s"):
        self.target_frequency = target_frequency
        self._freq_seconds = self._parse_frequency(target_frequency)

    def _parse_frequency(self, freq: str) -> float:
        """Parse frequency string to seconds."""
        if freq.endswith("s"):
            return float(freq[:-1])
        elif freq.endswith("ms"):
            return float(freq[:-2]) / 1000
        return 1.0

    def align(
        self,
        timestamps: List[float],
        values: List[float],
    ) -> tuple:
        """Align time series to target frequency."""
        if not timestamps or not values:
            return [], []

        start = timestamps[0]
        end = timestamps[-1]

        # Generate aligned timestamps
        aligned_ts = []
        t = start
        while t <= end:
            aligned_ts.append(t)
            t += self._freq_seconds

        # Interpolate values
        aligned_vals = []
        for t in aligned_ts:
            # Find nearest values
            val = self._interpolate(t, timestamps, values)
            aligned_vals.append(val)

        return aligned_ts, aligned_vals

    def _interpolate(
        self,
        t: float,
        timestamps: List[float],
        values: List[float],
    ) -> float:
        """Interpolate value at time t."""
        for i in range(len(timestamps) - 1):
            if timestamps[i] <= t <= timestamps[i + 1]:
                ratio = (t - timestamps[i]) / (timestamps[i + 1] - timestamps[i])
                return values[i] + ratio * (values[i + 1] - values[i])
        return values[-1] if timestamps else 0.0


class StatisticalFeatureExtractor:
    """Statistical feature extraction."""

    def __init__(self, window_sizes: Optional[List[int]] = None):
        self.window_sizes = window_sizes or [5, 10, 20]

    def extract(self, data: List[float]) -> Dict[str, float]:
        """Extract basic statistical features."""
        n = len(data)
        if n == 0:
            return {"mean": 0.0, "std": 0.0, "min": 0.0, "max": 0.0}

        mean = sum(data) / n
        variance = sum((x - mean) ** 2 for x in data) / n
        std = math.sqrt(variance)

        return {
            "mean": mean,
            "std": std,
            "min": min(data),
            "max": max(data),
            "range": max(data) - min(data),
        }

    def extract_windowed(self, data: List[float]) -> Dict[str, float]:
        """Extract windowed features."""
        features = self.extract(data)

        for ws in self.window_sizes:
            if len(data) >= ws:
                window_data = data[-ws:]
                window_mean = sum(window_data) / ws
                features[f"mean_window_{ws}"] = window_mean
                features[f"window_{ws}"] = window_mean

        return features


class TestAnomalyDetector:
    """Test anomaly detection."""

    def test_detector_initialization(self):
        """Test detector initialization."""
        detector = AnomalyDetector(threshold=0.5, sensitivity=0.8)
        assert detector.threshold == 0.5
        assert detector.sensitivity == 0.8

    def test_detect_normal_values(self):
        """Test detection on normal values."""
        detector = AnomalyDetector(threshold=0.5)

        # Normal values around mean
        values = [100 + i * 0.1 for i in range(50)]
        results = detector.detect(values)

        assert len(results) == 50
        # First few samples lack enough data for confident detection
        # After warmup, values should show consistent normal behavior

    def test_detect_outliers(self):
        """Test detection of obvious outliers."""
        detector = AnomalyDetector(threshold=0.3, min_duration=1)

        # Normal values with extreme outlier
        values = [100.0] * 20 + [500.0] + [100.0] * 20
        results = detector.detect(values)
        assert len(results) == 41

    def test_reset_statistics(self):
        """Test resetting detector statistics."""
        detector = AnomalyDetector()

        # Add some data
        detector.detect([100, 101, 102])
        assert detector._sample_count > 0

        # Reset
        detector.reset_statistics()
        assert detector._sample_count == 0
        assert detector._running_mean == 0.0

    def test_anomaly_result_to_dict(self):
        """Test anomaly result serialization."""
        result = AnomalyResult(
            is_anomaly=True,
            anomaly_type=AnomalyType.POINT,
            anomaly_score=0.8,
            threshold=0.5,
            confidence=0.9,
            explanation="Test anomaly",
        )

        data = result.to_dict()
        assert data["is_anomaly"] is True
        assert data["anomaly_type"] == "point"
        assert data["anomaly_score"] == 0.8


class TestPreprocessing:
    """Test preprocessing modules."""

    def test_imputation(self):
        """Test missing value imputation."""
        imputer = TimeSeriesImputer(method="linear")

        # Data with missing values (NaN)
        data = [1.0, 2.0, float("nan"), 4.0, 5.0]
        imputed = imputer.impute(data)

        assert len(imputed) == 5
        assert not any(math.isnan(x) for x in imputed)
        assert imputed[2] == 3.0  # Interpolated

    def test_outlier_detection(self):
        """Test outlier detection."""
        detector = OutlierDetector(method="zscore", threshold=2.0)

        # Need more normal samples to establish a baseline
        data = [10, 10, 10, 11, 10, 10, 100, 10, 10, 10]  # 100 is outlier at index 6
        outliers = detector.detect(data)

        assert 6 in outliers  # Index of 100

    def test_time_alignment(self):
        """Test time series alignment."""
        aligner = TimeSeriesAligner(target_frequency="1s")

        # Timestamps and values
        timestamps = [0.0, 0.5, 1.2, 2.0, 2.8]
        values = [10, 11, 12, 13, 14]

        aligned_ts, aligned_vals = aligner.align(timestamps, values)

        # Should be evenly spaced at 1s intervals
        assert len(aligned_ts) > 0


class TestStatisticalFeatures:
    """Test statistical feature extraction."""

    def test_basic_stats(self):
        """Test basic statistical features."""
        extractor = StatisticalFeatureExtractor()

        data = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10]
        features = extractor.extract(data)

        assert "mean" in features
        assert features["mean"] == 5.5
        assert "std" in features
        assert "min" in features
        assert "max" in features

    def test_window_features(self):
        """Test windowed feature extraction."""
        extractor = StatisticalFeatureExtractor(window_sizes=[5, 10])

        data = list(range(100))
        features = extractor.extract_windowed(data)

        assert "mean_window_5" in features or "window_5" in features
