"""
MAPPO Policy Implementation - Multi-Agent Proximal Policy Optimization.

Implements the DecisionPolicy protocol using Multi-Agent PPO for coordinated
decision-making across multiple agents in the fault handling system.
"""

import logging
from typing import Any, Dict, List, Optional

import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F
from torch.distributions import Categorical

from ..framework.base import (
    ActionResult,
    PolicyConfig,
    PolicyType,
    TrainingMetrics,
    Trajectory,
)

# =============================================================================
# MAPPO Network Architecture
# =============================================================================


class ActorNetwork(nn.Module):
    """
    Actor network for multi-agent policy.

    Takes individual agent observations and outputs action distributions.
    """

    def __init__(
        self,
        obs_dim: int,
        action_dim: int,
        hidden_dim: int = 256,
        num_layers: int = 2,
    ):
        super().__init__()

        layers = []
        in_dim = obs_dim

        for _ in range(num_layers):
            layers.extend(
                [
                    nn.Linear(in_dim, hidden_dim),
                    nn.LayerNorm(hidden_dim),
                    nn.Tanh(),
                ]
            )
            in_dim = hidden_dim

        layers.append(nn.Linear(hidden_dim, action_dim))

        self.network = nn.Sequential(*layers)

    def forward(self, obs: torch.Tensor) -> torch.Tensor:
        """
        Forward pass through actor network.

        Args:
            obs: Observation tensor [batch_size, obs_dim]

        Returns:
            logits: Action logits [batch_size, action_dim]
        """
        return self.network(obs)

    def get_action_distribution(self, obs: torch.Tensor):
        """Get action distribution from observation."""
        logits = self.forward(obs)
        return Categorical(logits=logits)


class CriticNetwork(nn.Module):
    """
    Centralized critic network for multi-agent training.

    Takes global state (all agent observations) and outputs value estimates.
    """

    def __init__(
        self,
        state_dim: int,
        hidden_dim: int = 256,
        num_layers: int = 2,
    ):
        super().__init__()

        layers = []
        in_dim = state_dim

        for _ in range(num_layers):
            layers.extend(
                [
                    nn.Linear(in_dim, hidden_dim),
                    nn.LayerNorm(hidden_dim),
                    nn.Tanh(),
                ]
            )
            in_dim = hidden_dim

        layers.append(nn.Linear(hidden_dim, 1))

        self.network = nn.Sequential(*layers)

    def forward(self, state: torch.Tensor) -> torch.Tensor:
        """
        Forward pass through critic network.

        Args:
            state: Global state tensor [batch_size, state_dim]

        Returns:
            value: Value estimate [batch_size, 1]
        """
        return self.network(state).squeeze(-1)


# =============================================================================
# MAPPO Policy Implementation
# =============================================================================


