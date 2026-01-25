"""
Rule-Based Decision Policy for Grid Fault Handling.

This policy implements expert rules derived from grid operation best practices:
1. Safety First: Isolate faults before any restoration
2. Progressive Restoration: Restore service incrementally
3. Load Balancing: Distribute load across available paths
4. Constraint Satisfaction: Respect thermal and voltage limits

Key Features:
- Deterministic: Same input always produces same output
- Explainable: Every action has a traceable rule
- Fast: No neural network inference required
- Fallback: Works without training data

Usage:
    policy = RuleBasedPolicy(config)
    result = policy.select_actions(observations)
"""

import logging
from dataclasses import dataclass, field
from enum import Enum, auto
from typing import Any, Dict, List, Optional

import numpy as np

from ..framework.base import (
    ActionResult,
    PolicyConfig,
    PolicyType,
    TrainingMetrics,
    Trajectory,
)

logger = logging.getLogger(__name__)


# =============================================================================
# Rule Definitions
# =============================================================================


class RulePriority(Enum):
    """Priority levels for operation rules."""

    CRITICAL = auto()  # Safety-critical, must execute first
    HIGH = auto()  # Important for fault isolation
    MEDIUM = auto()  # Service restoration
    LOW = auto()  # Optimization


@dataclass
class RuleCondition:
    """Condition that must be met for a rule to apply."""

    name: str
    check: callable  # Function: (state_dict) -> bool
    description: str = ""


@dataclass
class RuleAction:
    """Action to take when rule conditions are met."""

    operation_type: str
    target_selector: callable  # Function: (state_dict) -> str (target element)
    parameters_builder: callable = None  # Function: (state_dict) -> dict
    description: str = ""


@dataclass
class OperationRule:
    """
    Expert rule for grid operations.

    Combines conditions with actions using priority-based execution.
    """

    name: str
    priority: RulePriority
    conditions: List[RuleCondition]
    actions: List[RuleAction]
    max_applications: int = 1  # Max times this rule can fire per step
    cooldown_steps: int = 0  # Steps to wait before re-applying
    enabled: bool = True

    # Runtime state
    _last_applied_step: int = field(default=-100, init=False, repr=False)
    _application_count: int = field(default=0, init=False, repr=False)

    def check_conditions(self, state_dict: Dict[str, Any]) -> bool:
        """Check if all conditions are satisfied."""
        if not self.enabled:
            return False
        return all(cond.check(state_dict) for cond in self.conditions)

    def generate_actions(self, state_dict: Dict[str, Any], agent_id: int = 0) -> List[Dict]:
        """Generate action dicts from rule actions."""
        result = []
        for action in self.actions:
            target = action.target_selector(state_dict)
            if target is None:
                continue

            params = {}
            if action.parameters_builder:
                params = action.parameters_builder(state_dict)

            result.append(
                {
                    "agent_id": agent_id,
                    "operation_type": action.operation_type,
                    "target_element": target,
                    "parameters": params,
                }
            )
        return result

    def reset(self) -> None:
        """Reset rule state for new episode."""
        self._last_applied_step = -100
        self._application_count = 0


# =============================================================================
# Rule Factory - Standard Grid Operation Rules
# =============================================================================


