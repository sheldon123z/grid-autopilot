"""
MAPPO Agent Implementation (Mock)

Multi-Agent Proximal Policy Optimization for coordinated grid decisions.
"""

from typing import Any

import numpy as np
from pydantic import BaseModel, Field

from .config import MAPPOConfig
from .environment import Action, OperationType


class ActorNetwork(BaseModel):
    """Mock actor network for policy."""

    input_dim: int = Field(description="Input observation dimension")
    hidden_dim: int = Field(description="Hidden layer dimension")
    output_dim: int = Field(description="Output action dimension")
    num_layers: int = Field(default=2, description="Number of hidden layers")

    # Mock parameters
    weights: list[list[float]] = Field(default_factory=list)

    class Config:
        arbitrary_types_allowed = True

    def forward(self, observation: np.ndarray) -> np.ndarray:
        """Forward pass through actor network.

        Args:
            observation: State observation

        Returns:
            Action logits
        """
        # Mock forward pass - in reality would use PyTorch
        # Simple linear transformation with tanh activation
        hidden = np.tanh(observation[:self.hidden_dim])
        logits = np.random.randn(self.output_dim)  # Mock output
        return logits

    def sample_action(self, observation: np.ndarray) -> tuple[np.ndarray, float]:
        """Sample action from policy.

        Args:
            observation: State observation

        Returns:
            Tuple of (action, log_prob)
        """
        logits = self.forward(observation)

        # Softmax to get probabilities
        exp_logits = np.exp(logits - np.max(logits))
        probs = exp_logits / np.sum(exp_logits)

        # Sample action
        action_idx = np.random.choice(len(probs), p=probs)
        log_prob = np.log(probs[action_idx] + 1e-8)

        # One-hot encode
        action = np.zeros(self.output_dim)
        action[action_idx] = 1

        return action, float(log_prob)


class CriticNetwork(BaseModel):
    """Mock critic network for value estimation."""

    input_dim: int = Field(description="Input observation dimension")
    hidden_dim: int = Field(description="Hidden layer dimension")
    num_layers: int = Field(default=2, description="Number of hidden layers")

    # Mock parameters
    weights: list[list[float]] = Field(default_factory=list)

    class Config:
        arbitrary_types_allowed = True

    def forward(self, observation: np.ndarray) -> float:
        """Forward pass through critic network.

        Args:
            observation: State observation

        Returns:
            State value estimate
        """
        # Mock forward pass
        hidden = np.tanh(observation[:self.hidden_dim])
        value = np.random.randn()  # Mock value
        return float(value)


class AgentMemory(BaseModel):
    """Memory buffer for agent experience."""

    observations: list[Any] = Field(default_factory=list)
    actions: list[Any] = Field(default_factory=list)
    rewards: list[float] = Field(default_factory=list)
    values: list[float] = Field(default_factory=list)
    log_probs: list[float] = Field(default_factory=list)
    dones: list[bool] = Field(default_factory=list)

    max_size: int = Field(default=10000)

    class Config:
        arbitrary_types_allowed = True

    def add(
        self,
        observation: Any,
        action: Any,
        reward: float,
        value: float,
        log_prob: float,
        done: bool
    ) -> None:
        """Add experience to memory."""
        self.observations.append(observation)
        self.actions.append(action)
        self.rewards.append(reward)
        self.values.append(value)
        self.log_probs.append(log_prob)
        self.dones.append(done)

        # Maintain max size
        if len(self.observations) > self.max_size:
            self.observations.pop(0)
            self.actions.pop(0)
            self.rewards.pop(0)
            self.values.pop(0)
            self.log_probs.pop(0)
            self.dones.pop(0)

    def clear(self) -> None:
        """Clear all memory."""
        self.observations.clear()
        self.actions.clear()
        self.rewards.clear()
        self.values.clear()
        self.log_probs.clear()
        self.dones.clear()


class AgentStatistics(BaseModel):
    """Statistics for agent performance."""

    total_episodes: int = Field(default=0)
    total_steps: int = Field(default=0)
    total_reward: float = Field(default=0.0)
    average_reward: float = Field(default=0.0)
    success_rate: float = Field(default=0.0)
    successful_episodes: int = Field(default=0)


