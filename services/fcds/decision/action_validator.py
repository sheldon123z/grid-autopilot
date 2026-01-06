"""
Action Validation for Grid Operations

Validates safety, sequencing, and resource constraints for grid actions.
"""

from abc import ABC, abstractmethod
from enum import Enum
from typing import Any

from pydantic import BaseModel, Field

from .environment import Action, GridState, OperationType


class ViolationType(str, Enum):
    """Types of validation violations."""

    SAFETY = "safety"  # Safety constraint violation
    SEQUENCE = "sequence"  # Operation sequence violation
    RESOURCE = "resource"  # Resource constraint violation
    TOPOLOGY = "topology"  # Topology constraint violation
    TIMING = "timing"  # Timing constraint violation


class Violation(BaseModel):
    """Validation violation record."""

    violation_type: ViolationType
    rule_name: str = Field(description="Name of violated rule")
    severity: str = Field(default="high", description="Violation severity (high/medium/low)")
    message: str = Field(description="Human-readable violation message")
    action_id: str | None = Field(default=None, description="Action that caused violation")
    details: dict[str, Any] = Field(default_factory=dict, description="Additional details")


class ValidationResult(BaseModel):
    """Result of action validation."""

    valid: bool = Field(description="Whether all actions are valid")
    violations: list[Violation] = Field(default_factory=list, description="List of violations")
    warnings: list[str] = Field(default_factory=list, description="Non-critical warnings")
    metadata: dict[str, Any] = Field(default_factory=dict, description="Additional metadata")

    def add_violation(
        self,
        violation_type: ViolationType,
        rule_name: str,
        message: str,
        severity: str = "high",
        action_id: str | None = None,
        **details: Any
    ) -> None:
        """Add a violation to the result."""
        self.violations.append(
            Violation(
                violation_type=violation_type,
                rule_name=rule_name,
                severity=severity,
                message=message,
                action_id=action_id,
                details=details
            )
        )
        self.valid = False

    def add_warning(self, message: str) -> None:
        """Add a warning to the result."""
        self.warnings.append(message)


class ValidationRule(ABC):
    """Base class for validation rules."""

    def __init__(self, name: str, enabled: bool = True):
        """Initialize validation rule.

        Args:
            name: Rule name
            enabled: Whether rule is enabled
        """
        self.name = name
        self.enabled = enabled

    @abstractmethod
    def validate(
        self,
        actions: list[Action],
        state: GridState,
        result: ValidationResult
    ) -> None:
        """Validate actions against this rule.

        Args:
            actions: Actions to validate
            state: Current grid state
            result: Validation result to update
        """
        pass


class SafetyRule(ValidationRule):
    """Safety constraint validation rules."""

    def validate(
        self,
        actions: list[Action],
        state: GridState,
        result: ValidationResult
    ) -> None:
        """Validate safety constraints."""
        if not self.enabled:
            return

        # Rule 1: Cannot close breaker if fault not isolated
        if state.fault_location and state.fault_location not in state.isolated_elements:
            for action in actions:
                if action.operation_type == OperationType.CLOSE_BREAKER:
                    result.add_violation(
                        violation_type=ViolationType.SAFETY,
                        rule_name=f"{self.name}.fault_isolation",
                        message=f"Cannot close breaker {action.target_element} while fault at {state.fault_location} is not isolated",
                        action_id=action.target_element,
                        fault_location=state.fault_location
                    )

        # Rule 2: Voltage limits
        for i, voltage in enumerate(state.bus_voltages):
            if voltage < 0.9 or voltage > 1.1:
                result.add_violation(
                    violation_type=ViolationType.SAFETY,
                    rule_name=f"{self.name}.voltage_limits",
                    message=f"Bus {i} voltage {voltage:.3f} p.u. exceeds safe limits [0.9, 1.1]",
                    bus_id=i,
                    voltage=voltage
                )

        # Rule 3: Cannot operate on faulty equipment
        for action in actions:
            if state.fault_location and action.target_element in state.fault_location:
                result.add_violation(
                    violation_type=ViolationType.SAFETY,
                    rule_name=f"{self.name}.faulty_equipment",
                    message=f"Cannot operate on faulty equipment {action.target_element}",
                    action_id=action.target_element
                )


