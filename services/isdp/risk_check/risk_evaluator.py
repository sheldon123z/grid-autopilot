"""
Risk Evaluation Module for ISDP Risk-Check Service.

Provides multi-factor risk assessment with configurable weights and thresholds
for comprehensive power system security evaluation.
"""

from datetime import datetime
from enum import Enum

from pydantic import BaseModel, ConfigDict, Field, computed_field

try:
    from .config import RiskConfig
except ImportError:  # pragma: no cover - fallback for direct module imports
    from config import RiskConfig  # type: ignore

try:
    from .contingency_analysis import ContingencyAnalysisResult
except ImportError:  # pragma: no cover - fallback for direct module imports
    from contingency_analysis import ContingencyAnalysisResult  # type: ignore

try:
    from .power_flow import PowerFlowResult
except ImportError:  # pragma: no cover - fallback for direct module imports
    from power_flow import PowerFlowResult  # type: ignore


class RiskLevel(str, Enum):
    """Risk level enumeration for overall system risk."""

    LOW = "low"  # Normal operation, no concerns
    MEDIUM = "medium"  # Some concerns, monitoring recommended
    HIGH = "high"  # Significant concerns, action recommended
    CRITICAL = "critical"  # Immediate action required


class RiskCategory(str, Enum):
    """Category of risk factor."""

    VOLTAGE = "voltage"
    LOADING = "loading"
    STABILITY = "stability"
    CONTINGENCY = "contingency"
    GENERATION = "generation"
    RESERVES = "reserves"


class RiskFactor(BaseModel):
    """Model for an individual risk factor."""

    model_config = ConfigDict(
        populate_by_name=True,
        use_enum_values=True,
    )

    factor_id: str = Field(
        ...,
        description="Unique identifier for the risk factor",
    )
    name: str = Field(
        ...,
        description="Human-readable name of the risk factor",
    )
    category: RiskCategory = Field(
        ...,
        description="Category of the risk factor",
    )
    description: str = Field(
        default="",
        description="Detailed description of the risk factor",
    )
    risk_level: RiskLevel = Field(
        default=RiskLevel.LOW,
        description="Risk level for this factor",
    )
    score: float = Field(
        default=0.0,
        ge=0.0,
        le=100.0,
        description="Numerical risk score (0-100)",
    )
    weight: float = Field(
        default=1.0,
        ge=0.0,
        le=1.0,
        description="Weight of this factor in overall risk calculation",
    )
    current_value: float = Field(
        default=0.0,
        description="Current value of the metric being assessed",
    )
    threshold_warning: float = Field(
        default=0.0,
        description="Warning threshold value",
    )
    threshold_critical: float = Field(
        default=0.0,
        description="Critical threshold value",
    )
    unit: str = Field(
        default="",
        description="Unit of the metric",
    )
    affected_elements: list[str] = Field(
        default_factory=list,
        description="List of affected element IDs",
    )
    recommendations: list[str] = Field(
        default_factory=list,
        description="List of recommended actions",
    )


class RiskMitigation(BaseModel):
    """Model for a risk mitigation recommendation."""

    model_config = ConfigDict(
        populate_by_name=True,
        use_enum_values=True,
    )

    mitigation_id: str = Field(
        ...,
        description="Unique identifier for the mitigation",
    )
    title: str = Field(
        ...,
        description="Short title of the mitigation action",
    )
    description: str = Field(
        default="",
        description="Detailed description of the mitigation action",
    )
    category: RiskCategory = Field(
        ...,
        description="Category of risk this mitigates",
    )
    priority: int = Field(
        default=1,
        ge=1,
        le=5,
        description="Priority (1=highest, 5=lowest)",
    )
    estimated_risk_reduction: float = Field(
        default=0.0,
        ge=0.0,
        le=100.0,
        description="Estimated reduction in risk score",
    )
    implementation_time: str = Field(
        default="immediate",
        description="Estimated time to implement",
    )
    automatic: bool = Field(
        default=False,
        description="Whether this can be automated",
    )
    related_factors: list[str] = Field(
        default_factory=list,
        description="Related risk factor IDs",
    )


