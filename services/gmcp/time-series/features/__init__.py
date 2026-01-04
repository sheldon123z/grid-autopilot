"""Feature extraction module for time-series data."""

from .statistical import StatisticalFeatureExtractor
from .spectral import SpectralFeatureExtractor
from .deep import DeepFeatureExtractor

__all__ = [
    "StatisticalFeatureExtractor",
    "SpectralFeatureExtractor",
    "DeepFeatureExtractor",
]
