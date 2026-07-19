"""
Quality metrics computation job for evaluation benchmarks and feedback.

Usage:
    python -m services.isdp.evaluation.metrics.quality --results-dir data/evaluation/results
"""

import argparse
import json
import logging
import sys
from datetime import datetime
from pathlib import Path
from typing import Any, Optional

from pydantic import BaseModel, Field

from shared.feedback.collection.models import Feedback
from shared.feedback.optimization.aggregator import (AggregationConfig,
                                                     FeedbackAggregator)
from shared.observability.metrics import update_benchmark_score

from ..runner.benchmark import BenchmarkResult

logger = logging.getLogger(__name__)


class QualityTrendPoint(BaseModel):
    """Single trend data point for benchmark scores."""

    run_id: str
    completed_at: str
    overall_score: float
    category_scores: dict[str, float] = Field(default_factory=dict)


class QualityMetricsReport(BaseModel):
    """Computed quality metrics report."""

    generated_at: str
    total_runs: int
    latest_run_id: str | None = None
    latest_overall_score: float | None = None
    latest_category_scores: dict[str, float] = Field(default_factory=dict)
    regressions_total: int = 0
    trend: list[QualityTrendPoint] = Field(default_factory=list)
    feedback_aggregation: dict[str, Any] | None = None


class QualityMetricsJob:
    """Computes benchmark score trends and aggregates feedback metrics."""

    def __init__(
        self,
        results_dir: str = "data/evaluation/results",
        feedback_file: str | None = None,
        aggregation_config: AggregationConfig | None = None,
    ):
        self.results_dir = Path(results_dir)
        self.feedback_file = Path(feedback_file) if feedback_file else None
        self.aggregation_config = aggregation_config or AggregationConfig()

    def _load_results(self) -> list[BenchmarkResult]:
        """Load benchmark results from disk."""
        if not self.results_dir.exists():
            logger.warning("Results directory not found: %s", self.results_dir)
            return []

        results = []
        for path in sorted(self.results_dir.glob("*.json")):
            if path.name.startswith("baseline_"):
                continue
            try:
                with open(path) as f:
                    data = json.load(f)
                results.append(BenchmarkResult(**data))
            except Exception as exc:
                logger.warning("Failed to parse result %s: %s", path.name, exc)
        return results

    def _load_feedback(self) -> list[Feedback]:
        """Load feedback records from disk."""
        if not self.feedback_file:
            return []
        if not self.feedback_file.exists():
            logger.info("Feedback file not found: %s", self.feedback_file)
            return []

        try:
            with open(self.feedback_file) as f:
                payload = json.load(f)
        except Exception as exc:
            logger.warning("Failed to read feedback file %s: %s", self.feedback_file, exc)
            return []

        items = payload.get("items") if isinstance(payload, dict) else payload
        if not isinstance(items, list):
            logger.warning("Unexpected feedback payload format")
            return []

        feedback = []
        for item in items:
            try:
                feedback.append(Feedback(**item))
            except Exception as exc:
                logger.warning("Invalid feedback record skipped: %s", exc)
        return feedback

    def _build_trend(self, results: list[BenchmarkResult]) -> list[QualityTrendPoint]:
        """Build score trend from benchmark results."""

        def key_fn(res: BenchmarkResult) -> str:
            return res.completed_at.isoformat() if res.completed_at else ""

        trend = []
        for result in sorted(results, key=key_fn):
            trend.append(
                QualityTrendPoint(
                    run_id=result.run_id,
                    completed_at=(
                        result.completed_at.isoformat()
                        if result.completed_at
                        else result.started_at.isoformat()
                    ),
                    overall_score=result.overall_score,
                    category_scores=result.category_scores,
                )
            )
        return trend

    def compute(self) -> QualityMetricsReport:
        """Compute quality metrics report."""
        results = self._load_results()
        trend = self._build_trend(results)
        regressions_total = sum(len(r.regressions) for r in results)

        latest_result = results[-1] if results else None
        latest_run_id = latest_result.run_id if latest_result else None
        latest_overall = latest_result.overall_score if latest_result else None
        latest_categories = latest_result.category_scores if latest_result else {}

        if latest_result:
            for category, score in latest_categories.items():
                update_benchmark_score(category, score)

        feedback_items = self._load_feedback()
        feedback_aggregation = None
        if feedback_items:
            aggregator = FeedbackAggregator(config=self.aggregation_config)
            aggregation = aggregator.aggregate(feedback_items)
            feedback_aggregation = aggregation.model_dump()

        return QualityMetricsReport(
            generated_at=datetime.utcnow().isoformat(),
            total_runs=len(results),
            latest_run_id=latest_run_id,
            latest_overall_score=latest_overall,
            latest_category_scores=latest_categories,
            regressions_total=regressions_total,
            trend=trend,
            feedback_aggregation=feedback_aggregation,
        )

    def write_report(self, output_path: Path, report: QualityMetricsReport) -> None:
        output_path.parent.mkdir(parents=True, exist_ok=True)
        with open(output_path, "w") as f:
            json.dump(report.model_dump(), f, indent=2)


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Compute evaluation quality metrics",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )
    parser.add_argument("--results-dir", default="data/evaluation/results")
    parser.add_argument("--feedback-file", help="Path to feedback JSON file")
    parser.add_argument("--output", default="data/evaluation/metrics/quality_metrics.json")
    parser.add_argument("--min-samples", type=int, default=50)
    parser.add_argument("--time-window-days", type=int, default=30)
    parser.add_argument("--performance-threshold", type=float, default=0.6)

    args = parser.parse_args()

    config = AggregationConfig(
        min_samples=args.min_samples,
        time_window_days=args.time_window_days,
        performance_threshold=args.performance_threshold,
    )

    job = QualityMetricsJob(
        results_dir=args.results_dir,
        feedback_file=args.feedback_file,
        aggregation_config=config,
    )
    report = job.compute()
    job.write_report(Path(args.output), report)

    print(f"Wrote quality metrics report to {args.output}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
