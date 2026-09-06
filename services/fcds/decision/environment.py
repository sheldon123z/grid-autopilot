"""
Grid Simulation Environment for MAPPO Training

Simulates the power grid for fault decision making.
"""

from enum import Enum, StrEnum
from typing import Any

import numpy as np
from config import EnvironmentConfig
from pydantic import BaseModel, Field
from reward import GridMetrics, RewardCalculator


class OperationType(StrEnum):
    """Types of grid operations."""

    OPEN_BREAKER = "open_breaker"  # Open circuit breaker
    CLOSE_BREAKER = "close_breaker"  # Close circuit breaker
    SWITCH_BUS = "switch_bus"  # Switch to another bus
    TRANSFER_LOAD = "transfer_load"  # Transfer load
    ADJUST_GENERATOR = "adjust_generator"  # Adjust generator output
    NO_OP = "no_op"  # No operation


class GridState(BaseModel):
    """Current state of the power grid."""

    # Network topology
    num_substations: int = Field(default=10)
    num_lines: int = Field(default=20)
    num_breakers: int = Field(default=40)

    # Breaker states (1=closed, 0=open)
    breaker_states: list[int] = Field(default_factory=list)

    # Power flow
    line_power_flow: list[float] = Field(default_factory=list, description="MW per line")
    bus_voltages: list[float] = Field(default_factory=list, description="Per-unit voltages")
    bus_loads: list[float] = Field(default_factory=list, description="MW per bus")

    # Fault information
    fault_location: str | None = Field(default=None)
    fault_type: str | None = Field(default=None)
    isolated_elements: list[str] = Field(default_factory=list)

    # Operational metrics
    total_load_served: float = Field(default=0.0, ge=0.0)
    total_load_shed: float = Field(default=0.0, ge=0.0)
    num_operations: int = Field(default=0, ge=0)

    # Time information
    current_step: int = Field(default=0, ge=0)
    elapsed_time: float = Field(default=0.0, ge=0.0, description="Simulated time in seconds")

    class Config:
        arbitrary_types_allowed = True

    def to_observation(self) -> np.ndarray:
        """Convert state to observation vector for agents."""
        # Flatten all state information into a fixed-size vector
        obs = []

        # Topology features (fixed size)
        obs.extend(self.breaker_states[:40])  # Pad or truncate to 40
        if len(self.breaker_states) < 40:
            obs.extend([0] * (40 - len(self.breaker_states)))

        # Power flow features
        obs.extend(self.line_power_flow[:20])
        if len(self.line_power_flow) < 20:
            obs.extend([0.0] * (20 - len(self.line_power_flow)))

        # Voltage features
        obs.extend(self.bus_voltages[:20])
        if len(self.bus_voltages) < 20:
            obs.extend([1.0] * (20 - len(self.bus_voltages)))  # Nominal voltage

        # Load features
        obs.extend(self.bus_loads[:20])
        if len(self.bus_loads) < 20:
            obs.extend([0.0] * (20 - len(self.bus_loads)))

        # Scalar features
        obs.extend(
            [
                self.total_load_served / 1000.0,  # Normalize by expected total
                self.total_load_shed / 100.0,
                self.num_operations / 10.0,
                self.current_step / 50.0,
            ]
        )

        return np.array(obs, dtype=np.float32)


class Action(BaseModel):
    """Agent action in the grid."""

    agent_id: int = Field(ge=0, description="Agent ID")
    operation_type: OperationType
    target_element: str = Field(description="Target breaker/switch ID")
    parameters: dict[str, Any] = Field(default_factory=dict, description="Operation parameters")

    class Config:
        use_enum_values = True


class StepResult(BaseModel):
    """Result of environment step."""

    observation: Any = Field(description="Next state observation")
    reward: float = Field(description="Reward for the action")
    done: bool = Field(description="Whether episode is done")
    truncated: bool = Field(default=False, description="Whether episode was truncated")
    info: dict[str, Any] = Field(default_factory=dict, description="Additional information")

    class Config:
        arbitrary_types_allowed = True


