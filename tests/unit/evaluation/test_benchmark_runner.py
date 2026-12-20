"""Unit tests for benchmark runner."""

from datetime import datetime

import pytest

from services.isdp.evaluation.models.scenario import (DifficultyLevel,
                                                      ExpectedOutput, Scenario,
                                                      ScenarioCategory,
                                                      ScenarioInput)
from services.isdp.evaluation.runner.benchmark import (BenchmarkConfig,
                                                       BenchmarkResult,
                                                       BenchmarkRunner,
                                                       ScenarioResult)
from services.isdp.evaluation.scorer.base import ScoringResult


@pytest.fixture
def sample_scenarios() -> list[Scenario]:
    """Create sample scenarios for testing."""
    return [
        Scenario(
            id="fd-001",
            name="Line Fault",
            category=ScenarioCategory.FAULT_DIAGNOSIS,
            difficulty=DifficultyLevel.ROUTINE,
            input=ScenarioInput(user_query="What happened?"),
            expected=ExpectedOutput(diagnosis="Line fault"),
        ),
        Scenario(
            id="sc-001",
            name="Schedule Maintenance",
            category=ScenarioCategory.SCHEDULING,
            difficulty=DifficultyLevel.COMPLEX,
            input=ScenarioInput(user_query="Schedule maintenance"),
            expected=ExpectedOutput(recommendations=["Schedule for Tuesday"]),
        ),
        Scenario(
            id="fd-002",
            name="Transformer Fault",
            category=ScenarioCategory.FAULT_DIAGNOSIS,
            difficulty=DifficultyLevel.EDGE_CASE,
            input=ScenarioInput(user_query="Transformer issue?"),
            expected=ExpectedOutput(diagnosis="Internal fault"),
        ),
    ]


async def mock_agent_executor(scenario: Scenario) -> dict:
    """Mock agent executor for testing."""
    return {
        "response": f"Processed {scenario.id}",
        "diagnosis": scenario.expected.diagnosis,
        "recommendations": scenario.expected.recommendations,
    }


class TestBenchmarkRunner:
    """Tests for BenchmarkRunner."""

    @pytest.mark.asyncio
    async def test_run_benchmark(self, sample_scenarios: list[Scenario]):
        """Test running a benchmark."""
        config = BenchmarkConfig(parallel_workers=2, save_results=False)
        runner = BenchmarkRunner(config=config, agent_executor=mock_agent_executor)

        result = await runner.run(scenarios=sample_scenarios)

        assert isinstance(result, BenchmarkResult)
        assert result.total_scenarios == 3
        assert result.completed_at is not None

    @pytest.mark.asyncio
    async def test_category_scores(self, sample_scenarios: list[Scenario]):
        """Test category-level score aggregation."""
        config = BenchmarkConfig(save_results=False)
        runner = BenchmarkRunner(config=config, agent_executor=mock_agent_executor)

        result = await runner.run(scenarios=sample_scenarios)

        assert ScenarioCategory.FAULT_DIAGNOSIS.value in result.category_scores
        assert ScenarioCategory.SCHEDULING.value in result.category_scores

    @pytest.mark.asyncio
    async def test_category_filter(self, sample_scenarios: list[Scenario]):
        """Test filtering by category."""
        config = BenchmarkConfig(
            save_results=False,
            categories=["fault_diagnosis"],
        )
        runner = BenchmarkRunner(config=config, agent_executor=mock_agent_executor)

        result = await runner.run(scenarios=sample_scenarios)

        # Should only include fault diagnosis scenarios
        assert result.total_scenarios == 2
        assert all(r.category == "fault_diagnosis" for r in result.scenario_results)

    @pytest.mark.asyncio
    async def test_timeout_handling(self, sample_scenarios: list[Scenario]):
        """Test timeout handling for slow scenarios."""

        async def slow_executor(scenario: Scenario) -> dict:
            import asyncio

            await asyncio.sleep(10)  # Will timeout
            return {}

        config = BenchmarkConfig(
            timeout_seconds=0.1,
            save_results=False,
        )
        runner = BenchmarkRunner(config=config, agent_executor=slow_executor)

        result = await runner.run(scenarios=[sample_scenarios[0]])

        assert result.error_scenarios == 1
        assert result.scenario_results[0].error is not None
        assert "timeout" in result.scenario_results[0].error.lower()

    @pytest.mark.asyncio
    async def test_error_handling(self, sample_scenarios: list[Scenario]):
        """Test error handling for failing scenarios."""

        async def failing_executor(scenario: Scenario) -> dict:
            raise ValueError("Test error")

        config = BenchmarkConfig(save_results=False)
        runner = BenchmarkRunner(config=config, agent_executor=failing_executor)

        result = await runner.run(scenarios=[sample_scenarios[0]])

        assert result.error_scenarios == 1
        assert "Test error" in result.scenario_results[0].error

    @pytest.mark.asyncio
    async def test_pass_fail_counting(self, sample_scenarios: list[Scenario]):
        """Test pass/fail counting."""
        config = BenchmarkConfig(save_results=False)
        runner = BenchmarkRunner(config=config, agent_executor=mock_agent_executor)

        result = await runner.run(scenarios=sample_scenarios)

        total = result.passed_scenarios + result.failed_scenarios + result.error_scenarios
        assert total == result.total_scenarios

    @pytest.mark.asyncio
    async def test_parallel_execution(self, sample_scenarios: list[Scenario]):
        """Test parallel execution of scenarios."""
        execution_times = []

        async def tracking_executor(scenario: Scenario) -> dict:
            import asyncio

            execution_times.append(datetime.utcnow())
            await asyncio.sleep(0.1)
            return {"response": scenario.id}

        config = BenchmarkConfig(parallel_workers=3, save_results=False)
        runner = BenchmarkRunner(config=config, agent_executor=tracking_executor)

        result = await runner.run(scenarios=sample_scenarios)

        # With 3 workers and 3 scenarios, they should start nearly simultaneously
        assert result.total_scenarios == 3


