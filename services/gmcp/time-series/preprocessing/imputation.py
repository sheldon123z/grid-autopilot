"""
Missing value imputation module for time-series data.

This module provides various imputation strategies for handling missing values
in SCADA/PMU time-series data, including linear interpolation, spline interpolation,
KNN-based imputation, and seasonal decomposition-based imputation.
"""

from abc import ABC, abstractmethod
from typing import Optional, Union

import numpy as np
from numpy.typing import NDArray


class BaseImputer(ABC):
    """Base class for time-series imputation."""

    def __init__(self, max_gap_size: int = 10):
        """
        Initialize the imputer.

        Args:
            max_gap_size: Maximum gap size (in samples) to interpolate.
                          Larger gaps will not be filled.
        """
        self.max_gap_size = max_gap_size

    @abstractmethod
    def fit(self, X: NDArray[np.float64]) -> "BaseImputer":
        """
        Fit the imputer to the data.

        Args:
            X: Input array of shape (n_samples,) or (n_samples, n_features)

        Returns:
            self
        """
        pass

    @abstractmethod
    def transform(self, X: NDArray[np.float64]) -> NDArray[np.float64]:
        """
        Transform the data by imputing missing values.

        Args:
            X: Input array with missing values (NaN)

        Returns:
            Array with missing values imputed
        """
        pass

    def fit_transform(self, X: NDArray[np.float64]) -> NDArray[np.float64]:
        """
        Fit the imputer and transform the data.

        Args:
            X: Input array with missing values

        Returns:
            Array with missing values imputed
        """
        return self.fit(X).transform(X)

    def _find_gaps(self, X: NDArray[np.float64]) -> list[tuple[int, int]]:
        """
        Find gaps (sequences of NaN values) in the data.

        Args:
            X: 1D array with possible NaN values

        Returns:
            List of (start, end) tuples for each gap
        """
        is_nan = np.isnan(X)
        gaps = []

        in_gap = False
        gap_start = 0

        for i, nan_flag in enumerate(is_nan):
            if nan_flag and not in_gap:
                in_gap = True
                gap_start = i
            elif not nan_flag and in_gap:
                in_gap = False
                gaps.append((gap_start, i))

        if in_gap:
            gaps.append((gap_start, len(X)))

        return gaps


class LinearInterpolationImputer(BaseImputer):
    """Linear interpolation imputer for time-series data."""

    def __init__(self, max_gap_size: int = 10, extrapolate: bool = False):
        """
        Initialize linear interpolation imputer.

        Args:
            max_gap_size: Maximum gap size to interpolate
            extrapolate: Whether to extrapolate at boundaries
        """
        super().__init__(max_gap_size)
        self.extrapolate = extrapolate

    def fit(self, X: NDArray[np.float64]) -> "LinearInterpolationImputer":
        """Fit is a no-op for linear interpolation."""
        return self

    def transform(self, X: NDArray[np.float64]) -> NDArray[np.float64]:
        """
        Impute missing values using linear interpolation.

        Args:
            X: Input array with missing values

        Returns:
            Array with missing values imputed
        """
        X = np.asarray(X, dtype=np.float64).copy()

        if X.ndim == 1:
            return self._interpolate_1d(X)
        else:
            # Handle multi-dimensional arrays column by column
            result = np.empty_like(X)
            for i in range(X.shape[1]):
                result[:, i] = self._interpolate_1d(X[:, i])
            return result

    def _interpolate_1d(self, x: NDArray[np.float64]) -> NDArray[np.float64]:
        """Interpolate a 1D array."""
        is_nan = np.isnan(x)

        if not np.any(is_nan):
            return x

        valid_idx = np.where(~is_nan)[0]

        if len(valid_idx) == 0:
            return x

        # Find gaps and interpolate
        gaps = self._find_gaps(x)

        for start, end in gaps:
            gap_size = end - start

            if gap_size > self.max_gap_size:
                continue

            # Get boundary values for interpolation
            left_idx = start - 1 if start > 0 else None
            right_idx = end if end < len(x) else None

            if left_idx is not None and right_idx is not None:
                # Linear interpolation between boundaries
                left_val = x[left_idx]
                right_val = x[right_idx]
                interp_vals = np.linspace(left_val, right_val, gap_size + 2)[1:-1]
                x[start:end] = interp_vals
            elif self.extrapolate:
                if left_idx is not None:
                    # Extrapolate from left
                    x[start:end] = x[left_idx]
                elif right_idx is not None:
                    # Extrapolate from right
                    x[start:end] = x[right_idx]

        return x