class MockMAPPOAgent:
    """Mock Multi-Agent PPO agent for grid decision making.

    In production, this would use a real RL framework like RLlib, Ray, or Stable-Baselines3.
    """

    def __init__(
        self,
        agent_id: int,
        observation_dim: int,
        action_dim: int,
        config: MAPPOConfig | None = None
    ):
        """Initialize MAPPO agent.

        Args:
            agent_id: Unique agent identifier
            observation_dim: Dimension of observation space
            action_dim: Dimension of action space
            config: MAPPO configuration
        """
        self.agent_id = agent_id
        self.observation_dim = observation_dim
        self.action_dim = action_dim
        self.config = config or MAPPOConfig()

        # Networks
        self.actor = ActorNetwork(
            input_dim=observation_dim,
            hidden_dim=self.config.hidden_dim,
            output_dim=action_dim
        )
        self.critic = CriticNetwork(
            input_dim=observation_dim,
            hidden_dim=self.config.hidden_dim
        )

        # Memory
        self.memory = AgentMemory()

        # Statistics
        self.stats = AgentStatistics()

        # Training state
        self.training_mode = True

    def select_action(
        self,
        observation: np.ndarray,
        deterministic: bool = False
    ) -> tuple[Action, dict[str, Any]]:
        """Select action based on current policy.

        Args:
            observation: Current state observation
            deterministic: If True, select best action; if False, sample

        Returns:
            Tuple of (action, info_dict)
        """
        # Get action from actor network
        action_vec, log_prob = self.actor.sample_action(observation)

        # Get value estimate
        value = self.critic.forward(observation)

        # Convert action vector to grid Action
        action = self._decode_action(action_vec)

        info = {
            "log_prob": log_prob,
            "value": value,
            "action_vector": action_vec.tolist(),
        }

        return action, info

    def update(
        self,
        observation: Any,
        action: Any,
        reward: float,
        next_observation: Any,
        done: bool
    ) -> dict[str, float]:
        """Update agent with experience.

        Args:
            observation: Current observation
            action: Action taken
            reward: Reward received
            next_observation: Next observation
            done: Whether episode is done

        Returns:
            Training metrics
        """
        # Store in memory (would use for batch updates)
        # For mock, just update statistics

        self.stats.total_steps += 1
        self.stats.total_reward += reward

        if done:
            self.stats.total_episodes += 1
            self.stats.average_reward = (
                self.stats.total_reward / self.stats.total_episodes
            )

        # Mock training metrics
        metrics = {
            "policy_loss": np.random.randn() * 0.1,
            "value_loss": np.random.randn() * 0.1,
            "entropy": np.random.rand() * 0.5,
            "kl_divergence": np.random.rand() * 0.01,
        }

        return metrics

    def save(self, path: str) -> None:
        """Save agent model.

        Args:
            path: Path to save model
        """
        # Mock save - in production would save PyTorch model
        print(f"[Mock] Agent {self.agent_id} model saved to {path}")

    def load(self, path: str) -> None:
        """Load agent model.

        Args:
            path: Path to load model from
        """
        # Mock load
        print(f"[Mock] Agent {self.agent_id} model loaded from {path}")

    def _decode_action(self, action_vec: np.ndarray) -> Action:
        """Decode action vector to grid Action.

        Args:
            action_vec: One-hot or continuous action vector

        Returns:
            Grid action
        """
        # Get operation type (first 6 dimensions)
        op_idx = int(np.argmax(action_vec[:6]))
        operation_type = list(OperationType)[op_idx]

        # Get target element (next dimensions)
        element_idx = int(np.argmax(action_vec[6:26])) if len(action_vec) > 6 else 0
        target_element = f"Breaker_{element_idx}"

        # Get parameters (remaining dimensions)
        parameters = {}
        if operation_type == OperationType.TRANSFER_LOAD:
            if len(action_vec) > 26:
                parameters["amount"] = float(action_vec[26] * 100)  # Scale to MW
                parameters["target_bus"] = int(action_vec[27] * 10) if len(action_vec) > 27 else 0

        return Action(
            agent_id=self.agent_id,
            operation_type=operation_type,
            target_element=target_element,
            parameters=parameters
        )

    def get_statistics(self) -> AgentStatistics:
        """Get agent statistics."""
        return self.stats

    def reset_statistics(self) -> None:
        """Reset agent statistics."""
        self.stats = AgentStatistics()


class MAPPOCoordinator:
    """Coordinator for multiple MAPPO agents."""

    def __init__(
        self,
        num_agents: int,
        observation_dim: int,
        action_dim: int,
        config: MAPPOConfig | None = None
    ):
        """Initialize coordinator.

        Args:
            num_agents: Number of agents
            observation_dim: Observation space dimension
            action_dim: Action space dimension
            config: MAPPO configuration
        """
        self.num_agents = num_agents
        self.config = config or MAPPOConfig()

        # Create agents
        self.agents = [
            MockMAPPOAgent(
                agent_id=i,
                observation_dim=observation_dim,
                action_dim=action_dim,
                config=self.config
            )
            for i in range(num_agents)
        ]

    def select_actions(
        self,
        observations: list[np.ndarray],
        deterministic: bool = False
    ) -> tuple[list[Action], list[dict[str, Any]]]:
        """Select actions for all agents.

        Args:
            observations: Observations for each agent
            deterministic: Whether to use deterministic policy

        Returns:
            Tuple of (actions, infos)
        """
        actions = []
        infos = []

        for i, agent in enumerate(self.agents):
            obs = observations[i] if i < len(observations) else observations[0]
            action, info = agent.select_action(obs, deterministic)
            actions.append(action)
            infos.append(info)

        return actions, infos

    def update_all(
        self,
        observations: list[Any],
        actions: list[Any],
        rewards: list[float],
        next_observations: list[Any],
        dones: list[bool]
    ) -> list[dict[str, float]]:
        """Update all agents.

        Args:
            observations: Observations for each agent
            actions: Actions taken
            rewards: Rewards received
            next_observations: Next observations
            dones: Done flags

        Returns:
            List of training metrics for each agent
        """
        metrics_list = []

        for i, agent in enumerate(self.agents):
            metrics = agent.update(
                observation=observations[i] if i < len(observations) else observations[0],
                action=actions[i] if i < len(actions) else actions[0],
                reward=rewards[i] if i < len(rewards) else rewards[0],
                next_observation=next_observations[i] if i < len(next_observations) else next_observations[0],
                done=dones[i] if i < len(dones) else dones[0]
            )
            metrics_list.append(metrics)

        return metrics_list

    def save_all(self, base_path: str) -> None:
        """Save all agent models."""
        for agent in self.agents:
            agent.save(f"{base_path}/agent_{agent.agent_id}.pt")

    def load_all(self, base_path: str) -> None:
        """Load all agent models."""
        for agent in self.agents:
            agent.load(f"{base_path}/agent_{agent.agent_id}.pt")