class RiskAssessmentResult(BaseModel):
    """Complete result of risk assessment."""

    model_config = ConfigDict(
        populate_by_name=True,
        use_enum_values=True,
    )

    assessment_id: str = Field(
        ...,
        description="Unique identifier for this assessment",
    )
    timestamp: datetime = Field(
        default_factory=datetime.now,
        description="Timestamp of the assessment",
    )
    overall_risk_level: RiskLevel = Field(
        default=RiskLevel.LOW,
        description="Overall system risk level",
    )
    overall_risk_score: float = Field(
        default=0.0,
        ge=0.0,
        le=100.0,
        description="Overall risk score (0-100)",
    )

    # Individual risk factors
    risk_factors: list[RiskFactor] = Field(
        default_factory=list,
        description="List of individual risk factors",
    )

    # Category summaries
    voltage_risk_score: float = Field(
        default=0.0,
        ge=0.0,
        le=100.0,
        description="Voltage-related risk score",
    )
    loading_risk_score: float = Field(
        default=0.0,
        ge=0.0,
        le=100.0,
        description="Loading-related risk score",
    )
    stability_risk_score: float = Field(
        default=0.0,
        ge=0.0,
        le=100.0,
        description="Stability-related risk score",
    )
    contingency_risk_score: float = Field(
        default=0.0,
        ge=0.0,
        le=100.0,
        description="Contingency-related risk score",
    )

    # Summary counts
    low_risk_factors: int = Field(default=0, ge=0)
    medium_risk_factors: int = Field(default=0, ge=0)
    high_risk_factors: int = Field(default=0, ge=0)
    critical_risk_factors: int = Field(default=0, ge=0)

    # Mitigations
    mitigations: list[RiskMitigation] = Field(
        default_factory=list,
        description="Recommended mitigation actions",
    )

    # Context
    is_n1_secure: bool = Field(
        default=True,
        description="Whether system is N-1 secure",
    )
    power_flow_converged: bool = Field(
        default=True,
        description="Whether base case power flow converged",
    )

    # Computation info
    computation_time_ms: float = Field(
        default=0.0,
        ge=0.0,
        description="Time for risk assessment in milliseconds",
    )
    warnings: list[str] = Field(
        default_factory=list,
        description="Warning messages from assessment",
    )

    @computed_field
    @property
    def total_risk_factors(self) -> int:
        """Total number of risk factors."""
        return len(self.risk_factors)

    def get_factors_by_category(self, category: RiskCategory) -> list[RiskFactor]:
        """Get all risk factors in a category."""
        return [f for f in self.risk_factors if f.category == category]

    def get_factors_by_level(self, level: RiskLevel) -> list[RiskFactor]:
        """Get all risk factors at a specific level."""
        return [f for f in self.risk_factors if f.risk_level == level]

    def get_top_mitigations(self, count: int = 5) -> list[RiskMitigation]:
        """Get top N mitigations by priority."""
        sorted_mitigations = sorted(self.mitigations, key=lambda m: m.priority)
        return sorted_mitigations[:count]