class SplineImputer(BaseImputer):
    """Cubic spline interpolation imputer for time-series data."""

    def __init__(
        self,
        max_gap_size: int = 10,
        smoothing_factor: float = 0.0,
        order: int = 3,
    ):
        """
        Initialize spline imputer.

        Args:
            max_gap_size: Maximum gap size to interpolate
            smoothing_factor: Smoothing factor for spline (0 = interpolation)
            order: Order of the spline (1-5, default 3 for cubic)
        """
        super().__init__(max_gap_size)
        self.smoothing_factor = smoothing_factor
        self.order = order

    def fit(self, X: NDArray[np.float64]) -> "SplineImputer":
        """Fit is a no-op for spline interpolation."""
        return self

    def transform(self, X: NDArray[np.float64]) -> NDArray[np.float64]:
        """
        Impute missing values using cubic spline interpolation.

        Args:
            X: Input array with missing values

        Returns:
            Array with missing values imputed
        """
        from scipy import interpolate

        X = np.asarray(X, dtype=np.float64).copy()

        if X.ndim == 1:
            return self._interpolate_1d(X, interpolate)
        else:
            result = np.empty_like(X)
            for i in range(X.shape[1]):
                result[:, i] = self._interpolate_1d(X[:, i], interpolate)
            return result

    def _interpolate_1d(self, x: NDArray[np.float64], interpolate) -> NDArray[np.float64]:
        """Interpolate a 1D array using cubic spline."""
        is_nan = np.isnan(x)

        if not np.any(is_nan):
            return x

        valid_idx = np.where(~is_nan)[0]

        if len(valid_idx) < self.order + 1:
            # Not enough points for spline, fall back to linear
            return LinearInterpolationImputer(self.max_gap_size).transform(x)

        # Build spline from valid points
        spline = interpolate.UnivariateSpline(
            valid_idx,
            x[valid_idx],
            k=self.order,
            s=self.smoothing_factor * len(valid_idx),
        )

        # Find gaps and interpolate only small ones
        gaps = self._find_gaps(x)

        for start, end in gaps:
            gap_size = end - start

            if gap_size > self.max_gap_size:
                continue

            # Only interpolate (not extrapolate)
            if start > 0 and end < len(x):
                gap_indices = np.arange(start, end)
                x[start:end] = spline(gap_indices)

        return x


class KNNImputer(BaseImputer):
    """K-Nearest Neighbors imputer for time-series data."""

    def __init__(
        self,
        max_gap_size: int = 10,
        n_neighbors: int = 5,
        weights: str = "distance",
    ):
        """
        Initialize KNN imputer.

        Args:
            max_gap_size: Maximum gap size to impute
            n_neighbors: Number of neighbors to use
            weights: Weight function ('uniform' or 'distance')
        """
        super().__init__(max_gap_size)
        self.n_neighbors = n_neighbors
        self.weights = weights
        self._reference_data: Optional[NDArray[np.float64]] = None

    def fit(self, X: NDArray[np.float64]) -> "KNNImputer":
        """
        Fit the KNN imputer by storing reference data.

        Args:
            X: Reference time-series data (without NaN)

        Returns:
            self
        """
        X = np.asarray(X, dtype=np.float64)

        # Store non-NaN data as reference
        if X.ndim == 1:
            valid_mask = ~np.isnan(X)
            self._reference_data = X[valid_mask].copy()
        else:
            # For 2D data, store valid rows
            valid_mask = ~np.any(np.isnan(X), axis=1)
            self._reference_data = X[valid_mask].copy()

        return self

    def transform(self, X: NDArray[np.float64]) -> NDArray[np.float64]:
        """
        Impute missing values using KNN.

        Args:
            X: Input array with missing values

        Returns:
            Array with missing values imputed
        """
        if self._reference_data is None:
            self.fit(X)

        X = np.asarray(X, dtype=np.float64).copy()

        if X.ndim == 1:
            return self._impute_1d(X)
        else:
            return self._impute_2d(X)

    def _impute_1d(self, x: NDArray[np.float64]) -> NDArray[np.float64]:
        """Impute 1D array using surrounding context."""
        is_nan = np.isnan(x)

        if not np.any(is_nan):
            return x

        gaps = self._find_gaps(x)

        for start, end in gaps:
            gap_size = end - start

            if gap_size > self.max_gap_size:
                continue

            # Use neighboring values for imputation
            context_size = self.n_neighbors
            left_start = max(0, start - context_size)
            right_end = min(len(x), end + context_size)

            left_context = x[left_start:start]
            right_context = x[end:right_end]

            valid_context = np.concatenate([
                left_context[~np.isnan(left_context)],
                right_context[~np.isnan(right_context)]
            ])

            if len(valid_context) > 0:
                if self.weights == "distance":
                    # Weight by distance from gap
                    weights = []
                    values = []

                    for i, val in enumerate(left_context[~np.isnan(left_context)]):
                        dist = start - (left_start + i)
                        weights.append(1.0 / (dist + 1))
                        values.append(val)

                    for i, val in enumerate(right_context[~np.isnan(right_context)]):
                        dist = (end + i) - end + 1
                        weights.append(1.0 / dist)
                        values.append(val)

                    if weights:
                        imputed_value = np.average(values, weights=weights)
                        x[start:end] = imputed_value
                else:
                    x[start:end] = np.mean(valid_context)

        return x

    def _impute_2d(self, X: NDArray[np.float64]) -> NDArray[np.float64]:
        """Impute 2D array column by column."""
        for i in range(X.shape[1]):
            X[:, i] = self._impute_1d(X[:, i])
        return X


