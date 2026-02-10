"""
Safety Verification Module for ISDP Risk-Check Service.

Provides rule-based safety verification with support for voltage, current,
and stability rules with violation reporting.
"""

from abc import ABC, abstractmethod
from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, ConfigDict, Field

try:
    from .config import RiskConfig
except ImportError:  # pragma: no cover - fallback for direct module imports
    from config import RiskConfig  # type: ignore

try:
    from .power_flow import PowerFlowResult
except ImportError:  # pragma: no cover - fallback for direct module imports
    from power_flow import PowerFlowResult  # type: ignore


class SafetyRuleType(str, Enum):
    """Type of safety rule."""

    VOLTAGE = "voltage"
    CURRENT = "current"
    LOADING = "loading"
    STABILITY = "stability"
    THERMAL = "thermal"
    GENERATION = "generation"
    CUSTOM = "custom"


class SafetySeverity(str, Enum):
    """Severity of safety violation."""

    INFO = "info"  # Informational, no action required
    WARNING = "warning"  # Warning, monitoring recommended
    VIOLATION = "violation"  # Safety limit violated
    CRITICAL = "critical"  # Critical safety issue


class SafetyViolation(BaseModel):
    """Model for a safety rule violation."""

    model_config = ConfigDict(
        populate_by_name=True,
        use_enum_values=True,
    )

    violation_id: str = Field(
        ...,
        description="Unique identifier for the violation",
    )
    rule_id: str = Field(
        ...,
        description="ID of the rule that was violated",
    )
    rule_name: str = Field(
        ...,
        description="Name of the violated rule",
    )
    rule_type: SafetyRuleType = Field(
        ...,
        description="Type of safety rule",
    )
    severity: SafetySeverity = Field(
        default=SafetySeverity.VIOLATION,
        description="Severity of the violation",
    )
    element_id: str = Field(
        ...,
        description="ID of the affected element",
    )
    element_name: str = Field(
        default="",
        description="Name of the affected element",
    )
    element_type: str = Field(
        default="",
        description="Type of the affected element (bus, line, generator)",
    )
    measured_value: float = Field(
        ...,
        description="Measured/calculated value that caused the violation",
    )
    limit_value: float = Field(
        ...,
        description="Limit value that was exceeded",
    )
    unit: str = Field(
        default="",
        description="Unit of measurement",
    )
    deviation_pct: float = Field(
        default=0.0,
        description="Percentage deviation from limit",
    )
    message: str = Field(
        default="",
        description="Human-readable violation message",
    )
    timestamp: datetime = Field(
        default_factory=datetime.now,
        description="Time when violation was detected",
    )
    metadata: Dict[str, Any] = Field(
        default_factory=dict,
        description="Additional metadata about the violation",
    )


class SafetyCheckResult(BaseModel):
    """Result of a safety rule check."""

    model_config = ConfigDict(
        populate_by_name=True,
        use_enum_values=True,
    )

    rule_id: str = Field(..., description="ID of the rule")
    rule_name: str = Field(..., description="Name of the rule")
    rule_type: SafetyRuleType = Field(..., description="Type of the rule")
    passed: bool = Field(default=True, description="Whether the check passed")
    violations: List[SafetyViolation] = Field(
        default_factory=list,
        description="List of violations found",
    )
    elements_checked: int = Field(
        default=0,
        ge=0,
        description="Number of elements checked",
    )
    elements_passed: int = Field(
        default=0,
        ge=0,
        description="Number of elements that passed",
    )
    check_time_ms: float = Field(
        default=0.0,
        ge=0.0,
        description="Time taken for check in milliseconds",
    )


