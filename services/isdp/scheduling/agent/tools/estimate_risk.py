"""Estimate Risk Tool.

This tool estimates operational risks for scheduling decisions,
considering equipment, weather, load, and safety factors.
"""

from datetime import datetime
from enum import Enum
from typing import Any, Optional
from pydantic import BaseModel, Field

from agent.tools.base import BaseTool, ToolInput, ToolResult, ToolStatus


class RiskCategory(str, Enum):
    """Categories of operational risks."""

    EQUIPMENT_FAILURE = "equipment_failure"
    SAFETY_INCIDENT = "safety_incident"
    LOAD_IMPACT = "load_impact"
    WEATHER = "weather"
    HUMAN_ERROR = "human_error"
    CASCADE_FAILURE = "cascade_failure"
    SCHEDULE_DELAY = "schedule_delay"


class RiskLevel(str, Enum):
    """Risk level classification."""

    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"
    NEGLIGIBLE = "negligible"


class RiskFactor(BaseModel):
    """Individual risk factor assessment.

    Attributes:
        category: Category of the risk.
        probability: Probability of occurrence (0-1).
        impact: Impact severity (1-10).
        score: Calculated risk score (probability * impact).
        description: Description of the risk.
        mitigation: Suggested mitigation measures.
    """

    category: RiskCategory = Field(description="Risk category")
    probability: float = Field(ge=0.0, le=1.0, description="Probability (0-1)")
    impact: float = Field(ge=1.0, le=10.0, description="Impact (1-10)")
    score: float = Field(description="Risk score")
    description: str = Field(description="Risk description")
    mitigation: Optional[str] = Field(
        default=None,
        description="Mitigation measures"
    )

    @property
    def level(self) -> RiskLevel:
        """Determine risk level from score."""
        if self.score >= 8:
            return RiskLevel.CRITICAL
        elif self.score >= 6:
            return RiskLevel.HIGH
        elif self.score >= 4:
            return RiskLevel.MEDIUM
        elif self.score >= 2:
            return RiskLevel.LOW
        else:
            return RiskLevel.NEGLIGIBLE


class RiskEstimateInput(ToolInput):
    """Input parameters for risk estimation.

    Attributes:
        task_ids: Task IDs to assess risks for.
        equipment_ids: Equipment IDs involved.
        operation_type: Type of operation being performed.
        scheduled_time: Scheduled time for the operation.
        duration_hours: Expected duration in hours.
        weather_conditions: Current/forecasted weather.
        load_percentage: Current system load percentage.
        crew_experience_level: Experience level of the crew.
    """

    task_ids: list[str] = Field(
        default_factory=list,
        description="Task IDs to assess"
    )
    equipment_ids: list[str] = Field(
        default_factory=list,
        description="Equipment IDs involved"
    )
    operation_type: str = Field(
        default="maintenance",
        description="Type of operation"
    )
    scheduled_time: Optional[datetime] = Field(
        default=None,
        description="Scheduled time"
    )
    duration_hours: float = Field(
        default=2.0,
        ge=0.25,
        le=24.0,
        description="Expected duration"
    )
    weather_conditions: Optional[str] = Field(
        default=None,
        description="Weather conditions"
    )
    load_percentage: float = Field(
        default=50.0,
        ge=0.0,
        le=100.0,
        description="System load percentage"
    )
    crew_experience_level: str = Field(
        default="intermediate",
        description="Crew experience level"
    )


class RiskEstimateResult(BaseModel):
    """Result of risk estimation.

    Attributes:
        overall_risk_score: Combined risk score (0-10).
        overall_risk_level: Overall risk level.
        risk_factors: Individual risk factor assessments.
        recommendation: Scheduling recommendation.
        requires_additional_approval: Whether additional approval is needed.
        suggested_alternatives: Alternative scheduling options.
    """

    overall_risk_score: float = Field(
        ge=0.0,
        le=10.0,
        description="Overall risk score"
    )
    overall_risk_level: RiskLevel = Field(description="Overall risk level")
    risk_factors: list[RiskFactor] = Field(
        default_factory=list,
        description="Individual risk factors"
    )
    recommendation: str = Field(description="Scheduling recommendation")
    requires_additional_approval: bool = Field(
        default=False,
        description="Needs additional approval"
    )
    suggested_alternatives: list[str] = Field(
        default_factory=list,
        description="Alternative options"
    )

    @property
    def is_acceptable(self) -> bool:
        """Check if risk level is acceptable for proceeding."""
        return self.overall_risk_level in [
            RiskLevel.LOW,
            RiskLevel.NEGLIGIBLE,
            RiskLevel.MEDIUM
        ]