class SequenceRule(ValidationRule):
    """Operation sequence validation rules."""

    def validate(
        self,
        actions: list[Action],
        state: GridState,
        result: ValidationResult
    ) -> None:
        """Validate operation sequences."""
        if not self.enabled:
            return

        # Rule 1: Cannot close and open same breaker in same step
        breaker_ops = {}
        for action in actions:
            if action.operation_type in [OperationType.OPEN_BREAKER, OperationType.CLOSE_BREAKER]:
                if action.target_element in breaker_ops:
                    result.add_violation(
                        violation_type=ViolationType.SEQUENCE,
                        rule_name=f"{self.name}.conflicting_operations",
                        message=f"Conflicting operations on breaker {action.target_element} in same step",
                        action_id=action.target_element
                    )
                breaker_ops[action.target_element] = action.operation_type

        # Rule 2: Load transfer requires source and target
        for action in actions:
            if action.operation_type == OperationType.TRANSFER_LOAD:
                if "target_bus" not in action.parameters:
                    result.add_violation(
                        violation_type=ViolationType.SEQUENCE,
                        rule_name=f"{self.name}.load_transfer_target",
                        message=f"Load transfer action missing target_bus parameter",
                        action_id=action.target_element
                    )

        # Rule 3: Bus switching requires preparation
        for action in actions:
            if action.operation_type == OperationType.SWITCH_BUS:
                # Check if source bus breakers are in correct state
                # (Simplified check)
                result.add_warning(
                    f"Bus switching on {action.target_element} - verify preparation steps"
                )


class ResourceRule(ValidationRule):
    """Resource constraint validation rules."""

    def __init__(
        self,
        name: str,
        max_simultaneous_ops: int = 5,
        enabled: bool = True
    ):
        """Initialize resource rule.

        Args:
            name: Rule name
            max_simultaneous_ops: Maximum simultaneous operations
            enabled: Whether rule is enabled
        """
        super().__init__(name, enabled)
        self.max_simultaneous_ops = max_simultaneous_ops

    def validate(
        self,
        actions: list[Action],
        state: GridState,
        result: ValidationResult
    ) -> None:
        """Validate resource constraints."""
        if not self.enabled:
            return

        # Rule 1: Maximum simultaneous operations
        if len(actions) > self.max_simultaneous_ops:
            result.add_violation(
                violation_type=ViolationType.RESOURCE,
                rule_name=f"{self.name}.max_operations",
                message=f"Too many simultaneous operations ({len(actions)} > {self.max_simultaneous_ops})",
                num_actions=len(actions),
                max_allowed=self.max_simultaneous_ops
            )

        # Rule 2: Load transfer capacity limits
        for action in actions:
            if action.operation_type == OperationType.TRANSFER_LOAD:
                transfer_amount = action.parameters.get("amount", 0.0)
                if transfer_amount > 200.0:  # 200 MW limit
                    result.add_violation(
                        violation_type=ViolationType.RESOURCE,
                        rule_name=f"{self.name}.load_transfer_capacity",
                        message=f"Load transfer amount {transfer_amount} MW exceeds capacity limit of 200 MW",
                        action_id=action.target_element,
                        amount=transfer_amount
                    )

        # Rule 3: Generator adjustment limits
        for action in actions:
            if action.operation_type == OperationType.ADJUST_GENERATOR:
                adjustment = action.parameters.get("adjustment", 0.0)
                if abs(adjustment) > 100.0:  # 100 MW adjustment limit
                    result.add_violation(
                        violation_type=ViolationType.RESOURCE,
                        rule_name=f"{self.name}.generator_adjustment",
                        message=f"Generator adjustment {adjustment} MW exceeds limit of ±100 MW",
                        action_id=action.target_element,
                        adjustment=adjustment
                    )