class RuleFactory:
    """Factory for creating standard grid operation rules."""

    @staticmethod
    def create_fault_isolation_rule() -> OperationRule:
        """Rule: Isolate faults by opening nearby breakers."""
        return OperationRule(
            name="fault_isolation",
            priority=RulePriority.CRITICAL,
            conditions=[
                RuleCondition(
                    name="has_fault",
                    check=lambda s: s.get("fault_location") is not None,
                    description="Active fault exists",
                ),
                RuleCondition(
                    name="not_isolated",
                    check=lambda s: s.get("fault_location") not in s.get("isolated_elements", []),
                    description="Fault not yet isolated",
                ),
            ],
            actions=[
                RuleAction(
                    operation_type="open_breaker",
                    target_selector=lambda s: RuleFactory._get_upstream_breaker(s),
                    description="Open upstream breaker to isolate fault",
                ),
                RuleAction(
                    operation_type="open_breaker",
                    target_selector=lambda s: RuleFactory._get_downstream_breaker(s),
                    description="Open downstream breaker to isolate fault",
                ),
            ],
            max_applications=1,
        )

    @staticmethod
    def create_voltage_correction_rule() -> OperationRule:
        """Rule: Correct voltage violations by adjusting generation or load."""
        return OperationRule(
            name="voltage_correction",
            priority=RulePriority.HIGH,
            conditions=[
                RuleCondition(
                    name="voltage_violation",
                    check=lambda s: any(v < 0.9 or v > 1.1 for v in s.get("bus_voltages", [1.0])),
                    description="Voltage outside safe limits",
                ),
            ],
            actions=[
                RuleAction(
                    operation_type="transfer_load",
                    target_selector=lambda s: RuleFactory._get_voltage_violation_bus(s),
                    parameters_builder=lambda s: {
                        "amount": 20.0,
                        "target_bus": RuleFactory._get_low_load_bus(s),
                    },
                    description="Transfer load from high-voltage bus",
                ),
            ],
            max_applications=3,
            cooldown_steps=1,
        )

    @staticmethod
    def create_load_restoration_rule() -> OperationRule:
        """Rule: Restore load by closing breakers to healthy sections."""
        return OperationRule(
            name="load_restoration",
            priority=RulePriority.MEDIUM,
            conditions=[
                RuleCondition(
                    name="fault_isolated",
                    check=lambda s: (
                        s.get("fault_location") is None
                        or s.get("fault_location") in s.get("isolated_elements", [])
                    ),
                    description="No active fault or fault is isolated",
                ),
                RuleCondition(
                    name="load_shed_exists",
                    check=lambda s: s.get("total_load_shed", 0) > 0,
                    description="Some load is not served",
                ),
            ],
            actions=[
                RuleAction(
                    operation_type="close_breaker",
                    target_selector=lambda s: RuleFactory._get_restoration_breaker(s),
                    description="Close breaker to restore service",
                ),
            ],
            max_applications=5,
            cooldown_steps=0,
        )

    @staticmethod
    def create_overload_mitigation_rule() -> OperationRule:
        """Rule: Mitigate overloads by transferring load."""
        return OperationRule(
            name="overload_mitigation",
            priority=RulePriority.HIGH,
            conditions=[
                RuleCondition(
                    name="has_overload",
                    check=lambda s: any(
                        p > 120.0 for p in s.get("line_power_flow", [])  # 120 MW threshold
                    ),
                    description="Line overload detected",
                ),
            ],
            actions=[
                RuleAction(
                    operation_type="transfer_load",
                    target_selector=lambda s: RuleFactory._get_overloaded_line_bus(s),
                    parameters_builder=lambda s: {
                        "amount": 30.0,
                        "target_bus": RuleFactory._get_available_capacity_bus(s),
                    },
                    description="Transfer load from overloaded path",
                ),
            ],
            max_applications=2,
            cooldown_steps=1,
        )

    @staticmethod
    def create_topology_optimization_rule() -> OperationRule:
        """Rule: Optimize topology for better load distribution."""
        return OperationRule(
            name="topology_optimization",
            priority=RulePriority.LOW,
            conditions=[
                RuleCondition(
                    name="no_violations",
                    check=lambda s: (
                        all(0.9 <= v <= 1.1 for v in s.get("bus_voltages", [1.0]))
                        and all(p <= 120.0 for p in s.get("line_power_flow", []))
                    ),
                    description="No safety violations",
                ),
                RuleCondition(
                    name="load_imbalance",
                    check=lambda s: (np.std(s.get("bus_loads", [0])) > 50.0),  # High load variance
                    description="Significant load imbalance",
                ),
            ],
            actions=[
                RuleAction(
                    operation_type="transfer_load",
                    target_selector=lambda s: RuleFactory._get_high_load_bus(s),
                    parameters_builder=lambda s: {
                        "amount": 15.0,
                        "target_bus": RuleFactory._get_low_load_bus(s),
                    },
                    description="Balance load distribution",
                ),
            ],
            max_applications=2,
            cooldown_steps=2,
        )

    # Helper methods for target selection
    @staticmethod
    def _get_upstream_breaker(state: Dict) -> Optional[str]:
        """Get upstream breaker near fault location."""
        fault_loc = state.get("fault_location", "")
        if not fault_loc:
            return None

        try:
            line_idx = int(fault_loc.split("_")[-1])
            return f"Breaker_{line_idx * 2}"
        except (ValueError, IndexError):
            return "Breaker_0"

    @staticmethod
    def _get_downstream_breaker(state: Dict) -> Optional[str]:
        """Get downstream breaker near fault location."""
        fault_loc = state.get("fault_location", "")
        if not fault_loc:
            return None

        try:
            line_idx = int(fault_loc.split("_")[-1])
            return f"Breaker_{line_idx * 2 + 1}"
        except (ValueError, IndexError):
            return "Breaker_1"

    @staticmethod
    def _get_voltage_violation_bus(state: Dict) -> Optional[str]:
        """Get bus with voltage violation."""
        voltages = state.get("bus_voltages", [])
        for i, v in enumerate(voltages):
            if v < 0.9 or v > 1.1:
                return f"Bus_{i}"
        return None

    @staticmethod
    def _get_restoration_breaker(state: Dict) -> Optional[str]:
        """Get breaker that can restore service when closed."""
        breaker_states = state.get("breaker_states", [])
        fault_loc = state.get("fault_location", "")
        state.get("isolated_elements", [])

        # Find first open breaker not near fault
        fault_idx = -1
        if fault_loc:
            try:
                fault_idx = int(fault_loc.split("_")[-1])
            except (ValueError, IndexError):
                pass

        for i, bs in enumerate(breaker_states):
            if bs == 0:  # Open breaker
                # Skip breakers near fault
                if fault_idx >= 0 and i in [fault_idx * 2, fault_idx * 2 + 1]:
                    continue
                return f"Breaker_{i}"
        return None

    @staticmethod
    def _get_high_load_bus(state: Dict) -> Optional[str]:
        """Get bus with highest load."""
        loads = state.get("bus_loads", [])
        if not loads:
            return None
        max_idx = np.argmax(loads)
        return f"Bus_{max_idx}"

    @staticmethod
    def _get_low_load_bus(state: Dict) -> Optional[str]:
        """Get bus with lowest load."""
        loads = state.get("bus_loads", [])
        if not loads:
            return None
        min_idx = np.argmin(loads)
        return f"Bus_{min_idx}"

    @staticmethod
    def _get_overloaded_line_bus(state: Dict) -> Optional[str]:
        """Get bus connected to overloaded line."""
        flows = state.get("line_power_flow", [])
        for i, flow in enumerate(flows):
            if flow > 120.0:
                return f"Bus_{i % len(state.get('bus_loads', [1]))}"
        return None

    @staticmethod
    def _get_available_capacity_bus(state: Dict) -> Optional[str]:
        """Get bus with available capacity."""
        loads = state.get("bus_loads", [])
        if not loads:
            return None
        # Find bus with below-average load
        avg_load = np.mean(loads)
        for i, load in enumerate(loads):
            if load < avg_load * 0.8:
                return i
        return 0


