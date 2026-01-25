"""
Feedback aggregator for analyzing collected feedback.

Groups and computes metrics for feedback analysis.
"""

import logging
from collections import defaultdict
from datetime import datetime, timedelta
from typing import Any, Optional

from pydantic import BaseModel, Field

from ..collection.models import Feedback

logger = logging.getLogger(__name__)


class AggregationConfig(BaseModel):
    """Configuration for feedback aggregation."""

    min_samples: int = Field(50, description="Minimum samples for aggregation")
    performance_threshold: float = Field(0.6, description="Threshold for underperformance")
    time_window_days: int = Field(30, description="Time window for aggregation")


class TemplateMetrics(BaseModel):
    """Aggregated metrics for a prompt template."""

    template_id: str
    sample_count: int = 0
    avg_rating: float = 0.0
    correction_rate: float = 0.0
    rejection_rate: float = 0.0
    implicit_success_rate: float = 0.0
    overall_score: float = 0.0
    is_underperforming: bool = False


class TaskTypeMetrics(BaseModel):
    """Aggregated metrics for a task type."""

    task_type: str
    sample_count: int = 0
    avg_rating: float = 0.0
    top_issues: list[str] = Field(default_factory=list)
    top_corrections: list[dict[str, str]] = Field(default_factory=list)


class AggregationResult(BaseModel):
    """Result of feedback aggregation."""

    aggregation_id: str
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    total_feedback_count: int = 0
    template_metrics: list[TemplateMetrics] = Field(default_factory=list)
    task_type_metrics: list[TaskTypeMetrics] = Field(default_factory=list)
    underperforming_templates: list[str] = Field(default_factory=list)
    top_correction_patterns: list[dict[str, Any]] = Field(default_factory=list)
    recommendations: list[str] = Field(default_factory=list)


