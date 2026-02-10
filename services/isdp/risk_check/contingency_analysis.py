"""
Contingency Analysis Module for ISDP Risk-Check Service.

Provides N-1 and N-2 contingency analysis with violation detection
for power system security assessment.
"""

import asyncio
import copy
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from enum import Enum
from typing import List, Optional

from pydantic import BaseModel, ConfigDict, Field

try:
    from .config import ContingencyConfig, PowerFlowConfig
except ImportError:  # pragma: no cover - fallback for direct module imports
    from config import ContingencyConfig, PowerFlowConfig  # type: ignore
from power_flow import (
    MockPowerFlowSolver,
    PowerFlowInput,
    PowerFlowResult,
)


class ContingencyType(str, Enum):
    """Type of contingency event."""

    LINE_OUTAGE = "line_outage"
    TRANSFORMER_OUTAGE = "transformer_outage"
    GENERATOR_OUTAGE = "generator_outage"
    BUS_OUTAGE = "bus_outage"
    DOUBLE_CIRCUIT_OUTAGE = "double_circuit_outage"


class ContingencySeverity(str, Enum):
    """Severity classification for contingency outcome."""

    NORMAL = "normal"  # No violations
    MARGINAL = "marginal"  # Minor violations, within margins
    SEVERE = "severe"  # Significant violations
    CRITICAL = "critical"  # System collapse or major violations


class ViolationType(str, Enum):
    """Type of security violation."""

    LOW_VOLTAGE = "low_voltage"
    HIGH_VOLTAGE = "high_voltage"
    OVERLOAD = "overload"
    ANGLE_DIFFERENCE = "angle_difference"
    ISLANDING = "islanding"
    LOSS_OF_SUPPLY = "loss_of_supply"
    NON_CONVERGENCE = "non_convergence"


class SecurityViolation(BaseModel):
    """Model for a security violation detected during contingency analysis."""

    model_config = ConfigDict(
        populate_by_name=True,
        use_enum_values=True,
    )

    violation_type: ViolationType = Field(
        ...,
        description="Type of security violation",
    )
    element_id: str = Field(
        ...,
        description="ID of the element with violation",
    )
    element_name: str = Field(
        default="",
        description="Name of the element with violation",
    )
    value: float = Field(
        ...,
        description="Actual value causing the violation",
    )
    limit: float = Field(
        ...,
        description="Limit that was violated",
    )
    violation_pct: float = Field(
        default=0.0,
        description="Percentage by which limit is violated",
    )
    unit: str = Field(
        default="",
        description="Unit of the value (pu, %, MW, etc.)",
    )
    description: str = Field(
        default="",
        description="Human-readable description of the violation",
    )


class ContingencyCase(BaseModel):
    """Model for a single contingency case."""

    model_config = ConfigDict(
        populate_by_name=True,
        use_enum_values=True,
    )

    case_id: str = Field(
        ...,
        description="Unique identifier for the contingency case",
    )
    name: str = Field(
        default="",
        description="Human-readable name for the contingency",
    )
    contingency_type: ContingencyType = Field(
        ...,
        description="Type of contingency",
    )
    outaged_elements: List[str] = Field(
        default_factory=list,
        description="List of element IDs that are outaged",
    )
    description: str = Field(
        default="",
        description="Description of the contingency scenario",
    )
    probability: float = Field(
        default=0.001,
        ge=0.0,
        le=1.0,
        description="Probability of this contingency occurring",
    )


