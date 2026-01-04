"""
Time-series data alignment module.

This module provides functionality for aligning and resampling time-series data
from different sources (SCADA, PMU) to a common time base.
"""

from dataclasses import dataclass
from datetime import datetime, timedelta
from enum import Enum
from typing import Callable, Dict, List, Optional, Tuple, Union

import numpy as np
from numpy.typing import NDArray


class ResamplingStrategy(str, Enum):
    """Resampling strategy enumeration."""

    MEAN = "mean"               # Average values in each interval
    MEDIAN = "median"           # Median value in each interval
    FIRST = "first"            # First value in each interval
    LAST = "last"              # Last value in each interval
    MAX = "max"                # Maximum value in each interval
    MIN = "min"                # Minimum value in each interval
    SUM = "sum"                # Sum of values in each interval
    INTERPOLATE = "interpolate"  # Linear interpolation to target times


class AggregationMethod(str, Enum):
    """Aggregation method for downsampling."""

    MEAN = "mean"
    MEDIAN = "median"
    MAX = "max"
    MIN = "min"
    SUM = "sum"
    STD = "std"
    VAR = "var"
    FIRST = "first"
    LAST = "last"


@dataclass
class TimeSeriesData:
    """Container for time-series data with timestamps."""

    timestamps: NDArray[np.datetime64]  # Array of timestamps
    values: NDArray[np.float64]         # Array of values (can be 1D or 2D)
    column_names: Optional[List[str]] = None  # Column names for 2D data

    def __post_init__(self):
        """Validate data consistency."""
        if len(self.timestamps) != len(self.values):
            raise ValueError(
                f"Timestamps length ({len(self.timestamps)}) must match "
                f"values length ({len(self.values)})"
            )

    @property
    def n_samples(self) -> int:
        """Number of samples."""
        return len(self.timestamps)

    @property
    def n_features(self) -> int:
        """Number of features/columns."""
        if self.values.ndim == 1:
            return 1
        return self.values.shape[1]

    def to_dict(self) -> Dict:
        """Convert to dictionary format."""
        return {
            "timestamps": self.timestamps.tolist(),
            "values": self.values.tolist(),
            "column_names": self.column_names,
        }