class MockGridEnvironment:
    """Mock grid environment for MAPPO training and testing.

    This is a simplified simulation for testing. In production, this would
    interface with a real grid simulator (e.g., MATPOWER, PandaPower, PSS/E).
    """

    def __init__(
        self,
        config: EnvironmentConfig | None = None,
        reward_calculator: RewardCalculator | None = None,
    ):
        """Initialize environment.

        Args:
            config: Environment configuration
            reward_calculator: Reward calculator instance
        """
        self.config = config or EnvironmentConfig()
        self.reward_calculator = reward_calculator or RewardCalculator()

        # Initialize state
        self.state: GridState | None = None
        self.initial_state: GridState | None = None

        # Define spaces
        self.observation_dim = self.config.observation_dim
        self.action_dim = self.config.action_dim
        self.num_agents = 4  # Fixed for now

        # Statistics
        self.episode_count = 0
        self.total_steps = 0

    def reset(
        self, fault_scenario: dict[str, Any] | None = None
    ) -> tuple[np.ndarray, dict[str, Any]]:
        """Reset environment to initial state.

        Args:
            fault_scenario: Optional fault scenario definition

        Returns:
            Tuple of (observation, info)
        """
        # Initialize grid state
        self.state = self._create_initial_state(fault_scenario)
        self.initial_state = self.state.model_copy(deep=True)

        self.episode_count += 1

        obs = self.state.to_observation()
        info = {
            "episode": self.episode_count,
            "fault_scenario": fault_scenario or {},
        }

        return obs, info

    def step(self, actions: list[Action]) -> StepResult:
        """Execute actions and return next state.

        Args:
            actions: List of actions from multiple agents

        Returns:
            Step result with observation, reward, done, info
        """
        if self.state is None:
            raise RuntimeError("Environment not initialized. Call reset() first.")

        # Apply actions to state
        self._apply_actions(actions)

        # Update state
        self.state.current_step += 1
        self.state.elapsed_time += 5.0  # Assume 5 seconds per step
        self.total_steps += 1

        # Calculate metrics
        metrics = self._calculate_metrics()

        # Check termination conditions
        done = self._check_done()
        truncated = self.state.current_step >= self.config.max_steps

        # Calculate reward
        reward_breakdown = self.reward_calculator.calculate(
            metrics=metrics, done=done, info={"timeout": truncated}
        )

        # Build info
        info = {
            "metrics": metrics.model_dump(),
            "reward_breakdown": reward_breakdown.model_dump(),
            "state": self.state.model_dump(),
        }

        obs = self.state.to_observation()

        return StepResult(
            observation=obs,
            reward=reward_breakdown.total_reward,
            done=done or truncated,
            truncated=truncated,
            info=info,
        )

    def _create_initial_state(self, fault_scenario: dict[str, Any] | None = None) -> GridState:
        """Create initial grid state with fault."""
        fault_scenario = fault_scenario or {}

        # Initialize with random but realistic values
        num_substations = self.config.num_substations
        num_lines = self.config.num_lines
        num_breakers = num_lines * 2  # Two breakers per line

        state = GridState(
            num_substations=num_substations,
            num_lines=num_lines,
            num_breakers=num_breakers,
            breaker_states=[1] * num_breakers,  # All closed initially
            line_power_flow=list(np.random.uniform(10, 100, num_lines)),
            bus_voltages=list(np.random.uniform(0.95, 1.05, num_substations)),
            bus_loads=list(np.random.uniform(20, 150, num_substations)),
            fault_location=fault_scenario.get("location", "Line_5"),
            fault_type=fault_scenario.get("type", "three_phase_short_circuit"),
            total_load_served=0.0,
            total_load_shed=0.0,
            num_operations=0,
            current_step=0,
            elapsed_time=0.0,
        )

        # Calculate initial load served
        state.total_load_served = sum(state.bus_loads)

        # Simulate fault isolation (open breakers near fault)
        if state.fault_location:
            # Open breakers for faulted line
            fault_line_idx = (
                int(state.fault_location.split("_")[-1]) if "_" in state.fault_location else 5
            )
            if fault_line_idx * 2 < len(state.breaker_states):
                state.breaker_states[fault_line_idx * 2] = 0
                state.breaker_states[fault_line_idx * 2 + 1] = 0
                state.isolated_elements.append(state.fault_location)

                # Simulate load shed
                state.total_load_shed = state.bus_loads[fault_line_idx % num_substations] * 0.3

        return state

    def _apply_actions(self, actions: list[Action]) -> None:
        """Apply agent actions to current state."""
        if self.state is None:
            return

        for action in actions:
            # Parse target element
            try:
                element_idx = int(action.target_element.split("_")[-1])
            except (ValueError, IndexError):
                continue

            # Apply operation
            if action.operation_type == OperationType.OPEN_BREAKER:
                if element_idx < len(self.state.breaker_states):
                    self.state.breaker_states[element_idx] = 0
                    self.state.num_operations += 1

            elif action.operation_type == OperationType.CLOSE_BREAKER:
                if element_idx < len(self.state.breaker_states):
                    self.state.breaker_states[element_idx] = 1
                    self.state.num_operations += 1

            elif action.operation_type == OperationType.TRANSFER_LOAD:
                # Simulate load transfer
                if element_idx < len(self.state.bus_loads):
                    transfer_amount = action.parameters.get("amount", 10.0)
                    target_bus = action.parameters.get(
                        "target_bus", (element_idx + 1) % len(self.state.bus_loads)
                    )

                    self.state.bus_loads[element_idx] -= transfer_amount
                    self.state.bus_loads[target_bus] += transfer_amount
                    self.state.num_operations += 1

        # Recalculate power flow (simplified)
        self._update_power_flow()

    def _update_power_flow(self) -> None:
        """Update power flow based on current topology."""
        if self.state is None:
            return

        # Simplified power flow update
        # In reality, this would solve AC/DC power flow equations
        for i in range(len(self.state.line_power_flow)):
            if i * 2 < len(self.state.breaker_states):
                if (
                    self.state.breaker_states[i * 2] == 1
                    and self.state.breaker_states[i * 2 + 1] == 1
                ):
                    # Line is energized
                    self.state.line_power_flow[i] = np.random.uniform(10, 100)
                else:
                    # Line is de-energized
                    self.state.line_power_flow[i] = 0.0

        # Update load served
        closed_breakers = sum(self.state.breaker_states)
        total_breakers = len(self.state.breaker_states)
        connectivity_ratio = closed_breakers / max(total_breakers, 1)

        total_load = sum(self.state.bus_loads)
        self.state.total_load_served = total_load * connectivity_ratio
        self.state.total_load_shed = total_load * (1 - connectivity_ratio)

    def _calculate_metrics(self) -> GridMetrics:
        """Calculate current grid metrics for reward."""
        if self.state is None:
            return GridMetrics()

        # Calculate voltage deviation
        voltage_dev = np.mean([abs(v - 1.0) for v in self.state.bus_voltages])

        # Calculate power flow balance
        total_flow = sum(abs(p) for p in self.state.line_power_flow)
        total_load = sum(self.state.bus_loads)
        flow_balance = min(1.0, total_flow / max(total_load, 1.0))

        # Check for overloads
        overloads = sum(1 for p in self.state.line_power_flow if abs(p) > 120)  # 120 MW threshold
        overload_ratio = overloads / max(len(self.state.line_power_flow), 1)

        # Safety violations (simplified)
        safety_violations = 0
        for v in self.state.bus_voltages:
            if v < 0.9 or v > 1.1:  # Voltage limits
                safety_violations += 1

        # Constraint satisfaction
        constraint_sat = 1.0 - (safety_violations / max(len(self.state.bus_voltages), 1))

        # Load balance
        load_std = np.std(self.state.bus_loads) if self.state.bus_loads else 0.0
        load_balance = max(0.0, 1.0 - load_std / 100.0)

        return GridMetrics(
            voltage_deviation=voltage_dev,
            frequency_deviation=0.0,  # Simplified
            power_flow_balance=flow_balance,
            restoration_time=self.state.elapsed_time,
            num_steps_taken=self.state.current_step,
            safety_violations=safety_violations,
            constraint_satisfaction=constraint_sat,
            operational_cost=self.state.num_operations * 1000.0,  # 1000 yuan per operation
            switching_cost=self.state.num_operations * 500.0,
            load_balance_score=load_balance,
            overload_ratio=overload_ratio,
            equipment_stress=min(1.0, self.state.num_operations / 20.0),
            aging_factor=0.0,  # Simplified
        )

    def _check_done(self) -> bool:
        """Check if episode should terminate (success condition)."""
        if self.state is None:
            return False

        # Success if most load is restored and no major violations
        metrics = self._calculate_metrics()
        load_restored_ratio = self.state.total_load_served / max(sum(self.state.bus_loads), 1.0)

        return load_restored_ratio >= 0.95 and metrics.safety_violations == 0

    def render(self) -> str:
        """Render current state as string."""
        if self.state is None:
            return "Environment not initialized"

        return f"""
Grid State (Step {self.state.current_step}):
  Breakers: {sum(self.state.breaker_states)}/{len(self.state.breaker_states)} closed
  Load Served: {self.state.total_load_served:.1f} MW
  Load Shed: {self.state.total_load_shed:.1f} MW
  Operations: {self.state.num_operations}
  Elapsed Time: {self.state.elapsed_time:.1f}s
"""
