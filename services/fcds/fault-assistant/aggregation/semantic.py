"""
Semantic alarm aggregator.

Uses LLM to generate semantic summaries and root cause hypotheses from alarm groups.
"""

import json
import logging
from typing import Any, Optional

from pydantic import BaseModel, Field

from ..models.alarm import AggregatedAlarm, AlarmGroup, AlarmSeverity, RawAlarm
from .spatial import SpatialCorrelator
from .temporal import TemporalGrouper

logger = logging.getLogger(__name__)


class SemanticConfig(BaseModel):
    """Configuration for semantic aggregation."""

    model_name: str = Field("qwen2.5-72b", description="LLM model for summarization")
    temperature: float = Field(0.2, description="Temperature for generation")
    max_hypotheses: int = Field(3, description="Maximum root cause hypotheses")
    include_confidence: bool = Field(True, description="Include confidence scores")


# Prompt template for semantic summarization
SUMMARIZATION_PROMPT = """You are an expert power grid operator analyzing alarm data.

## Alarm Sequence
{alarm_data}

## Temporal Information
- Time span: {time_span}
- Total alarms: {alarm_count}
- Affected equipment: {equipment}

## Task
Analyze this alarm sequence and provide:
1. A concise summary (1-2 sentences) describing what happened
2. The most probable root cause
3. Alternative hypotheses (up to 2)
4. Impact assessment

Respond in JSON format:
{{
  "summary": "Brief description of the fault event",
  "probable_cause": "Most likely root cause",
  "cause_confidence": 0.0-1.0,
  "hypotheses": [
    {{"cause": "Alternative 1", "confidence": 0.0-1.0}},
    {{"cause": "Alternative 2", "confidence": 0.0-1.0}}
  ],
  "impact_assessment": "Description of impact on grid operation",
  "severity": "critical|major|minor|warning"
}}
"""