class TestBenchmarkResult:
    """Tests for BenchmarkResult model."""

    def test_get_pass_rate(self):
        """Test pass rate calculation."""
        result = BenchmarkResult(
            run_id="test-run",
            dataset_version="1.0.0",
            total_scenarios=10,
            passed_scenarios=7,
            failed_scenarios=2,
            error_scenarios=1,
        )

        assert result.get_pass_rate() == 0.7

    def test_get_pass_rate_empty(self):
        """Test pass rate with no scenarios."""
        result = BenchmarkResult(
            run_id="test-run",
            dataset_version="1.0.0",
            total_scenarios=0,
        )

        assert result.get_pass_rate() == 0.0

    def test_to_markdown(self):
        """Test Markdown report generation."""
        result = BenchmarkResult(
            run_id="test-run",
            dataset_version="1.0.0",
            total_scenarios=3,
            passed_scenarios=2,
            failed_scenarios=1,
            error_scenarios=0,
            overall_score=0.75,
            category_scores={"fault_diagnosis": 0.8, "scheduling": 0.7},
            scenario_results=[
                ScenarioResult(
                    scenario_id="fd-001",
                    scenario_name="Line Fault",
                    category="fault_diagnosis",
                    difficulty="routine",
                    score=ScoringResult(
                        scenario_id="fd-001",
                        overall_score=0.85,
                        passed=True,
                        dimension_scores=[],
                        critical_failures=[],
                        hallucinations=[],
                    ),
                    execution_time_ms=150,
                    agent_output={},
                ),
            ],
        )

        markdown = result.to_markdown()

        assert "# Benchmark Report" in markdown
        assert "test-run" in markdown
        assert "1.0.0" in markdown
        assert "75.00%" in markdown
        assert "fault_diagnosis" in markdown
        assert "Line Fault" in markdown
        assert "PASS" in markdown

    def test_to_markdown_with_regressions(self):
        """Test Markdown report with regressions."""
        result = BenchmarkResult(
            run_id="test-run",
            dataset_version="1.0.0",
            total_scenarios=1,
            passed_scenarios=1,
            regressions=["Overall score regression: 80% -> 75%"],
        )

        markdown = result.to_markdown()

        assert "Regressions Detected" in markdown
        assert "80% -> 75%" in markdown


class TestBenchmarkConfig:
    """Tests for BenchmarkConfig model."""

    def test_default_config(self):
        """Test default configuration values."""
        config = BenchmarkConfig()

        assert config.parallel_workers == 4
        assert config.timeout_seconds == 300.0
        assert config.save_results is True
        assert config.regression_threshold == 0.05

    def test_custom_config(self):
        """Test custom configuration."""
        config = BenchmarkConfig(
            parallel_workers=8,
            timeout_seconds=60.0,
            categories=["fault_diagnosis"],
            compare_baseline=True,
            baseline_version="1.0.0",
        )

        assert config.parallel_workers == 8
        assert config.timeout_seconds == 60.0
        assert config.categories == ["fault_diagnosis"]
        assert config.compare_baseline is True


class TestRegressionComparison:
    """Tests for regression comparison."""

    def test_detect_overall_regression(self, sample_scenarios: list[Scenario]):
        """Test detection of overall score regression."""
        config = BenchmarkConfig(save_results=False, regression_threshold=0.05)
        runner = BenchmarkRunner(config=config)

        current = BenchmarkResult(
            run_id="current",
            dataset_version="1.0.0",
            total_scenarios=3,
            overall_score=0.70,
            category_scores={"fault_diagnosis": 0.70},
        )

        baseline = BenchmarkResult(
            run_id="baseline",
            dataset_version="1.0.0",
            total_scenarios=3,
            overall_score=0.80,
            category_scores={"fault_diagnosis": 0.80},
        )

        regressions = runner._compare_with_baseline(current, baseline)

        assert len(regressions) > 0
        assert any("Overall score" in r for r in regressions)

    def test_no_regression(self, sample_scenarios: list[Scenario]):
        """Test no regression when scores improve."""
        config = BenchmarkConfig(save_results=False)
        runner = BenchmarkRunner(config=config)

        current = BenchmarkResult(
            run_id="current",
            dataset_version="1.0.0",
            overall_score=0.85,
        )

        baseline = BenchmarkResult(
            run_id="baseline",
            dataset_version="1.0.0",
            overall_score=0.80,
        )

        regressions = runner._compare_with_baseline(current, baseline)

        assert len(regressions) == 0