class SafetyRule(ABC):
    """
    Abstract base class for safety rules.

    All safety rules should inherit from this class and implement
    the check() method.
    """

    def __init__(
        self,
        rule_id: str,
        rule_name: str,
        rule_type: SafetyRuleType,
        enabled: bool = True,
    ):
        """
        Initialize the safety rule.

        Args:
            rule_id: Unique identifier for the rule
            rule_name: Human-readable name
            rule_type: Type of safety rule
            enabled: Whether the rule is enabled
        """
        self.rule_id = rule_id
        self.rule_name = rule_name
        self.rule_type = rule_type
        self.enabled = enabled

    @abstractmethod
    def check(self, power_flow_result: PowerFlowResult) -> SafetyCheckResult:
        """
        Check the safety rule against power flow results.

        Args:
            power_flow_result: Power flow calculation result

        Returns:
            SafetyCheckResult with violations if any
        """
        pass

    def _create_violation(
        self,
        element_id: str,
        element_name: str,
        element_type: str,
        measured_value: float,
        limit_value: float,
        unit: str,
        severity: SafetySeverity = SafetySeverity.VIOLATION,
        message: str = "",
        metadata: Optional[Dict[str, Any]] = None,
    ) -> SafetyViolation:
        """Create a safety violation object."""
        from uuid import uuid4

        deviation_pct = 0.0
        if limit_value != 0:
            deviation_pct = abs(measured_value - limit_value) / abs(limit_value) * 100

        if not message:
            message = (
                f"{self.rule_name}: {element_name} has {measured_value:.4f} {unit}, "
                f"limit is {limit_value:.4f} {unit}"
            )

        return SafetyViolation(
            violation_id=f"v_{uuid4().hex[:8]}",
            rule_id=self.rule_id,
            rule_name=self.rule_name,
            rule_type=self.rule_type,
            severity=severity,
            element_id=element_id,
            element_name=element_name,
            element_type=element_type,
            measured_value=measured_value,
            limit_value=limit_value,
            unit=unit,
            deviation_pct=deviation_pct,
            message=message,
            metadata=metadata or {},
        )


