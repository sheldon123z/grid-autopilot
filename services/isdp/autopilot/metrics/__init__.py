"""
Metrics Module

Provides metrics collection, storage, and reporting for the autopilot system.
"""

from .collector import (
    MetricsCollector,
    collect_metrics,
)
from .reporter import (
    CruiseSummary,
    ImprovementReport,
    MetricsReporter,
)
from .store import (
    AggregationType,
    MetricPoint,
    MetricsStore,
)

__all__ = [
    # Collector
    "MetricsCollector",
    "collect_metrics",
    # Store
    "MetricsStore",
    "MetricPoint",
    "AggregationType",
    # Reporter
    "MetricsReporter",
    "CruiseSummary",
    "ImprovementReport",
]