class TopologyRule(ValidationRule):
    """Topology constraint validation rules."""

    def validate(
        self,
        actions: list[Action],
        state: GridState,
        result: ValidationResult
    ) -> None:
        """Validate topology constraints."""
        if not self.enabled:
            return

        # Rule 1: Cannot island critical substations
        critical_substations = [0, 1]  # Assume first two are critical

        # Simulate topology after actions
        simulated_state = self._simulate_topology(state, actions)

        # Check connectivity (simplified)
        if not self._check_connectivity(simulated_state, critical_substations):
            result.add_violation(
                violation_type=ViolationType.TOPOLOGY,
                rule_name=f"{self.name}.critical_substation_connectivity",
                message="Actions would island critical substations",
                critical_substations=critical_substations
            )

        # Rule 2: Radial network constraints (if applicable)
        # Check for loops in radial sections
        # (Simplified - not implemented)

    def _simulate_topology(
        self,
        state: GridState,
        actions: list[Action]
    ) -> GridState:
        """Simulate topology after applying actions."""
        # Create a copy of state
        simulated = state.model_copy(deep=True)

        # Apply actions
        for action in actions:
            try:
                element_idx = int(action.target_element.split("_")[-1])
            except (ValueError, IndexError):
                continue

            if action.operation_type == OperationType.OPEN_BREAKER:
                if element_idx < len(simulated.breaker_states):
                    simulated.breaker_states[element_idx] = 0

            elif action.operation_type == OperationType.CLOSE_BREAKER:
                if element_idx < len(simulated.breaker_states):
                    simulated.breaker_states[element_idx] = 1

        return simulated

    def _check_connectivity(
        self,
        state: GridState,
        critical_substations: list[int]
    ) -> bool:
        """Check if critical substations remain connected."""
        # Simplified connectivity check
        # In reality, would use graph algorithms

        # Check if enough breakers are closed to maintain connectivity
        closed_breakers = sum(state.breaker_states)
        min_required = state.num_substations - 1  # Minimum spanning tree

        return closed_breakers >= min_required


class ActionValidator:
    """Validates grid actions against multiple rules."""

    def __init__(self, strict_mode: bool = True):
        """Initialize action validator.

        Args:
            strict_mode: If True, any violation marks actions as invalid
        """
        self.strict_mode = strict_mode

        # Initialize validation rules
        self.rules: list[ValidationRule] = [
            SafetyRule(name="safety"),
            SequenceRule(name="sequence"),
            ResourceRule(name="resource", max_simultaneous_ops=5),
            TopologyRule(name="topology"),
        ]

    def add_rule(self, rule: ValidationRule) -> None:
        """Add a custom validation rule."""
        self.rules.append(rule)

    def remove_rule(self, rule_name: str) -> bool:
        """Remove a validation rule by name."""
        initial_count = len(self.rules)
        self.rules = [r for r in self.rules if r.name != rule_name]
        return len(self.rules) < initial_count

    def validate(
        self,
        actions: list[Action],
        state: GridState
    ) -> ValidationResult:
        """Validate actions against all rules.

        Args:
            actions: Actions to validate
            state: Current grid state

        Returns:
            Validation result with violations and warnings
        """
        result = ValidationResult(valid=True)

        # Run all enabled rules
        for rule in self.rules:
            if rule.enabled:
                rule.validate(actions, state, result)

        # In non-strict mode, downgrade high-severity violations to warnings
        if not self.strict_mode:
            for violation in result.violations:
                if violation.severity == "low":
                    result.warnings.append(
                        f"[{violation.rule_name}] {violation.message}"
                    )
            # Remove low-severity violations
            result.violations = [
                v for v in result.violations if v.severity != "low"
            ]
            # Mark valid if only low-severity violations
            if not result.violations:
                result.valid = True

        # Add metadata
        result.metadata = {
            "num_actions": len(actions),
            "num_rules_applied": sum(1 for r in self.rules if r.enabled),
            "strict_mode": self.strict_mode,
        }

        return result

    def validate_single_action(
        self,
        action: Action,
        state: GridState
    ) -> ValidationResult:
        """Validate a single action.

        Args:
            action: Action to validate
            state: Current grid state

        Returns:
            Validation result
        """
        return self.validate([action], state)
