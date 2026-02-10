"""
Outlier detection module for time-series data.

This module provides various outlier detection strategies for SCADA/PMU
time-series data, including Z-score, IQR, MAD, and Isolation Forest methods.
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Optional, Union

import numpy as np
from numpy.typing import NDArray


@dataclass
class OutlierResult:
    """Result of outlier detection."""

    is_outlier: NDArray[np.bool_]  # Boolean mask of outliers
    scores: NDArray[np.float64]  # Anomaly scores
    thresholds: dict  # Threshold values used
    n_outliers: int  # Number of outliers detected


class BaseOutlierDetector(ABC):
    """Base class for outlier detection."""

    def __init__(self, contamination: float = 0.05):
        """
        Initialize the outlier detector.

        Args:
            contamination: Expected proportion of outliers in the data
        """
        self.contamination = contamination

    @abstractmethod
    def fit(self, X: NDArray[np.float64]) -> "BaseOutlierDetector":
        """
        Fit the detector to the data.

        Args:
            X: Input array of shape (n_samples,) or (n_samples, n_features)

        Returns:
            self
        """
        pass

    @abstractmethod
    def predict(self, X: NDArray[np.float64]) -> OutlierResult:
        """
        Detect outliers in the data.

        Args:
            X: Input array to check for outliers

        Returns:
            OutlierResult with detection results
        """
        pass

    def fit_predict(self, X: NDArray[np.float64]) -> OutlierResult:
        """
        Fit the detector and predict outliers.

        Args:
            X: Input array

        Returns:
            OutlierResult with detection results
        """
        return self.fit(X).predict(X)

    def remove_outliers(
        self, X: NDArray[np.float64], replace_with: str = "nan"
    ) -> NDArray[np.float64]:
        """
        Remove outliers from the data.

        Args:
            X: Input array
            replace_with: How to replace outliers ('nan', 'median', 'mean', 'clip')

        Returns:
            Array with outliers handled
        """
        result = self.predict(X)
        X = np.asarray(X, dtype=np.float64).copy()

        if replace_with == "nan":
            if X.ndim == 1:
                X[result.is_outlier] = np.nan
            else:
                X[result.is_outlier] = np.nan
        elif replace_with == "median":
            if X.ndim == 1:
                median_val = np.nanmedian(X[~result.is_outlier])
                X[result.is_outlier] = median_val
            else:
                for i in range(X.shape[1]):
                    col_outliers = (
                        result.is_outlier[:, i] if result.is_outlier.ndim > 1 else result.is_outlier
                    )
                    median_val = np.nanmedian(X[~col_outliers, i])
                    X[col_outliers, i] = median_val
        elif replace_with == "mean":
            if X.ndim == 1:
                mean_val = np.nanmean(X[~result.is_outlier])
                X[result.is_outlier] = mean_val
            else:
                for i in range(X.shape[1]):
                    col_outliers = (
                        result.is_outlier[:, i] if result.is_outlier.ndim > 1 else result.is_outlier
                    )
                    mean_val = np.nanmean(X[~col_outliers, i])
                    X[col_outliers, i] = mean_val
        elif replace_with == "clip":
            # Clip to threshold bounds
            pass  # Implemented in specific detectors

        return X


class ZScoreDetector(BaseOutlierDetector):
    """Z-score based outlier detector."""

    def __init__(
        self,
        threshold: float = 3.0,
        contamination: float = 0.05,
        use_modified: bool = False,
    ):
        """
        Initialize Z-score detector.

        Args:
            threshold: Z-score threshold for outlier detection
            contamination: Expected proportion of outliers
            use_modified: Use modified Z-score (based on MAD) instead
        """
        super().__init__(contamination)
        self.threshold = threshold
        self.use_modified = use_modified
        self._mean: Optional[NDArray[np.float64]] = None
        self._std: Optional[NDArray[np.float64]] = None
        self._median: Optional[NDArray[np.float64]] = None
        self._mad: Optional[NDArray[np.float64]] = None

    def fit(self, X: NDArray[np.float64]) -> "ZScoreDetector":
        """
        Fit the Z-score detector.

        Args:
            X: Input array

        Returns:
            self
        """
        X = np.asarray(X, dtype=np.float64)

        if self.use_modified:
            self._median = np.nanmedian(X, axis=0)
            self._mad = np.nanmedian(np.abs(X - self._median), axis=0)
            # Prevent division by zero
            self._mad = np.maximum(self._mad, 1e-10)
        else:
            self._mean = np.nanmean(X, axis=0)
            self._std = np.nanstd(X, axis=0)
            # Prevent division by zero
            self._std = np.maximum(self._std, 1e-10)

        return self

    def predict(self, X: NDArray[np.float64]) -> OutlierResult:
        """
        Detect outliers using Z-score.

        Args:
            X: Input array

        Returns:
            OutlierResult with detection results
        """
        X = np.asarray(X, dtype=np.float64)

        if self.use_modified:
            if self._median is None:
                self.fit(X)
            # Modified Z-score using MAD
            scores = 0.6745 * np.abs(X - self._median) / self._mad
        else:
            if self._mean is None:
                self.fit(X)
            scores = np.abs(X - self._mean) / self._std

        is_outlier = scores > self.threshold

        return OutlierResult(
            is_outlier=is_outlier,
            scores=scores,
            thresholds={"threshold": self.threshold},
            n_outliers=int(np.sum(is_outlier)),
        )


class IQRDetector(BaseOutlierDetector):
    """Interquartile Range (IQR) based outlier detector."""

    def __init__(
        self,
        multiplier: float = 1.5,
        contamination: float = 0.05,
    ):
        """
        Initialize IQR detector.

        Args:
            multiplier: IQR multiplier for threshold calculation
            contamination: Expected proportion of outliers
        """
        super().__init__(contamination)
        self.multiplier = multiplier
        self._q1: Optional[NDArray[np.float64]] = None
        self._q3: Optional[NDArray[np.float64]] = None
        self._iqr: Optional[NDArray[np.float64]] = None
        self._lower_bound: Optional[NDArray[np.float64]] = None
        self._upper_bound: Optional[NDArray[np.float64]] = None

    def fit(self, X: NDArray[np.float64]) -> "IQRDetector":
        """
        Fit the IQR detector.

        Args:
            X: Input array

        Returns:
            self
        """
        X = np.asarray(X, dtype=np.float64)

        self._q1 = np.nanpercentile(X, 25, axis=0)
        self._q3 = np.nanpercentile(X, 75, axis=0)
        self._iqr = self._q3 - self._q1

        self._lower_bound = self._q1 - self.multiplier * self._iqr
        self._upper_bound = self._q3 + self.multiplier * self._iqr

        return self

    def predict(self, X: NDArray[np.float64]) -> OutlierResult:
        """
        Detect outliers using IQR method.

        Args:
            X: Input array

        Returns:
            OutlierResult with detection results
        """
        X = np.asarray(X, dtype=np.float64)

        if self._q1 is None:
            self.fit(X)

        # Check if values are outside bounds
        is_below = X < self._lower_bound
        is_above = X > self._upper_bound
        is_outlier = is_below | is_above

        # Calculate scores as distance from nearest bound normalized by IQR
        iqr_safe = np.maximum(self._iqr, 1e-10)

        distance_below = np.maximum(self._lower_bound - X, 0) / iqr_safe
        distance_above = np.maximum(X - self._upper_bound, 0) / iqr_safe
        scores = np.maximum(distance_below, distance_above)

        return OutlierResult(
            is_outlier=is_outlier,
            scores=scores,
            thresholds={
                "lower_bound": self._lower_bound,
                "upper_bound": self._upper_bound,
                "multiplier": self.multiplier,
            },
            n_outliers=int(np.sum(is_outlier)),
        )


class MADDetector(BaseOutlierDetector):
    """Median Absolute Deviation (MAD) based outlier detector."""

    def __init__(
        self,
        threshold: float = 3.5,
        contamination: float = 0.05,
    ):
        """
        Initialize MAD detector.

        Args:
            threshold: MAD threshold for outlier detection
            contamination: Expected proportion of outliers
        """
        super().__init__(contamination)
        self.threshold = threshold
        self._median: Optional[NDArray[np.float64]] = None
        self._mad: Optional[NDArray[np.float64]] = None

    def fit(self, X: NDArray[np.float64]) -> "MADDetector":
        """
        Fit the MAD detector.

        Args:
            X: Input array

        Returns:
            self
        """
        X = np.asarray(X, dtype=np.float64)

        self._median = np.nanmedian(X, axis=0)
        self._mad = np.nanmedian(np.abs(X - self._median), axis=0)
        # Prevent division by zero
        self._mad = np.maximum(self._mad, 1e-10)

        return self

    def predict(self, X: NDArray[np.float64]) -> OutlierResult:
        """
        Detect outliers using MAD method.

        Args:
            X: Input array

        Returns:
            OutlierResult with detection results
        """
        X = np.asarray(X, dtype=np.float64)

        if self._median is None:
            self.fit(X)

        # Modified Z-score based on MAD
        # 0.6745 is the 0.75th quantile of the standard normal distribution
        scores = 0.6745 * np.abs(X - self._median) / self._mad

        is_outlier = scores > self.threshold

        return OutlierResult(
            is_outlier=is_outlier,
            scores=scores,
            thresholds={"threshold": self.threshold},
            n_outliers=int(np.sum(is_outlier)),
        )


class IsolationForestDetector(BaseOutlierDetector):
    """Isolation Forest based outlier detector."""

    def __init__(
        self,
        n_estimators: int = 100,
        contamination: float = 0.05,
        max_samples: Union[int, str] = "auto",
        random_state: Optional[int] = None,
    ):
        """
        Initialize Isolation Forest detector.

        Args:
            n_estimators: Number of trees in the forest
            contamination: Expected proportion of outliers
            max_samples: Number of samples to draw for each tree
            random_state: Random state for reproducibility
        """
        super().__init__(contamination)
        self.n_estimators = n_estimators
        self.max_samples = max_samples
        self.random_state = random_state
        self._model = None
        self._threshold: Optional[float] = None

    def fit(self, X: NDArray[np.float64]) -> "IsolationForestDetector":
        """
        Fit the Isolation Forest detector.

        Args:
            X: Input array

        Returns:
            self
        """
        from sklearn.ensemble import IsolationForest

        X = np.asarray(X, dtype=np.float64)

        # Ensure 2D input
        if X.ndim == 1:
            X = X.reshape(-1, 1)

        # Remove NaN rows for fitting
        valid_mask = ~np.any(np.isnan(X), axis=1)
        X_valid = X[valid_mask]

        self._model = IsolationForest(
            n_estimators=self.n_estimators,
            contamination=self.contamination,
            max_samples=self.max_samples,
            random_state=self.random_state,
        )
        self._model.fit(X_valid)

        # Calculate threshold from training data
        scores = -self._model.score_samples(X_valid)
        self._threshold = np.percentile(scores, 100 * (1 - self.contamination))

        return self

    def predict(self, X: NDArray[np.float64]) -> OutlierResult:
        """
        Detect outliers using Isolation Forest.

        Args:
            X: Input array

        Returns:
            OutlierResult with detection results
        """
        X = np.asarray(X, dtype=np.float64)
        original_shape = X.shape

        # Ensure 2D input
        if X.ndim == 1:
            X = X.reshape(-1, 1)

        if self._model is None:
            self.fit(X)

        # Handle NaN values
        valid_mask = ~np.any(np.isnan(X), axis=1)

        scores = np.full(len(X), np.nan)
        is_outlier = np.full(len(X), False)

        if np.any(valid_mask):
            X_valid = X[valid_mask]

            # Get anomaly scores (higher = more anomalous)
            scores[valid_mask] = -self._model.score_samples(X_valid)

            # Predict outliers
            predictions = self._model.predict(X_valid)
            is_outlier[valid_mask] = predictions == -1

        # Reshape if input was 1D
        if len(original_shape) == 1:
            scores = scores.ravel()

        return OutlierResult(
            is_outlier=is_outlier,
            scores=scores,
            thresholds={"threshold": self._threshold},
            n_outliers=int(np.sum(is_outlier)),
        )


class SlidingWindowOutlierDetector(BaseOutlierDetector):
    """Sliding window outlier detector for streaming data."""

    def __init__(
        self,
        window_size: int = 100,
        base_detector: str = "zscore",
        threshold: float = 3.0,
        contamination: float = 0.05,
    ):
        """
        Initialize sliding window detector.

        Args:
            window_size: Size of the sliding window
            base_detector: Base detector type ('zscore', 'iqr', 'mad')
            threshold: Threshold for the base detector
            contamination: Expected proportion of outliers
        """
        super().__init__(contamination)
        self.window_size = window_size
        self.base_detector = base_detector
        self.threshold = threshold
        self._buffer: list = []

    def fit(self, X: NDArray[np.float64]) -> "SlidingWindowOutlierDetector":
        """Initialize the buffer with data."""
        X = np.asarray(X, dtype=np.float64)

        if X.ndim == 1:
            self._buffer = list(X[-self.window_size :])
        else:
            self._buffer = [x for x in X[-self.window_size :]]

        return self

    def predict(self, X: NDArray[np.float64]) -> OutlierResult:
        """
        Detect outliers using sliding window.

        Args:
            X: Input array

        Returns:
            OutlierResult with detection results
        """
        X = np.asarray(X, dtype=np.float64)

        if X.ndim == 1:
            return self._predict_1d(X)
        else:
            # Process each column
            results = []
            for i in range(X.shape[1]):
                results.append(self._predict_1d(X[:, i]))

            # Combine results
            is_outlier = np.column_stack([r.is_outlier for r in results])
            scores = np.column_stack([r.scores for r in results])

            return OutlierResult(
                is_outlier=is_outlier,
                scores=scores,
                thresholds={"window_size": self.window_size, "threshold": self.threshold},
                n_outliers=int(np.sum(is_outlier)),
            )

    def _predict_1d(self, x: NDArray[np.float64]) -> OutlierResult:
        """Predict outliers for 1D array."""
        n = len(x)
        is_outlier = np.zeros(n, dtype=bool)
        scores = np.zeros(n, dtype=np.float64)

        for i, val in enumerate(x):
            if len(self._buffer) >= self.window_size // 2:
                window_data = np.array(self._buffer[-self.window_size :])
                valid_data = window_data[~np.isnan(window_data)]

                if len(valid_data) > 0:
                    if self.base_detector == "zscore":
                        mean = np.mean(valid_data)
                        std = np.std(valid_data)
                        if std > 0:
                            z_score = abs(val - mean) / std
                            scores[i] = z_score
                            is_outlier[i] = z_score > self.threshold
                    elif self.base_detector == "iqr":
                        q1, q3 = np.percentile(valid_data, [25, 75])
                        iqr = q3 - q1
                        lower = q1 - self.threshold * iqr
                        upper = q3 + self.threshold * iqr
                        is_outlier[i] = val < lower or val > upper
                        if iqr > 0:
                            scores[i] = max(lower - val, val - upper, 0) / iqr
                    elif self.base_detector == "mad":
                        median = np.median(valid_data)
                        mad = np.median(np.abs(valid_data - median))
                        if mad > 0:
                            mad_score = 0.6745 * abs(val - median) / mad
                            scores[i] = mad_score
                            is_outlier[i] = mad_score > self.threshold

            # Update buffer
            self._buffer.append(val)
            if len(self._buffer) > self.window_size * 2:
                self._buffer = self._buffer[-self.window_size :]

        return OutlierResult(
            is_outlier=is_outlier,
            scores=scores,
            thresholds={"window_size": self.window_size, "threshold": self.threshold},
            n_outliers=int(np.sum(is_outlier)),
        )


def create_outlier_detector(
    method: str = "zscore", threshold: float = 3.0, contamination: float = 0.05, **kwargs
) -> BaseOutlierDetector:
    """
    Factory function to create an outlier detector.

    Args:
        method: Detection method ('zscore', 'iqr', 'mad', 'isolation_forest', 'sliding_window')
        threshold: Detection threshold
        contamination: Expected proportion of outliers
        **kwargs: Additional arguments for the specific detector

    Returns:
        OutlierDetector instance
    """
    detectors = {
        "zscore": lambda: ZScoreDetector(
            threshold=threshold, contamination=contamination, **kwargs
        ),
        "iqr": lambda: IQRDetector(multiplier=threshold / 2, contamination=contamination),
        "mad": lambda: MADDetector(threshold=threshold, contamination=contamination),
        "isolation_forest": lambda: IsolationForestDetector(contamination=contamination, **kwargs),
        "sliding_window": lambda: SlidingWindowOutlierDetector(
            threshold=threshold, contamination=contamination, **kwargs
        ),
    }

    if method not in detectors:
        raise ValueError(
            f"Unknown outlier detection method: {method}. "
            f"Available methods: {list(detectors.keys())}"
        )

    return detectors[method]()