class VoltageRule(SafetyRule):
    """Safety rule for voltage limits."""

    def __init__(
        self,
        min_voltage_pu: float = 0.90,
        max_voltage_pu: float = 1.10,
        warning_low_pu: float = 0.95,
        warning_high_pu: float = 1.05,
        enabled: bool = True,
    ):
        """
        Initialize voltage rule.

        Args:
            min_voltage_pu: Minimum voltage limit in per-unit
            max_voltage_pu: Maximum voltage limit in per-unit
            warning_low_pu: Warning threshold for low voltage
            warning_high_pu: Warning threshold for high voltage
            enabled: Whether the rule is enabled
        """
        super().__init__(
            rule_id="voltage_limits",
            rule_name="Voltage Limits",
            rule_type=SafetyRuleType.VOLTAGE,
            enabled=enabled,
        )
        self.min_voltage_pu = min_voltage_pu
        self.max_voltage_pu = max_voltage_pu
        self.warning_low_pu = warning_low_pu
        self.warning_high_pu = warning_high_pu

    def check(self, power_flow_result: PowerFlowResult) -> SafetyCheckResult:
        """Check voltage limits on all buses."""
        import time

        start_time = time.time()
        violations = []
        elements_checked = len(power_flow_result.bus_results)
        elements_passed = 0

        for bus in power_flow_result.bus_results:
            violation_found = False

            # Check for critical low voltage
            if bus.voltage_pu < self.min_voltage_pu:
                violations.append(
                    self._create_violation(
                        element_id=bus.bus_id,
                        element_name=bus.bus_name,
                        element_type="bus",
                        measured_value=bus.voltage_pu,
                        limit_value=self.min_voltage_pu,
                        unit="pu",
                        severity=(
                            SafetySeverity.CRITICAL
                            if bus.voltage_pu < 0.85
                            else SafetySeverity.VIOLATION
                        ),
                        message=f"Low voltage at {bus.bus_name}: {bus.voltage_pu:.4f} pu < {self.min_voltage_pu} pu",
                        metadata={"voltage_kv": bus.voltage_kv, "base_kv": bus.base_kv},
                    )
                )
                violation_found = True

            # Check for critical high voltage
            elif bus.voltage_pu > self.max_voltage_pu:
                violations.append(
                    self._create_violation(
                        element_id=bus.bus_id,
                        element_name=bus.bus_name,
                        element_type="bus",
                        measured_value=bus.voltage_pu,
                        limit_value=self.max_voltage_pu,
                        unit="pu",
                        severity=(
                            SafetySeverity.CRITICAL
                            if bus.voltage_pu > 1.15
                            else SafetySeverity.VIOLATION
                        ),
                        message=f"High voltage at {bus.bus_name}: {bus.voltage_pu:.4f} pu > {self.max_voltage_pu} pu",
                        metadata={"voltage_kv": bus.voltage_kv, "base_kv": bus.base_kv},
                    )
                )
                violation_found = True

            # Check for warnings
            elif bus.voltage_pu < self.warning_low_pu:
                violations.append(
                    self._create_violation(
                        element_id=bus.bus_id,
                        element_name=bus.bus_name,
                        element_type="bus",
                        measured_value=bus.voltage_pu,
                        limit_value=self.warning_low_pu,
                        unit="pu",
                        severity=SafetySeverity.WARNING,
                        message=f"Low voltage warning at {bus.bus_name}: {bus.voltage_pu:.4f} pu",
                    )
                )
                violation_found = True

            elif bus.voltage_pu > self.warning_high_pu:
                violations.append(
                    self._create_violation(
                        element_id=bus.bus_id,
                        element_name=bus.bus_name,
                        element_type="bus",
                        measured_value=bus.voltage_pu,
                        limit_value=self.warning_high_pu,
                        unit="pu",
                        severity=SafetySeverity.WARNING,
                        message=f"High voltage warning at {bus.bus_name}: {bus.voltage_pu:.4f} pu",
                    )
                )
                violation_found = True

            if not violation_found:
                elements_passed += 1

        check_time_ms = (time.time() - start_time) * 1000

        return SafetyCheckResult(
            rule_id=self.rule_id,
            rule_name=self.rule_name,
            rule_type=self.rule_type,
            passed=len(
                [
                    v
                    for v in violations
                    if v.severity in (SafetySeverity.VIOLATION, SafetySeverity.CRITICAL)
                ]
            )
            == 0,
            violations=violations,
            elements_checked=elements_checked,
            elements_passed=elements_passed,
            check_time_ms=check_time_ms,
        )


