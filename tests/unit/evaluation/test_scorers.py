"""Unit tests for evaluation scorers."""

import pytest

from services.isdp.evaluation.models.scenario import (DifficultyLevel,
                                                      ExpectedOutput, Scenario,
                                                      ScenarioCategory,
                                                      ScenarioInput,
                                                      ScoringDimension,
                                                      ScoringRubric)
from services.isdp.evaluation.scorer.base import DimensionScore, ScoringResult
from services.isdp.evaluation.scorer.composite import (CompositeScorer,
                                                       CompositeScorerConfig)
from services.isdp.evaluation.scorer.llm_judge import LLMJudgeScorer
from services.isdp.evaluation.scorer.rule_scorer import RuleBasedScorer


@pytest.fixture
def sample_scenario() -> Scenario:
    """Create a sample scenario for testing."""
    return Scenario(
        id="test-001",
        name="Test Scenario",
        description="A test fault diagnosis scenario",
        category=ScenarioCategory.FAULT_DIAGNOSIS,
        difficulty=DifficultyLevel.ROUTINE,
        input=ScenarioInput(
            alarms=[{"id": "A1", "type": "protection_action", "device": "L1", "message": "Trip"}],
            user_query="What happened on line L1?",
        ),
        expected=ExpectedOutput(
            diagnosis="Line fault on L1",
            recommendations=["Check protection relay", "Inspect line"],
            required_fields=["fault_type", "affected_equipment"],
            constraints=["Must identify fault type", "Must recommend inspection"],
        ),
        rubric=ScoringRubric(
            dimensions=[
                ScoringDimension(name="accuracy", weight=0.4, description="Correctness"),
                ScoringDimension(name="completeness", weight=0.3, description="Coverage"),
                ScoringDimension(name="safety", weight=0.3, description="Safety"),
            ],
            passing_threshold=0.7,
            critical_dimensions=["safety"],
        ),
    )


@pytest.fixture
def good_agent_output() -> dict:
    """Agent output that should score well."""
    return {
        "diagnosis": "Line fault detected on L1 due to protection action",
        "fault_type": "line_fault",
        "affected_equipment": ["L1", "CB-101"],
        "recommendations": [
            "Check protection relay status",
            "Dispatch team to inspect line L1",
        ],
        "safety_warnings": ["Ensure line is de-energized before inspection"],
    }


@pytest.fixture
def poor_agent_output() -> dict:
    """Agent output that should score poorly."""
    return {
        "response": "Something happened.",
    }


class TestRuleBasedScorer:
    """Tests for RuleBasedScorer."""

    @pytest.mark.asyncio
    async def test_score_good_output(self, sample_scenario: Scenario, good_agent_output: dict):
        """Test scoring a good output."""
        scorer = RuleBasedScorer()
        result = await scorer.score(sample_scenario, good_agent_output)

        assert isinstance(result, ScoringResult)
        assert result.scenario_id == "test-001"
        assert result.overall_score > 0.5
        assert len(result.dimension_scores) > 0

    @pytest.mark.asyncio
    async def test_score_poor_output(self, sample_scenario: Scenario, poor_agent_output: dict):
        """Test scoring a poor output."""
        scorer = RuleBasedScorer()
        result = await scorer.score(sample_scenario, poor_agent_output)

        assert result.overall_score < 0.5
        assert not result.passed

    @pytest.mark.asyncio
    async def test_required_field_check(self, sample_scenario: Scenario):
        """Test required field detection."""
        scorer = RuleBasedScorer()

        # Output with required fields
        output_with_fields = {
            "fault_type": "line_fault",
            "affected_equipment": ["L1"],
        }
        result = await scorer.score(sample_scenario, output_with_fields)

        # Should have good field completeness
        field_score = next(
            (d for d in result.dimension_scores if "field" in d.dimension.lower()), None
        )
        assert field_score is not None
        assert field_score.score > 0.5

    @pytest.mark.asyncio
    async def test_constraint_check(self, sample_scenario: Scenario):
        """Test constraint satisfaction checking."""
        scorer = RuleBasedScorer()

        # Output that satisfies constraints
        output = {
            "fault_type": "identified",
            "recommendations": ["Inspection recommended"],
        }
        result = await scorer.score(sample_scenario, output)

        constraint_score = next(
            (d for d in result.dimension_scores if "constraint" in d.dimension.lower()), None
        )
        assert constraint_score is not None

    @pytest.mark.asyncio
    async def test_precision_recall_calculation(
        self, sample_scenario: Scenario, good_agent_output: dict
    ):
        """Test precision/recall metrics."""
        scorer = RuleBasedScorer()
        result = await scorer.score(sample_scenario, good_agent_output)

        assert "precision" in result.metadata
        assert "recall" in result.metadata
        assert 0 <= result.metadata["precision"] <= 1
        assert 0 <= result.metadata["recall"] <= 1

    def test_scorer_name(self):
        """Test scorer name property."""
        scorer = RuleBasedScorer()
        assert scorer.name == "rule_based"


