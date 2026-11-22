"""
Recommendation engine for fault disposal.

Generates step-by-step recommendations based on regulations, procedures, and historical cases.
"""

import json
import logging
from typing import Any, Optional
from uuid import uuid4

from pydantic import BaseModel, Field

from ..models.alarm import AggregatedAlarm
from ..models.evidence import EvidenceChain
from ..models.recommendation import (DisposalRecommendation,
                                     RecommendationPriority,
                                     RecommendationStep, SafetyLevel,
                                     SafetyPrecaution, StepType)

logger = logging.getLogger(__name__)


class RecommendationEngineConfig(BaseModel):
    """Configuration for recommendation engine."""

    model_name: str = Field("qwen2.5-72b", description="LLM model for generation")
    temperature: float = Field(0.2, description="Temperature for generation")
    use_regulations: bool = Field(True, description="Include regulation references")
    use_historical_cases: bool = Field(True, description="Use historical case patterns")
    max_steps: int = Field(15, description="Maximum recommendation steps")


# Prompt template for recommendation generation
RECOMMENDATION_PROMPT = """You are an expert power grid operator generating disposal recommendations.

## Fault Summary
{fault_summary}

## Evidence
{evidence_summary}

## Affected Equipment
{equipment}

## Context
{context}

## Task
Generate a step-by-step disposal recommendation including:
1. Investigation steps
2. Isolation procedures
3. Safety precautions
4. Repair/restoration actions
5. Post-restoration verification

Respond in JSON format:
{{
  "priority": "immediate|high|medium|low",
  "steps": [
    {{
      "step_number": 1,
      "type": "investigation|isolation|verification|repair|restoration|communication|documentation",
      "action": "Brief action description",
      "description": "Detailed description",
      "target_equipment": ["device1", "device2"],
      "safety_precautions": [
        {{"description": "Safety measure", "level": "high_risk|medium_risk|low_risk", "mandatory": true}}
      ],
      "requires_approval": false
    }}
  ],
  "constraints": ["List of constraints"],
  "safety_summary": "Overall safety considerations",
  "alternative_approaches": ["Alternative 1", "Alternative 2"]
}}
"""