class CurrentRule(SafetyRule):
    """Safety rule for current/loading limits."""

    def __init__(
        self,
        max_loading_pct: float = 100.0,
        warning_loading_pct: float = 90.0,
        emergency_loading_pct: float = 120.0,
        enabled: bool = True,
    ):
        """
        Initialize current/loading rule.

        Args:
            max_loading_pct: Maximum normal loading percentage
            warning_loading_pct: Warning threshold percentage
            emergency_loading_pct: Emergency/critical threshold percentage
            enabled: Whether the rule is enabled
        """
        super().__init__(
            rule_id="current_limits",
            rule_name="Current/Loading Limits",
            rule_type=SafetyRuleType.CURRENT,
            enabled=enabled,
        )
        self.max_loading_pct = max_loading_pct
        self.warning_loading_pct = warning_loading_pct
        self.emergency_loading_pct = emergency_loading_pct

    def check(self, power_flow_result: PowerFlowResult) -> SafetyCheckResult:
        """Check loading limits on all lines."""
        import time

        start_time = time.time()
        violations = []
        elements_checked = sum(1 for line in power_flow_result.line_results if line.in_service)
        elements_passed = 0

        for line in power_flow_result.line_results:
            if not line.in_service:
                continue

            violation_found = False

            # Check for emergency overload
            if line.loading_pct > self.emergency_loading_pct:
                violations.append(
                    self._create_violation(
                        element_id=line.line_id,
                        element_name=line.line_name,
                        element_type="line",
                        measured_value=line.loading_pct,
                        limit_value=self.emergency_loading_pct,
                        unit="%",
                        severity=SafetySeverity.CRITICAL,
                        message=f"Emergency overload on {line.line_name}: {line.loading_pct:.1f}% > {self.emergency_loading_pct}%",
                        metadata={
                            "current_from_ka": line.current_from_ka,
                            "rating_mva": line.rating_mva,
                            "p_from_mw": line.p_from_mw,
                        },
                    )
                )
                violation_found = True

            # Check for overload
            elif line.loading_pct > self.max_loading_pct:
                violations.append(
                    self._create_violation(
                        element_id=line.line_id,
                        element_name=line.line_name,
                        element_type="line",
                        measured_value=line.loading_pct,
                        limit_value=self.max_loading_pct,
                        unit="%",
                        severity=SafetySeverity.VIOLATION,
                        message=f"Overload on {line.line_name}: {line.loading_pct:.1f}% > {self.max_loading_pct}%",
                        metadata={
                            "current_from_ka": line.current_from_ka,
                            "rating_mva": line.rating_mva,
                        },
                    )
                )
                violation_found = True

            # Check for warning
            elif line.loading_pct > self.warning_loading_pct:
                violations.append(
                    self._create_violation(
                        element_id=line.line_id,
                        element_name=line.line_name,
                        element_type="line",
                        measured_value=line.loading_pct,
                        limit_value=self.warning_loading_pct,
                        unit="%",
                        severity=SafetySeverity.WARNING,
                        message=f"High loading on {line.line_name}: {line.loading_pct:.1f}%",
                    )
                )
                violation_found = True

            if not violation_found:
                elements_passed += 1

        check_time_ms = (time.time() - start_time) * 1000

        return SafetyCheckResult(
            rule_id=self.rule_id,
            rule_name=self.rule_name,
            rule_type=self.rule_type,
            passed=len(
                [
                    v
                    for v in violations
                    if v.severity in (SafetySeverity.VIOLATION, SafetySeverity.CRITICAL)
                ]
            )
            == 0,
            violations=violations,
            elements_checked=elements_checked,
            elements_passed=elements_passed,
            check_time_ms=check_time_ms,
        )


