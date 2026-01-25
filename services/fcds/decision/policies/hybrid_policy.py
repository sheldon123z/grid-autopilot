"""
Hybrid Decision Policy - Combining Rule-Based and RL Approaches.

This policy blends expert rules with learned RL behavior for optimal
fault handling decisions that are both safe and adaptive.

Key Features:
1. Safety Override: Rules filter unsafe RL actions
2. Adaptive Weighting: Configurable balance between rules and RL
3. Mode Switching: Pure RL, pure rules, or hybrid
4. Explainability: Tracks rule interventions and RL confidence

Design Philosophy:
- Use RL for optimization and adaptation
- Use rules as safety guardrails and domain constraints
- Learn when to trust RL vs. fall back to rules
- Provide full transparency on decision sources

Usage:
    # Create hybrid policy with PPO backend
    from .ppo_policy import create_ppo_policy
    from .rule_based import RuleBasedPolicy

    rl_policy = create_ppo_policy(config=config, env=env)
    rule_policy = RuleBasedPolicy(config=config)
    hybrid = HybridPolicy(
        rl_policy=rl_policy,
        rule_policy=rule_policy,
        mode="hybrid",
        rl_weight=0.7,
        safety_override=True,
    )

    result = hybrid.select_actions(observations)
"""

import logging
from enum import Enum
from typing import Any, Dict, List, Optional

import numpy as np

from ..framework.base import (
    ActionResult,
    DecisionPolicy,
    PolicyConfig,
    PolicyType,
    TrainingMetrics,
    Trajectory,
)

logger = logging.getLogger(__name__)


# =============================================================================
# Hybrid Policy Modes
# =============================================================================


class HybridMode(str, Enum):
    """Operating modes for hybrid policy."""

    PURE_RL = "pure_rl"  # Only use RL policy
    PURE_RULES = "pure_rules"  # Only use rule-based policy
    HYBRID = "hybrid"  # Blend RL and rules with weighting
    ADAPTIVE = "adaptive"  # Dynamically adjust based on confidence


# =============================================================================
# Safety Validator
# =============================================================================


class SafetyValidator:
    """
    Validates actions against safety constraints.

    Uses rule-based logic to check if RL-generated actions are safe.
    """

    def __init__(self):
        self.violation_count = 0
        self.total_checks = 0

    def is_safe(
        self,
        action: Dict[str, Any],
        state_dict: Dict[str, Any],
    ) -> tuple[bool, Optional[str]]:
        """
        Check if action is safe to execute.

        Args:
            action: Action to validate
            state_dict: Current grid state

        Returns:
            (is_safe, violation_reason)
        """
        self.total_checks += 1

        operation = action.get("operation_type", "")
        target = action.get("target_element", "")

        # Safety Rule 1: Don't close breakers on fault location
        if operation == "close_breaker":
            fault_loc = state_dict.get("fault_location")
            if fault_loc:
                # Check if target breaker is near fault
                fault_idx = self._extract_index(fault_loc)
                breaker_idx = self._extract_index(target)

                if fault_idx >= 0 and breaker_idx in [fault_idx * 2, fault_idx * 2 + 1]:
                    self.violation_count += 1
                    return False, f"Cannot close breaker {target} near fault {fault_loc}"

        # Safety Rule 2: Don't transfer load to overloaded bus
        if operation == "transfer_load":
            target_bus = action.get("parameters", {}).get("target_bus")
            if target_bus is not None:
                bus_idx = (
                    self._extract_index(target_bus) if isinstance(target_bus, str) else target_bus
                )
                bus_loads = state_dict.get("bus_loads", [])

                if 0 <= bus_idx < len(bus_loads):
                    if bus_loads[bus_idx] > 150.0:  # Threshold
                        self.violation_count += 1
                        return (
                            False,
                            f"Target bus {target_bus} already overloaded ({bus_loads[bus_idx]:.1f} MW)",
                        )

        # Safety Rule 3: Don't open breakers that would cause cascading failure
        if operation == "open_breaker":
            breaker_states = state_dict.get("breaker_states", [])
            breaker_idx = self._extract_index(target)

            if 0 <= breaker_idx < len(breaker_states):
                # Count open breakers
                num_open = sum(1 for s in breaker_states if s == 0)
                if num_open >= len(breaker_states) * 0.5:  # More than 50% open
                    self.violation_count += 1
                    return (
                        False,
                        f"Too many breakers already open ({num_open}/{len(breaker_states)})",
                    )

        # Safety Rule 4: Don't violate voltage limits
        bus_voltages = state_dict.get("bus_voltages", [])
        if any(v < 0.85 or v > 1.15 for v in bus_voltages):
            # In critical voltage state, only allow corrective actions
            if operation not in ["transfer_load", "no_op"]:
                self.violation_count += 1
                return False, "Voltage violation detected, only corrective actions allowed"

        return True, None

    def _extract_index(self, element_name: str) -> int:
        """Extract numeric index from element name like 'Bus_3' -> 3."""
        try:
            return int(element_name.split("_")[-1])
        except (ValueError, IndexError):
            return -1

    def get_stats(self) -> Dict[str, float]:
        """Get safety validation statistics."""
        return {
            "total_checks": self.total_checks,
            "violations": self.violation_count,
            "violation_rate": self.violation_count / max(1, self.total_checks),
        }