class ContingencyResult(BaseModel):
    """Result of analyzing a single contingency case."""

    model_config = ConfigDict(
        populate_by_name=True,
        use_enum_values=True,
    )

    case_id: str = Field(
        ...,
        description="ID of the contingency case",
    )
    case_name: str = Field(
        default="",
        description="Name of the contingency case",
    )
    contingency_type: ContingencyType = Field(
        ...,
        description="Type of contingency",
    )
    outaged_elements: List[str] = Field(
        default_factory=list,
        description="List of outaged element IDs",
    )
    converged: bool = Field(
        default=False,
        description="Whether post-contingency power flow converged",
    )
    severity: ContingencySeverity = Field(
        default=ContingencySeverity.NORMAL,
        description="Severity classification of the contingency outcome",
    )
    violations: List[SecurityViolation] = Field(
        default_factory=list,
        description="List of security violations",
    )
    violation_count: int = Field(
        default=0,
        ge=0,
        description="Total number of violations",
    )
    worst_violation_pct: float = Field(
        default=0.0,
        description="Worst violation as percentage of limit",
    )

    # Post-contingency power flow summary
    min_voltage_pu: Optional[float] = Field(
        default=None,
        description="Minimum voltage after contingency",
    )
    max_voltage_pu: Optional[float] = Field(
        default=None,
        description="Maximum voltage after contingency",
    )
    max_loading_pct: Optional[float] = Field(
        default=None,
        description="Maximum line loading after contingency",
    )
    load_shed_mw: float = Field(
        default=0.0,
        ge=0.0,
        description="Amount of load shed in MW",
    )

    computation_time_ms: float = Field(
        default=0.0,
        ge=0.0,
        description="Time to analyze this contingency in milliseconds",
    )
    error_message: Optional[str] = Field(
        default=None,
        description="Error message if analysis failed",
    )


class ContingencyAnalysisResult(BaseModel):
    """Complete result of contingency analysis."""

    model_config = ConfigDict(
        populate_by_name=True,
        use_enum_values=True,
    )

    analysis_id: str = Field(
        ...,
        description="Unique identifier for this analysis",
    )
    timestamp: datetime = Field(
        default_factory=datetime.now,
        description="Timestamp of the analysis",
    )
    total_cases: int = Field(
        default=0,
        ge=0,
        description="Total number of contingency cases analyzed",
    )
    converged_cases: int = Field(
        default=0,
        ge=0,
        description="Number of cases that converged",
    )
    cases_with_violations: int = Field(
        default=0,
        ge=0,
        description="Number of cases with at least one violation",
    )
    critical_cases: int = Field(
        default=0,
        ge=0,
        description="Number of cases classified as critical",
    )
    severe_cases: int = Field(
        default=0,
        ge=0,
        description="Number of cases classified as severe",
    )

    results: List[ContingencyResult] = Field(
        default_factory=list,
        description="Results for each contingency case",
    )

    # Sorted summary lists
    worst_voltage_cases: List[str] = Field(
        default_factory=list,
        description="Case IDs sorted by worst voltage violation",
    )
    worst_loading_cases: List[str] = Field(
        default_factory=list,
        description="Case IDs sorted by worst loading violation",
    )
    non_convergent_cases: List[str] = Field(
        default_factory=list,
        description="Case IDs that did not converge",
    )

    total_computation_time_ms: float = Field(
        default=0.0,
        ge=0.0,
        description="Total analysis time in milliseconds",
    )
    is_n1_secure: bool = Field(
        default=False,
        description="Whether system is N-1 secure (no critical/severe cases)",
    )

    def get_result_by_case_id(self, case_id: str) -> Optional[ContingencyResult]:
        """Find a contingency result by case ID."""
        for result in self.results:
            if result.case_id == case_id:
                return result
        return None

    def get_results_by_severity(self, severity: ContingencySeverity) -> List[ContingencyResult]:
        """Get all results with a specific severity."""
        return [r for r in self.results if r.severity == severity]


