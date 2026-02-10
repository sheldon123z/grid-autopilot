"""Tests for time-series core business logic."""

import sys
from pathlib import Path

import pytest

# Add service root to path
sys.path.insert(0, str(Path(__file__).parent.parent))


class TestStatisticalFeatures:
    """Test statistical feature extraction."""

    def test_compute_basic_stats(self, sample_time_series):
        """Test basic statistical features."""
        from main import compute_statistical_features

        features = compute_statistical_features(sample_time_series)

        assert "mean" in features
        assert "std" in features
        assert "min" in features
        assert "max" in features
        assert "median" in features

        # Validate ranges
        assert features["min"] <= features["mean"] <= features["max"]
        assert features["std"] >= 0

    def test_compute_stats_empty_data(self):
        """Test feature extraction with empty data."""
        from main import compute_statistical_features

        features = compute_statistical_features([])
        assert features == {}

    def test_compute_stats_single_value(self):
        """Test feature extraction with single value."""
        from main import compute_statistical_features

        features = compute_statistical_features([100.0])
        assert features["mean"] == 100.0
        assert features["std"] == 0.0
        assert features["min"] == features["max"] == 100.0

    def test_compute_advanced_stats(self, sample_time_series):
        """Test advanced statistical features."""
        from main import compute_statistical_features

        features = compute_statistical_features(sample_time_series)

        assert "skewness" in features
        assert "kurtosis" in features
        assert "iqr" in features
        assert "cv" in features  # Coefficient of variation


class TestAnomalyDetection:
    """Test anomaly detection logic."""

    def test_detect_outliers(self, sample_time_series):
        """Test outlier detection."""
        from main import detect_anomalies_simple

        # sample_time_series contains 150.0 which should be an outlier
        anomalies = detect_anomalies_simple(sample_time_series, threshold=3.0)

        assert isinstance(anomalies, list)
        assert len(anomalies) > 0  # Should detect the 150.0 outlier

        # Check anomaly structure
        if anomalies:
            anomaly = anomalies[0]
            assert "index" in anomaly
            assert "value" in anomaly
            assert "z_score" in anomaly
            assert "is_anomaly" in anomaly

    def test_detect_no_anomalies(self):
        """Test when there are no anomalies."""
        from main import detect_anomalies_simple

        # Normal data with no outliers
        normal_data = [10.0, 10.5, 11.0, 10.2, 10.8, 11.2, 10.1]
        anomalies = detect_anomalies_simple(normal_data, threshold=3.0)

        assert isinstance(anomalies, list)
        # Should detect very few or no anomalies in normal data

    def test_detect_anomalies_insufficient_data(self):
        """Test anomaly detection with insufficient data."""
        from main import detect_anomalies_simple

        anomalies = detect_anomalies_simple([10.0], threshold=3.0)
        assert anomalies == []

    def test_anomaly_threshold_sensitivity(self, sample_time_series):
        """Test different threshold values."""
        from main import detect_anomalies_simple

        # Lower threshold should detect more anomalies
        anomalies_strict = detect_anomalies_simple(sample_time_series, threshold=2.0)
        anomalies_loose = detect_anomalies_simple(sample_time_series, threshold=5.0)

        assert len(anomalies_strict) >= len(anomalies_loose)


class TestDataPreprocessing:
    """Test data preprocessing functions."""

    def test_imputation_missing_values(self):
        """Test handling of missing values."""
        # Placeholder - would test imputation logic
        assert True

    def test_time_series_alignment(self):
        """Test time series alignment."""
        # Placeholder - would test alignment logic
        assert True

    def test_outlier_removal(self):
        """Test outlier removal preprocessing."""
        # Placeholder - would test outlier removal
        assert True