# =============================================================================
# Hybrid Policy Implementation
# =============================================================================


class HybridPolicy:
    """
    Hybrid Decision Policy combining RL and rule-based approaches.

    Architecture:
    1. RL Policy: Learns optimal actions from experience
    2. Rule Policy: Provides safety constraints and domain knowledge
    3. Blending Strategy: Weighted combination or safety filtering
    4. Mode Switching: Dynamically adjust based on situation

    Features:
    - Safety override: Rules can veto unsafe RL actions
    - Configurable weighting: Adjust RL vs. rules influence
    - Explainability: Track which component made each decision
    - Adaptive mode: Learn when to trust RL vs. fall back to rules
    """

    def __init__(
        self,
        rl_policy: DecisionPolicy,
        rule_policy: DecisionPolicy,
        config: Optional[PolicyConfig] = None,
        mode: HybridMode = HybridMode.HYBRID,
        rl_weight: float = 0.7,
        safety_override: bool = True,
    ):
        """
        Initialize hybrid policy.

        Args:
            rl_policy: RL-based policy (PPO, MAPPO, etc.)
            rule_policy: Rule-based policy
            config: Policy configuration
            mode: Operating mode (pure_rl, pure_rules, hybrid, adaptive)
            rl_weight: Weight for RL actions (0.0 = all rules, 1.0 = all RL)
            safety_override: If True, rules can veto unsafe RL actions
        """
        self.rl_policy = rl_policy
        self.rule_policy = rule_policy
        self.config = config or PolicyConfig()
        self.mode = mode
        self.rl_weight = rl_weight
        self.safety_override = safety_override

        self.safety_validator = SafetyValidator()

        # Statistics
        self.total_decisions = 0
        self.rl_decisions = 0
        self.rule_decisions = 0
        self.hybrid_decisions = 0
        self.safety_interventions = 0

        logger.info(
            f"[HybridPolicy] Initialized: mode={mode}, rl_weight={rl_weight}, "
            f"safety_override={safety_override}"
        )

    @property
    def name(self) -> str:
        return f"hybrid-{self.rl_policy.name}-{self.rule_policy.name}"

    @property
    def policy_type(self) -> PolicyType:
        return PolicyType.HYBRID

    @property
    def requires_training(self) -> bool:
        return self.rl_policy.requires_training

    @property
    def is_mock(self) -> bool:
        return False

    def select_actions(
        self,
        observations: List[np.ndarray],
        deterministic: bool = False,
        **kwargs,
    ) -> ActionResult:
        """
        Select actions using hybrid strategy.

        Strategy depends on mode:
        - PURE_RL: Use only RL policy
        - PURE_RULES: Use only rule-based policy
        - HYBRID: Blend RL and rules with weighting
        - ADAPTIVE: Choose based on confidence/state

        Args:
            observations: List of observation arrays
            deterministic: If True, select most likely action
            **kwargs: Additional context (grid_state, etc.)

        Returns:
            ActionResult with hybrid decision and metadata
        """
        self.total_decisions += 1

        # Mode-based dispatch
        if self.mode == HybridMode.PURE_RL:
            return self._pure_rl_mode(observations, deterministic, **kwargs)
        elif self.mode == HybridMode.PURE_RULES:
            return self._pure_rules_mode(observations, deterministic, **kwargs)
        elif self.mode == HybridMode.HYBRID:
            return self._hybrid_mode(observations, deterministic, **kwargs)
        elif self.mode == HybridMode.ADAPTIVE:
            return self._adaptive_mode(observations, deterministic, **kwargs)
        else:
            logger.warning(f"Unknown mode {self.mode}, falling back to hybrid")
            return self._hybrid_mode(observations, deterministic, **kwargs)

    def _pure_rl_mode(
        self,
        observations: List[np.ndarray],
        deterministic: bool,
        **kwargs,
    ) -> ActionResult:
        """Use only RL policy."""
        self.rl_decisions += 1
        result = self.rl_policy.select_actions(observations, deterministic, **kwargs)

        # Apply safety override if enabled
        if self.safety_override:
            result = self._apply_safety_filter(result, kwargs)

        result.metadata.update(
            {
                "hybrid_mode": self.mode.value,
                "decision_source": "rl",
                "rl_weight": 1.0,
            }
        )
        return result

    def _pure_rules_mode(
        self,
        observations: List[np.ndarray],
        deterministic: bool,
        **kwargs,
    ) -> ActionResult:
        """Use only rule-based policy."""
        self.rule_decisions += 1
        result = self.rule_policy.select_actions(observations, deterministic, **kwargs)
        result.metadata.update(
            {
                "hybrid_mode": self.mode.value,
                "decision_source": "rules",
                "rl_weight": 0.0,
            }
        )
        return result

    def _hybrid_mode(
        self,
        observations: List[np.ndarray],
        deterministic: bool,
        **kwargs,
    ) -> ActionResult:
        """
        Blend RL and rule-based actions with weighting.

        Strategy:
        1. Get actions from both policies
        2. Blend based on rl_weight
        3. Apply safety filter to RL actions
        4. Combine explanations
        """
        self.hybrid_decisions += 1

        # Get actions from both policies
        rl_result = self.rl_policy.select_actions(observations, deterministic, **kwargs)
        rule_result = self.rule_policy.select_actions(observations, True, **kwargs)

        # Apply safety filter to RL actions
        if self.safety_override:
            rl_result = self._apply_safety_filter(rl_result, kwargs)

        # Blend actions based on weight
        blended_actions = self._blend_actions(
            rl_result.actions,
            rule_result.actions,
            self.rl_weight,
        )

        # Combine metadata
        metadata = {
            "hybrid_mode": self.mode.value,
            "decision_source": "hybrid",
            "rl_weight": self.rl_weight,
            "rl_actions": len(rl_result.actions),
            "rule_actions": len(rule_result.actions),
            "blended_actions": len(blended_actions),
            "rl_metadata": rl_result.metadata,
            "rule_metadata": rule_result.metadata,
        }

        return ActionResult(
            actions=blended_actions,
            log_probs=rl_result.log_probs,
            values=rl_result.values,
            metadata=metadata,
        )

    def _adaptive_mode(
        self,
        observations: List[np.ndarray],
        deterministic: bool,
        **kwargs,
    ) -> ActionResult:
        """
        Adaptively choose between RL and rules based on confidence.

        Strategy:
        1. Evaluate situation criticality
        2. If critical (fault detected, voltage violation), use rules
        3. If normal, use RL for optimization
        4. Always apply safety filter
        """
        # Extract state for decision
        grid_state = kwargs.get("grid_state") or kwargs.get("state")
        state_dict = self._extract_state_dict(grid_state)

        # Check criticality
        is_critical = self._is_critical_state(state_dict)

        if is_critical:
            # Use rules in critical situations
            logger.debug("Critical state detected, using rule-based policy")
            return self._pure_rules_mode(observations, deterministic, **kwargs)
        else:
            # Use RL for optimization in normal situations
            logger.debug("Normal state, using RL policy")
            result = self._pure_rl_mode(observations, deterministic, **kwargs)
            result.metadata["adaptive_choice"] = "rl"
            return result

    def _apply_safety_filter(
        self,
        result: ActionResult,
        context: Dict[str, Any],
    ) -> ActionResult:
        """
        Filter RL actions through safety validator.

        Removes or replaces unsafe actions with rule-based alternatives.
        """
        grid_state = context.get("grid_state") or context.get("state")
        state_dict = self._extract_state_dict(grid_state)

        safe_actions = []
        unsafe_actions = []

        for action in result.actions:
            is_safe, reason = self.safety_validator.is_safe(action, state_dict)
            if is_safe:
                safe_actions.append(action)
            else:
                unsafe_actions.append((action, reason))
                logger.warning(f"Safety violation: {reason}")

        # If all actions filtered, fall back to rules
        if not safe_actions:
            self.safety_interventions += 1
            logger.warning("All RL actions unsafe, falling back to rules")

            # Get observations from context
            observations = context.get("observations", [np.zeros(128)])
            rule_result = self.rule_policy.select_actions(observations, True, **context)

            result.actions = rule_result.actions
            result.metadata["safety_intervention"] = True
            result.metadata["unsafe_actions"] = [
                {"action": action, "reason": reason} for action, reason in unsafe_actions
            ]
        else:
            result.actions = safe_actions
            if unsafe_actions:
                result.metadata["filtered_actions"] = len(unsafe_actions)

        return result

    def _blend_actions(
        self,
        rl_actions: List[Dict],
        rule_actions: List[Dict],
        rl_weight: float,
    ) -> List[Dict]:
        """
        Blend actions from RL and rules based on weight.

        Strategy:
        - rl_weight = 1.0: Use all RL actions
        - rl_weight = 0.0: Use all rule actions
        - 0 < rl_weight < 1: Probabilistically mix

        For discrete actions, we sample from both policies with weights.
        """
        if rl_weight >= 1.0:
            return rl_actions
        elif rl_weight <= 0.0:
            return rule_actions

        # Probabilistic blending
        blended = []
        max_actions = max(len(rl_actions), len(rule_actions))

        for i in range(max_actions):
            # Sample from RL or rules based on weight
            if np.random.rand() < rl_weight:
                # Use RL action if available
                if i < len(rl_actions):
                    blended.append(rl_actions[i])
            else:
                # Use rule action if available
                if i < len(rule_actions):
                    blended.append(rule_actions[i])

        # Ensure at least one action
        if not blended:
            blended = rl_actions if rl_actions else rule_actions

        return blended

    def _is_critical_state(self, state_dict: Dict[str, Any]) -> bool:
        """Check if state is critical (requires rule-based safety)."""
        # Critical if fault detected
        if state_dict.get("fault_location") is not None:
            return True

        # Critical if voltage violation
        bus_voltages = state_dict.get("bus_voltages", [])
        if any(v < 0.9 or v > 1.1 for v in bus_voltages):
            return True

        # Critical if overload
        line_flows = state_dict.get("line_power_flow", [])
        if any(p > 120.0 for p in line_flows):
            return True

        return False

    def _extract_state_dict(self, grid_state: Any) -> Dict[str, Any]:
        """Extract state dictionary from various formats."""
        if grid_state is None:
            return {}
        elif hasattr(grid_state, "model_dump"):
            return grid_state.model_dump()
        elif isinstance(grid_state, dict):
            return grid_state
        else:
            return {}

    def update(self, trajectories: List[Trajectory]) -> TrainingMetrics:
        """
        Update hybrid policy from experience.

        Strategy:
        1. Train RL component with trajectories
        2. Optionally update rule weights/thresholds
        3. Learn adaptive switching criteria

        Args:
            trajectories: Experience trajectories

        Returns:
            Training metrics from RL component
        """
        # Update RL policy if trainable
        if self.rl_policy.requires_training:
            rl_metrics = self.rl_policy.update(trajectories)

            # Add hybrid-specific metrics
            rl_metrics.extra.update(
                {
                    "hybrid_mode": self.mode.value,
                    "rl_weight": self.rl_weight,
                    "safety_interventions": self.safety_interventions,
                    "safety_stats": self.safety_validator.get_stats(),
                }
            )

            return rl_metrics

        return TrainingMetrics()

    def reset(self) -> None:
        """Reset both policies and statistics."""
        self.rl_policy.reset()
        self.rule_policy.reset()

        # Reset episode-level statistics (not cumulative)
        # Keep cumulative stats for analysis

    def save(self, path: str) -> None:
        """Save hybrid policy configuration and RL weights."""
        # Save RL policy
        self.rl_policy.save(f"{path}.rl")

        # Save hybrid config
        import json

        config = {
            "mode": self.mode.value,
            "rl_weight": self.rl_weight,
            "safety_override": self.safety_override,
            "policy_config": self.config.to_dict(),
            "statistics": self.get_stats(),
        }
        with open(f"{path}.hybrid.json", "w") as f:
            json.dump(config, f, indent=2)

        logger.info(f"[HybridPolicy] Saved to {path}")

    def load(self, path: str) -> None:
        """Load hybrid policy configuration and RL weights."""
        # Load RL policy
        self.rl_policy.load(f"{path}.rl")

        # Load hybrid config
        import json

        with open(f"{path}.hybrid.json", "r") as f:
            config = json.load(f)

        self.mode = HybridMode(config.get("mode", "hybrid"))
        self.rl_weight = config.get("rl_weight", 0.7)
        self.safety_override = config.get("safety_override", True)

        logger.info(f"[HybridPolicy] Loaded from {path}")

    def get_config(self) -> Dict[str, Any]:
        """Get hybrid policy configuration."""
        return {
            "name": self.name,
            "policy_type": self.policy_type.value,
            "requires_training": self.requires_training,
            "is_mock": self.is_mock,
            "mode": self.mode.value,
            "rl_weight": self.rl_weight,
            "safety_override": self.safety_override,
            "rl_policy": self.rl_policy.get_config(),
            "rule_policy": self.rule_policy.get_config(),
            "statistics": self.get_stats(),
        }

    def get_stats(self) -> Dict[str, Any]:
        """Get decision statistics."""
        return {
            "total_decisions": self.total_decisions,
            "rl_decisions": self.rl_decisions,
            "rule_decisions": self.rule_decisions,
            "hybrid_decisions": self.hybrid_decisions,
            "safety_interventions": self.safety_interventions,
            "rl_percentage": 100.0 * self.rl_decisions / max(1, self.total_decisions),
            "rule_percentage": 100.0 * self.rule_decisions / max(1, self.total_decisions),
            "hybrid_percentage": 100.0 * self.hybrid_decisions / max(1, self.total_decisions),
            "safety_validator": self.safety_validator.get_stats(),
        }

    def set_mode(self, mode: HybridMode) -> None:
        """Dynamically switch operating mode."""
        logger.info(f"[HybridPolicy] Switching mode: {self.mode.value} -> {mode.value}")
        self.mode = mode

    def set_rl_weight(self, weight: float) -> None:
        """Dynamically adjust RL weight (0.0 to 1.0)."""
        if not 0.0 <= weight <= 1.0:
            raise ValueError(f"RL weight must be in [0, 1], got {weight}")

        logger.info(f"[HybridPolicy] Adjusting RL weight: {self.rl_weight:.2f} -> {weight:.2f}")
        self.rl_weight = weight