class TimeSeriesAligner:
    """
    Time-series data aligner for synchronizing multiple data streams.

    This class handles alignment of time-series data from different sources
    with potentially different sampling rates and time bases.
    """

    def __init__(
        self,
        target_frequency: str = "1s",
        tolerance: str = "100ms",
        resampling_strategy: ResamplingStrategy = ResamplingStrategy.MEAN,
        fill_method: str = "forward",
    ):
        """
        Initialize the time-series aligner.

        Args:
            target_frequency: Target resampling frequency (e.g., '1s', '100ms', '1min')
            tolerance: Maximum time difference for alignment (e.g., '100ms', '1s')
            resampling_strategy: Strategy for resampling data
            fill_method: Method for filling gaps ('forward', 'backward', 'interpolate', 'nan')
        """
        self.target_frequency = target_frequency
        self.tolerance = tolerance
        self.resampling_strategy = resampling_strategy
        self.fill_method = fill_method

        # Parse frequency and tolerance to timedelta
        self._target_delta = self._parse_frequency(target_frequency)
        self._tolerance_delta = self._parse_frequency(tolerance)

    @staticmethod
    def _parse_frequency(freq_str: str) -> timedelta:
        """
        Parse frequency string to timedelta.

        Args:
            freq_str: Frequency string (e.g., '1s', '100ms', '5min', '1h')

        Returns:
            timedelta object
        """
        freq_str = freq_str.strip().lower()

        # Extract number and unit
        import re
        match = re.match(r"(\d+(?:\.\d+)?)\s*([a-z]+)", freq_str)
        if not match:
            raise ValueError(f"Invalid frequency string: {freq_str}")

        value = float(match.group(1))
        unit = match.group(2)

        unit_mapping = {
            "ms": timedelta(milliseconds=value),
            "millisecond": timedelta(milliseconds=value),
            "milliseconds": timedelta(milliseconds=value),
            "s": timedelta(seconds=value),
            "sec": timedelta(seconds=value),
            "second": timedelta(seconds=value),
            "seconds": timedelta(seconds=value),
            "min": timedelta(minutes=value),
            "minute": timedelta(minutes=value),
            "minutes": timedelta(minutes=value),
            "h": timedelta(hours=value),
            "hr": timedelta(hours=value),
            "hour": timedelta(hours=value),
            "hours": timedelta(hours=value),
            "d": timedelta(days=value),
            "day": timedelta(days=value),
            "days": timedelta(days=value),
        }

        if unit not in unit_mapping:
            raise ValueError(f"Unknown time unit: {unit}")

        return unit_mapping[unit]

    def align(
        self,
        data: TimeSeriesData,
        target_timestamps: Optional[NDArray[np.datetime64]] = None,
    ) -> TimeSeriesData:
        """
        Align time-series data to target timestamps.

        Args:
            data: Input time-series data
            target_timestamps: Target timestamps to align to. If None, generates
                              based on data range and target frequency.

        Returns:
            Aligned TimeSeriesData
        """
        if target_timestamps is None:
            target_timestamps = self._generate_target_timestamps(
                data.timestamps[0],
                data.timestamps[-1],
            )

        # Resample to target timestamps
        aligned_values = self._resample(
            data.timestamps,
            data.values,
            target_timestamps,
        )

        return TimeSeriesData(
            timestamps=target_timestamps,
            values=aligned_values,
            column_names=data.column_names,
        )

    def align_multiple(
        self,
        data_list: List[TimeSeriesData],
        target_timestamps: Optional[NDArray[np.datetime64]] = None,
    ) -> List[TimeSeriesData]:
        """
        Align multiple time-series to common timestamps.

        Args:
            data_list: List of TimeSeriesData to align
            target_timestamps: Target timestamps. If None, uses union of all timestamps.

        Returns:
            List of aligned TimeSeriesData
        """
        if target_timestamps is None:
            # Find common time range
            start_times = [d.timestamps[0] for d in data_list]
            end_times = [d.timestamps[-1] for d in data_list]

            common_start = max(start_times)
            common_end = min(end_times)

            target_timestamps = self._generate_target_timestamps(common_start, common_end)

        return [self.align(data, target_timestamps) for data in data_list]

    def _generate_target_timestamps(
        self,
        start: np.datetime64,
        end: np.datetime64,
    ) -> NDArray[np.datetime64]:
        """Generate target timestamps based on frequency."""
        # Convert to nanoseconds for precision
        start_ns = start.astype("datetime64[ns]").astype(np.int64)
        end_ns = end.astype("datetime64[ns]").astype(np.int64)
        delta_ns = int(self._target_delta.total_seconds() * 1e9)

        timestamps_ns = np.arange(start_ns, end_ns + 1, delta_ns)
        return timestamps_ns.astype("datetime64[ns]")

    def _resample(
        self,
        timestamps: NDArray[np.datetime64],
        values: NDArray[np.float64],
        target_timestamps: NDArray[np.datetime64],
    ) -> NDArray[np.float64]:
        """
        Resample data to target timestamps.

        Args:
            timestamps: Source timestamps
            values: Source values
            target_timestamps: Target timestamps

        Returns:
            Resampled values
        """
        # Convert timestamps to nanoseconds for computation
        src_ns = timestamps.astype("datetime64[ns]").astype(np.int64)
        tgt_ns = target_timestamps.astype("datetime64[ns]").astype(np.int64)
        tolerance_ns = int(self._tolerance_delta.total_seconds() * 1e9)

        # Handle 1D and 2D values
        if values.ndim == 1:
            values = values.reshape(-1, 1)
            squeeze_output = True
        else:
            squeeze_output = False

        n_features = values.shape[1]
        result = np.full((len(target_timestamps), n_features), np.nan, dtype=np.float64)

        if self.resampling_strategy == ResamplingStrategy.INTERPOLATE:
            # Linear interpolation
            for j in range(n_features):
                valid_mask = ~np.isnan(values[:, j])
                if np.any(valid_mask):
                    result[:, j] = np.interp(
                        tgt_ns,
                        src_ns[valid_mask],
                        values[valid_mask, j],
                    )
        else:
            # Aggregation-based resampling
            agg_func = self._get_aggregation_function()

            for i, t in enumerate(tgt_ns):
                # Find values within tolerance of target timestamp
                mask = np.abs(src_ns - t) <= tolerance_ns

                if np.any(mask):
                    for j in range(n_features):
                        window_values = values[mask, j]
                        valid_values = window_values[~np.isnan(window_values)]
                        if len(valid_values) > 0:
                            result[i, j] = agg_func(valid_values)

        # Fill gaps based on fill_method
        result = self._fill_gaps(result)

        if squeeze_output:
            result = result.squeeze(axis=1)

        return result

    def _get_aggregation_function(self) -> Callable:
        """Get aggregation function based on strategy."""
        agg_functions = {
            ResamplingStrategy.MEAN: np.mean,
            ResamplingStrategy.MEDIAN: np.median,
            ResamplingStrategy.FIRST: lambda x: x[0],
            ResamplingStrategy.LAST: lambda x: x[-1],
            ResamplingStrategy.MAX: np.max,
            ResamplingStrategy.MIN: np.min,
            ResamplingStrategy.SUM: np.sum,
        }
        return agg_functions[self.resampling_strategy]

    def _fill_gaps(self, values: NDArray[np.float64]) -> NDArray[np.float64]:
        """Fill gaps in the data based on fill_method."""
        if self.fill_method == "nan":
            return values

        for j in range(values.shape[1]):
            col = values[:, j]
            nan_mask = np.isnan(col)

            if not np.any(nan_mask):
                continue

            if self.fill_method == "forward":
                # Forward fill
                last_valid = np.nan
                for i in range(len(col)):
                    if np.isnan(col[i]):
                        col[i] = last_valid
                    else:
                        last_valid = col[i]

            elif self.fill_method == "backward":
                # Backward fill
                next_valid = np.nan
                for i in range(len(col) - 1, -1, -1):
                    if np.isnan(col[i]):
                        col[i] = next_valid
                    else:
                        next_valid = col[i]

            elif self.fill_method == "interpolate":
                # Linear interpolation
                valid_idx = np.where(~nan_mask)[0]
                if len(valid_idx) >= 2:
                    col[:] = np.interp(
                        np.arange(len(col)),
                        valid_idx,
                        col[valid_idx],
                    )

            values[:, j] = col

        return values