class RecommendationEngine:
    """Generates disposal recommendations for faults."""

    def __init__(
        self,
        config: RecommendationEngineConfig | None = None,
        regulation_service: Any | None = None,
        case_database: Any | None = None,
        llm_client: Any | None = None,
    ):
        """Initialize recommendation engine.

        Args:
            config: Engine configuration
            regulation_service: Service for regulation lookup
            case_database: Historical case database
            llm_client: LLM client for generation
        """
        self.config = config or RecommendationEngineConfig()
        self._regulation_service = regulation_service
        self._case_db = case_database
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

    async def generate(
        self,
        aggregated: AggregatedAlarm,
        evidence: EvidenceChain | None = None,
        context: dict[str, Any] | None = None,
    ) -> DisposalRecommendation:
        """Generate disposal recommendation for a fault.

        Args:
            aggregated: Aggregated alarm data
            evidence: Evidence chain supporting diagnosis
            context: Additional context (regulations, constraints)

        Returns:
            Complete disposal recommendation
        """
        context = context or {}
        recommendation_id = f"rec_{uuid4().hex[:8]}"

        # Get relevant regulations
        regulations = []
        if self.config.use_regulations and self._regulation_service:
            regulations = await self._regulation_service.get_relevant(
                fault_type=aggregated.probable_cause,
                equipment=aggregated.group.affected_equipment,
            )

        # Format evidence summary
        evidence_summary = ""
        if evidence:
            evidence_summary = evidence.to_summary()

        # Generate recommendation using LLM
        prompt = RECOMMENDATION_PROMPT.format(
            fault_summary=aggregated.summary,
            evidence_summary=evidence_summary or "No detailed evidence available",
            equipment=", ".join(aggregated.group.affected_equipment[:10]),
            context=json.dumps(context, indent=2, default=str),
        )

        llm = await self._get_llm_client()
        response = await llm.generate(
            prompt=prompt,
            temperature=self.config.temperature,
            max_tokens=2048,
        )

        # Parse response
        rec_data = self._parse_recommendation(response)

        # Build recommendation object
        steps = self._build_steps(rec_data.get("steps", []))
        priority = self._determine_priority(aggregated, rec_data)

        recommendation = DisposalRecommendation(
            id=recommendation_id,
            fault_summary=aggregated.summary,
            fault_hypothesis=aggregated.probable_cause,
            priority=priority,
            steps=steps,
            total_duration_min=self._estimate_total_duration(steps),
            personnel_requirements=self._extract_personnel(steps),
            equipment_requirements=self._extract_equipment(steps),
            safety_summary=rec_data.get("safety_summary", ""),
            constraints=rec_data.get("constraints", []),
            alternative_approaches=rec_data.get("alternative_approaches", []),
            regulation_references=[r.get("id", "") for r in regulations],
            confidence=aggregated.confidence,
        )

        # Add case references if available
        if self.config.use_historical_cases and evidence:
            for item in evidence.evidence_items:
                if item.type.value == "historical_case":
                    case_id = item.value.get("case_id") if isinstance(item.value, dict) else ""
                    if case_id:
                        recommendation.case_references.append(case_id)

        return recommendation

    def _parse_recommendation(self, response: str) -> dict[str, Any]:
        """Parse LLM response into structured data."""
        try:
            if "```json" in response:
                json_str = response.split("```json")[1].split("```")[0]
            elif "```" in response:
                json_str = response.split("```")[1].split("```")[0]
            else:
                json_str = response

            return json.loads(json_str.strip())
        except (json.JSONDecodeError, IndexError) as e:
            logger.error(f"Failed to parse recommendation: {e}")
            return self._get_default_recommendation()

    def _get_default_recommendation(self) -> dict[str, Any]:
        """Get default recommendation structure."""
        return {
            "priority": "high",
            "steps": [
                {
                    "step_number": 1,
                    "type": "investigation",
                    "action": "Verify fault location and affected equipment",
                    "description": "Review alarms and measurements to confirm fault scope",
                    "target_equipment": [],
                    "safety_precautions": [],
                    "requires_approval": False,
                },
                {
                    "step_number": 2,
                    "type": "isolation",
                    "action": "Ensure affected equipment is isolated",
                    "description": "Verify all relevant breakers and disconnectors are open",
                    "target_equipment": [],
                    "safety_precautions": [
                        {
                            "description": "Verify de-energization before work",
                            "level": "high_risk",
                            "mandatory": True,
                        }
                    ],
                    "requires_approval": True,
                },
                {
                    "step_number": 3,
                    "type": "verification",
                    "action": "Apply safety grounds and verify safety zone",
                    "description": "Install temporary grounds and confirm safety zone boundaries",
                    "target_equipment": [],
                    "safety_precautions": [],
                    "requires_approval": False,
                },
            ],
            "constraints": ["Follow standard safety procedures"],
            "safety_summary": "Standard safety protocols apply",
            "alternative_approaches": [],
        }

    def _build_steps(self, step_data: list[dict[str, Any]]) -> list[RecommendationStep]:
        """Build step objects from parsed data."""
        steps = []

        for i, data in enumerate(step_data[: self.config.max_steps]):
            step_type = self._parse_step_type(data.get("type", "investigation"))

            safety_precautions = []
            for p in data.get("safety_precautions", []):
                safety_precautions.append(
                    SafetyPrecaution(
                        id=f"precaution_{i}_{len(safety_precautions)}",
                        description=p.get("description", ""),
                        level=self._parse_safety_level(p.get("level", "standard")),
                        mandatory=p.get("mandatory", True),
                    )
                )

            step = RecommendationStep(
                step_number=data.get("step_number", i + 1),
                type=step_type,
                action=data.get("action", "Perform step"),
                description=data.get("description", ""),
                target_equipment=data.get("target_equipment", []),
                safety_precautions=safety_precautions,
                success_criteria=data.get("success_criteria", []),
                fallback_action=data.get("fallback_action"),
                requires_approval=data.get("requires_approval", False),
                estimated_duration_min=data.get("estimated_duration_min"),
            )
            steps.append(step)

        return steps

    def _parse_step_type(self, type_str: str) -> StepType:
        """Parse step type string to enum."""
        type_map = {
            "investigation": StepType.INVESTIGATION,
            "isolation": StepType.ISOLATION,
            "verification": StepType.VERIFICATION,
            "repair": StepType.REPAIR,
            "restoration": StepType.RESTORATION,
            "communication": StepType.COMMUNICATION,
            "documentation": StepType.DOCUMENTATION,
        }
        return type_map.get(type_str.lower(), StepType.INVESTIGATION)

    def _parse_safety_level(self, level_str: str) -> SafetyLevel:
        """Parse safety level string to enum."""
        level_map = {
            "high_risk": SafetyLevel.HIGH_RISK,
            "medium_risk": SafetyLevel.MEDIUM_RISK,
            "low_risk": SafetyLevel.LOW_RISK,
            "standard": SafetyLevel.STANDARD,
        }
        return level_map.get(level_str.lower(), SafetyLevel.STANDARD)

    def _determine_priority(
        self,
        aggregated: AggregatedAlarm,
        rec_data: dict[str, Any],
    ) -> RecommendationPriority:
        """Determine recommendation priority."""
        # Check LLM suggestion
        priority_str = rec_data.get("priority", "").lower()
        if priority_str == "immediate":
            return RecommendationPriority.IMMEDIATE
        if priority_str == "high":
            return RecommendationPriority.HIGH
        if priority_str == "medium":
            return RecommendationPriority.MEDIUM
        if priority_str == "low":
            return RecommendationPriority.LOW

        # Determine from severity
        from ..models.alarm import AlarmSeverity

        if aggregated.severity == AlarmSeverity.CRITICAL:
            return RecommendationPriority.IMMEDIATE
        if aggregated.severity == AlarmSeverity.MAJOR:
            return RecommendationPriority.HIGH

        return RecommendationPriority.MEDIUM

    def _estimate_total_duration(self, steps: list[RecommendationStep]) -> int:
        """Estimate total duration in minutes."""
        total = 0
        for step in steps:
            if step.estimated_duration_min:
                total += step.estimated_duration_min
            else:
                # Default estimates by type
                defaults = {
                    StepType.INVESTIGATION: 15,
                    StepType.ISOLATION: 10,
                    StepType.VERIFICATION: 10,
                    StepType.REPAIR: 60,
                    StepType.RESTORATION: 20,
                    StepType.COMMUNICATION: 5,
                    StepType.DOCUMENTATION: 10,
                }
                total += defaults.get(step.type, 15)
        return total

    def _extract_personnel(self, steps: list[RecommendationStep]) -> list[str]:
        """Extract all required personnel from steps."""
        personnel = set()
        for step in steps:
            personnel.update(step.personnel_required)

        # Add defaults if empty
        if not personnel:
            personnel = {"Dispatcher", "Field Crew"}

        return list(personnel)

    def _extract_equipment(self, steps: list[RecommendationStep]) -> list[str]:
        """Extract all target equipment from steps."""
        equipment = set()
        for step in steps:
            equipment.update(step.target_equipment)
        return list(equipment)