class ContingencyAnalyzer:
    """
    Analyzer for N-1 and N-2 contingency analysis.

    Performs security assessment by simulating outages of system elements
    and checking for violations in the post-contingency state.
    """

    def __init__(
        self,
        config: Optional[ContingencyConfig] = None,
        power_flow_config: Optional[PowerFlowConfig] = None,
    ):
        """
        Initialize the contingency analyzer.

        Args:
            config: Contingency analysis configuration
            power_flow_config: Power flow solver configuration
        """
        self.config = config or ContingencyConfig()
        self.pf_config = power_flow_config or PowerFlowConfig()
        self.solver = MockPowerFlowSolver(self.pf_config)

        # Voltage and loading limits for violation detection
        self.min_voltage_pu = 0.90  # Emergency low voltage limit
        self.max_voltage_pu = 1.10  # Emergency high voltage limit
        self.warning_voltage_low = 0.95
        self.warning_voltage_high = 1.05
        self.max_loading_pct = 100.0  # Normal rating
        self.emergency_loading_pct = 120.0  # Short-term emergency rating

    def generate_n1_cases(self, base_case: PowerFlowInput) -> List[ContingencyCase]:
        """
        Generate N-1 contingency cases from base case.

        Args:
            base_case: Base power flow case

        Returns:
            List of contingency cases for each possible single outage
        """
        cases = []
        excluded = set(self.config.exclude_elements)

        # Line outages
        for i, line in enumerate(base_case.lines):
            line_id = line.get("id", f"line_{i}")
            if line_id in excluded:
                continue

            line_name = line.get("name", line_id)
            cases.append(
                ContingencyCase(
                    case_id=f"n1_line_{line_id}",
                    name=f"Outage of {line_name}",
                    contingency_type=ContingencyType.LINE_OUTAGE,
                    outaged_elements=[line_id],
                    description=f"Single line outage: {line_name}",
                )
            )

        # Transformer outages (treat as lines for simplicity)
        for i, transformer in enumerate(base_case.transformers):
            xfmr_id = transformer.get("id", f"xfmr_{i}")
            if xfmr_id in excluded:
                continue

            xfmr_name = transformer.get("name", xfmr_id)
            cases.append(
                ContingencyCase(
                    case_id=f"n1_xfmr_{xfmr_id}",
                    name=f"Outage of {xfmr_name}",
                    contingency_type=ContingencyType.TRANSFORMER_OUTAGE,
                    outaged_elements=[xfmr_id],
                    description=f"Single transformer outage: {xfmr_name}",
                )
            )

        # Generator outages
        for i, gen in enumerate(base_case.generators):
            gen_id = gen.get("id", f"gen_{i}")
            if gen_id in excluded:
                continue

            gen_name = gen.get("name", gen_id)
            cases.append(
                ContingencyCase(
                    case_id=f"n1_gen_{gen_id}",
                    name=f"Outage of {gen_name}",
                    contingency_type=ContingencyType.GENERATOR_OUTAGE,
                    outaged_elements=[gen_id],
                    description=f"Single generator outage: {gen_name}",
                )
            )

        # Limit number of cases if configured
        if self.config.max_contingencies > 0:
            cases = cases[: self.config.max_contingencies]

        return cases

    def analyze_n1(
        self,
        base_case: PowerFlowInput,
        base_result: Optional[PowerFlowResult] = None,
    ) -> ContingencyAnalysisResult:
        """
        Perform N-1 contingency analysis.

        Args:
            base_case: Base power flow case data
            base_result: Optional pre-computed base case result

        Returns:
            ContingencyAnalysisResult with all contingency outcomes
        """
        import time
        from uuid import uuid4

        start_time = time.time()
        analysis_id = f"n1_{uuid4().hex[:12]}"

        # Run base case if not provided
        if base_result is None:
            base_result = self.solver.calculate(base_case)

        if not base_result.converged:
            return ContingencyAnalysisResult(
                analysis_id=analysis_id,
                timestamp=datetime.now(),
                total_cases=0,
                is_n1_secure=False,
                total_computation_time_ms=(time.time() - start_time) * 1000,
            )

        # Generate contingency cases
        cases = self.generate_n1_cases(base_case)

        # Analyze each case
        results = []
        for case in cases:
            result = self._analyze_single_case(base_case, case, base_result)
            results.append(result)

        # Compile statistics
        converged_cases = sum(1 for r in results if r.converged)
        cases_with_violations = sum(1 for r in results if r.violation_count > 0)
        critical_cases = sum(1 for r in results if r.severity == ContingencySeverity.CRITICAL)
        severe_cases = sum(1 for r in results if r.severity == ContingencySeverity.SEVERE)

        # Sort cases by severity
        non_convergent = [r.case_id for r in results if not r.converged]
        worst_voltage = sorted(
            [r for r in results if r.min_voltage_pu is not None],
            key=lambda r: r.min_voltage_pu or 1.0,
        )
        worst_loading = sorted(
            [r for r in results if r.max_loading_pct is not None],
            key=lambda r: r.max_loading_pct or 0.0,
            reverse=True,
        )

        is_n1_secure = critical_cases == 0 and severe_cases == 0 and len(non_convergent) == 0

        total_time_ms = (time.time() - start_time) * 1000

        return ContingencyAnalysisResult(
            analysis_id=analysis_id,
            timestamp=datetime.now(),
            total_cases=len(cases),
            converged_cases=converged_cases,
            cases_with_violations=cases_with_violations,
            critical_cases=critical_cases,
            severe_cases=severe_cases,
            results=results,
            worst_voltage_cases=[r.case_id for r in worst_voltage[:10]],
            worst_loading_cases=[r.case_id for r in worst_loading[:10]],
            non_convergent_cases=non_convergent,
            total_computation_time_ms=total_time_ms,
            is_n1_secure=is_n1_secure,
        )

    async def analyze_n1_async(
        self,
        base_case: PowerFlowInput,
        base_result: Optional[PowerFlowResult] = None,
    ) -> ContingencyAnalysisResult:
        """
        Perform N-1 contingency analysis asynchronously.

        Uses a thread pool for parallel power flow calculations.

        Args:
            base_case: Base power flow case data
            base_result: Optional pre-computed base case result

        Returns:
            ContingencyAnalysisResult with all contingency outcomes
        """
        loop = asyncio.get_event_loop()
        with ThreadPoolExecutor(max_workers=self.config.parallel_workers) as executor:
            result = await loop.run_in_executor(
                executor, lambda: self.analyze_n1(base_case, base_result)
            )
        return result

    def _analyze_single_case(
        self,
        base_case: PowerFlowInput,
        contingency: ContingencyCase,
        base_result: PowerFlowResult,
    ) -> ContingencyResult:
        """
        Analyze a single contingency case.

        Args:
            base_case: Base power flow case
            contingency: Contingency case to analyze
            base_result: Base case power flow result

        Returns:
            ContingencyResult for this contingency
        """
        import time

        start_time = time.time()

        # Create modified case with outaged elements
        modified_case = self._apply_contingency(base_case, contingency)

        # Run power flow for contingency case
        try:
            pf_result = self.solver.calculate(modified_case)
        except Exception as e:
            return ContingencyResult(
                case_id=contingency.case_id,
                case_name=contingency.name,
                contingency_type=contingency.contingency_type,
                outaged_elements=contingency.outaged_elements,
                converged=False,
                severity=ContingencySeverity.CRITICAL,
                violation_count=1,
                violations=[
                    SecurityViolation(
                        violation_type=ViolationType.NON_CONVERGENCE,
                        element_id="system",
                        value=0,
                        limit=0,
                        description=f"Power flow failed: {str(e)}",
                    )
                ],
                computation_time_ms=(time.time() - start_time) * 1000,
                error_message=str(e),
            )

        # Detect violations
        violations = self._detect_violations(pf_result, base_result)

        # Classify severity
        severity = self._classify_severity(pf_result, violations)

        # Find worst violation
        worst_violation_pct = 0.0
        if violations:
            worst_violation_pct = max(v.violation_pct for v in violations)

        computation_time_ms = (time.time() - start_time) * 1000

        return ContingencyResult(
            case_id=contingency.case_id,
            case_name=contingency.name,
            contingency_type=contingency.contingency_type,
            outaged_elements=contingency.outaged_elements,
            converged=pf_result.converged,
            severity=severity,
            violations=violations,
            violation_count=len(violations),
            worst_violation_pct=worst_violation_pct,
            min_voltage_pu=pf_result.min_voltage_pu,
            max_voltage_pu=pf_result.max_voltage_pu,
            max_loading_pct=pf_result.max_line_loading_pct,
            computation_time_ms=computation_time_ms,
        )

    def _apply_contingency(
        self,
        base_case: PowerFlowInput,
        contingency: ContingencyCase,
    ) -> PowerFlowInput:
        """
        Create a modified power flow case with contingency applied.

        Args:
            base_case: Original power flow case
            contingency: Contingency to apply

        Returns:
            Modified PowerFlowInput with outaged elements
        """
        # Deep copy the base case
        modified = PowerFlowInput(
            network_id=f"{base_case.network_id}_ctg_{contingency.case_id}",
            buses=copy.deepcopy(base_case.buses),
            lines=[
                line
                for line in base_case.lines
                if line.get("id") not in contingency.outaged_elements
            ],
            transformers=[
                t for t in base_case.transformers if t.get("id") not in contingency.outaged_elements
            ],
            generators=[
                g for g in base_case.generators if g.get("id") not in contingency.outaged_elements
            ],
            loads=copy.deepcopy(base_case.loads),
            options=base_case.options,
        )
        return modified

    def _detect_violations(
        self,
        pf_result: PowerFlowResult,
        base_result: PowerFlowResult,
    ) -> List[SecurityViolation]:
        """
        Detect security violations in post-contingency state.

        Args:
            pf_result: Post-contingency power flow result
            base_result: Base case power flow result

        Returns:
            List of detected security violations
        """
        violations = []

        # Check for non-convergence
        if not pf_result.converged:
            violations.append(
                SecurityViolation(
                    violation_type=ViolationType.NON_CONVERGENCE,
                    element_id="system",
                    element_name="Power System",
                    value=pf_result.mismatch,
                    limit=self.pf_config.tolerance,
                    violation_pct=100.0,
                    unit="pu",
                    description="Post-contingency power flow did not converge",
                )
            )
            return violations

        # Check voltage violations
        for bus in pf_result.bus_results:
            if bus.voltage_pu < self.min_voltage_pu:
                violation_pct = ((self.min_voltage_pu - bus.voltage_pu) / self.min_voltage_pu) * 100
                violations.append(
                    SecurityViolation(
                        violation_type=ViolationType.LOW_VOLTAGE,
                        element_id=bus.bus_id,
                        element_name=bus.bus_name,
                        value=bus.voltage_pu,
                        limit=self.min_voltage_pu,
                        violation_pct=violation_pct,
                        unit="pu",
                        description=f"Low voltage at {bus.bus_name}: {bus.voltage_pu:.4f} pu < {self.min_voltage_pu} pu",
                    )
                )
            elif bus.voltage_pu > self.max_voltage_pu:
                violation_pct = ((bus.voltage_pu - self.max_voltage_pu) / self.max_voltage_pu) * 100
                violations.append(
                    SecurityViolation(
                        violation_type=ViolationType.HIGH_VOLTAGE,
                        element_id=bus.bus_id,
                        element_name=bus.bus_name,
                        value=bus.voltage_pu,
                        limit=self.max_voltage_pu,
                        violation_pct=violation_pct,
                        unit="pu",
                        description=f"High voltage at {bus.bus_name}: {bus.voltage_pu:.4f} pu > {self.max_voltage_pu} pu",
                    )
                )

        # Check loading violations
        for line in pf_result.line_results:
            if line.loading_pct > self.max_loading_pct:
                violation_pct = (
                    (line.loading_pct - self.max_loading_pct) / self.max_loading_pct
                ) * 100
                violations.append(
                    SecurityViolation(
                        violation_type=ViolationType.OVERLOAD,
                        element_id=line.line_id,
                        element_name=line.line_name,
                        value=line.loading_pct,
                        limit=self.max_loading_pct,
                        violation_pct=violation_pct,
                        unit="%",
                        description=f"Overload on {line.line_name}: {line.loading_pct:.1f}% > {self.max_loading_pct}%",
                    )
                )

        return violations

    def _classify_severity(
        self,
        pf_result: PowerFlowResult,
        violations: List[SecurityViolation],
    ) -> ContingencySeverity:
        """
        Classify the severity of a contingency outcome.

        Args:
            pf_result: Post-contingency power flow result
            violations: List of detected violations

        Returns:
            Severity classification
        """
        if not pf_result.converged:
            return ContingencySeverity.CRITICAL

        if not violations:
            return ContingencySeverity.NORMAL

        # Count by violation type and severity
        has_emergency_overload = any(
            v.violation_type == ViolationType.OVERLOAD and v.value > self.emergency_loading_pct
            for v in violations
        )
        has_critical_voltage = any(
            (v.violation_type == ViolationType.LOW_VOLTAGE and v.value < 0.85)
            or (v.violation_type == ViolationType.HIGH_VOLTAGE and v.value > 1.15)
            for v in violations
        )

        if has_emergency_overload or has_critical_voltage:
            return ContingencySeverity.CRITICAL

        # Check for severe conditions
        severe_overloads = sum(
            1
            for v in violations
            if v.violation_type == ViolationType.OVERLOAD and v.violation_pct > 10
        )
        severe_voltages = sum(
            1
            for v in violations
            if v.violation_type in (ViolationType.LOW_VOLTAGE, ViolationType.HIGH_VOLTAGE)
            and v.violation_pct > 5
        )

        if severe_overloads > 0 or severe_voltages > 2:
            return ContingencySeverity.SEVERE

        # Minor violations
        if len(violations) > 0:
            return ContingencySeverity.MARGINAL

        return ContingencySeverity.NORMAL
