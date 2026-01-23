"""Feature extraction module for time-series data."""

from .deep import DeepFeatureExtractor
from .spectral import SpectralFeatureExtractor
from .statistical import StatisticalFeatureExtractor

__all__ = [
    "StatisticalFeatureExtractor",
    "SpectralFeatureExtractor",
    "DeepFeatureExtractor",
]