# =============================================================================
# Factory Functions
# =============================================================================


def create_hybrid_policy(
    rl_policy: DecisionPolicy,
    rule_policy: DecisionPolicy,
    config: Optional[PolicyConfig] = None,
    mode: str = "hybrid",
    rl_weight: float = 0.7,
    safety_override: bool = True,
) -> HybridPolicy:
    """
    Create a hybrid policy combining RL and rules.

    Args:
        rl_policy: RL-based policy (PPO, MAPPO, etc.)
        rule_policy: Rule-based policy
        config: Policy configuration
        mode: Operating mode ("pure_rl", "pure_rules", "hybrid", "adaptive")
        rl_weight: Weight for RL vs. rules (0.0 to 1.0)
        safety_override: Enable safety filtering

    Returns:
        HybridPolicy instance

    Example:
        from .ppo_policy import create_ppo_policy
        from .rule_based import RuleBasedPolicy

        rl_policy = create_ppo_policy(config=config, env=env)
        rule_policy = RuleBasedPolicy(config=config)

        hybrid = create_hybrid_policy(
            rl_policy=rl_policy,
            rule_policy=rule_policy,
            mode="hybrid",
            rl_weight=0.7,
        )
    """
    return HybridPolicy(
        rl_policy=rl_policy,
        rule_policy=rule_policy,
        config=config,
        mode=HybridMode(mode),
        rl_weight=rl_weight,
        safety_override=safety_override,
    )