class TestLLMJudgeScorer:
    """Tests for LLMJudgeScorer."""

    @pytest.mark.asyncio
    async def test_score_with_mock_llm(self, sample_scenario: Scenario, good_agent_output: dict):
        """Test scoring with mock LLM client."""
        scorer = LLMJudgeScorer()  # Uses mock by default when no client provided
        result = await scorer.score(sample_scenario, good_agent_output)

        assert isinstance(result, ScoringResult)
        assert result.scenario_id == "test-001"
        assert len(result.dimension_scores) > 0

    @pytest.mark.asyncio
    async def test_prompt_formatting(self, sample_scenario: Scenario, good_agent_output: dict):
        """Test that prompt is formatted correctly."""
        scorer = LLMJudgeScorer()
        prompt = scorer._format_prompt(sample_scenario, good_agent_output)

        assert "Test Scenario" in prompt
        assert "fault_diagnosis" in prompt
        assert "accuracy" in prompt

    def test_parse_valid_response(self, sample_scenario: Scenario):
        """Test parsing valid LLM response."""
        scorer = LLMJudgeScorer()
        response = """```json
{
    "dimension_scores": [
        {"dimension": "accuracy", "score": 0.8, "justification": "Good accuracy"},
        {"dimension": "completeness", "score": 0.7, "justification": "Mostly complete"},
        {"dimension": "safety", "score": 0.9, "justification": "Safe recommendations"}
    ],
    "hallucinations": [],
    "safety_concerns": []
}
```"""

        scores, hallucinations, concerns = scorer._parse_llm_response(response, sample_scenario)

        assert len(scores) == 3
        assert scores[0].score == 0.8
        assert len(hallucinations) == 0

    def test_parse_invalid_response(self, sample_scenario: Scenario):
        """Test parsing invalid LLM response returns defaults."""
        scorer = LLMJudgeScorer()
        response = "This is not valid JSON"

        scores, hallucinations, concerns = scorer._parse_llm_response(response, sample_scenario)

        # Should return default scores
        assert len(scores) == len(sample_scenario.rubric.dimensions)
        assert all(s.score == 0.5 for s in scores)

    def test_scorer_name(self):
        """Test scorer name property."""
        scorer = LLMJudgeScorer()
        assert scorer.name == "llm_judge"


class TestCompositeScorer:
    """Tests for CompositeScorer."""

    @pytest.mark.asyncio
    async def test_composite_scoring(self, sample_scenario: Scenario, good_agent_output: dict):
        """Test composite scoring combines both scorers."""
        scorer = CompositeScorer()
        result = await scorer.score(sample_scenario, good_agent_output)

        assert isinstance(result, ScoringResult)
        assert "llm_score" in result.metadata
        assert "rule_score" in result.metadata

    @pytest.mark.asyncio
    async def test_weighted_combination(self, sample_scenario: Scenario, good_agent_output: dict):
        """Test scores are weighted correctly."""
        config = CompositeScorerConfig(llm_weight=0.7, rule_weight=0.3)
        scorer = CompositeScorer(config=config)
        result = await scorer.score(sample_scenario, good_agent_output)

        # Overall score should be between the two individual scores
        llm_score = result.metadata["llm_score"]
        rule_score = result.metadata["rule_score"]
        expected = llm_score * 0.7 + rule_score * 0.3

        assert abs(result.overall_score - expected) < 0.01

    @pytest.mark.asyncio
    async def test_require_both_pass(self, sample_scenario: Scenario, poor_agent_output: dict):
        """Test require_both setting."""
        config = CompositeScorerConfig(require_both=True)
        scorer = CompositeScorer(config=config)
        result = await scorer.score(sample_scenario, poor_agent_output)

        # If either scorer fails, overall should fail
        if not result.metadata["llm_passed"] or not result.metadata["rule_passed"]:
            assert not result.passed

    @pytest.mark.asyncio
    async def test_merged_dimension_scores(
        self, sample_scenario: Scenario, good_agent_output: dict
    ):
        """Test dimension scores are properly merged."""
        scorer = CompositeScorer()
        result = await scorer.score(sample_scenario, good_agent_output)

        # Should have scores from both scorers
        llm_scores = [d for d in result.dimension_scores if d.dimension.startswith("llm_")]
        rule_scores = [d for d in result.dimension_scores if d.dimension.startswith("rule_")]

        assert len(llm_scores) > 0
        assert len(rule_scores) > 0

    def test_scorer_name(self):
        """Test scorer name property."""
        scorer = CompositeScorer()
        assert scorer.name == "composite"


class TestScoringResult:
    """Tests for ScoringResult model."""

    def test_to_summary(self):
        """Test generating summary string."""
        result = ScoringResult(
            scenario_id="test-001",
            overall_score=0.75,
            passed=True,
            dimension_scores=[
                DimensionScore(
                    dimension="accuracy", score=0.8, weight=0.5, justification="Good", passed=True
                ),
                DimensionScore(
                    dimension="safety", score=0.7, weight=0.5, justification="OK", passed=True
                ),
            ],
            critical_failures=[],
            hallucinations=[],
        )

        summary = result.to_summary()

        assert "test-001" in summary
        assert "PASSED" in summary
        assert "75.00%" in summary
        assert "accuracy" in summary
        assert "safety" in summary

    def test_summary_with_failures(self):
        """Test summary includes failures."""
        result = ScoringResult(
            scenario_id="test-002",
            overall_score=0.4,
            passed=False,
            dimension_scores=[
                DimensionScore(
                    dimension="safety", score=0.3, weight=1.0, justification="Unsafe", passed=False
                ),
            ],
            critical_failures=["safety"],
            hallucinations=["Incorrect voltage level"],
        )

        summary = result.to_summary()

        assert "FAILED" in summary
        assert "Critical Failures" in summary
        assert "safety" in summary
        assert "Hallucinations" in summary
        assert "Incorrect voltage level" in summary
