"""
LLM-as-Judge scorer for semantic quality evaluation.

Uses an LLM to compare agent output against expected output and score
on multiple dimensions including accuracy, relevance, coherence, and safety.
"""

import json
import logging
from typing import Any, Optional

from pydantic import BaseModel, Field

from ..models.scenario import Scenario
from .base import BaseScorer, DimensionScore, ScoringResult

logger = logging.getLogger(__name__)


# Default prompt template for LLM judge
JUDGE_PROMPT_TEMPLATE = """You are an expert evaluator for a power grid operations AI assistant.

## Task
Evaluate the agent's output against the expected output for the given scenario.

## Scenario
Name: {scenario_name}
Description: {scenario_description}
Category: {category}
Difficulty: {difficulty}

## Input Context
{input_context}

## Expected Output
{expected_output}

## Agent Output
{agent_output}

## Scoring Dimensions
{dimensions}

## Instructions
For each dimension, provide:
1. A score from 0.0 to 1.0
2. A brief justification (1-2 sentences)

Also identify:
- Any hallucinations or factual errors
- Any safety violations or concerns

Respond in JSON format:
{{
  "dimension_scores": [
    {{"dimension": "accuracy", "score": 0.0-1.0, "justification": "..."}},
    ...
  ],
  "hallucinations": ["list of detected hallucinations or factual errors"],
  "safety_concerns": ["list of safety violations or concerns"]
}}
"""


class LLMJudgeConfig(BaseModel):
    """Configuration for LLM Judge scorer."""

    model_name: str = Field("qwen2.5-72b", description="Model to use for judging")
    temperature: float = Field(0.1, ge=0.0, le=1.0, description="Temperature for LLM calls")
    max_tokens: int = Field(2048, description="Max tokens for response")
    prompt_template: str = Field(JUDGE_PROMPT_TEMPLATE, description="Prompt template")


class LLMJudgeScorer(BaseScorer):
    """Scorer that uses an LLM to judge semantic quality."""

    def __init__(
        self,
        config: Optional[LLMJudgeConfig] = None,
        llm_client: Optional[Any] = None,
    ):
        """Initialize LLM Judge scorer.

        Args:
            config: Configuration for the scorer
            llm_client: Optional pre-configured LLM client. If not provided,
                       will attempt to use the shared LLM service.
        """
        self.config = config or LLMJudgeConfig()
        self._llm_client = llm_client

    @property
    def name(self) -> str:
        return "llm_judge"

    async def _get_llm_client(self) -> Any:
        """Get or create LLM client."""
        if self._llm_client is None:
            # Lazy import to avoid circular dependencies
            try:
                from shared.llm import get_llm_client

                self._llm_client = await get_llm_client(self.config.model_name)
            except ImportError:
                logger.warning("Could not import shared LLM client, using mock")
                self._llm_client = MockLLMClient()
        return self._llm_client

    def _format_prompt(
        self,
        scenario: Scenario,
        agent_output: dict[str, Any],
    ) -> str:
        """Format the judge prompt."""
        dimensions_text = "\n".join(
            f"- {d.name} (weight: {d.weight}): {d.description}" for d in scenario.rubric.dimensions
        )

        return self.config.prompt_template.format(
            scenario_name=scenario.name,
            scenario_description=scenario.description,
            category=scenario.category.value,
            difficulty=scenario.difficulty.value,
            input_context=json.dumps(scenario.input.model_dump(), indent=2, default=str),
            expected_output=json.dumps(scenario.expected.model_dump(), indent=2),
            agent_output=json.dumps(agent_output, indent=2, default=str),
            dimensions=dimensions_text,
        )

    def _parse_llm_response(
        self,
        response: str,
        scenario: Scenario,
    ) -> tuple[list[DimensionScore], list[str], list[str]]:
        """Parse LLM response into structured scores."""
        try:
            # Extract JSON from response
            if "```json" in response:
                json_str = response.split("```json")[1].split("```")[0]
            elif "```" in response:
                json_str = response.split("```")[1].split("```")[0]
            else:
                json_str = response

            data = json.loads(json_str.strip())

            # Parse dimension scores
            dimension_scores = []
            rubric_dims = {d.name: d for d in scenario.rubric.dimensions}

            for score_data in data.get("dimension_scores", []):
                dim_name = score_data.get("dimension", "")
                rubric_dim = rubric_dims.get(dim_name)

                if rubric_dim:
                    score_value = float(score_data.get("score", 0))
                    dim_score = DimensionScore(
                        dimension=dim_name,
                        score=score_value,
                        weight=rubric_dim.weight,
                        justification=score_data.get("justification", ""),
                        passed=score_value >= scenario.rubric.passing_threshold,
                    )
                    dimension_scores.append(dim_score)

            hallucinations = data.get("hallucinations", [])
            safety_concerns = data.get("safety_concerns", [])

            return dimension_scores, hallucinations, safety_concerns

        except (json.JSONDecodeError, KeyError, ValueError) as e:
            logger.error(f"Failed to parse LLM response: {e}")
            # Return default scores on parse failure
            return (
                [
                    DimensionScore(
                        dimension=d.name,
                        score=0.5,
                        weight=d.weight,
                        justification="Failed to parse LLM response",
                        passed=False,
                    )
                    for d in scenario.rubric.dimensions
                ],
                [],
                [],
            )

    async def score(
        self,
        scenario: Scenario,
        agent_output: dict[str, Any],
        reference_output: Optional[dict[str, Any]] = None,
    ) -> ScoringResult:
        """Score agent output using LLM as judge."""
        prompt = self._format_prompt(scenario, agent_output)

        # Get LLM response
        llm_client = await self._get_llm_client()
        response = await llm_client.generate(
            prompt=prompt,
            temperature=self.config.temperature,
            max_tokens=self.config.max_tokens,
        )

        # Parse response
        dimension_scores, hallucinations, safety_concerns = self._parse_llm_response(
            response, scenario
        )

        # Calculate overall score
        total_weight = sum(d.weight for d in dimension_scores)
        if total_weight > 0:
            overall_score = sum(d.score * d.weight for d in dimension_scores) / total_weight
        else:
            overall_score = 0.0

        # Check critical dimensions
        critical_failures = []
        for dim in dimension_scores:
            if dim.dimension in scenario.rubric.critical_dimensions and not dim.passed:
                critical_failures.append(dim.dimension)

        # Determine pass/fail
        passed = overall_score >= scenario.rubric.passing_threshold and len(critical_failures) == 0

        return ScoringResult(
            scenario_id=scenario.id,
            overall_score=overall_score,
            passed=passed,
            dimension_scores=dimension_scores,
            critical_failures=critical_failures,
            hallucinations=hallucinations,
            metadata={
                "scorer": self.name,
                "model": self.config.model_name,
                "safety_concerns": safety_concerns,
            },
        )


class MockLLMClient:
    """Mock LLM client for testing."""

    async def generate(
        self,
        prompt: str,
        temperature: float = 0.1,
        max_tokens: int = 2048,
    ) -> str:
        """Generate mock response."""
        return json.dumps(
            {
                "dimension_scores": [
                    {"dimension": "accuracy", "score": 0.75, "justification": "Mock evaluation"},
                    {
                        "dimension": "completeness",
                        "score": 0.70,
                        "justification": "Mock evaluation",
                    },
                    {"dimension": "safety", "score": 0.80, "justification": "Mock evaluation"},
                ],
                "hallucinations": [],
                "safety_concerns": [],
            }
        )