class SeasonalImputer(BaseImputer):
    """Seasonal decomposition-based imputer for time-series data."""

    def __init__(
        self,
        max_gap_size: int = 10,
        period: int = 24,
        model: str = "additive",
    ):
        """
        Initialize seasonal imputer.

        Args:
            max_gap_size: Maximum gap size to impute
            period: Seasonal period (e.g., 24 for hourly data with daily seasonality)
            model: Decomposition model ('additive' or 'multiplicative')
        """
        super().__init__(max_gap_size)
        self.period = period
        self.model = model
        self._seasonal_pattern: Optional[NDArray[np.float64]] = None
        self._trend: Optional[NDArray[np.float64]] = None

    def fit(self, X: NDArray[np.float64]) -> "SeasonalImputer":
        """
        Fit the seasonal imputer by extracting seasonal patterns.

        Args:
            X: Reference time-series data

        Returns:
            self
        """
        X = np.asarray(X, dtype=np.float64)

        if X.ndim > 1:
            X = X[:, 0]  # Use first column for pattern extraction

        # Simple seasonal pattern extraction using period averaging
        valid_mask = ~np.isnan(X)
        valid_x = X[valid_mask]
        valid_idx = np.where(valid_mask)[0]

        if len(valid_x) < self.period * 2:
            self._seasonal_pattern = np.zeros(self.period)
            return self

        # Calculate seasonal pattern
        seasonal = np.zeros(self.period)
        counts = np.zeros(self.period)

        for idx, val in zip(valid_idx, valid_x):
            phase = idx % self.period
            seasonal[phase] += val
            counts[phase] += 1

        # Avoid division by zero
        counts = np.maximum(counts, 1)
        self._seasonal_pattern = seasonal / counts

        return self

    def transform(self, X: NDArray[np.float64]) -> NDArray[np.float64]:
        """
        Impute missing values using seasonal patterns.

        Args:
            X: Input array with missing values

        Returns:
            Array with missing values imputed
        """
        if self._seasonal_pattern is None:
            self.fit(X)

        X = np.asarray(X, dtype=np.float64).copy()

        if X.ndim == 1:
            return self._impute_1d(X)
        else:
            result = np.empty_like(X)
            for i in range(X.shape[1]):
                result[:, i] = self._impute_1d(X[:, i])
            return result

    def _impute_1d(self, x: NDArray[np.float64]) -> NDArray[np.float64]:
        """Impute 1D array using seasonal pattern."""
        is_nan = np.isnan(x)

        if not np.any(is_nan):
            return x

        gaps = self._find_gaps(x)

        for start, end in gaps:
            gap_size = end - start

            if gap_size > self.max_gap_size:
                continue

            # Impute using seasonal pattern
            for i in range(start, end):
                phase = i % self.period
                x[i] = self._seasonal_pattern[phase]

        return x


def create_imputer(
    method: str = "linear",
    max_gap_size: int = 10,
    **kwargs
) -> BaseImputer:
    """
    Factory function to create an imputer.

    Args:
        method: Imputation method ('linear', 'spline', 'knn', 'seasonal')
        max_gap_size: Maximum gap size to interpolate
        **kwargs: Additional arguments for the specific imputer

    Returns:
        Imputer instance
    """
    imputers = {
        "linear": LinearInterpolationImputer,
        "spline": SplineImputer,
        "knn": KNNImputer,
        "seasonal": SeasonalImputer,
    }

    if method not in imputers:
        raise ValueError(f"Unknown imputation method: {method}. "
                        f"Available methods: {list(imputers.keys())}")

    return imputers[method](max_gap_size=max_gap_size, **kwargs)
