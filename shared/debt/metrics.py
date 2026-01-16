"""
Prometheus metrics for technical debt tracking.

Exports debt statistics to Prometheus for monitoring and alerting.
"""

from typing import Optional

try:
    from prometheus_client import Counter, Gauge, Histogram, REGISTRY
    PROMETHEUS_AVAILABLE = True
except ImportError:
    PROMETHEUS_AVAILABLE = False

from shared.debt.models import DebtSnapshot, DebtSeverity, DebtCategory


# Define metrics only if prometheus_client is available
if PROMETHEUS_AVAILABLE:
    # Gauges for current state
    DEBT_TOTAL = Gauge(
        "tech_debt_total",
        "Total number of technical debt items",
        ["category", "severity"],
    )

    DEBT_HEALTH_SCORE = Gauge(
        "tech_debt_health_score",
        "Overall codebase health score (0-100)",
        ["branch"],
    )

    DEBT_TREND = Gauge(
        "tech_debt_trend",
        "Debt trend direction (-1=improving, 0=stable, 1=degrading)",
        ["branch"],
    )

    # Counters for tracking changes
    DEBT_DETECTED = Counter(
        "tech_debt_detected_total",
        "Total debt items detected (cumulative)",
        ["category", "severity"],
    )

    DEBT_RESOLVED = Counter(
        "tech_debt_resolved_total",
        "Total debt items resolved (cumulative)",
        ["category", "resolution_type"],
    )

    # Histograms for distribution
    DEBT_AGE = Histogram(
        "tech_debt_age_days",
        "Age of debt items in days",
        ["category"],
        buckets=[1, 7, 14, 30, 60, 90, 180, 365],
    )

    DEBT_PRIORITY = Histogram(
        "tech_debt_priority_score",
        "Priority score distribution",
        ["category"],
        buckets=[10, 20, 30, 40, 50, 60, 70, 80, 90, 100],
    )


class DebtMetrics:
    """
    Manager for technical debt Prometheus metrics.

    Example usage:
        metrics = DebtMetrics()
        metrics.update_from_snapshot(snapshot)
        metrics.export_to_file("metrics.txt")
    """

    def __init__(self):
        """Initialize the metrics manager."""
        if not PROMETHEUS_AVAILABLE:
            print("Warning: prometheus_client not installed, metrics disabled")

    def update_from_snapshot(self, snapshot: DebtSnapshot) -> None:
        """
        Update all metrics from a debt snapshot.

        Args:
            snapshot: DebtSnapshot to update metrics from
        """
        if not PROMETHEUS_AVAILABLE:
            return

        # Reset gauges by setting to 0 first
        for category in DebtCategory:
            for severity in DebtSeverity:
                DEBT_TOTAL.labels(
                    category=category.value,
                    severity=severity.value,
                ).set(0)

        # Helper to get string value from enum or string
        def get_val(v):
            return v.value if hasattr(v, 'value') else v

        # Update totals by category and severity
        for item in snapshot.items:
            DEBT_TOTAL.labels(
                category=get_val(item.category),
                severity=get_val(item.severity),
            ).inc()

            # Track age
            from datetime import datetime
            age_days = (datetime.now() - item.first_detected).days
            DEBT_AGE.labels(category=get_val(item.category)).observe(age_days)

            # Track priority
            DEBT_PRIORITY.labels(category=get_val(item.category)).observe(
                item.priority_score
            )

        # Update health score
        DEBT_HEALTH_SCORE.labels(branch=snapshot.branch).set(snapshot.health_score)

        # Update trend
        trend_value = {
            "improving": -1,
            "stable": 0,
            "degrading": 1,
        }.get(snapshot.trend, 0)
        DEBT_TREND.labels(branch=snapshot.branch).set(trend_value)

    def record_resolution(
        self,
        category: DebtCategory,
        resolution_type: str = "manual",
    ) -> None:
        """
        Record a debt item resolution.

        Args:
            category: Category of the resolved item
            resolution_type: How it was resolved (manual, auto-fix)
        """
        if not PROMETHEUS_AVAILABLE:
            return

        DEBT_RESOLVED.labels(
            category=category.value,
            resolution_type=resolution_type,
        ).inc()

    def record_detection(
        self,
        category: DebtCategory,
        severity: DebtSeverity,
    ) -> None:
        """
        Record a new debt item detection.

        Args:
            category: Category of the detected item
            severity: Severity of the detected item
        """
        if not PROMETHEUS_AVAILABLE:
            return

        DEBT_DETECTED.labels(
            category=category.value,
            severity=severity.value,
        ).inc()

    def export_to_file(self, filepath: str) -> None:
        """
        Export current metrics to a text file.

        Args:
            filepath: Path to write metrics to
        """
        if not PROMETHEUS_AVAILABLE:
            return

        from prometheus_client import generate_latest
        with open(filepath, "wb") as f:
            f.write(generate_latest(REGISTRY))

    def get_summary(self, snapshot: DebtSnapshot) -> dict:
        """
        Get a summary dict of metrics for logging/reporting.

        Args:
            snapshot: DebtSnapshot to summarize

        Returns:
            Dictionary with key metrics
        """
        return {
            "total_items": snapshot.total_items,
            "health_score": snapshot.health_score,
            "trend": snapshot.trend,
            "by_severity": snapshot.items_by_severity,
            "by_category": snapshot.items_by_category,
            "new_items": snapshot.new_items,
            "resolved_items": snapshot.resolved_items,
            "auto_fixable_count": sum(
                1 for item in snapshot.items if item.auto_fixable
            ),
            "critical_count": snapshot.items_by_severity.get(
                DebtSeverity.CRITICAL.value, 0
            ),
            "high_count": snapshot.items_by_severity.get(
                DebtSeverity.HIGH.value, 0
            ),
        }


def export_metrics_for_grafana(snapshot: DebtSnapshot) -> dict:
    """
    Export metrics in a format suitable for Grafana import.

    Args:
        snapshot: DebtSnapshot to export

    Returns:
        Dictionary with Grafana-compatible metrics data
    """
    return {
        "timestamp": snapshot.created_at.isoformat(),
        "commit": snapshot.commit_sha,
        "branch": snapshot.branch,
        "metrics": {
            "health_score": snapshot.health_score,
            "total_items": snapshot.total_items,
            "trend": snapshot.trend,
            "by_severity": snapshot.items_by_severity,
            "by_category": snapshot.items_by_category,
            "changes": {
                "new": snapshot.new_items,
                "resolved": snapshot.resolved_items,
            },
        },
        "top_items": [
            {
                "file": item.file_path,
                "line": item.line_start,
                "title": item.title,
                "category": item.category.value,
                "severity": item.severity.value,
                "priority": item.priority_score,
            }
            for item in sorted(
                snapshot.items,
                key=lambda x: x.priority_score,
                reverse=True,
            )[:10]
        ],
    }
