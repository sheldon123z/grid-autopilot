"""
Benchmark execution engine for agent evaluation.

Supports parallel scenario execution, regression comparison, and report generation.
"""

import asyncio
import json
import logging
from datetime import datetime
from pathlib import Path
from typing import Any, Callable, Optional

from pydantic import BaseModel, Field

from ..dataset.loader import DatasetLoader
from ..models.scenario import Scenario
from ..scorer.base import ScoringResult
from ..scorer.composite import CompositeScorer

logger = logging.getLogger(__name__)


class BenchmarkConfig(BaseModel):
    """Configuration for benchmark runs."""

    parallel_workers: int = Field(4, ge=1, le=16, description="Number of parallel workers")
    timeout_seconds: float = Field(300.0, description="Timeout per scenario in seconds")
    save_results: bool = Field(True, description="Save results to disk")
    results_dir: str = Field("data/evaluation/results", description="Directory for results")
    compare_baseline: bool = Field(False, description="Compare against baseline")
    baseline_version: Optional[str] = Field(None, description="Baseline version to compare")
    categories: Optional[list[str]] = Field(None, description="Categories to run (None = all)")
    regression_threshold: float = Field(0.05, description="Threshold for regression alert")


class ScenarioResult(BaseModel):
    """Result for a single scenario."""

    scenario_id: str
    scenario_name: str
    category: str
    difficulty: str
    score: ScoringResult
    execution_time_ms: float
    agent_output: dict[str, Any]
    error: Optional[str] = None


class BenchmarkResult(BaseModel):
    """Complete benchmark run result."""

    run_id: str = Field(..., description="Unique run identifier")
    dataset_version: str = Field(..., description="Dataset version used")
    started_at: datetime = Field(default_factory=datetime.utcnow)
    completed_at: Optional[datetime] = None
    total_scenarios: int = 0
    passed_scenarios: int = 0
    failed_scenarios: int = 0
    error_scenarios: int = 0
    overall_score: float = 0.0
    category_scores: dict[str, float] = Field(default_factory=dict)
    scenario_results: list[ScenarioResult] = Field(default_factory=list)
    regressions: list[str] = Field(default_factory=list)
    metadata: dict[str, Any] = Field(default_factory=dict)

    def get_pass_rate(self) -> float:
        """Calculate overall pass rate."""
        if self.total_scenarios == 0:
            return 0.0
        return self.passed_scenarios / self.total_scenarios

    def to_markdown(self) -> str:
        """Generate Markdown report."""
        lines = [
            "# Benchmark Report",
            "",
            f"**Run ID**: {self.run_id}",
            f"**Dataset Version**: {self.dataset_version}",
            f"**Started**: {self.started_at.isoformat()}",
            f"**Completed**: {self.completed_at.isoformat() if self.completed_at else 'In Progress'}",
            "",
            "## Summary",
            "",
            "| Metric | Value |",
            "|--------|-------|",
            f"| Total Scenarios | {self.total_scenarios} |",
            f"| Passed | {self.passed_scenarios} |",
            f"| Failed | {self.failed_scenarios} |",
            f"| Errors | {self.error_scenarios} |",
            f"| Pass Rate | {self.get_pass_rate():.1%} |",
            f"| Overall Score | {self.overall_score:.2%} |",
            "",
            "## Scores by Category",
            "",
            "| Category | Score |",
            "|----------|-------|",
        ]

        for category, score in sorted(self.category_scores.items()):
            lines.append(f"| {category} | {score:.2%} |")

        if self.regressions:
            lines.extend(
                [
                    "",
                    "## Regressions Detected",
                    "",
                ]
            )
            for reg in self.regressions:
                lines.append(f"- {reg}")

        lines.extend(
            [
                "",
                "## Scenario Details",
                "",
                "| Scenario | Category | Difficulty | Score | Status |",
                "|----------|----------|------------|-------|--------|",
            ]
        )

        for result in self.scenario_results:
            status = "PASS" if result.score.passed else "FAIL"
            if result.error:
                status = "ERROR"
            lines.append(
                f"| {result.scenario_name} | {result.category} | "
                f"{result.difficulty} | {result.score.overall_score:.2%} | {status} |"
            )

        return "\n".join(lines)