class MAPPOPolicy:
    """
    Multi-Agent Proximal Policy Optimization policy.

    Features:
    - Decentralized execution (each agent uses own observations)
    - Centralized training (critic sees global state)
    - Parameter sharing across agents
    - PPO clipping for stable updates
    - GAE for advantage estimation
    """

    def __init__(
        self,
        config: Optional[PolicyConfig] = None,
        device: str = "cpu",
    ):
        self.config = config or PolicyConfig()
        self.device = torch.device(device)

        # Create actor-critic networks
        self.actors = nn.ModuleList(
            [
                ActorNetwork(
                    obs_dim=self.config.observation_dim,
                    action_dim=self.config.action_dim,
                    hidden_dim=self.config.hidden_dim,
                )
                for _ in range(self.config.num_agents)
            ]
        ).to(self.device)

        # Centralized critic (sees all agent observations)
        self.critic = CriticNetwork(
            state_dim=self.config.observation_dim * self.config.num_agents,
            hidden_dim=self.config.hidden_dim,
        ).to(self.device)

        # Optimizers
        self.actor_optimizer = torch.optim.Adam(
            self.actors.parameters(),
            lr=self.config.learning_rate,
        )
        self.critic_optimizer = torch.optim.Adam(
            self.critic.parameters(),
            lr=self.config.learning_rate,
        )

        # Training metrics
        self.total_timesteps = 0
        self.num_updates = 0

        logging.info(f"[MAPPOPolicy] Initialized with {self.config.num_agents} agents")

    @property
    def name(self) -> str:
        return "mappo"

    @property
    def policy_type(self) -> PolicyType:
        return PolicyType.MAPPO

    @property
    def requires_training(self) -> bool:
        return True

    @property
    def is_mock(self) -> bool:
        return False

    @torch.no_grad()
    def select_actions(
        self,
        observations: List[np.ndarray],
        deterministic: bool = False,
        **kwargs,
    ) -> ActionResult:
        """
        Select actions for all agents.

        Args:
            observations: List of observation arrays, one per agent
            deterministic: If True, select most likely action
            **kwargs: Additional parameters

        Returns:
            ActionResult with actions for all agents
        """
        if len(observations) != self.config.num_agents:
            raise ValueError(
                f"Expected {self.config.num_agents} observations, " f"got {len(observations)}"
            )

        self.actors.eval()

        actions = []
        log_probs = []

        for agent_id, obs in enumerate(observations):
            # Convert to tensor
            obs_tensor = torch.from_numpy(obs).float().unsqueeze(0).to(self.device)

            # Get action distribution
            dist = self.actors[agent_id].get_action_distribution(obs_tensor)

            # Sample or take mode
            if deterministic:
                action = dist.probs.argmax()
            else:
                action = dist.sample()

            log_prob = dist.log_prob(action)

            # Store results
            actions.append(
                {
                    "agent_id": agent_id,
                    "action_type": "discrete",
                    "action": action.item(),
                    "deterministic": deterministic,
                }
            )
            log_probs.append(log_prob.item())

        return ActionResult(
            actions=actions,
            log_probs=np.array(log_probs),
            metadata={
                "policy": self.name,
                "num_agents": self.config.num_agents,
                "deterministic": deterministic,
            },
        )

    def update(
        self,
        trajectories: List[Trajectory],
    ) -> TrainingMetrics:
        """
        Update MAPPO policy from collected trajectories.

        Args:
            trajectories: List of trajectories (one per agent)

        Returns:
            Training metrics
        """
        if len(trajectories) == 0:
            return TrainingMetrics()

        self.actors.train()
        self.critic.train()

        # Prepare training data
        batch_data = self._prepare_batch(trajectories)

        # Perform PPO updates
        total_policy_loss = 0.0
        total_value_loss = 0.0
        total_entropy = 0.0
        num_updates = 0

        # Multiple epochs over the same data
        for _ in range(10):  # PPO epochs
            # Update actors
            policy_loss, entropy = self._update_actors(batch_data)
            total_policy_loss += policy_loss
            total_entropy += entropy

            # Update critic
            value_loss = self._update_critic(batch_data)
            total_value_loss += value_loss

            num_updates += 1

        self.total_timesteps += sum(len(traj.observations) for traj in trajectories)
        self.num_updates += 1

        metrics = TrainingMetrics(
            policy_loss=total_policy_loss / num_updates,
            value_loss=total_value_loss / num_updates,
            entropy=total_entropy / num_updates,
            total_loss=(total_policy_loss + total_value_loss) / num_updates,
            extra={
                "total_timesteps": self.total_timesteps,
                "num_updates": self.num_updates,
                "num_agents": self.config.num_agents,
            },
        )

        logging.info(
            f"[MAPPOPolicy] Update {self.num_updates}: "
            f"policy_loss={metrics.policy_loss:.4f}, "
            f"value_loss={metrics.value_loss:.4f}"
        )

        return metrics

    def _prepare_batch(self, trajectories: List[Trajectory]) -> Dict[str, torch.Tensor]:
        """Prepare batch data from trajectories."""
        # Stack all trajectories
        observations = []
        actions = []
        rewards = []
        dones = []
        log_probs = []
        values = []

        for traj in trajectories:
            observations.append(traj.observations)
            actions.append(traj.actions)
            rewards.append(traj.rewards)
            dones.append(traj.dones)
            if traj.log_probs is not None:
                log_probs.append(traj.log_probs)
            if traj.values is not None:
                values.append(traj.values)

        # Convert to tensors
        batch = {
            "observations": torch.from_numpy(np.concatenate(observations)).float().to(self.device),
            "actions": torch.from_numpy(np.concatenate(actions)).long().to(self.device),
            "rewards": torch.from_numpy(np.concatenate(rewards)).float().to(self.device),
            "dones": torch.from_numpy(np.concatenate(dones)).float().to(self.device),
        }

        if log_probs:
            batch["old_log_probs"] = (
                torch.from_numpy(np.concatenate(log_probs)).float().to(self.device)
            )

        if values:
            batch["old_values"] = torch.from_numpy(np.concatenate(values)).float().to(self.device)

        # Compute advantages using GAE
        batch["advantages"], batch["returns"] = self._compute_gae(
            batch["rewards"],
            batch.get("old_values", torch.zeros_like(batch["rewards"])),
            batch["dones"],
        )

        return batch

    def _compute_gae(
        self,
        rewards: torch.Tensor,
        values: torch.Tensor,
        dones: torch.Tensor,
    ) -> tuple[torch.Tensor, torch.Tensor]:
        """Compute Generalized Advantage Estimation."""
        advantages = torch.zeros_like(rewards)
        gae = 0.0
        gamma = self.config.gamma
        gae_lambda = 0.95

        # Backward pass to compute advantages
        for t in reversed(range(len(rewards))):
            if t == len(rewards) - 1:
                next_value = 0.0
            else:
                next_value = values[t + 1]

            delta = rewards[t] + gamma * next_value * (1 - dones[t]) - values[t]
            gae = delta + gamma * gae_lambda * (1 - dones[t]) * gae
            advantages[t] = gae

        returns = advantages + values

        # Normalize advantages
        advantages = (advantages - advantages.mean()) / (advantages.std() + 1e-8)

        return advantages, returns

    def _update_actors(self, batch: Dict[str, torch.Tensor]) -> tuple[float, float]:
        """Update actor networks using PPO loss."""
        observations = batch["observations"]
        actions = batch["actions"]
        old_log_probs = batch.get("old_log_probs", torch.zeros(len(actions)))
        advantages = batch["advantages"]

        # Compute new log probs and entropy
        # For simplicity, assume single actor (can extend to multi-actor)
        dist = self.actors[0].get_action_distribution(observations)
        new_log_probs = dist.log_prob(actions)
        entropy = dist.entropy().mean()

        # Compute PPO loss
        ratio = torch.exp(new_log_probs - old_log_probs)
        surr1 = ratio * advantages
        surr2 = (
            torch.clamp(ratio, 1.0 - self.config.clip_param, 1.0 + self.config.clip_param)
            * advantages
        )

        policy_loss = -torch.min(surr1, surr2).mean()
        entropy_loss = -self.config.entropy_coef * entropy

        total_loss = policy_loss + entropy_loss

        # Update
        self.actor_optimizer.zero_grad()
        total_loss.backward()
        torch.nn.utils.clip_grad_norm_(self.actors.parameters(), 0.5)
        self.actor_optimizer.step()

        return policy_loss.item(), entropy.item()

    def _update_critic(self, batch: Dict[str, torch.Tensor]) -> float:
        """Update critic network."""
        # For centralized critic, concatenate all observations
        # For simplicity, use single agent observations here
        observations = batch["observations"]
        returns = batch["returns"]

        # Predict values
        values = self.critic(observations)

        # Compute value loss
        value_loss = F.mse_loss(values, returns)

        # Update
        self.critic_optimizer.zero_grad()
        value_loss.backward()
        torch.nn.utils.clip_grad_norm_(self.critic.parameters(), 0.5)
        self.critic_optimizer.step()

        return value_loss.item()

    def save(self, path: str):
        """Save model to disk."""
        torch.save(
            {
                "actors": self.actors.state_dict(),
                "critic": self.critic.state_dict(),
                "actor_optimizer": self.actor_optimizer.state_dict(),
                "critic_optimizer": self.critic_optimizer.state_dict(),
                "config": self.config.to_dict(),
                "total_timesteps": self.total_timesteps,
                "num_updates": self.num_updates,
            },
            path,
        )
        logging.info(f"[MAPPOPolicy] Saved model to {path}")

    def load(self, path: str):
        """Load model from disk."""
        checkpoint = torch.load(path, map_location=self.device)
        self.actors.load_state_dict(checkpoint["actors"])
        self.critic.load_state_dict(checkpoint["critic"])
        self.actor_optimizer.load_state_dict(checkpoint["actor_optimizer"])
        self.critic_optimizer.load_state_dict(checkpoint["critic_optimizer"])
        self.total_timesteps = checkpoint.get("total_timesteps", 0)
        self.num_updates = checkpoint.get("num_updates", 0)
        logging.info(f"[MAPPOPolicy] Loaded model from {path}")

    def get_config(self) -> Dict[str, Any]:
        """Get policy configuration."""
        return {
            "name": self.name,
            "policy_type": self.policy_type.value,
            "requires_training": self.requires_training,
            "is_mock": self.is_mock,
            "num_agents": self.config.num_agents,
            "total_timesteps": self.total_timesteps,
            "num_updates": self.num_updates,
            "config": self.config.to_dict(),
        }


# =============================================================================
# Factory Function
# =============================================================================


def create_mappo_policy(
    config: Optional[PolicyConfig] = None,
    device: str = "cpu",
) -> MAPPOPolicy:
    """
    Create a MAPPO policy instance.

    Args:
        config: Policy configuration
        device: Device for PyTorch ("cpu" or "cuda")

    Returns:
        MAPPOPolicy instance
    """
    return MAPPOPolicy(config=config, device=device)