class StabilityRule(SafetyRule):
    """Safety rule for stability-related limits."""

    def __init__(
        self,
        max_angle_diff_deg: float = 30.0,
        critical_angle_diff_deg: float = 45.0,
        max_q_limit_ratio: float = 0.5,
        enabled: bool = True,
    ):
        """
        Initialize stability rule.

        Args:
            max_angle_diff_deg: Maximum voltage angle difference between buses
            critical_angle_diff_deg: Critical angle difference threshold
            max_q_limit_ratio: Maximum ratio of generators at Q limits
            enabled: Whether the rule is enabled
        """
        super().__init__(
            rule_id="stability_limits",
            rule_name="Stability Limits",
            rule_type=SafetyRuleType.STABILITY,
            enabled=enabled,
        )
        self.max_angle_diff_deg = max_angle_diff_deg
        self.critical_angle_diff_deg = critical_angle_diff_deg
        self.max_q_limit_ratio = max_q_limit_ratio

    def check(self, power_flow_result: PowerFlowResult) -> SafetyCheckResult:
        """Check stability-related limits."""
        import time

        start_time = time.time()
        violations = []
        elements_checked = 0
        elements_passed = 0

        # Check voltage angle differences
        if len(power_flow_result.bus_results) >= 2:
            angles = [
                (bus.bus_id, bus.bus_name, bus.voltage_angle_deg)
                for bus in power_flow_result.bus_results
            ]
            min_angle_bus = min(angles, key=lambda x: x[2])
            max_angle_bus = max(angles, key=lambda x: x[2])
            angle_diff = max_angle_bus[2] - min_angle_bus[2]

            elements_checked += 1

            if angle_diff > self.critical_angle_diff_deg:
                violations.append(
                    self._create_violation(
                        element_id="system_angle",
                        element_name="System Angle Difference",
                        element_type="system",
                        measured_value=angle_diff,
                        limit_value=self.critical_angle_diff_deg,
                        unit="degrees",
                        severity=SafetySeverity.CRITICAL,
                        message=f"Critical angle difference: {angle_diff:.1f} deg between {max_angle_bus[1]} and {min_angle_bus[1]}",
                        metadata={
                            "max_angle_bus": max_angle_bus[0],
                            "min_angle_bus": min_angle_bus[0],
                        },
                    )
                )
            elif angle_diff > self.max_angle_diff_deg:
                violations.append(
                    self._create_violation(
                        element_id="system_angle",
                        element_name="System Angle Difference",
                        element_type="system",
                        measured_value=angle_diff,
                        limit_value=self.max_angle_diff_deg,
                        unit="degrees",
                        severity=SafetySeverity.WARNING,
                        message=f"Large angle difference: {angle_diff:.1f} deg",
                    )
                )
            else:
                elements_passed += 1

        # Check generator Q limits
        in_service_gens = [g for g in power_flow_result.generator_results if g.in_service]
        if in_service_gens:
            gens_at_limit = [g for g in in_service_gens if g.at_q_limit]
            q_limit_ratio = len(gens_at_limit) / len(in_service_gens)

            elements_checked += 1

            if q_limit_ratio > self.max_q_limit_ratio:
                violations.append(
                    self._create_violation(
                        element_id="gen_q_limits",
                        element_name="Generator Q Limits",
                        element_type="system",
                        measured_value=q_limit_ratio * 100,
                        limit_value=self.max_q_limit_ratio * 100,
                        unit="%",
                        severity=(
                            SafetySeverity.WARNING
                            if q_limit_ratio < 0.75
                            else SafetySeverity.VIOLATION
                        ),
                        message=f"{len(gens_at_limit)} of {len(in_service_gens)} generators at Q limits ({q_limit_ratio*100:.0f}%)",
                        metadata={
                            "gens_at_limit": [g.gen_id for g in gens_at_limit],
                        },
                    )
                )
            else:
                elements_passed += 1

        check_time_ms = (time.time() - start_time) * 1000

        return SafetyCheckResult(
            rule_id=self.rule_id,
            rule_name=self.rule_name,
            rule_type=self.rule_type,
            passed=len(
                [
                    v
                    for v in violations
                    if v.severity in (SafetySeverity.VIOLATION, SafetySeverity.CRITICAL)
                ]
            )
            == 0,
            violations=violations,
            elements_checked=elements_checked,
            elements_passed=elements_passed,
            check_time_ms=check_time_ms,
        )


