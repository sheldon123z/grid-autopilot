"""
Reward Function for Grid Decision Making

Multi-objective reward calculation for MAPPO agent training and evaluation.
"""

from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


class RewardComponent(str, Enum):
    """Components of the reward function."""

    STABILITY = "stability"  # Grid stability (voltage, frequency)
    SPEED = "speed"  # Restoration speed
    SAFETY = "safety"  # Safety constraints satisfaction
    COST = "cost"  # Operational cost
    LOAD_BALANCE = "load_balance"  # Load balancing
    EQUIPMENT_STRESS = "equipment_stress"  # Equipment stress minimization


class RewardConfig(BaseModel):
    """Configuration for reward calculation."""

    # Component weights (should sum to 1.0)
    weight_stability: float = Field(default=0.35, ge=0.0, le=1.0)
    weight_speed: float = Field(default=0.25, ge=0.0, le=1.0)
    weight_safety: float = Field(default=0.20, ge=0.0, le=1.0)
    weight_cost: float = Field(default=0.10, ge=0.0, le=1.0)
    weight_load_balance: float = Field(default=0.05, ge=0.0, le=1.0)
    weight_equipment_stress: float = Field(default=0.05, ge=0.0, le=1.0)

    # Penalty factors
    violation_penalty: float = Field(default=-10.0, description="Safety violation penalty")
    timeout_penalty: float = Field(default=-5.0, description="Timeout penalty")

    # Normalization parameters
    max_restoration_time: float = Field(default=300.0, description="Max restoration time (seconds)")
    max_cost: float = Field(default=1000000.0, description="Max operational cost (yuan)")

    class Config:
        frozen = True

    def validate_weights(self) -> bool:
        """Validate that weights sum to approximately 1.0."""
        total = (
            self.weight_stability
            + self.weight_speed
            + self.weight_safety
            + self.weight_cost
            + self.weight_load_balance
            + self.weight_equipment_stress
        )
        return abs(total - 1.0) < 1e-6


class GridMetrics(BaseModel):
    """Grid state metrics for reward calculation."""

    # Stability metrics
    voltage_deviation: float = Field(
        default=0.0, ge=0.0, description="Voltage deviation from nominal"
    )
    frequency_deviation: float = Field(
        default=0.0, ge=0.0, description="Frequency deviation from 50Hz"
    )
    power_flow_balance: float = Field(
        default=1.0, ge=0.0, le=1.0, description="Power flow balance score"
    )

    # Speed metrics
    restoration_time: float = Field(
        default=0.0, ge=0.0, description="Time to restore service (seconds)"
    )
    num_steps_taken: int = Field(default=0, ge=0, description="Number of steps taken")

    # Safety metrics
    safety_violations: int = Field(default=0, ge=0, description="Number of safety violations")
    constraint_satisfaction: float = Field(
        default=1.0, ge=0.0, le=1.0, description="Constraint satisfaction ratio"
    )

    # Cost metrics
    operational_cost: float = Field(default=0.0, ge=0.0, description="Operational cost (yuan)")
    switching_cost: float = Field(default=0.0, ge=0.0, description="Switching operation cost")

    # Load metrics
    load_balance_score: float = Field(default=1.0, ge=0.0, le=1.0, description="Load balance score")
    overload_ratio: float = Field(default=0.0, ge=0.0, description="Overload ratio")

    # Equipment metrics
    equipment_stress: float = Field(
        default=0.0, ge=0.0, le=1.0, description="Equipment stress level"
    )
    aging_factor: float = Field(default=0.0, ge=0.0, description="Equipment aging factor")


class RewardBreakdown(BaseModel):
    """Breakdown of reward components."""

    stability_reward: float = Field(default=0.0)
    speed_reward: float = Field(default=0.0)
    safety_reward: float = Field(default=0.0)
    cost_reward: float = Field(default=0.0)
    load_balance_reward: float = Field(default=0.0)
    equipment_stress_reward: float = Field(default=0.0)
    penalty: float = Field(default=0.0)
    total_reward: float = Field(default=0.0)

    component_scores: dict[str, float] = Field(default_factory=dict)