class MockLLMClient:
    """Mock LLM client for testing."""

    async def generate(
        self,
        prompt: str,
        temperature: float = 0.2,
        max_tokens: int = 2048,
    ) -> str:
        """Generate mock response."""
        return json.dumps(
            {
                "priority": "high",
                "steps": [
                    {
                        "step_number": 1,
                        "type": "investigation",
                        "action": "Review alarm sequence and confirm fault type",
                        "description": "Analyze protection relay data and fault recorder output",
                        "target_equipment": [],
                        "safety_precautions": [],
                        "requires_approval": False,
                        "estimated_duration_min": 10,
                    },
                    {
                        "step_number": 2,
                        "type": "isolation",
                        "action": "Verify line isolation status",
                        "description": "Confirm all breakers are open on both ends",
                        "target_equipment": ["CB-101", "CB-102"],
                        "safety_precautions": [
                            {
                                "description": "Verify synchroscope indicates no voltage",
                                "level": "high_risk",
                                "mandatory": True,
                            }
                        ],
                        "requires_approval": True,
                        "estimated_duration_min": 5,
                    },
                    {
                        "step_number": 3,
                        "type": "verification",
                        "action": "Apply safety grounds",
                        "description": "Install temporary protective grounds at work location",
                        "target_equipment": ["GS-101", "GS-102"],
                        "safety_precautions": [
                            {
                                "description": "Test for absence of voltage before grounding",
                                "level": "high_risk",
                                "mandatory": True,
                            }
                        ],
                        "requires_approval": False,
                        "estimated_duration_min": 15,
                    },
                    {
                        "step_number": 4,
                        "type": "repair",
                        "action": "Dispatch patrol team for visual inspection",
                        "description": "Inspect line for damage, focusing on area identified by fault locator",
                        "target_equipment": [],
                        "safety_precautions": [],
                        "requires_approval": False,
                        "estimated_duration_min": 60,
                    },
                    {
                        "step_number": 5,
                        "type": "restoration",
                        "action": "Remove grounds and restore to service",
                        "description": "Remove temporary grounds, close breakers, verify normal operation",
                        "target_equipment": ["CB-101", "CB-102"],
                        "safety_precautions": [],
                        "requires_approval": True,
                        "estimated_duration_min": 20,
                    },
                ],
                "constraints": [
                    "Weather conditions must permit outdoor work",
                    "Backup supply must be available before restoration",
                ],
                "safety_summary": "Standard line switching safety procedures apply. Ensure all personnel clear before energization.",
                "alternative_approaches": [
                    "If damage is extensive, consider temporary bypass",
                    "Coordinate with load dispatch for extended outage",
                ],
            }
        )