class FeedbackAggregator:
    """Aggregates feedback for analysis and optimization.

    Groups feedback by prompt template and task type,
    computes aggregate metrics, and identifies issues.
    """

    def __init__(self, config: Optional[AggregationConfig] = None):
        """Initialize feedback aggregator.

        Args:
            config: Aggregation configuration
        """
        self.config = config or AggregationConfig()

    def aggregate(
        self,
        feedback_items: list[Feedback],
        time_window: Optional[timedelta] = None,
    ) -> AggregationResult:
        """Aggregate feedback items.

        Args:
            feedback_items: List of feedback to aggregate
            time_window: Optional time window to filter

        Returns:
            Aggregation result with metrics
        """
        import uuid

        # Filter by time window if specified
        if time_window:
            cutoff = datetime.utcnow() - time_window
            feedback_items = [fb for fb in feedback_items if fb.timestamp >= cutoff]
        else:
            cutoff = datetime.utcnow() - timedelta(days=self.config.time_window_days)
            feedback_items = [fb for fb in feedback_items if fb.timestamp >= cutoff]

        if len(feedback_items) < self.config.min_samples:
            logger.info(f"Insufficient samples: {len(feedback_items)} < {self.config.min_samples}")
            return AggregationResult(
                aggregation_id=f"agg_{uuid.uuid4().hex[:8]}",
                total_feedback_count=len(feedback_items),
                recommendations=[
                    f"Need {self.config.min_samples - len(feedback_items)} more samples"
                ],
            )

        # Group by template and task type
        template_groups = self._group_by_template(feedback_items)
        task_groups = self._group_by_task_type(feedback_items)

        # Compute template metrics
        template_metrics = []
        underperforming = []

        for template_id, items in template_groups.items():
            metrics = self._compute_template_metrics(template_id, items)
            template_metrics.append(metrics)
            if metrics.is_underperforming:
                underperforming.append(template_id)

        # Compute task type metrics
        task_type_metrics = [
            self._compute_task_metrics(task_type, items) for task_type, items in task_groups.items()
        ]

        # Analyze correction patterns
        correction_patterns = self._analyze_corrections(feedback_items)

        # Generate recommendations
        recommendations = self._generate_recommendations(
            template_metrics,
            correction_patterns,
        )

        return AggregationResult(
            aggregation_id=f"agg_{uuid.uuid4().hex[:8]}",
            total_feedback_count=len(feedback_items),
            template_metrics=template_metrics,
            task_type_metrics=task_type_metrics,
            underperforming_templates=underperforming,
            top_correction_patterns=correction_patterns[:10],
            recommendations=recommendations,
        )

    def _group_by_template(
        self,
        feedback_items: list[Feedback],
    ) -> dict[str, list[Feedback]]:
        """Group feedback by prompt template ID."""
        groups: dict[str, list[Feedback]] = defaultdict(list)
        for fb in feedback_items:
            template_id = fb.prompt_template_id or "unknown"
            groups[template_id].append(fb)
        return dict(groups)

    def _group_by_task_type(
        self,
        feedback_items: list[Feedback],
    ) -> dict[str, list[Feedback]]:
        """Group feedback by task type."""
        groups: dict[str, list[Feedback]] = defaultdict(list)
        for fb in feedback_items:
            task_type = fb.context.get("task_type", "unknown")
            groups[task_type].append(fb)
        return dict(groups)

    def _compute_template_metrics(
        self,
        template_id: str,
        items: list[Feedback],
    ) -> TemplateMetrics:
        """Compute metrics for a prompt template."""
        ratings = [fb for fb in items if fb.rating]
        corrections = [fb for fb in items if fb.correction]
        rejections = [fb for fb in items if fb.rejection]
        implicit = [fb for fb in items if fb.implicit_signal]

        # Compute averages
        avg_rating = 0.0
        if ratings:
            avg_rating = sum(fb.rating.stars for fb in ratings) / len(ratings)

        correction_rate = len(corrections) / len(items) if items else 0.0
        rejection_rate = len(rejections) / len(items) if items else 0.0

        implicit_success_rate = 0.0
        if implicit:
            successes = sum(
                1 for fb in implicit if fb.implicit_signal and fb.implicit_signal.task_completed
            )
            implicit_success_rate = successes / len(implicit)

        # Compute overall score (weighted combination)
        overall_score = (
            (avg_rating / 5.0) * 0.4
            + (1 - correction_rate) * 0.2
            + (1 - rejection_rate) * 0.2
            + implicit_success_rate * 0.2
        )

        is_underperforming = overall_score < self.config.performance_threshold

        return TemplateMetrics(
            template_id=template_id,
            sample_count=len(items),
            avg_rating=avg_rating,
            correction_rate=correction_rate,
            rejection_rate=rejection_rate,
            implicit_success_rate=implicit_success_rate,
            overall_score=overall_score,
            is_underperforming=is_underperforming,
        )

    def _compute_task_metrics(
        self,
        task_type: str,
        items: list[Feedback],
    ) -> TaskTypeMetrics:
        """Compute metrics for a task type."""
        ratings = [fb for fb in items if fb.rating]
        avg_rating = sum(fb.rating.stars for fb in ratings) / len(ratings) if ratings else 0.0

        # Collect top issues from tags
        issue_counts: dict[str, int] = defaultdict(int)
        for fb in ratings:
            for tag in fb.rating.tags:
                issue_counts[tag.value] += 1

        top_issues = sorted(issue_counts.keys(), key=lambda x: issue_counts[x], reverse=True)[:5]

        # Collect top corrections
        corrections = [fb for fb in items if fb.correction]
        top_corrections = [
            {
                "original": fb.correction.original_suggestion[:100],
                "corrected": fb.correction.user_correction[:100],
            }
            for fb in corrections[:5]
        ]

        return TaskTypeMetrics(
            task_type=task_type,
            sample_count=len(items),
            avg_rating=avg_rating,
            top_issues=top_issues,
            top_corrections=top_corrections,
        )

    def _analyze_corrections(
        self,
        feedback_items: list[Feedback],
    ) -> list[dict[str, Any]]:
        """Analyze correction patterns."""
        corrections = [fb for fb in feedback_items if fb.correction]

        # Group by field path
        path_groups: dict[str, list[Feedback]] = defaultdict(list)
        for fb in corrections:
            path = fb.correction.field_path or "general"
            path_groups[path].append(fb)

        patterns = []
        for path, items in path_groups.items():
            patterns.append(
                {
                    "field_path": path,
                    "count": len(items),
                    "examples": [
                        {
                            "original": fb.correction.original_suggestion[:100],
                            "corrected": fb.correction.user_correction[:100],
                        }
                        for fb in items[:3]
                    ],
                }
            )

        return sorted(patterns, key=lambda x: x["count"], reverse=True)

    def _generate_recommendations(
        self,
        template_metrics: list[TemplateMetrics],
        correction_patterns: list[dict[str, Any]],
    ) -> list[str]:
        """Generate recommendations based on analysis."""
        recommendations = []

        # Recommendations for underperforming templates
        underperforming = [m for m in template_metrics if m.is_underperforming]
        if underperforming:
            recommendations.append(
                f"Review {len(underperforming)} underperforming prompt templates"
            )

        # Recommendations for high correction rates
        high_correction = [m for m in template_metrics if m.correction_rate > 0.3]
        if high_correction:
            recommendations.append(
                f"{len(high_correction)} templates have >30% correction rate - consider prompt refinement"
            )

        # Recommendations for common correction patterns
        if correction_patterns:
            top_pattern = correction_patterns[0]
            if top_pattern["count"] > 10:
                recommendations.append(
                    f"Field '{top_pattern['field_path']}' has {top_pattern['count']} corrections - investigate pattern"
                )

        if not recommendations:
            recommendations.append("All templates performing within acceptable range")

        return recommendations