def resample_to_frequency(
    timestamps: NDArray[np.datetime64],
    values: NDArray[np.float64],
    target_frequency: str,
    method: AggregationMethod = AggregationMethod.MEAN,
) -> Tuple[NDArray[np.datetime64], NDArray[np.float64]]:
    """
    Convenience function to resample time-series to target frequency.

    Args:
        timestamps: Input timestamps
        values: Input values
        target_frequency: Target frequency string
        method: Aggregation method

    Returns:
        Tuple of (resampled_timestamps, resampled_values)
    """
    aligner = TimeSeriesAligner(
        target_frequency=target_frequency,
        resampling_strategy=ResamplingStrategy(method.value),
    )

    data = TimeSeriesData(timestamps=timestamps, values=values)
    aligned = aligner.align(data)

    return aligned.timestamps, aligned.values


def compute_time_differences(
    timestamps: NDArray[np.datetime64],
) -> NDArray[np.float64]:
    """
    Compute time differences between consecutive timestamps.

    Args:
        timestamps: Array of timestamps

    Returns:
        Array of time differences in seconds
    """
    if len(timestamps) < 2:
        return np.array([])

    # Convert to nanoseconds for precision
    ts_ns = timestamps.astype("datetime64[ns]").astype(np.int64)
    diffs_ns = np.diff(ts_ns)

    # Convert to seconds
    return diffs_ns / 1e9


def detect_sampling_rate(
    timestamps: NDArray[np.datetime64],
    tolerance: float = 0.1,
) -> Optional[float]:
    """
    Detect the sampling rate from timestamps.

    Args:
        timestamps: Array of timestamps
        tolerance: Tolerance for sampling rate detection (fraction)

    Returns:
        Detected sampling rate in Hz, or None if irregular
    """
    diffs = compute_time_differences(timestamps)

    if len(diffs) == 0:
        return None

    # Use median to be robust to outliers
    median_diff = np.median(diffs)

    if median_diff == 0:
        return None

    # Check if regular (most differences within tolerance of median)
    deviation = np.abs(diffs - median_diff) / median_diff
    regularity = np.mean(deviation < tolerance)

    if regularity < 0.9:
        return None

    return 1.0 / median_diff


def synchronize_streams(
    streams: Dict[str, TimeSeriesData],
    target_frequency: str = "1s",
    method: str = "outer",
) -> Dict[str, TimeSeriesData]:
    """
    Synchronize multiple data streams to a common time base.

    Args:
        streams: Dictionary mapping stream names to TimeSeriesData
        target_frequency: Target frequency for resampling
        method: Join method ('inner', 'outer', 'left', 'right')

    Returns:
        Dictionary of synchronized TimeSeriesData
    """
    if not streams:
        return {}

    # Determine common time range based on method
    all_starts = [d.timestamps[0] for d in streams.values()]
    all_ends = [d.timestamps[-1] for d in streams.values()]

    if method == "inner":
        common_start = max(all_starts)
        common_end = min(all_ends)
    elif method == "outer":
        common_start = min(all_starts)
        common_end = max(all_ends)
    elif method == "left":
        first_key = next(iter(streams))
        common_start = streams[first_key].timestamps[0]
        common_end = streams[first_key].timestamps[-1]
    else:  # right
        last_key = list(streams.keys())[-1]
        common_start = streams[last_key].timestamps[0]
        common_end = streams[last_key].timestamps[-1]

    # Check if valid range
    if common_start > common_end:
        raise ValueError("No overlapping time range between streams")

    # Create aligner
    aligner = TimeSeriesAligner(target_frequency=target_frequency)

    # Generate target timestamps
    target_timestamps = aligner._generate_target_timestamps(common_start, common_end)

    # Align each stream
    result = {}
    for name, data in streams.items():
        result[name] = aligner.align(data, target_timestamps)

    return result