class RiskEvaluator:
    """
    Evaluator for multi-factor risk assessment.

    Combines power flow results and contingency analysis to produce
    a comprehensive risk assessment with recommendations.
    """

    def __init__(self, config: RiskConfig | None = None):
        """
        Initialize the risk evaluator.

        Args:
            config: Risk assessment configuration
        """
        self.config = config or RiskConfig()

    def evaluate(
        self,
        power_flow_result: PowerFlowResult,
        contingency_result: ContingencyAnalysisResult | None = None,
    ) -> RiskAssessmentResult:
        """
        Perform comprehensive risk assessment.

        Args:
            power_flow_result: Base case power flow result
            contingency_result: Optional contingency analysis result

        Returns:
            RiskAssessmentResult with all risk factors and mitigations
        """
        import time
        from uuid import uuid4

        start_time = time.time()
        assessment_id = f"risk_{uuid4().hex[:12]}"

        risk_factors = []
        warnings = []

        # Check power flow convergence
        if not power_flow_result.converged:
            warnings.append("Base case power flow did not converge")
            return self._create_non_converged_result(assessment_id, power_flow_result, start_time)

        # Evaluate voltage risks
        voltage_factors = self._evaluate_voltage_risks(power_flow_result)
        risk_factors.extend(voltage_factors)

        # Evaluate loading risks
        loading_factors = self._evaluate_loading_risks(power_flow_result)
        risk_factors.extend(loading_factors)

        # Evaluate stability risks
        stability_factors = self._evaluate_stability_risks(power_flow_result)
        risk_factors.extend(stability_factors)

        # Evaluate contingency risks
        contingency_factors = []
        is_n1_secure = True
        if contingency_result:
            contingency_factors = self._evaluate_contingency_risks(contingency_result)
            risk_factors.extend(contingency_factors)
            is_n1_secure = contingency_result.is_n1_secure

        # Calculate category scores
        voltage_score = self._calculate_category_score(
            [f for f in risk_factors if f.category == RiskCategory.VOLTAGE]
        )
        loading_score = self._calculate_category_score(
            [f for f in risk_factors if f.category == RiskCategory.LOADING]
        )
        stability_score = self._calculate_category_score(
            [f for f in risk_factors if f.category == RiskCategory.STABILITY]
        )
        contingency_score = self._calculate_category_score(
            [f for f in risk_factors if f.category == RiskCategory.CONTINGENCY]
        )

        # Calculate overall score (clamped to valid range for Pydantic model)
        overall_score = min(
            max(
                voltage_score * self.config.voltage_weight
                + loading_score * self.config.loading_weight
                + stability_score * self.config.stability_weight
                + contingency_score * self.config.contingency_weight,
                0.0,
            ),
            100.0,
        )

        # Determine overall risk level
        overall_level = self._score_to_level(overall_score)

        # Count factors by level
        level_counts = self._count_by_level(risk_factors)

        # Generate mitigations
        mitigations = self._generate_mitigations(risk_factors)

        computation_time_ms = (time.time() - start_time) * 1000

        return RiskAssessmentResult(
            assessment_id=assessment_id,
            timestamp=datetime.now(),
            overall_risk_level=overall_level,
            overall_risk_score=overall_score,
            risk_factors=risk_factors,
            voltage_risk_score=voltage_score,
            loading_risk_score=loading_score,
            stability_risk_score=stability_score,
            contingency_risk_score=contingency_score,
            low_risk_factors=level_counts[RiskLevel.LOW],
            medium_risk_factors=level_counts[RiskLevel.MEDIUM],
            high_risk_factors=level_counts[RiskLevel.HIGH],
            critical_risk_factors=level_counts[RiskLevel.CRITICAL],
            mitigations=mitigations,
            is_n1_secure=is_n1_secure,
            power_flow_converged=power_flow_result.converged,
            computation_time_ms=computation_time_ms,
            warnings=warnings,
        )

    def _evaluate_voltage_risks(self, pf_result: PowerFlowResult) -> list[RiskFactor]:
        """Evaluate voltage-related risks."""
        factors = []
        thresholds = self.config.voltage_thresholds

        # Low voltage risk
        low_voltage_buses = [
            bus for bus in pf_result.bus_results if bus.voltage_pu < thresholds.min_voltage_pu
        ]
        if low_voltage_buses:
            worst_bus = min(low_voltage_buses, key=lambda b: b.voltage_pu)
            severity = self._voltage_severity(worst_bus.voltage_pu, "low")
            score = self._voltage_score(worst_bus.voltage_pu, "low")

            factors.append(
                RiskFactor(
                    factor_id="voltage_low",
                    name="Low Voltage Condition",
                    category=RiskCategory.VOLTAGE,
                    description=f"Voltage below {thresholds.min_voltage_pu} pu at {len(low_voltage_buses)} bus(es)",
                    risk_level=severity,
                    score=score,
                    weight=self.config.voltage_weight,
                    current_value=worst_bus.voltage_pu,
                    threshold_warning=thresholds.min_voltage_pu,
                    threshold_critical=thresholds.critical_low_voltage_pu,
                    unit="pu",
                    affected_elements=[bus.bus_id for bus in low_voltage_buses],
                    recommendations=[
                        "Increase reactive power support",
                        "Reduce load in affected area",
                        "Check transformer tap positions",
                    ],
                )
            )

        # High voltage risk
        high_voltage_buses = [
            bus for bus in pf_result.bus_results if bus.voltage_pu > thresholds.max_voltage_pu
        ]
        if high_voltage_buses:
            worst_bus = max(high_voltage_buses, key=lambda b: b.voltage_pu)
            severity = self._voltage_severity(worst_bus.voltage_pu, "high")
            score = self._voltage_score(worst_bus.voltage_pu, "high")

            factors.append(
                RiskFactor(
                    factor_id="voltage_high",
                    name="High Voltage Condition",
                    category=RiskCategory.VOLTAGE,
                    description=f"Voltage above {thresholds.max_voltage_pu} pu at {len(high_voltage_buses)} bus(es)",
                    risk_level=severity,
                    score=score,
                    weight=self.config.voltage_weight,
                    current_value=worst_bus.voltage_pu,
                    threshold_warning=thresholds.max_voltage_pu,
                    threshold_critical=thresholds.critical_high_voltage_pu,
                    unit="pu",
                    affected_elements=[bus.bus_id for bus in high_voltage_buses],
                    recommendations=[
                        "Reduce reactive power generation",
                        "Switch in shunt reactors",
                        "Reduce generator voltage setpoints",
                    ],
                )
            )

        # Voltage deviation (even if within limits, large deviation is a concern)
        max_deviation = (
            max(abs(bus.voltage_pu - 1.0) for bus in pf_result.bus_results)
            if pf_result.bus_results
            else 0
        )

        if max_deviation > 0.03:  # More than 3% deviation
            deviation_score = min(max_deviation * 500, 50)  # Scale to max 50
            deviation_level = (
                RiskLevel.HIGH
                if max_deviation > 0.07
                else RiskLevel.MEDIUM if max_deviation > 0.05 else RiskLevel.LOW
            )
            factors.append(
                RiskFactor(
                    factor_id="voltage_deviation",
                    name="Voltage Profile Deviation",
                    category=RiskCategory.VOLTAGE,
                    description=f"Maximum voltage deviation from nominal: {max_deviation*100:.1f}%",
                    risk_level=deviation_level,
                    score=deviation_score,
                    weight=self.config.voltage_weight * 0.5,
                    current_value=max_deviation,
                    threshold_warning=0.05,
                    threshold_critical=0.10,
                    unit="pu",
                )
            )

        return factors

    def _evaluate_loading_risks(self, pf_result: PowerFlowResult) -> list[RiskFactor]:
        """Evaluate loading-related risks."""
        factors = []
        thresholds = self.config.loading_thresholds

        # Overloaded lines
        overloaded_lines = [
            line
            for line in pf_result.line_results
            if line.loading_pct > thresholds.warning_loading_pct
        ]

        if overloaded_lines:
            worst_line = max(overloaded_lines, key=lambda ln: ln.loading_pct)
            severity = self._loading_severity(worst_line.loading_pct)
            score = self._loading_score(worst_line.loading_pct)

            factors.append(
                RiskFactor(
                    factor_id="loading_overload",
                    name="Equipment Overload",
                    category=RiskCategory.LOADING,
                    description=f"Loading exceeds {thresholds.warning_loading_pct}% on {len(overloaded_lines)} line(s)",
                    risk_level=severity,
                    score=score,
                    weight=self.config.loading_weight,
                    current_value=worst_line.loading_pct,
                    threshold_warning=thresholds.warning_loading_pct,
                    threshold_critical=thresholds.critical_loading_pct,
                    unit="%",
                    affected_elements=[line.line_id for line in overloaded_lines],
                    recommendations=[
                        "Reduce power transfer on affected lines",
                        "Redispatch generation",
                        "Switch in parallel lines if available",
                        "Consider load shedding if critical",
                    ],
                )
            )

        # High loading (not overloaded but close)
        high_loading_lines = [
            line
            for line in pf_result.line_results
            if thresholds.normal_loading_pct < line.loading_pct <= thresholds.warning_loading_pct
        ]

        if high_loading_lines:
            worst_line = max(high_loading_lines, key=lambda ln: ln.loading_pct)
            score = min((worst_line.loading_pct - thresholds.normal_loading_pct) / 10 * 20, 100)

            factors.append(
                RiskFactor(
                    factor_id="loading_high",
                    name="High Equipment Loading",
                    category=RiskCategory.LOADING,
                    description=f"{len(high_loading_lines)} line(s) above {thresholds.normal_loading_pct}% loading",
                    risk_level=RiskLevel.MEDIUM,
                    score=score,
                    weight=self.config.loading_weight * 0.5,
                    current_value=worst_line.loading_pct,
                    threshold_warning=thresholds.normal_loading_pct,
                    threshold_critical=thresholds.warning_loading_pct,
                    unit="%",
                    affected_elements=[line.line_id for line in high_loading_lines],
                    recommendations=[
                        "Monitor loading trends",
                        "Prepare contingency actions",
                    ],
                )
            )

        # Losses (high losses indicate stressed system)
        loss_percentage = (
            pf_result.total_losses_mw / pf_result.total_generation_mw * 100
            if pf_result.total_generation_mw > 0
            else 0
        )

        if loss_percentage > 3:  # More than 3% losses
            loss_score = min((loss_percentage - 3) * 10, 40)
            loss_level = (
                RiskLevel.HIGH
                if loss_percentage > 6
                else RiskLevel.MEDIUM if loss_percentage > 4 else RiskLevel.LOW
            )
            factors.append(
                RiskFactor(
                    factor_id="loading_losses",
                    name="High System Losses",
                    category=RiskCategory.LOADING,
                    description=f"System losses at {loss_percentage:.1f}% of generation",
                    risk_level=loss_level,
                    score=loss_score,
                    weight=self.config.loading_weight * 0.3,
                    current_value=loss_percentage,
                    threshold_warning=3.0,
                    threshold_critical=5.0,
                    unit="%",
                    recommendations=[
                        "Review power flow patterns",
                        "Optimize generation dispatch",
                    ],
                )
            )

        return factors

    def _evaluate_stability_risks(self, pf_result: PowerFlowResult) -> list[RiskFactor]:
        """Evaluate stability-related risks."""
        factors = []

        # Angle differences between buses (voltage angle spread)
        if len(pf_result.bus_results) >= 2:
            angles = [bus.voltage_angle_deg for bus in pf_result.bus_results]
            max_angle_diff = max(angles) - min(angles)

            if max_angle_diff > 20:  # More than 20 degrees
                angle_score = min((max_angle_diff - 20) * 3, 60)
                angle_level = (
                    RiskLevel.CRITICAL
                    if max_angle_diff > 45
                    else (
                        RiskLevel.HIGH
                        if max_angle_diff > 35
                        else RiskLevel.MEDIUM if max_angle_diff > 25 else RiskLevel.LOW
                    )
                )
                factors.append(
                    RiskFactor(
                        factor_id="stability_angle",
                        name="Large Angle Differences",
                        category=RiskCategory.STABILITY,
                        description=f"Maximum voltage angle difference: {max_angle_diff:.1f} degrees",
                        risk_level=angle_level,
                        score=angle_score,
                        weight=self.config.stability_weight,
                        current_value=max_angle_diff,
                        threshold_warning=25.0,
                        threshold_critical=40.0,
                        unit="degrees",
                        recommendations=[
                            "Review power transfer levels",
                            "Consider generation redispatch",
                            "Monitor for oscillations",
                        ],
                    )
                )

        # Generator reactive power limits
        in_service_gens = [gen for gen in pf_result.generator_results if gen.in_service]
        gens_at_limit = [gen for gen in in_service_gens if gen.at_q_limit]

        if gens_at_limit and in_service_gens:
            limit_ratio = len(gens_at_limit) / len(in_service_gens) * 100
            limit_score = min(limit_ratio * 0.5, 50)
            limit_level = (
                RiskLevel.HIGH
                if limit_ratio > 50
                else RiskLevel.MEDIUM if limit_ratio > 25 else RiskLevel.LOW
            )
            factors.append(
                RiskFactor(
                    factor_id="stability_q_limits",
                    name="Generators at Q Limits",
                    category=RiskCategory.STABILITY,
                    description=f"{len(gens_at_limit)} generator(s) at reactive power limits",
                    risk_level=limit_level,
                    score=limit_score,
                    weight=self.config.stability_weight * 0.7,
                    current_value=len(gens_at_limit),
                    threshold_warning=1,
                    threshold_critical=3,
                    unit="count",
                    affected_elements=[gen.gen_id for gen in gens_at_limit],
                    recommendations=[
                        "Review voltage setpoints",
                        "Consider bringing online additional reactive support",
                        "Monitor voltage stability margin",
                    ],
                )
            )

        return factors

    def _evaluate_contingency_risks(
        self, ctg_result: ContingencyAnalysisResult
    ) -> list[RiskFactor]:
        """Evaluate contingency-related risks."""
        factors = []

        # Non-convergent cases
        if ctg_result.non_convergent_cases:
            nc_score = min(len(ctg_result.non_convergent_cases) * 20, 80)
            factors.append(
                RiskFactor(
                    factor_id="contingency_non_convergent",
                    name="Non-Convergent Contingencies",
                    category=RiskCategory.CONTINGENCY,
                    description=f"{len(ctg_result.non_convergent_cases)} contingencies did not converge",
                    risk_level=RiskLevel.CRITICAL,
                    score=nc_score,
                    weight=self.config.contingency_weight,
                    current_value=len(ctg_result.non_convergent_cases),
                    threshold_warning=1,
                    threshold_critical=1,
                    unit="count",
                    affected_elements=ctg_result.non_convergent_cases,
                    recommendations=[
                        "Investigate non-convergent contingencies",
                        "Strengthen system in affected areas",
                        "Consider preventive actions",
                    ],
                )
            )

        # Critical and severe cases
        if ctg_result.critical_cases > 0:
            critical_score = min(ctg_result.critical_cases * 30, 100)
            factors.append(
                RiskFactor(
                    factor_id="contingency_critical",
                    name="Critical Contingency Outcomes",
                    category=RiskCategory.CONTINGENCY,
                    description=f"{ctg_result.critical_cases} contingencies with critical violations",
                    risk_level=RiskLevel.CRITICAL,
                    score=critical_score,
                    weight=self.config.contingency_weight,
                    current_value=ctg_result.critical_cases,
                    threshold_warning=1,
                    threshold_critical=1,
                    unit="count",
                    recommendations=[
                        "Take immediate preventive actions",
                        "Increase operating margins",
                        "Consider load reduction",
                    ],
                )
            )

        if ctg_result.severe_cases > 0:
            severe_score = min(ctg_result.severe_cases * 15, 70)
            factors.append(
                RiskFactor(
                    factor_id="contingency_severe",
                    name="Severe Contingency Outcomes",
                    category=RiskCategory.CONTINGENCY,
                    description=f"{ctg_result.severe_cases} contingencies with severe violations",
                    risk_level=RiskLevel.HIGH,
                    score=severe_score,
                    weight=self.config.contingency_weight * 0.8,
                    current_value=ctg_result.severe_cases,
                    threshold_warning=1,
                    threshold_critical=3,
                    unit="count",
                    recommendations=[
                        "Review contingency mitigation plans",
                        "Increase operating reserves",
                    ],
                )
            )

        # N-1 security status
        if not ctg_result.is_n1_secure:
            factors.append(
                RiskFactor(
                    factor_id="contingency_n1_insecure",
                    name="N-1 Security Violation",
                    category=RiskCategory.CONTINGENCY,
                    description="System is not N-1 secure",
                    risk_level=RiskLevel.CRITICAL,
                    score=90,
                    weight=self.config.contingency_weight,
                    current_value=0,
                    threshold_warning=0,
                    threshold_critical=0,
                    unit="",
                    recommendations=[
                        "Immediate action required to restore N-1 security",
                        "Reduce power transfers",
                        "Increase generation margin",
                    ],
                )
            )

        return factors

    def _voltage_severity(self, voltage_pu: float, direction: str) -> RiskLevel:
        """Determine severity level for voltage deviation."""
        thresholds = self.config.voltage_thresholds

        if direction == "low":
            if voltage_pu < thresholds.critical_low_voltage_pu:
                return RiskLevel.CRITICAL
            elif voltage_pu < thresholds.min_voltage_pu - 0.02:
                return RiskLevel.HIGH
            elif voltage_pu < thresholds.min_voltage_pu:
                return RiskLevel.MEDIUM
            return RiskLevel.LOW
        else:  # high
            if voltage_pu > thresholds.critical_high_voltage_pu:
                return RiskLevel.CRITICAL
            elif voltage_pu > thresholds.max_voltage_pu + 0.02:
                return RiskLevel.HIGH
            elif voltage_pu > thresholds.max_voltage_pu:
                return RiskLevel.MEDIUM
            return RiskLevel.LOW

    def _voltage_score(self, voltage_pu: float, direction: str) -> float:
        """Calculate voltage risk score."""
        thresholds = self.config.voltage_thresholds

        if direction == "low":
            if voltage_pu >= thresholds.min_voltage_pu:
                return 0.0
            deviation = thresholds.min_voltage_pu - voltage_pu
            return min(deviation * 1000, 100)  # 0.1 pu = 100 points
        else:  # high
            if voltage_pu <= thresholds.max_voltage_pu:
                return 0.0
            deviation = voltage_pu - thresholds.max_voltage_pu
            return min(deviation * 1000, 100)

    def _loading_severity(self, loading_pct: float) -> RiskLevel:
        """Determine severity level for equipment loading."""
        thresholds = self.config.loading_thresholds

        if loading_pct > thresholds.emergency_loading_pct:
            return RiskLevel.CRITICAL
        elif loading_pct > thresholds.critical_loading_pct:
            return RiskLevel.HIGH
        elif loading_pct > thresholds.warning_loading_pct:
            return RiskLevel.MEDIUM
        return RiskLevel.LOW

    def _loading_score(self, loading_pct: float) -> float:
        """Calculate loading risk score."""
        thresholds = self.config.loading_thresholds

        if loading_pct <= thresholds.warning_loading_pct:
            return 0.0
        elif loading_pct <= thresholds.critical_loading_pct:
            return (loading_pct - thresholds.warning_loading_pct) * 3
        elif loading_pct <= thresholds.emergency_loading_pct:
            return 30 + (loading_pct - thresholds.critical_loading_pct) * 5
        else:
            return min(80 + (loading_pct - thresholds.emergency_loading_pct) * 2, 100)

    def _score_to_level(self, score: float) -> RiskLevel:
        """Convert numerical score to risk level."""
        if score >= 75:
            return RiskLevel.CRITICAL
        elif score >= 50:
            return RiskLevel.HIGH
        elif score >= 25:
            return RiskLevel.MEDIUM
        return RiskLevel.LOW

    def _calculate_category_score(self, factors: list[RiskFactor]) -> float:
        """Calculate weighted average score for a category."""
        if not factors:
            return 0.0

        total_weight = sum(f.weight for f in factors)
        if total_weight == 0:
            return 0.0

        weighted_sum = sum(f.score * f.weight for f in factors)
        return weighted_sum / total_weight

    def _count_by_level(self, factors: list[RiskFactor]) -> dict[RiskLevel, int]:
        """Count risk factors by level."""
        counts = dict.fromkeys(RiskLevel, 0)
        for factor in factors:
            counts[factor.risk_level] += 1
        return counts

    def _generate_mitigations(self, factors: list[RiskFactor]) -> list[RiskMitigation]:
        """Generate mitigation recommendations based on risk factors."""
        mitigations = []
        mitigation_id = 0

        # Priority 1: Critical factors
        critical_factors = [f for f in factors if f.risk_level == RiskLevel.CRITICAL]
        for factor in critical_factors:
            for rec in factor.recommendations[:2]:  # Top 2 recommendations
                mitigation_id += 1
                mitigations.append(
                    RiskMitigation(
                        mitigation_id=f"mit_{mitigation_id:03d}",
                        title=rec,
                        description=f"Addresses {factor.name}",
                        category=factor.category,
                        priority=1,
                        estimated_risk_reduction=factor.score * 0.5,
                        implementation_time="immediate",
                        related_factors=[factor.factor_id],
                    )
                )

        # Priority 2: High factors
        high_factors = [f for f in factors if f.risk_level == RiskLevel.HIGH]
        for factor in high_factors:
            for rec in factor.recommendations[:1]:  # Top 1 recommendation
                mitigation_id += 1
                mitigations.append(
                    RiskMitigation(
                        mitigation_id=f"mit_{mitigation_id:03d}",
                        title=rec,
                        description=f"Addresses {factor.name}",
                        category=factor.category,
                        priority=2,
                        estimated_risk_reduction=factor.score * 0.4,
                        implementation_time="short_term",
                        related_factors=[factor.factor_id],
                    )
                )

        return mitigations

    def _create_non_converged_result(
        self,
        assessment_id: str,
        pf_result: PowerFlowResult,
        start_time: float,
    ) -> RiskAssessmentResult:
        """Create result for non-converged power flow."""
        import time

        return RiskAssessmentResult(
            assessment_id=assessment_id,
            timestamp=datetime.now(),
            overall_risk_level=RiskLevel.CRITICAL,
            overall_risk_score=100.0,
            risk_factors=[
                RiskFactor(
                    factor_id="pf_non_convergent",
                    name="Power Flow Non-Convergent",
                    category=RiskCategory.STABILITY,
                    description="Base case power flow did not converge",
                    risk_level=RiskLevel.CRITICAL,
                    score=100.0,
                    weight=1.0,
                    current_value=pf_result.mismatch,
                    threshold_warning=0.001,
                    threshold_critical=0.01,
                    unit="pu",
                    recommendations=[
                        "Check network data for errors",
                        "Verify generator and load balance",
                        "Review slack bus specification",
                    ],
                )
            ],
            critical_risk_factors=1,
            power_flow_converged=False,
            is_n1_secure=False,
            computation_time_ms=(time.time() - start_time) * 1000,
            warnings=["Base case power flow did not converge - risk assessment limited"],
        )