class SemanticAggregator:
    """Aggregates alarms with semantic understanding."""

    def __init__(
        self,
        config: Optional[SemanticConfig] = None,
        temporal_grouper: Optional[TemporalGrouper] = None,
        spatial_correlator: Optional[SpatialCorrelator] = None,
        llm_client: Optional[Any] = None,
    ):
        """Initialize semantic aggregator.

        Args:
            config: Aggregation configuration
            temporal_grouper: Temporal grouping component
            spatial_correlator: Spatial correlation component
            llm_client: LLM client for summarization
        """
        self.config = config or SemanticConfig()
        self._temporal = temporal_grouper or TemporalGrouper()
        self._spatial = spatial_correlator or SpatialCorrelator()
        self._llm_client = llm_client

    async def _get_llm_client(self) -> Any:
        """Get or create LLM client."""
        if self._llm_client is None:
            try:
                from shared.llm import get_llm_client

                self._llm_client = await get_llm_client(self.config.model_name)
            except ImportError:
                logger.warning("Could not import LLM client, using mock")
                self._llm_client = MockLLMClient()
        return self._llm_client

    async def aggregate(
        self,
        alarms: list[RawAlarm],
        topology_context: Optional[dict[str, Any]] = None,
    ) -> list[AggregatedAlarm]:
        """Aggregate alarms into semantic groups.

        Args:
            alarms: Raw alarms to aggregate
            topology_context: Optional topology information

        Returns:
            List of aggregated alarms with semantic summaries
        """
        if not alarms:
            return []

        # Step 1: Temporal grouping
        temporal_groups = self._temporal.group(alarms)

        # Step 2: Spatial correlation within groups
        for group in temporal_groups:
            group_alarms = [a for a in alarms if a.id in group.alarm_ids]
            spatial_correlations = await self._spatial.correlate(group_alarms, topology_context)
            group.correlations.extend(spatial_correlations)

        # Step 3: Generate semantic summaries
        aggregated = []
        for group in temporal_groups:
            group_alarms = [a for a in alarms if a.id in group.alarm_ids]
            agg = await self._create_aggregation(group, group_alarms)
            aggregated.append(agg)

        return aggregated

    async def _create_aggregation(
        self,
        group: AlarmGroup,
        alarms: list[RawAlarm],
    ) -> AggregatedAlarm:
        """Create an aggregated alarm with semantic summary."""
        # Prepare alarm data for LLM
        alarm_data = self._format_alarms_for_prompt(alarms)
        time_span = f"{group.time_span_start.isoformat()} to {group.time_span_end.isoformat()}"

        # Get LLM summary
        prompt = SUMMARIZATION_PROMPT.format(
            alarm_data=alarm_data,
            time_span=time_span,
            alarm_count=len(alarms),
            equipment=", ".join(group.affected_equipment[:10]),
        )

        llm = await self._get_llm_client()
        response = await llm.generate(
            prompt=prompt,
            temperature=self.config.temperature,
            max_tokens=512,
        )

        # Parse response
        summary_data = self._parse_summary(response)

        # Determine overall severity
        severity = self._determine_severity(alarms, summary_data)

        return AggregatedAlarm(
            id=f"agg_{group.group_id}",
            group=group,
            raw_alarms=alarms,
            summary=summary_data.get("summary", "Alarm event detected"),
            probable_cause=summary_data.get("probable_cause", "Unknown"),
            confidence=summary_data.get("cause_confidence", 0.5),
            hypotheses=summary_data.get("hypotheses", []),
            severity=severity,
            impact_assessment=summary_data.get("impact_assessment", ""),
        )

    def _format_alarms_for_prompt(self, alarms: list[RawAlarm]) -> str:
        """Format alarms for LLM prompt."""
        sorted_alarms = sorted(alarms, key=lambda a: a.timestamp)

        lines = []
        for alarm in sorted_alarms[:20]:  # Limit to 20 alarms
            lines.append(
                f"- {alarm.timestamp.strftime('%H:%M:%S.%f')[:-3]} | "
                f"{alarm.device_id} | {alarm.type.value} | {alarm.message}"
            )

        return "\n".join(lines)

    def _parse_summary(self, response: str) -> dict[str, Any]:
        """Parse LLM response into structured data."""
        try:
            # Extract JSON from response
            if "```json" in response:
                json_str = response.split("```json")[1].split("```")[0]
            elif "```" in response:
                json_str = response.split("```")[1].split("```")[0]
            else:
                json_str = response

            return json.loads(json_str.strip())
        except (json.JSONDecodeError, IndexError) as e:
            logger.error(f"Failed to parse LLM response: {e}")
            return {
                "summary": "Alarm sequence detected",
                "probable_cause": "Analysis failed",
                "cause_confidence": 0.3,
            }

    def _determine_severity(
        self,
        alarms: list[RawAlarm],
        summary_data: dict[str, Any],
    ) -> AlarmSeverity:
        """Determine overall severity from alarms and summary."""
        # Check for critical alarms
        if any(a.severity == AlarmSeverity.CRITICAL for a in alarms):
            return AlarmSeverity.CRITICAL

        # Check LLM assessment
        llm_severity = summary_data.get("severity", "").lower()
        if llm_severity == "critical":
            return AlarmSeverity.CRITICAL
        if llm_severity == "major":
            return AlarmSeverity.MAJOR

        # Check for major alarms
        if any(a.severity == AlarmSeverity.MAJOR for a in alarms):
            return AlarmSeverity.MAJOR

        # Default based on alarm count
        if len(alarms) > 10:
            return AlarmSeverity.MAJOR
        if len(alarms) > 3:
            return AlarmSeverity.MINOR

        return AlarmSeverity.WARNING

    async def generate_root_cause_hypotheses(
        self,
        aggregated: AggregatedAlarm,
    ) -> list[dict[str, Any]]:
        """Generate detailed root cause hypotheses.

        Args:
            aggregated: Aggregated alarm to analyze

        Returns:
            List of hypotheses with supporting evidence
        """
        hypotheses = []

        # Start with the probable cause
        hypotheses.append(
            {
                "cause": aggregated.probable_cause,
                "confidence": aggregated.confidence,
                "supporting_evidence": self._get_supporting_evidence(
                    aggregated.probable_cause, aggregated.raw_alarms
                ),
                "is_primary": True,
            }
        )

        # Add alternative hypotheses
        for alt in aggregated.hypotheses[: self.config.max_hypotheses - 1]:
            hypotheses.append(
                {
                    "cause": alt.get("cause", "Unknown"),
                    "confidence": alt.get("confidence", 0.3),
                    "supporting_evidence": self._get_supporting_evidence(
                        alt.get("cause", ""), aggregated.raw_alarms
                    ),
                    "is_primary": False,
                }
            )

        return hypotheses

    def _get_supporting_evidence(
        self,
        hypothesis: str,
        alarms: list[RawAlarm],
    ) -> list[str]:
        """Get evidence supporting a hypothesis."""
        evidence = []
        hypothesis_lower = hypothesis.lower()

        # Check for related alarm types
        if "line fault" in hypothesis_lower or "ground fault" in hypothesis_lower:
            ground_alarms = [a for a in alarms if "ground" in a.type.value.lower()]
            if ground_alarms:
                evidence.append(f"{len(ground_alarms)} ground fault indication(s)")

        if "protection" in hypothesis_lower:
            protection_alarms = [a for a in alarms if "protection" in a.type.value.lower()]
            if protection_alarms:
                evidence.append(f"{len(protection_alarms)} protection action(s)")

        if "breaker" in hypothesis_lower:
            breaker_alarms = [a for a in alarms if "breaker" in a.type.value.lower()]
            if breaker_alarms:
                evidence.append(f"{len(breaker_alarms)} breaker event(s)")

        # Add timing evidence
        if len(alarms) > 1:
            time_span = (alarms[-1].timestamp - alarms[0].timestamp).total_seconds()
            evidence.append(f"Alarm sequence over {time_span:.1f} seconds")

        return evidence


class MockLLMClient:
    """Mock LLM client for testing."""

    async def generate(
        self,
        prompt: str,
        temperature: float = 0.2,
        max_tokens: int = 512,
    ) -> str:
        """Generate mock response."""
        return json.dumps(
            {
                "summary": "Line fault detected with protection action and subsequent breaker trips",
                "probable_cause": "Single-phase ground fault on transmission line",
                "cause_confidence": 0.85,
                "hypotheses": [
                    {"cause": "Lightning strike on line", "confidence": 0.7},
                    {"cause": "Insulator failure", "confidence": 0.5},
                ],
                "impact_assessment": "Line out of service, backup path available",
                "severity": "major",
            }
        )
