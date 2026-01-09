"""
Metrics Reporter

Generates reports and summaries from collected metrics.
"""

import logging
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field

from .collector import CruiseMetrics, MetricsCollector, SessionMetrics
from .store import AggregationType, MetricsStore

logger = logging.getLogger(__name__)


class CruiseSummary(BaseModel):
    """Summary of a cruise operation's effectiveness."""

    cruise_id: str
    title: str = ""
    status: str = "completed"
    started_at: datetime
    completed_at: Optional[datetime] = None
    duration_hours: float = 0.0

    # Coverage metrics
    total_equipment_count: int = 0
    covered_equipment_count: int = 0
    coverage_rate: float = 0.0

    # Alarm metrics
    total_alarms: int = 0
    noise_alarms: int = 0
    noise_reduction_rate: float = 0.0

    # Diagnosis metrics
    total_faults: int = 0
    diagnosed_faults: int = 0
    avg_locate_time_seconds: float = 0.0

    # Disposal metrics
    tickets_generated: int = 0
    tickets_closed: int = 0
    avg_ticket_close_hours: float = 0.0

    # Suggestion metrics
    suggestions_made: int = 0
    suggestions_adopted: int = 0
    adoption_rate: float = 0.0

    # False positive metrics
    total_detections: int = 0
    false_positives: int = 0
    false_positive_rate: float = 0.0

    # Highlights
    highlights: List[str] = Field(default_factory=list)
    areas_for_improvement: List[str] = Field(default_factory=list)


class ImprovementReport(BaseModel):
    """Report comparing current cruise to previous ones."""

    cruise_id: str
    comparison_period: str = "previous"
    generated_at: datetime = Field(default_factory=datetime.utcnow)

    # Comparison metrics
    coverage_change: float = 0.0
    coverage_trend: str = "stable"  # improved, declined, stable

    noise_reduction_change: float = 0.0
    noise_reduction_trend: str = "stable"

    locate_time_change: float = 0.0
    locate_time_trend: str = "stable"

    adoption_rate_change: float = 0.0
    adoption_rate_trend: str = "stable"

    false_positive_change: float = 0.0
    false_positive_trend: str = "stable"

    # Overall assessment
    overall_trend: str = "stable"
    improvement_score: float = 0.0  # -100 to 100

    # Key changes
    improvements: List[str] = Field(default_factory=list)
    regressions: List[str] = Field(default_factory=list)
    recommendations: List[str] = Field(default_factory=list)


class ReviewReport(BaseModel):
    """Comprehensive review report for documentation."""

    cruise_id: str
    title: str
    generated_at: datetime = Field(default_factory=datetime.utcnow)
    author: str = "Autopilot System"

    # Summary section
    executive_summary: str = ""
    summary: CruiseSummary

    # Timeline
    timeline: List[Dict[str, Any]] = Field(default_factory=list)

    # Key events
    key_events: List[Dict[str, Any]] = Field(default_factory=list)

    # Lessons learned
    lessons_learned: List[str] = Field(default_factory=list)

    # Experience documentation
    experience_entries: List[Dict[str, Any]] = Field(default_factory=list)

    # Appendix
    raw_metrics: Dict[str, Any] = Field(default_factory=dict)