# =============================================================================
# Rule-Based Policy Implementation
# =============================================================================


class RuleBasedPolicy:
    """
    Rule-Based Decision Policy for Grid Operations.

    Implements the DecisionPolicy protocol using expert rules.

    Features:
    - Priority-based rule execution
    - Deterministic action selection
    - Full explainability
    - No training required

    Usage:
        policy = RuleBasedPolicy()
        result = policy.select_actions(observations)
    """

    def __init__(
        self,
        config: Optional[PolicyConfig] = None,
        rules: Optional[List[OperationRule]] = None,
    ):
        self._config = config or PolicyConfig()
        self._name = "rule-based"
        self._current_step = 0

        # Initialize rules
        if rules:
            self._rules = rules
        else:
            self._rules = self._create_default_rules()

        # Sort rules by priority
        self._rules.sort(key=lambda r: r.priority.value)

        logger.info(f"RuleBasedPolicy initialized with {len(self._rules)} rules")

    def _create_default_rules(self) -> List[OperationRule]:
        """Create default set of grid operation rules."""
        return [
            RuleFactory.create_fault_isolation_rule(),
            RuleFactory.create_voltage_correction_rule(),
            RuleFactory.create_overload_mitigation_rule(),
            RuleFactory.create_load_restoration_rule(),
            RuleFactory.create_topology_optimization_rule(),
        ]

    @property
    def name(self) -> str:
        return self._name

    @property
    def policy_type(self) -> PolicyType:
        return PolicyType.RULE_BASED

    @property
    def requires_training(self) -> bool:
        return False

    @property
    def is_mock(self) -> bool:
        return False

    def select_actions(
        self,
        observations: List[np.ndarray],
        deterministic: bool = True,  # Always deterministic for rule-based
        **kwargs,
    ) -> ActionResult:
        """
        Select actions based on expert rules.

        Args:
            observations: List of observation arrays (one per agent)
            deterministic: Ignored (always deterministic for rules)
            **kwargs: Additional context (e.g., grid_state)

        Returns:
            ActionResult with selected actions and metadata
        """
        # Get grid state from kwargs or decode from observation
        grid_state = kwargs.get("grid_state") or kwargs.get("state")
        if grid_state is None:
            # Decode state from observation if not provided
            state_dict = self._decode_observation(
                observations[0] if observations else np.zeros(100)
            )
        elif hasattr(grid_state, "model_dump"):
            state_dict = grid_state.model_dump()
        elif isinstance(grid_state, dict):
            state_dict = grid_state
        else:
            state_dict = {}

        self._current_step += 1
        state_dict["current_step"] = self._current_step

        # Collect actions from applicable rules
        all_actions = []
        applied_rules = []

        for rule in self._rules:
            # Check cooldown
            if self._current_step - rule._last_applied_step < rule.cooldown_steps:
                continue

            # Check conditions
            if not rule.check_conditions(state_dict):
                continue

            # Check application limit
            if rule._application_count >= rule.max_applications:
                continue

            # Generate actions
            actions = rule.generate_actions(state_dict, agent_id=len(all_actions) % 4)
            if actions:
                all_actions.extend(actions)
                applied_rules.append(rule.name)
                rule._last_applied_step = self._current_step
                rule._application_count += 1

        # If no rules fired, return NO_OP
        if not all_actions:
            all_actions.append(
                {
                    "agent_id": 0,
                    "operation_type": "no_op",
                    "target_element": "none",
                    "parameters": {},
                }
            )
            applied_rules.append("no_action")

        return ActionResult(
            actions=all_actions,
            metadata={
                "policy": self._name,
                "deterministic": True,
                "applied_rules": applied_rules,
                "step": self._current_step,
                "num_actions": len(all_actions),
            },
        )

    def update(self, trajectories: List[Trajectory]) -> TrainingMetrics:
        """
        Update policy from experience.

        For rule-based policy, this is a no-op but could be used for:
        - Rule weight tuning
        - Rule statistics collection
        - Adaptive thresholds

        Args:
            trajectories: List of experience trajectories

        Returns:
            Empty training metrics
        """
        # Rule-based policy doesn't learn from experience
        # Could implement adaptive rule thresholds here
        return TrainingMetrics(
            policy_loss=0.0,
            value_loss=0.0,
            entropy_loss=0.0,
            total_loss=0.0,
            learning_rate=0.0,
            metadata={"policy": self._name, "trained": False},
        )

    def reset(self) -> None:
        """Reset policy state for new episode."""
        self._current_step = 0
        for rule in self._rules:
            rule.reset()

    def _decode_observation(self, obs: np.ndarray) -> Dict[str, Any]:
        """
        Decode observation array back to state dictionary.

        This is the inverse of GridState.to_observation().
        """
        if len(obs) < 104:
            # Pad if needed
            obs = np.pad(obs, (0, 104 - len(obs)))

        # Extract features from observation (based on GridState.to_observation)
        breaker_states = obs[:40].astype(int).tolist()
        line_power_flow = obs[40:60].tolist()
        bus_voltages = obs[60:80].tolist()
        bus_loads = obs[80:100].tolist()

        total_load_served = obs[100] * 1000.0 if len(obs) > 100 else 0.0
        total_load_shed = obs[101] * 100.0 if len(obs) > 101 else 0.0
        num_operations = int(obs[102] * 10.0) if len(obs) > 102 else 0
        current_step = int(obs[103] * 50.0) if len(obs) > 103 else 0

        # Infer fault location from breaker states
        fault_location = None
        isolated_elements = []
        for i in range(0, len(breaker_states) - 1, 2):
            if breaker_states[i] == 0 and breaker_states[i + 1] == 0:
                fault_location = f"Line_{i // 2}"
                isolated_elements.append(fault_location)
                break

        return {
            "breaker_states": breaker_states,
            "line_power_flow": line_power_flow,
            "bus_voltages": bus_voltages,
            "bus_loads": bus_loads,
            "total_load_served": total_load_served,
            "total_load_shed": total_load_shed,
            "num_operations": num_operations,
            "current_step": current_step,
            "fault_location": fault_location,
            "isolated_elements": isolated_elements,
        }

    def explain_decision(self, result: ActionResult) -> str:
        """
        Generate human-readable explanation of decision.

        Args:
            result: ActionResult from select_actions

        Returns:
            Explanation string
        """
        rules = result.metadata.get("applied_rules", [])
        actions = result.actions

        if not rules or rules == ["no_action"]:
            return "No action required - grid state satisfies all constraints."

        explanation_parts = [
            f"Applied {len(rules)} rule(s): {', '.join(rules)}",
            f"Generated {len(actions)} action(s):",
        ]

        for i, action in enumerate(actions):
            if isinstance(action, dict):
                op_type = action.get("operation_type", "unknown")
                target = action.get("target_element", "unknown")
            else:
                op_type = action.operation_type
                target = action.target_element

            explanation_parts.append(f"  {i+1}. {op_type} on {target}")

        return "\n".join(explanation_parts)

    def get_rule_stats(self) -> Dict[str, Dict[str, Any]]:
        """Get statistics for all rules."""
        return {
            rule.name: {
                "priority": rule.priority.name,
                "enabled": rule.enabled,
                "application_count": rule._application_count,
                "last_applied_step": rule._last_applied_step,
            }
            for rule in self._rules
        }