class RewardCalculator:
    """Multi-objective reward calculator for grid decision making."""

    def __init__(self, config: RewardConfig | None = None):
        """Initialize reward calculator.

        Args:
            config: Reward configuration. If None, uses default.
        """
        self.config = config or RewardConfig()
        if not self.config.validate_weights():
            raise ValueError("Reward weights must sum to 1.0")

    def calculate(
        self, metrics: GridMetrics, done: bool = False, info: dict[str, Any] | None = None
    ) -> RewardBreakdown:
        """Calculate total reward from grid metrics.

        Args:
            metrics: Current grid state metrics
            done: Whether episode is done
            info: Additional information

        Returns:
            Reward breakdown with component scores
        """
        info = info or {}

        # Calculate individual components
        stability_reward = self._calculate_stability_reward(metrics)
        speed_reward = self._calculate_speed_reward(metrics)
        safety_reward = self._calculate_safety_reward(metrics)
        cost_reward = self._calculate_cost_reward(metrics)
        load_balance_reward = self._calculate_load_balance_reward(metrics)
        equipment_stress_reward = self._calculate_equipment_stress_reward(metrics)

        # Calculate penalties
        penalty = 0.0
        if metrics.safety_violations > 0:
            penalty += self.config.violation_penalty * metrics.safety_violations

        if info.get("timeout", False):
            penalty += self.config.timeout_penalty

        # Weighted sum
        total_reward = (
            self.config.weight_stability * stability_reward
            + self.config.weight_speed * speed_reward
            + self.config.weight_safety * safety_reward
            + self.config.weight_cost * cost_reward
            + self.config.weight_load_balance * load_balance_reward
            + self.config.weight_equipment_stress * equipment_stress_reward
            + penalty
        )

        return RewardBreakdown(
            stability_reward=stability_reward,
            speed_reward=speed_reward,
            safety_reward=safety_reward,
            cost_reward=cost_reward,
            load_balance_reward=load_balance_reward,
            equipment_stress_reward=equipment_stress_reward,
            penalty=penalty,
            total_reward=total_reward,
            component_scores={
                RewardComponent.STABILITY: stability_reward,
                RewardComponent.SPEED: speed_reward,
                RewardComponent.SAFETY: safety_reward,
                RewardComponent.COST: cost_reward,
                RewardComponent.LOAD_BALANCE: load_balance_reward,
                RewardComponent.EQUIPMENT_STRESS: equipment_stress_reward,
            },
        )

    def _calculate_stability_reward(self, metrics: GridMetrics) -> float:
        """Calculate stability reward component."""
        # Penalize voltage and frequency deviations
        voltage_score = max(
            0.0, 1.0 - metrics.voltage_deviation / 0.1
        )  # Assume 10% is max acceptable
        frequency_score = max(
            0.0, 1.0 - metrics.frequency_deviation / 0.5
        )  # Assume 0.5Hz is max acceptable
        power_flow_score = metrics.power_flow_balance

        # Average of stability metrics
        stability_score = (voltage_score + frequency_score + power_flow_score) / 3.0
        return stability_score

    def _calculate_speed_reward(self, metrics: GridMetrics) -> float:
        """Calculate speed reward component."""
        # Reward faster restoration
        time_score = max(0.0, 1.0 - metrics.restoration_time / self.config.max_restoration_time)

        # Penalize excessive steps
        step_penalty = min(1.0, metrics.num_steps_taken / 20.0)  # Assume 20 steps is reasonable

        speed_score = time_score * (1.0 - 0.3 * step_penalty)
        return max(0.0, speed_score)

    def _calculate_safety_reward(self, metrics: GridMetrics) -> float:
        """Calculate safety reward component."""
        # Binary: full reward if no violations, zero otherwise
        if metrics.safety_violations > 0:
            return 0.0

        # Scale by constraint satisfaction
        return metrics.constraint_satisfaction

    def _calculate_cost_reward(self, metrics: GridMetrics) -> float:
        """Calculate cost reward component."""
        # Normalize and invert (lower cost = higher reward)
        total_cost = metrics.operational_cost + metrics.switching_cost
        cost_score = max(0.0, 1.0 - total_cost / self.config.max_cost)
        return cost_score

    def _calculate_load_balance_reward(self, metrics: GridMetrics) -> float:
        """Calculate load balance reward component."""
        # Penalize overloads
        overload_penalty = min(1.0, metrics.overload_ratio)
        load_score = metrics.load_balance_score * (1.0 - overload_penalty)
        return max(0.0, load_score)

    def _calculate_equipment_stress_reward(self, metrics: GridMetrics) -> float:
        """Calculate equipment stress reward component."""
        # Lower stress and aging = higher reward
        stress_score = 1.0 - metrics.equipment_stress
        aging_score = max(0.0, 1.0 - metrics.aging_factor / 10.0)  # Assume 10 is max aging

        equipment_score = (stress_score + aging_score) / 2.0
        return equipment_score


# Default reward calculator instance
default_reward_calculator = RewardCalculator()