class BenchmarkRunner:
    """Runs benchmark evaluations on agent outputs."""

    def __init__(
        self,
        config: Optional[BenchmarkConfig] = None,
        scorer: Optional[CompositeScorer] = None,
        agent_executor: Optional[Callable[[Scenario], Any]] = None,
    ):
        """Initialize benchmark runner.

        Args:
            config: Benchmark configuration
            scorer: Scorer to use for evaluation
            agent_executor: Function that executes agent and returns output
        """
        self.config = config or BenchmarkConfig()
        self.scorer = scorer or CompositeScorer()
        self._agent_executor = agent_executor

    async def _execute_scenario(
        self,
        scenario: Scenario,
        semaphore: asyncio.Semaphore,
    ) -> ScenarioResult:
        """Execute and score a single scenario."""
        async with semaphore:
            start_time = datetime.utcnow()
            error: Optional[str] = None
            agent_output: dict[str, Any] = {}

            try:
                # Execute agent
                if self._agent_executor:
                    agent_output = await asyncio.wait_for(
                        self._agent_executor(scenario),
                        timeout=self.config.timeout_seconds,
                    )
                else:
                    # Mock execution for testing
                    agent_output = {"mock": True, "scenario_id": scenario.id}

                # Score output
                score = await self.scorer.score(scenario, agent_output)

            except asyncio.TimeoutError:
                error = f"Timeout after {self.config.timeout_seconds}s"
                score = ScoringResult(
                    scenario_id=scenario.id,
                    overall_score=0.0,
                    passed=False,
                    dimension_scores=[],
                    critical_failures=["timeout"],
                    hallucinations=[],
                )
            except Exception as e:
                logger.error(f"Error executing scenario {scenario.id}: {e}")
                error = str(e)
                score = ScoringResult(
                    scenario_id=scenario.id,
                    overall_score=0.0,
                    passed=False,
                    dimension_scores=[],
                    critical_failures=["execution_error"],
                    hallucinations=[],
                )

            end_time = datetime.utcnow()
            execution_time_ms = (end_time - start_time).total_seconds() * 1000

            return ScenarioResult(
                scenario_id=scenario.id,
                scenario_name=scenario.name,
                category=scenario.category.value,
                difficulty=scenario.difficulty.value,
                score=score,
                execution_time_ms=execution_time_ms,
                agent_output=agent_output,
                error=error,
            )

    def _compare_with_baseline(
        self,
        current: BenchmarkResult,
        baseline: BenchmarkResult,
    ) -> list[str]:
        """Compare current results with baseline and detect regressions."""
        regressions = []

        # Overall score regression
        score_diff = baseline.overall_score - current.overall_score
        if score_diff > self.config.regression_threshold:
            regressions.append(
                f"Overall score regression: {baseline.overall_score:.2%} -> {current.overall_score:.2%} "
                f"(-{score_diff:.2%})"
            )

        # Category score regressions
        for category, baseline_score in baseline.category_scores.items():
            current_score = current.category_scores.get(category, 0.0)
            diff = baseline_score - current_score
            if diff > self.config.regression_threshold:
                regressions.append(
                    f"Category '{category}' regression: {baseline_score:.2%} -> {current_score:.2%} "
                    f"(-{diff:.2%})"
                )

        # Individual scenario regressions
        baseline_scenarios = {r.scenario_id: r for r in baseline.scenario_results}
        for result in current.scenario_results:
            baseline_result = baseline_scenarios.get(result.scenario_id)
            if baseline_result:
                diff = baseline_result.score.overall_score - result.score.overall_score
                if diff > self.config.regression_threshold:
                    regressions.append(
                        f"Scenario '{result.scenario_name}' regression: "
                        f"{baseline_result.score.overall_score:.2%} -> {result.score.overall_score:.2%}"
                    )

        return regressions

    async def run(
        self,
        dataset_version: Optional[str] = None,
        scenarios: Optional[list[Scenario]] = None,
    ) -> BenchmarkResult:
        """Run benchmark on all scenarios.

        Args:
            dataset_version: Specific dataset version to use
            scenarios: Optional list of scenarios (overrides dataset loading)

        Returns:
            Complete benchmark result
        """
        run_id = f"benchmark_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}"

        # Load scenarios if not provided
        if scenarios is None:
            loader = DatasetLoader()
            scenarios = loader.load(dataset_version)
            version = loader.version.version if loader.version else "unknown"
        else:
            version = dataset_version or "custom"

        # Filter by category if specified
        if self.config.categories:
            categories = set(self.config.categories)
            scenarios = [s for s in scenarios if s.category.value in categories]

        logger.info(f"Starting benchmark {run_id} with {len(scenarios)} scenarios")

        result = BenchmarkResult(
            run_id=run_id,
            dataset_version=version,
            total_scenarios=len(scenarios),
        )

        # Execute scenarios in parallel
        semaphore = asyncio.Semaphore(self.config.parallel_workers)
        tasks = [self._execute_scenario(s, semaphore) for s in scenarios]
        scenario_results = await asyncio.gather(*tasks)

        # Process results
        category_scores: dict[str, list[float]] = {}

        for sr in scenario_results:
            result.scenario_results.append(sr)

            if sr.error:
                result.error_scenarios += 1
            elif sr.score.passed:
                result.passed_scenarios += 1
            else:
                result.failed_scenarios += 1

            # Aggregate category scores
            if sr.category not in category_scores:
                category_scores[sr.category] = []
            category_scores[sr.category].append(sr.score.overall_score)

        # Calculate averages
        all_scores = [sr.score.overall_score for sr in scenario_results]
        result.overall_score = sum(all_scores) / len(all_scores) if all_scores else 0.0

        for category, scores in category_scores.items():
            result.category_scores[category] = sum(scores) / len(scores) if scores else 0.0

        result.completed_at = datetime.utcnow()

        # Compare with baseline if configured
        if self.config.compare_baseline and self.config.baseline_version:
            baseline = self._load_baseline(self.config.baseline_version)
            if baseline:
                result.regressions = self._compare_with_baseline(result, baseline)

        # Save results
        if self.config.save_results:
            self._save_results(result)

        logger.info(
            f"Benchmark {run_id} completed: {result.passed_scenarios}/{result.total_scenarios} passed, "
            f"overall score: {result.overall_score:.2%}"
        )

        return result

    def _load_baseline(self, version: str) -> Optional[BenchmarkResult]:
        """Load baseline results from disk."""
        results_path = Path(self.config.results_dir) / f"baseline_{version}.json"
        if not results_path.exists():
            logger.warning(f"Baseline not found: {results_path}")
            return None

        with open(results_path) as f:
            data = json.load(f)
            return BenchmarkResult(**data)

    def _save_results(self, result: BenchmarkResult) -> None:
        """Save benchmark results to disk."""
        results_dir = Path(self.config.results_dir)
        results_dir.mkdir(parents=True, exist_ok=True)

        # Save JSON
        json_path = results_dir / f"{result.run_id}.json"
        with open(json_path, "w") as f:
            json.dump(result.model_dump(), f, indent=2, default=str)

        # Save Markdown report
        md_path = results_dir / f"{result.run_id}.md"
        with open(md_path, "w") as f:
            f.write(result.to_markdown())

        logger.info(f"Results saved to {results_dir}")