class EstimateRiskTool(BaseTool[RiskEstimateResult]):
    """Tool for estimating operational risks.

    Assesses various risk factors for scheduling decisions including
    equipment reliability, safety, load impact, and weather conditions.
    """

    def __init__(self, risk_service_url: str = "http://isdp-risk-check:8080"):
        """Initialize the risk estimation tool.

        Args:
            risk_service_url: URL of the risk check service.
        """
        super().__init__(
            name="estimate_risk",
            description=(
                "Estimate operational risks for proposed scheduling tasks. "
                "Considers equipment reliability, safety factors, load impact, "
                "weather conditions, and crew experience."
            ),
            version="1.0.0"
        )
        self.risk_service_url = risk_service_url

    async def execute(
        self,
        input_data: RiskEstimateInput
    ) -> ToolResult[RiskEstimateResult]:
        """Execute risk estimation.

        Args:
            input_data: Risk estimation parameters.

        Returns:
            ToolResult containing risk assessment.
        """
        try:
            result = await self._calculate_risks(input_data)
            return ToolResult(
                status=ToolStatus.SUCCESS,
                data=result,
                metadata={
                    "task_count": len(input_data.task_ids),
                    "equipment_count": len(input_data.equipment_ids),
                    "operation_type": input_data.operation_type
                }
            )
        except Exception as e:
            return ToolResult(
                status=ToolStatus.FAILURE,
                error=f"Risk estimation failed: {str(e)}",
                metadata={"exception_type": type(e).__name__}
            )

    async def _calculate_risks(
        self,
        input_data: RiskEstimateInput
    ) -> RiskEstimateResult:
        """Calculate risk factors and overall risk.

        Args:
            input_data: Risk estimation parameters.

        Returns:
            Risk estimation result.
        """
        risk_factors: list[RiskFactor] = []

        # Assess equipment failure risk
        equipment_risk = await self._assess_equipment_risk(input_data)
        risk_factors.append(equipment_risk)

        # Assess safety incident risk
        safety_risk = await self._assess_safety_risk(input_data)
        risk_factors.append(safety_risk)

        # Assess load impact risk
        load_risk = await self._assess_load_impact_risk(input_data)
        risk_factors.append(load_risk)

        # Assess weather risk
        weather_risk = await self._assess_weather_risk(input_data)
        risk_factors.append(weather_risk)

        # Assess human error risk
        human_risk = await self._assess_human_error_risk(input_data)
        risk_factors.append(human_risk)

        # Calculate overall risk score (weighted average)
        weights = {
            RiskCategory.EQUIPMENT_FAILURE: 0.25,
            RiskCategory.SAFETY_INCIDENT: 0.30,
            RiskCategory.LOAD_IMPACT: 0.20,
            RiskCategory.WEATHER: 0.15,
            RiskCategory.HUMAN_ERROR: 0.10,
        }

        overall_score = sum(
            rf.score * weights.get(rf.category, 0.1)
            for rf in risk_factors
        )

        # Determine overall risk level
        if overall_score >= 8:
            overall_level = RiskLevel.CRITICAL
        elif overall_score >= 6:
            overall_level = RiskLevel.HIGH
        elif overall_score >= 4:
            overall_level = RiskLevel.MEDIUM
        elif overall_score >= 2:
            overall_level = RiskLevel.LOW
        else:
            overall_level = RiskLevel.NEGLIGIBLE

        # Generate recommendation
        recommendation = self._generate_recommendation(
            overall_level,
            risk_factors
        )

        # Determine if additional approval is needed
        requires_approval = overall_level in [RiskLevel.HIGH, RiskLevel.CRITICAL]

        # Generate alternatives if risk is high
        alternatives = []
        if overall_level in [RiskLevel.HIGH, RiskLevel.CRITICAL]:
            alternatives = self._suggest_alternatives(input_data, risk_factors)

        return RiskEstimateResult(
            overall_risk_score=round(overall_score, 2),
            overall_risk_level=overall_level,
            risk_factors=risk_factors,
            recommendation=recommendation,
            requires_additional_approval=requires_approval,
            suggested_alternatives=alternatives
        )

    async def _assess_equipment_risk(
        self,
        input_data: RiskEstimateInput
    ) -> RiskFactor:
        """Assess equipment failure risk.

        Args:
            input_data: Risk estimation parameters.

        Returns:
            Equipment failure risk factor.
        """
        # Mock: Higher risk for older/critical equipment
        critical_equipment = sum(
            1 for e in input_data.equipment_ids
            if "220kV" in e or "500kV" in e
        )
        probability = min(0.1 + (critical_equipment * 0.05), 0.5)
        impact = 5.0 + (critical_equipment * 1.0)

        return RiskFactor(
            category=RiskCategory.EQUIPMENT_FAILURE,
            probability=probability,
            impact=min(impact, 10.0),
            score=probability * impact,
            description=(
                f"Equipment failure risk for {len(input_data.equipment_ids)} "
                f"equipment items ({critical_equipment} critical)"
            ),
            mitigation="Ensure backup equipment and isolation procedures ready"
        )

    async def _assess_safety_risk(
        self,
        input_data: RiskEstimateInput
    ) -> RiskFactor:
        """Assess safety incident risk.

        Args:
            input_data: Risk estimation parameters.

        Returns:
            Safety incident risk factor.
        """
        # Mock: Risk based on operation type and duration
        operation_risk = {
            "maintenance": 0.15,
            "switching": 0.25,
            "inspection": 0.10,
            "repair": 0.30,
            "installation": 0.20,
        }
        probability = operation_risk.get(input_data.operation_type, 0.15)
        probability += input_data.duration_hours * 0.02

        return RiskFactor(
            category=RiskCategory.SAFETY_INCIDENT,
            probability=min(probability, 0.6),
            impact=8.0,  # Safety always high impact
            score=min(probability, 0.6) * 8.0,
            description=(
                f"Safety risk for {input_data.operation_type} operation "
                f"({input_data.duration_hours}h duration)"
            ),
            mitigation="Follow safety protocols, ensure proper PPE and lockout/tagout"
        )

    async def _assess_load_impact_risk(
        self,
        input_data: RiskEstimateInput
    ) -> RiskFactor:
        """Assess load impact risk.

        Args:
            input_data: Risk estimation parameters.

        Returns:
            Load impact risk factor.
        """
        # Higher load = higher risk of impact
        load_factor = input_data.load_percentage / 100.0
        probability = load_factor * 0.4
        impact = 3.0 + (load_factor * 5.0)

        return RiskFactor(
            category=RiskCategory.LOAD_IMPACT,
            probability=probability,
            impact=impact,
            score=probability * impact,
            description=(
                f"Load impact risk at {input_data.load_percentage}% system load"
            ),
            mitigation="Monitor load conditions, prepare load shedding if needed"
        )

    async def _assess_weather_risk(
        self,
        input_data: RiskEstimateInput
    ) -> RiskFactor:
        """Assess weather-related risk.

        Args:
            input_data: Risk estimation parameters.

        Returns:
            Weather risk factor.
        """
        # Mock: Risk based on weather conditions
        weather_risk = {
            "clear": (0.05, 1.0),
            "cloudy": (0.10, 2.0),
            "rain": (0.25, 4.0),
            "storm": (0.50, 7.0),
            "snow": (0.35, 5.0),
            "wind": (0.30, 4.5),
        }
        conditions = input_data.weather_conditions or "clear"
        probability, impact = weather_risk.get(
            conditions.lower(),
            (0.10, 2.0)
        )

        return RiskFactor(
            category=RiskCategory.WEATHER,
            probability=probability,
            impact=impact,
            score=probability * impact,
            description=f"Weather risk under {conditions} conditions",
            mitigation="Monitor weather forecast, prepare for delays or rescheduling"
        )

    async def _assess_human_error_risk(
        self,
        input_data: RiskEstimateInput
    ) -> RiskFactor:
        """Assess human error risk.

        Args:
            input_data: Risk estimation parameters.

        Returns:
            Human error risk factor.
        """
        # Mock: Risk based on crew experience
        experience_factor = {
            "expert": (0.05, 3.0),
            "experienced": (0.10, 4.0),
            "intermediate": (0.15, 5.0),
            "junior": (0.25, 6.0),
            "trainee": (0.35, 7.0),
        }
        probability, impact = experience_factor.get(
            input_data.crew_experience_level.lower(),
            (0.15, 5.0)
        )

        # Fatigue factor for long operations
        if input_data.duration_hours > 4:
            probability += 0.05 * (input_data.duration_hours - 4)

        return RiskFactor(
            category=RiskCategory.HUMAN_ERROR,
            probability=min(probability, 0.5),
            impact=impact,
            score=min(probability, 0.5) * impact,
            description=(
                f"Human error risk with {input_data.crew_experience_level} "
                f"crew over {input_data.duration_hours}h"
            ),
            mitigation="Provide supervision, enforce break schedules, double-check procedures"
        )

    def _generate_recommendation(
        self,
        level: RiskLevel,
        factors: list[RiskFactor]
    ) -> str:
        """Generate scheduling recommendation based on risk assessment.

        Args:
            level: Overall risk level.
            factors: Individual risk factors.

        Returns:
            Recommendation string.
        """
        if level == RiskLevel.CRITICAL:
            return (
                "CRITICAL RISK: Do not proceed. Reschedule or implement "
                "significant risk mitigation measures before proceeding."
            )
        elif level == RiskLevel.HIGH:
            return (
                "HIGH RISK: Proceed with caution. Requires management approval "
                "and enhanced safety measures. Consider rescheduling."
            )
        elif level == RiskLevel.MEDIUM:
            return (
                "MODERATE RISK: Acceptable to proceed with standard safety "
                "protocols. Monitor conditions and be prepared for contingencies."
            )
        elif level == RiskLevel.LOW:
            return (
                "LOW RISK: Proceed with standard safety measures. "
                "No special precautions required."
            )
        else:
            return (
                "NEGLIGIBLE RISK: Routine operation. Follow standard procedures."
            )

    def _suggest_alternatives(
        self,
        input_data: RiskEstimateInput,
        factors: list[RiskFactor]
    ) -> list[str]:
        """Suggest alternative scheduling options.

        Args:
            input_data: Original input parameters.
            factors: Risk factors identified.

        Returns:
            List of alternative suggestions.
        """
        alternatives = []

        # Check weather-related suggestions
        weather_risk = next(
            (f for f in factors if f.category == RiskCategory.WEATHER),
            None
        )
        if weather_risk and weather_risk.score > 2:
            alternatives.append(
                "Reschedule to a day with better weather conditions"
            )

        # Check load-related suggestions
        load_risk = next(
            (f for f in factors if f.category == RiskCategory.LOAD_IMPACT),
            None
        )
        if load_risk and load_risk.score > 3:
            alternatives.append(
                "Schedule during off-peak hours (22:00-06:00) for lower load impact"
            )

        # Check crew-related suggestions
        human_risk = next(
            (f for f in factors if f.category == RiskCategory.HUMAN_ERROR),
            None
        )
        if human_risk and human_risk.score > 2:
            alternatives.append(
                "Assign more experienced crew or provide additional supervision"
            )

        # Check duration-related suggestions
        if input_data.duration_hours > 6:
            alternatives.append(
                "Split operation into multiple shorter sessions to reduce fatigue risk"
            )

        return alternatives

    def _get_input_schema(self) -> dict[str, Any]:
        """Get the input parameter schema.

        Returns:
            Dictionary containing the input schema.
        """
        return {
            "type": "object",
            "properties": {
                "task_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Task IDs to assess"
                },
                "equipment_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Equipment IDs involved"
                },
                "operation_type": {
                    "type": "string",
                    "enum": [
                        "maintenance", "switching", "inspection",
                        "repair", "installation"
                    ],
                    "default": "maintenance",
                    "description": "Type of operation"
                },
                "scheduled_time": {
                    "type": "string",
                    "format": "date-time",
                    "description": "Scheduled time"
                },
                "duration_hours": {
                    "type": "number",
                    "minimum": 0.25,
                    "maximum": 24,
                    "default": 2.0,
                    "description": "Expected duration in hours"
                },
                "weather_conditions": {
                    "type": "string",
                    "enum": ["clear", "cloudy", "rain", "storm", "snow", "wind"],
                    "description": "Weather conditions"
                },
                "load_percentage": {
                    "type": "number",
                    "minimum": 0,
                    "maximum": 100,
                    "default": 50,
                    "description": "System load percentage"
                },
                "crew_experience_level": {
                    "type": "string",
                    "enum": [
                        "expert", "experienced", "intermediate",
                        "junior", "trainee"
                    ],
                    "default": "intermediate",
                    "description": "Crew experience level"
                }
            },
            "required": ["task_ids"]
        }