class GenerationRule(SafetyRule):
    """Safety rule for generation limits and reserves."""

    def __init__(
        self,
        min_reserve_pct: float = 10.0,
        max_gen_loading_pct: float = 95.0,
        enabled: bool = True,
    ):
        """
        Initialize generation rule.

        Args:
            min_reserve_pct: Minimum spinning reserve percentage
            max_gen_loading_pct: Maximum generator loading percentage
            enabled: Whether the rule is enabled
        """
        super().__init__(
            rule_id="generation_limits",
            rule_name="Generation Limits",
            rule_type=SafetyRuleType.GENERATION,
            enabled=enabled,
        )
        self.min_reserve_pct = min_reserve_pct
        self.max_gen_loading_pct = max_gen_loading_pct

    def check(self, power_flow_result: PowerFlowResult) -> SafetyCheckResult:
        """Check generation limits and reserves."""
        import time

        start_time = time.time()
        violations = []
        elements_checked = 0
        elements_passed = 0

        in_service_gens = [g for g in power_flow_result.generator_results if g.in_service]

        # Check individual generator loading
        for gen in in_service_gens:
            if gen.p_max_mw <= 0:
                continue

            elements_checked += 1
            loading_pct = (gen.p_mw / gen.p_max_mw) * 100

            if loading_pct > self.max_gen_loading_pct:
                violations.append(
                    self._create_violation(
                        element_id=gen.gen_id,
                        element_name=gen.gen_name,
                        element_type="generator",
                        measured_value=loading_pct,
                        limit_value=self.max_gen_loading_pct,
                        unit="%",
                        severity=SafetySeverity.WARNING,
                        message=f"High generator loading: {gen.gen_name} at {loading_pct:.1f}%",
                        metadata={
                            "p_mw": gen.p_mw,
                            "p_max_mw": gen.p_max_mw,
                        },
                    )
                )
            else:
                elements_passed += 1

        # Check system reserve
        if in_service_gens:
            total_capacity = sum(g.p_max_mw for g in in_service_gens)
            total_generation = sum(g.p_mw for g in in_service_gens)
            reserve_pct = (
                ((total_capacity - total_generation) / total_capacity * 100)
                if total_capacity > 0
                else 0
            )

            elements_checked += 1

            if reserve_pct < self.min_reserve_pct:
                violations.append(
                    self._create_violation(
                        element_id="system_reserve",
                        element_name="System Reserve",
                        element_type="system",
                        measured_value=reserve_pct,
                        limit_value=self.min_reserve_pct,
                        unit="%",
                        severity=(
                            SafetySeverity.VIOLATION if reserve_pct < 5 else SafetySeverity.WARNING
                        ),
                        message=f"Low spinning reserve: {reserve_pct:.1f}% < {self.min_reserve_pct}%",
                        metadata={
                            "total_capacity_mw": total_capacity,
                            "total_generation_mw": total_generation,
                            "reserve_mw": total_capacity - total_generation,
                        },
                    )
                )
            else:
                elements_passed += 1

        check_time_ms = (time.time() - start_time) * 1000

        return SafetyCheckResult(
            rule_id=self.rule_id,
            rule_name=self.rule_name,
            rule_type=self.rule_type,
            passed=len(
                [
                    v
                    for v in violations
                    if v.severity in (SafetySeverity.VIOLATION, SafetySeverity.CRITICAL)
                ]
            )
            == 0,
            violations=violations,
            elements_checked=elements_checked,
            elements_passed=elements_passed,
            check_time_ms=check_time_ms,
        )


class SafetyCheckReport(BaseModel):
    """Complete safety check report."""

    model_config = ConfigDict(
        populate_by_name=True,
        use_enum_values=True,
    )

    report_id: str = Field(..., description="Unique identifier for the report")
    timestamp: datetime = Field(
        default_factory=datetime.now,
        description="Timestamp of the safety check",
    )
    overall_passed: bool = Field(
        default=True,
        description="Whether all safety checks passed",
    )
    total_rules_checked: int = Field(
        default=0,
        ge=0,
        description="Total number of rules checked",
    )
    rules_passed: int = Field(
        default=0,
        ge=0,
        description="Number of rules that passed",
    )
    total_violations: int = Field(
        default=0,
        ge=0,
        description="Total number of violations found",
    )
    critical_violations: int = Field(
        default=0,
        ge=0,
        description="Number of critical violations",
    )
    warning_count: int = Field(
        default=0,
        ge=0,
        description="Number of warnings",
    )

    check_results: List[SafetyCheckResult] = Field(
        default_factory=list,
        description="Results from each safety rule check",
    )
    all_violations: List[SafetyViolation] = Field(
        default_factory=list,
        description="All violations across all rules",
    )

    total_check_time_ms: float = Field(
        default=0.0,
        ge=0.0,
        description="Total time for all checks in milliseconds",
    )

    def get_violations_by_severity(self, severity: SafetySeverity) -> List[SafetyViolation]:
        """Get all violations of a specific severity."""
        return [v for v in self.all_violations if v.severity == severity]

    def get_violations_by_element(self, element_id: str) -> List[SafetyViolation]:
        """Get all violations for a specific element."""
        return [v for v in self.all_violations if v.element_id == element_id]