class MetricsReporter:
    """
    Generates reports from collected metrics.

    Features:
    - Cruise effectiveness summaries
    - Period-over-period comparisons
    - Review report generation
    - Experience documentation
    """

    def __init__(
        self,
        collector: Optional[MetricsCollector] = None,
        store: Optional[MetricsStore] = None,
    ):
        """
        Initialize MetricsReporter.

        Args:
            collector: MetricsCollector instance
            store: MetricsStore instance
        """
        self.collector = collector or MetricsCollector()
        self.store = store or MetricsStore()

    async def generate_cruise_summary(
        self,
        cruise_id: str,
        title: Optional[str] = None,
    ) -> CruiseSummary:
        """
        Generate a summary of cruise effectiveness.

        Args:
            cruise_id: Cruise identifier
            title: Optional title for the summary

        Returns:
            Cruise summary report
        """
        metrics = self.collector.get_cruise_metrics(cruise_id)

        if not metrics:
            return CruiseSummary(
                cruise_id=cruise_id,
                title=title or f"Cruise {cruise_id}",
                started_at=datetime.utcnow(),
            )

        summary = CruiseSummary(
            cruise_id=cruise_id,
            title=title or f"Cruise Report: {cruise_id}",
            started_at=metrics.timestamp,
            coverage_rate=metrics.coverage_rate,
            total_alarms=metrics.total_alarms_processed,
            noise_reduction_rate=metrics.alarm_noise_reduction_rate,
            total_faults=metrics.total_faults_diagnosed,
            diagnosed_faults=metrics.total_faults_diagnosed,
            avg_locate_time_seconds=metrics.avg_locate_time_seconds,
            tickets_generated=metrics.total_tickets_generated,
            adoption_rate=metrics.suggestion_adoption_rate,
            false_positive_rate=metrics.false_positive_rate,
        )

        # Generate highlights
        summary.highlights = self._generate_highlights(metrics)
        summary.areas_for_improvement = self._generate_improvements(metrics)

        return summary

    def _generate_highlights(self, metrics: CruiseMetrics) -> List[str]:
        """Generate highlight items from metrics."""
        highlights = []

        if metrics.coverage_rate >= 0.95:
            highlights.append(f"Excellent coverage rate: {metrics.coverage_rate:.1%}")
        elif metrics.coverage_rate >= 0.8:
            highlights.append(f"Good coverage rate: {metrics.coverage_rate:.1%}")

        if metrics.alarm_noise_reduction_rate >= 0.5:
            highlights.append(
                f"Significant noise reduction: {metrics.alarm_noise_reduction_rate:.1%}"
            )

        if metrics.avg_locate_time_seconds < 60:
            highlights.append(
                f"Fast fault localization: {metrics.avg_locate_time_seconds:.1f}s average"
            )

        if metrics.suggestion_adoption_rate >= 0.8:
            highlights.append(
                f"High suggestion adoption: {metrics.suggestion_adoption_rate:.1%}"
            )

        if metrics.total_faults_diagnosed > 0:
            highlights.append(
                f"Successfully diagnosed {metrics.total_faults_diagnosed} faults"
            )

        return highlights

    def _generate_improvements(self, metrics: CruiseMetrics) -> List[str]:
        """Generate areas for improvement from metrics."""
        improvements = []

        if metrics.coverage_rate < 0.8:
            improvements.append(
                f"Coverage rate below target ({metrics.coverage_rate:.1%} < 80%)"
            )

        if metrics.false_positive_rate > 0.1:
            improvements.append(
                f"False positive rate needs attention ({metrics.false_positive_rate:.1%})"
            )

        if metrics.avg_locate_time_seconds > 300:
            improvements.append(
                f"Fault localization time could be improved ({metrics.avg_locate_time_seconds:.0f}s)"
            )

        if metrics.suggestion_adoption_rate < 0.5:
            improvements.append(
                f"Low suggestion adoption rate ({metrics.suggestion_adoption_rate:.1%})"
            )

        return improvements

    async def compare_with_previous(
        self,
        cruise_id: str,
        previous_cruise_id: Optional[str] = None,
    ) -> ImprovementReport:
        """
        Compare current cruise metrics with previous.

        Args:
            cruise_id: Current cruise ID
            previous_cruise_id: Optional specific previous cruise to compare

        Returns:
            Improvement report
        """
        current = self.collector.get_cruise_metrics(cruise_id)
        previous = (
            self.collector.get_cruise_metrics(previous_cruise_id)
            if previous_cruise_id
            else None
        )

        report = ImprovementReport(
            cruise_id=cruise_id,
            comparison_period="previous" if previous_cruise_id else "baseline",
        )

        if not current:
            return report

        if not previous:
            # Compare with baseline values
            report.improvements.append("First cruise - establishing baseline metrics")
            return report

        # Calculate changes
        report.coverage_change = current.coverage_rate - previous.coverage_rate
        report.coverage_trend = self._get_trend(report.coverage_change, 0.05)

        report.noise_reduction_change = (
            current.alarm_noise_reduction_rate - previous.alarm_noise_reduction_rate
        )
        report.noise_reduction_trend = self._get_trend(report.noise_reduction_change, 0.05)

        # Lower is better for locate time
        report.locate_time_change = (
            previous.avg_locate_time_seconds - current.avg_locate_time_seconds
        )
        report.locate_time_trend = self._get_trend(report.locate_time_change, 10)

        report.adoption_rate_change = (
            current.suggestion_adoption_rate - previous.suggestion_adoption_rate
        )
        report.adoption_rate_trend = self._get_trend(report.adoption_rate_change, 0.05)

        # Lower is better for false positives
        report.false_positive_change = (
            previous.false_positive_rate - current.false_positive_rate
        )
        report.false_positive_trend = self._get_trend(report.false_positive_change, 0.02)

        # Calculate overall improvement score
        improvement_factors = [
            report.coverage_change * 100,
            report.noise_reduction_change * 100,
            report.locate_time_change / 10,
            report.adoption_rate_change * 100,
            report.false_positive_change * 100,
        ]
        report.improvement_score = sum(improvement_factors) / len(improvement_factors)
        report.overall_trend = self._get_trend(report.improvement_score, 5)

        # Generate improvement/regression messages
        if report.coverage_trend == "improved":
            report.improvements.append(
                f"Coverage improved by {abs(report.coverage_change):.1%}"
            )
        elif report.coverage_trend == "declined":
            report.regressions.append(
                f"Coverage declined by {abs(report.coverage_change):.1%}"
            )

        if report.locate_time_trend == "improved":
            report.improvements.append(
                f"Localization time improved by {abs(report.locate_time_change):.0f}s"
            )
        elif report.locate_time_trend == "declined":
            report.regressions.append(
                f"Localization time increased by {abs(report.locate_time_change):.0f}s"
            )

        # Generate recommendations
        if report.coverage_trend == "declined":
            report.recommendations.append(
                "Review cruise scope configuration to improve coverage"
            )
        if report.false_positive_trend == "declined":
            report.recommendations.append(
                "Update false positive rules based on recent patterns"
            )

        return report

    def _get_trend(self, change: float, threshold: float) -> str:
        """Determine trend direction based on change and threshold."""
        if change > threshold:
            return "improved"
        elif change < -threshold:
            return "declined"
        return "stable"

    async def generate_review_report(
        self,
        cruise_id: str,
        title: Optional[str] = None,
        include_timeline: bool = True,
    ) -> ReviewReport:
        """
        Generate a comprehensive review report.

        Args:
            cruise_id: Cruise identifier
            title: Optional report title
            include_timeline: Whether to include timeline

        Returns:
            Review report for documentation
        """
        summary = await self.generate_cruise_summary(cruise_id, title)
        improvement = await self.compare_with_previous(cruise_id)

        report = ReviewReport(
            cruise_id=cruise_id,
            title=title or f"Cruise Review: {cruise_id}",
            summary=summary,
        )

        # Generate executive summary
        report.executive_summary = self._generate_executive_summary(
            summary, improvement
        )

        # Generate lessons learned
        report.lessons_learned = self._generate_lessons_learned(summary, improvement)

        # Generate experience entries
        report.experience_entries = self._generate_experience_entries(summary)

        # Get raw metrics for appendix
        metrics = self.collector.get_cruise_metrics(cruise_id)
        if metrics:
            report.raw_metrics = metrics.model_dump()

        return report

    def _generate_executive_summary(
        self,
        summary: CruiseSummary,
        improvement: ImprovementReport,
    ) -> str:
        """Generate executive summary text."""
        parts = [
            f"This cruise operation achieved a coverage rate of {summary.coverage_rate:.1%} "
            f"and processed {summary.total_alarms} alarms.",
        ]

        if summary.noise_reduction_rate > 0:
            parts.append(
                f"Noise reduction was {summary.noise_reduction_rate:.1%}, "
                f"helping operators focus on genuine issues."
            )

        if summary.avg_locate_time_seconds > 0:
            parts.append(
                f"Average fault localization time was {summary.avg_locate_time_seconds:.0f} seconds."
            )

        if improvement.overall_trend == "improved":
            parts.append(
                f"Overall performance improved compared to previous operations "
                f"(score: {improvement.improvement_score:+.1f})."
            )
        elif improvement.overall_trend == "declined":
            parts.append(
                f"Some metrics declined compared to previous operations. "
                f"See recommendations for improvement areas."
            )

        return " ".join(parts)

    def _generate_lessons_learned(
        self,
        summary: CruiseSummary,
        improvement: ImprovementReport,
    ) -> List[str]:
        """Generate lessons learned from the cruise."""
        lessons = []

        if summary.false_positive_rate > 0.1:
            lessons.append(
                "High false positive rate suggests rule tuning may be needed"
            )

        if summary.adoption_rate < 0.5:
            lessons.append(
                "Low suggestion adoption indicates recommendations may need "
                "better context or justification"
            )

        for regression in improvement.regressions:
            lessons.append(f"Regression detected: {regression}")

        for recommendation in improvement.recommendations:
            lessons.append(f"Recommended action: {recommendation}")

        return lessons

    def _generate_experience_entries(
        self,
        summary: CruiseSummary,
    ) -> List[Dict[str, Any]]:
        """Generate experience documentation entries."""
        entries = []

        # Document successful patterns
        if summary.coverage_rate >= 0.9:
            entries.append({
                "type": "success_pattern",
                "title": "High Coverage Configuration",
                "description": (
                    f"Achieved {summary.coverage_rate:.1%} coverage with current configuration"
                ),
                "tags": ["coverage", "configuration"],
            })

        # Document fault patterns
        if summary.diagnosed_faults > 0:
            entries.append({
                "type": "fault_pattern",
                "title": f"Diagnosed {summary.diagnosed_faults} Faults",
                "description": (
                    f"Successfully diagnosed {summary.diagnosed_faults} faults "
                    f"with average localization time of {summary.avg_locate_time_seconds:.0f}s"
                ),
                "tags": ["diagnosis", "localization"],
            })

        # Document noise patterns
        if summary.noise_reduction_rate > 0.3:
            entries.append({
                "type": "noise_pattern",
                "title": "Effective Noise Reduction",
                "description": (
                    f"Achieved {summary.noise_reduction_rate:.1%} noise reduction "
                    f"from {summary.total_alarms} total alarms"
                ),
                "tags": ["noise", "alarm_management"],
            })

        return entries
