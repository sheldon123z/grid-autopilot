"""
Statistical feature extraction module for time-series data.

This module provides time-domain statistical features including mean, std,
skewness, kurtosis, percentiles, and other statistical measures.
"""

from dataclasses import dataclass
from typing import Dict, List, Optional

import numpy as np
from numpy.typing import NDArray


@dataclass
class StatisticalFeatures:
    """Container for extracted statistical features."""

    features: NDArray[np.float64]  # Feature matrix [n_windows, n_features]
    feature_names: List[str]  # List of feature names
    window_timestamps: Optional[NDArray[np.datetime64]] = None  # Window start timestamps

    def to_dict(self) -> Dict:
        """Convert to dictionary format."""
        return {name: self.features[:, i].tolist() for i, name in enumerate(self.feature_names)}


class StatisticalFeatureExtractor:
    """
    Statistical feature extractor for time-series data.

    Extracts time-domain statistical features such as mean, standard deviation,
    skewness, kurtosis, percentiles, etc.
    """

    # Available feature functions
    AVAILABLE_FEATURES = {
        "mean": lambda x: np.nanmean(x),
        "std": lambda x: np.nanstd(x, ddof=1),
        "var": lambda x: np.nanvar(x, ddof=1),
        "min": lambda x: np.nanmin(x),
        "max": lambda x: np.nanmax(x),
        "median": lambda x: np.nanmedian(x),
        "range": lambda x: np.nanmax(x) - np.nanmin(x),
        "q25": lambda x: np.nanpercentile(x, 25),
        "q75": lambda x: np.nanpercentile(x, 75),
        "q10": lambda x: np.nanpercentile(x, 10),
        "q90": lambda x: np.nanpercentile(x, 90),
        "iqr": lambda x: np.nanpercentile(x, 75) - np.nanpercentile(x, 25),
        "skewness": lambda x: StatisticalFeatureExtractor._skewness(x),
        "kurtosis": lambda x: StatisticalFeatureExtractor._kurtosis(x),
        "rms": lambda x: np.sqrt(np.nanmean(x**2)),
        "peak_to_peak": lambda x: np.nanmax(x) - np.nanmin(x),
        "crest_factor": lambda x: np.nanmax(np.abs(x)) / (np.sqrt(np.nanmean(x**2)) + 1e-10),
        "form_factor": lambda x: (np.sqrt(np.nanmean(x**2)) + 1e-10)
        / (np.nanmean(np.abs(x)) + 1e-10),
        "pulse_indicator": lambda x: np.nanmax(np.abs(x)) / (np.nanmean(np.abs(x)) + 1e-10),
        "entropy": lambda x: StatisticalFeatureExtractor._entropy(x),
        "zero_crossing_rate": lambda x: StatisticalFeatureExtractor._zero_crossing_rate(x),
        "mean_crossing_rate": lambda x: StatisticalFeatureExtractor._mean_crossing_rate(x),
        "abs_energy": lambda x: np.nansum(x**2),
        "abs_sum_of_changes": lambda x: np.nansum(np.abs(np.diff(x))),
        "mean_abs_change": lambda x: np.nanmean(np.abs(np.diff(x))),
        "mean_change": lambda x: np.nanmean(np.diff(x)),
        "length": lambda x: len(x),
        "count_above_mean": lambda x: np.sum(x > np.nanmean(x)),
        "count_below_mean": lambda x: np.sum(x < np.nanmean(x)),
        "first_location_of_maximum": lambda x: np.argmax(x) / len(x) if len(x) > 0 else 0,
        "last_location_of_maximum": lambda x: (
            (len(x) - 1 - np.argmax(x[::-1])) / len(x) if len(x) > 0 else 0
        ),
        "first_location_of_minimum": lambda x: np.argmin(x) / len(x) if len(x) > 0 else 0,
        "last_location_of_minimum": lambda x: (
            (len(x) - 1 - np.argmin(x[::-1])) / len(x) if len(x) > 0 else 0
        ),
    }

    def __init__(
        self,
        features: Optional[List[str]] = None,
        window_sizes: Optional[List[int]] = None,
        step_size: Optional[int] = None,
        normalize: bool = False,
    ):
        """
        Initialize the statistical feature extractor.

        Args:
            features: List of features to extract. If None, uses default set.
            window_sizes: List of window sizes for sliding window feature extraction.
                         If None, extracts features from entire series.
            step_size: Step size for sliding window. Defaults to window_size.
            normalize: Whether to normalize features using z-score.
        """
        self.features = features or [
            "mean",
            "std",
            "min",
            "max",
            "median",
            "skewness",
            "kurtosis",
            "q25",
            "q75",
            "iqr",
        ]
        self.window_sizes = window_sizes
        self.step_size = step_size
        self.normalize = normalize

        # Validate features
        for feat in self.features:
            if feat not in self.AVAILABLE_FEATURES:
                raise ValueError(
                    f"Unknown feature: {feat}. "
                    f"Available features: {list(self.AVAILABLE_FEATURES.keys())}"
                )

        # Feature normalization parameters
        self._feature_means: Optional[NDArray[np.float64]] = None
        self._feature_stds: Optional[NDArray[np.float64]] = None

    @staticmethod
    def _skewness(x: NDArray[np.float64]) -> float:
        """Calculate skewness of array."""
        n = len(x)
        if n < 3:
            return 0.0

        mean = np.nanmean(x)
        std = np.nanstd(x, ddof=0)

        if std == 0:
            return 0.0

        return np.nanmean(((x - mean) / std) ** 3)

    @staticmethod
    def _kurtosis(x: NDArray[np.float64]) -> float:
        """Calculate kurtosis of array (excess kurtosis)."""
        n = len(x)
        if n < 4:
            return 0.0

        mean = np.nanmean(x)
        std = np.nanstd(x, ddof=0)

        if std == 0:
            return 0.0

        return np.nanmean(((x - mean) / std) ** 4) - 3

    @staticmethod
    def _entropy(x: NDArray[np.float64], bins: int = 10) -> float:
        """Calculate entropy of array."""
        x = x[~np.isnan(x)]
        if len(x) == 0:
            return 0.0

        # Discretize into bins
        hist, _ = np.histogram(x, bins=bins, density=True)
        hist = hist[hist > 0]  # Remove zero bins

        if len(hist) == 0:
            return 0.0

        # Calculate entropy
        return -np.sum(hist * np.log2(hist + 1e-10))

    @staticmethod
    def _zero_crossing_rate(x: NDArray[np.float64]) -> float:
        """Calculate zero crossing rate."""
        x = x[~np.isnan(x)]
        if len(x) < 2:
            return 0.0

        signs = np.sign(x)
        signs[signs == 0] = 1  # Treat 0 as positive
        crossings = np.sum(np.abs(np.diff(signs)) > 0)

        return crossings / (len(x) - 1)

    @staticmethod
    def _mean_crossing_rate(x: NDArray[np.float64]) -> float:
        """Calculate mean crossing rate."""
        x = x[~np.isnan(x)]
        if len(x) < 2:
            return 0.0

        mean = np.mean(x)
        centered = x - mean

        return StatisticalFeatureExtractor._zero_crossing_rate(centered)

    def extract(
        self,
        x: NDArray[np.float64],
        timestamps: Optional[NDArray[np.datetime64]] = None,
    ) -> StatisticalFeatures:
        """
        Extract statistical features from time-series data.

        Args:
            x: Input array of shape (n_samples,) or (n_samples, n_features)
            timestamps: Optional timestamps for window alignment

        Returns:
            StatisticalFeatures object
        """
        x = np.asarray(x, dtype=np.float64)

        if self.window_sizes is None:
            # Extract features from entire series
            return self._extract_global(x)
        else:
            # Extract features using sliding windows
            return self._extract_windowed(x, timestamps)

    def _extract_global(self, x: NDArray[np.float64]) -> StatisticalFeatures:
        """Extract features from entire series."""
        if x.ndim == 1:
            x = x.reshape(-1, 1)

        n_features = x.shape[1]
        all_features = []
        all_names = []

        for col_idx in range(n_features):
            col_data = x[:, col_idx]

            for feat_name in self.features:
                feat_func = self.AVAILABLE_FEATURES[feat_name]
                try:
                    value = feat_func(col_data)
                except Exception:
                    value = np.nan

                all_features.append(value)

                if n_features > 1:
                    all_names.append(f"col{col_idx}_{feat_name}")
                else:
                    all_names.append(feat_name)

        features_array = np.array(all_features, dtype=np.float64).reshape(1, -1)

        if self.normalize and self._feature_means is not None:
            features_array = (features_array - self._feature_means) / (self._feature_stds + 1e-10)

        return StatisticalFeatures(
            features=features_array,
            feature_names=all_names,
        )

    def _extract_windowed(
        self,
        x: NDArray[np.float64],
        timestamps: Optional[NDArray[np.datetime64]] = None,
    ) -> StatisticalFeatures:
        """Extract features using sliding windows."""
        if x.ndim == 1:
            x = x.reshape(-1, 1)

        n_samples, n_cols = x.shape

        all_window_features = []
        window_timestamps = []

        for window_size in self.window_sizes:
            step = self.step_size or window_size

            # Calculate number of windows
            n_windows = max(1, (n_samples - window_size) // step + 1)

            for i in range(n_windows):
                start_idx = i * step
                end_idx = start_idx + window_size

                if end_idx > n_samples:
                    break

                window_data = x[start_idx:end_idx]

                # Extract features for this window
                window_features = []

                for col_idx in range(n_cols):
                    col_data = window_data[:, col_idx]

                    for feat_name in self.features:
                        feat_func = self.AVAILABLE_FEATURES[feat_name]
                        try:
                            value = feat_func(col_data)
                        except Exception:
                            value = np.nan
                        window_features.append(value)

                all_window_features.append(window_features)

                if timestamps is not None and len(window_timestamps) < n_windows:
                    window_timestamps.append(timestamps[start_idx])

        # Build feature names
        feature_names = []
        for window_size in self.window_sizes:
            for col_idx in range(n_cols):
                for feat_name in self.features:
                    if n_cols > 1:
                        feature_names.append(f"w{window_size}_col{col_idx}_{feat_name}")
                    else:
                        feature_names.append(f"w{window_size}_{feat_name}")

        # Handle case where we have multiple window sizes
        if len(self.window_sizes) > 1:
            # Flatten all features for each position
            pass

        features_array = np.array(all_window_features, dtype=np.float64)

        # Adjust feature names to match actual extraction
        n_cols * len(self.features)
        actual_names = []
        for col_idx in range(n_cols):
            for feat_name in self.features:
                if n_cols > 1:
                    actual_names.append(f"col{col_idx}_{feat_name}")
                else:
                    actual_names.append(feat_name)

        if self.normalize and self._feature_means is not None:
            features_array = (features_array - self._feature_means) / (self._feature_stds + 1e-10)

        return StatisticalFeatures(
            features=features_array,
            feature_names=actual_names,
            window_timestamps=np.array(window_timestamps) if window_timestamps else None,
        )

    def fit(self, x: NDArray[np.float64]) -> "StatisticalFeatureExtractor":
        """
        Fit the feature extractor (compute normalization parameters).

        Args:
            x: Training data

        Returns:
            self
        """
        if self.normalize:
            features = self.extract(x)
            self._feature_means = np.nanmean(features.features, axis=0)
            self._feature_stds = np.nanstd(features.features, axis=0)

        return self

    def fit_transform(
        self,
        x: NDArray[np.float64],
        timestamps: Optional[NDArray[np.datetime64]] = None,
    ) -> StatisticalFeatures:
        """
        Fit and transform in one step.

        Args:
            x: Input data
            timestamps: Optional timestamps

        Returns:
            StatisticalFeatures object
        """
        self.fit(x)
        return self.extract(x, timestamps)


def extract_rolling_statistics(
    x: NDArray[np.float64],
    window_size: int,
    features: Optional[List[str]] = None,
    min_periods: int = 1,
) -> Dict[str, NDArray[np.float64]]:
    """
    Extract rolling statistics from time-series data.

    Args:
        x: Input array
        window_size: Rolling window size
        features: List of features to compute
        min_periods: Minimum number of observations required

    Returns:
        Dictionary mapping feature names to arrays
    """
    features = features or ["mean", "std", "min", "max"]
    x = np.asarray(x, dtype=np.float64)
    n = len(x)

    result = {}

    for feat in features:
        values = np.full(n, np.nan, dtype=np.float64)

        for i in range(n):
            start_idx = max(0, i - window_size + 1)
            window = x[start_idx : i + 1]
            valid_count = np.sum(~np.isnan(window))

            if valid_count >= min_periods:
                if feat == "mean":
                    values[i] = np.nanmean(window)
                elif feat == "std":
                    values[i] = np.nanstd(window, ddof=1) if valid_count > 1 else 0
                elif feat == "min":
                    values[i] = np.nanmin(window)
                elif feat == "max":
                    values[i] = np.nanmax(window)
                elif feat == "median":
                    values[i] = np.nanmedian(window)
                elif feat == "sum":
                    values[i] = np.nansum(window)

        result[feat] = values

    return result


def compute_change_features(
    x: NDArray[np.float64],
    periods: List[int] = [1, 5, 10],
) -> Dict[str, NDArray[np.float64]]:
    """
    Compute change-based features (differences, percent changes).

    Args:
        x: Input array
        periods: List of periods for computing changes

    Returns:
        Dictionary mapping feature names to arrays
    """
    x = np.asarray(x, dtype=np.float64)
    result = {}

    for period in periods:
        # Absolute change
        diff = np.full_like(x, np.nan)
        diff[period:] = x[period:] - x[:-period]
        result[f"diff_{period}"] = diff

        # Percent change
        pct_change = np.full_like(x, np.nan)
        with np.errstate(divide="ignore", invalid="ignore"):
            pct_change[period:] = (x[period:] - x[:-period]) / (np.abs(x[:-period]) + 1e-10)
        result[f"pct_change_{period}"] = pct_change

        # Rate of change (per sample)
        roc = np.full_like(x, np.nan)
        roc[period:] = (x[period:] - x[:-period]) / period
        result[f"roc_{period}"] = roc

    return result