class SafetyChecker:
    """
    Safety checker that runs multiple safety rules.

    Aggregates results from all configured safety rules into
    a comprehensive safety report.
    """

    def __init__(self, config: Optional[RiskConfig] = None):
        """
        Initialize the safety checker.

        Args:
            config: Risk configuration for thresholds
        """
        self.config = config or RiskConfig()
        self.rules: List[SafetyRule] = []
        self._initialize_default_rules()

    def _initialize_default_rules(self) -> None:
        """Initialize default safety rules from configuration."""
        vt = self.config.voltage_thresholds
        lt = self.config.loading_thresholds
        st = self.config.stability_thresholds

        self.rules = [
            VoltageRule(
                min_voltage_pu=vt.critical_low_voltage_pu,
                max_voltage_pu=vt.critical_high_voltage_pu,
                warning_low_pu=vt.min_voltage_pu,
                warning_high_pu=vt.max_voltage_pu,
            ),
            CurrentRule(
                max_loading_pct=lt.critical_loading_pct,
                warning_loading_pct=lt.warning_loading_pct,
                emergency_loading_pct=lt.emergency_loading_pct,
            ),
            StabilityRule(
                max_angle_diff_deg=st.max_angle_difference_deg,
            ),
            GenerationRule(),
        ]

    def add_rule(self, rule: SafetyRule) -> None:
        """Add a safety rule to the checker."""
        self.rules.append(rule)

    def remove_rule(self, rule_id: str) -> bool:
        """Remove a safety rule by ID. Returns True if found and removed."""
        for i, rule in enumerate(self.rules):
            if rule.rule_id == rule_id:
                del self.rules[i]
                return True
        return False

    def check_all(self, power_flow_result: PowerFlowResult) -> SafetyCheckReport:
        """
        Run all safety checks on the power flow result.

        Args:
            power_flow_result: Power flow calculation result

        Returns:
            SafetyCheckReport with all results and violations
        """
        import time
        from uuid import uuid4

        start_time = time.time()
        report_id = f"safety_{uuid4().hex[:12]}"

        check_results = []
        all_violations = []

        # Run each enabled rule
        for rule in self.rules:
            if not rule.enabled:
                continue

            result = rule.check(power_flow_result)
            check_results.append(result)
            all_violations.extend(result.violations)

        # Compile statistics
        total_rules = len(check_results)
        rules_passed = sum(1 for r in check_results if r.passed)
        total_violations = len(all_violations)
        critical_violations = sum(
            1 for v in all_violations if v.severity == SafetySeverity.CRITICAL
        )
        warning_count = sum(1 for v in all_violations if v.severity == SafetySeverity.WARNING)

        overall_passed = all(r.passed for r in check_results)

        total_check_time_ms = (time.time() - start_time) * 1000

        return SafetyCheckReport(
            report_id=report_id,
            timestamp=datetime.now(),
            overall_passed=overall_passed,
            total_rules_checked=total_rules,
            rules_passed=rules_passed,
            total_violations=total_violations,
            critical_violations=critical_violations,
            warning_count=warning_count,
            check_results=check_results,
            all_violations=all_violations,
            total_check_time_ms=total_check_time_ms,
        )

    def check_single_rule(
        self,
        rule_id: str,
        power_flow_result: PowerFlowResult,
    ) -> Optional[SafetyCheckResult]:
        """
        Run a single safety rule check.

        Args:
            rule_id: ID of the rule to check
            power_flow_result: Power flow calculation result

        Returns:
            SafetyCheckResult or None if rule not found
        """
        for rule in self.rules:
            if rule.rule_id == rule_id and rule.enabled:
                return rule.check(power_flow_result)
        return None

    def get_rule_ids(self) -> List[str]:
        """Get list of all rule IDs."""
        return [rule.rule_id for rule in self.rules]

    def get_enabled_rules(self) -> List[SafetyRule]:
        """Get list of enabled rules."""
        return [rule for rule in self.rules if rule.enabled]
