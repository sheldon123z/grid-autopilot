"""
Decision Policy Protocol - Model-agnostic interface for decision generation.

This module defines the standard interface that ANY decision-making approach
must implement to be used in the fault handling pipeline.

Design Philosophy:
- The RL algorithm (MAPPO/PPO/etc.) is an implementation detail
- Focus on action generation and validation contracts
- Support rule-based, RL-based, LLM-based, and hybrid approaches
- Enable A/B testing between different policy implementations
"""

from abc import abstractmethod
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional, Protocol, runtime_checkable

import numpy as np

# =============================================================================
# Enums and Types (Compatible with existing decision module)
# =============================================================================


class PolicyType(str, Enum):
    """Types of decision policies."""

    MOCK = "mock"
    RULE_BASED = "rule-based"
    PPO = "ppo"
    MAPPO = "mappo"
    IMITATION = "imitation"
    MCTS = "mcts"
    LLM = "llm"
    HYBRID = "hybrid"


@dataclass
class PolicyConfig:
    """Configuration for decision policies."""

    hidden_dim: int = 256
    num_agents: int = 4
    observation_dim: int = 128
    action_dim: int = 32
    gamma: float = 0.99
    learning_rate: float = 3e-4
    clip_param: float = 0.2  # PPO clipping
    entropy_coef: float = 0.01
    value_loss_coef: float = 0.5

    # Hybrid policy settings
    safety_override: bool = True
    rl_weight: float = 0.7  # Weight for RL vs rule-based in hybrid

    # Additional settings
    extra: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "hidden_dim": self.hidden_dim,
            "num_agents": self.num_agents,
            "observation_dim": self.observation_dim,
            "action_dim": self.action_dim,
            "gamma": self.gamma,
            "learning_rate": self.learning_rate,
            "clip_param": self.clip_param,
            "entropy_coef": self.entropy_coef,
            "value_loss_coef": self.value_loss_coef,
            "safety_override": self.safety_override,
            "rl_weight": self.rl_weight,
            **self.extra,
        }


# =============================================================================
# Action and Result Types
# =============================================================================


@dataclass
class ActionResult:
    """
    Result of action selection from a policy.

    Compatible with existing Action model in decision_generator.py.
    """

    actions: List[Dict[str, Any]]  # List of action dicts per agent
    log_probs: Optional[np.ndarray] = None  # Log probabilities (for RL)
    values: Optional[np.ndarray] = None  # Value estimates (for RL)
    metadata: Dict[str, Any] = field(default_factory=dict)

    @property
    def num_actions(self) -> int:
        return len(self.actions)

    def get_action(self, agent_id: int) -> Optional[Dict[str, Any]]:
        """Get action for specific agent."""
        for action in self.actions:
            if action.get("agent_id") == agent_id:
                return action
        return None


@dataclass
class TrainingMetrics:
    """Metrics from a training update step."""

    policy_loss: float = 0.0
    value_loss: float = 0.0
    entropy: float = 0.0
    kl_divergence: float = 0.0
    total_loss: float = 0.0
    extra: Dict[str, Any] = field(default_factory=dict)


@dataclass
class Trajectory:
    """Single trajectory for training."""

    observations: np.ndarray  # (timesteps, obs_dim)
    actions: np.ndarray  # (timesteps, action_dim)
    rewards: np.ndarray  # (timesteps,)
    dones: np.ndarray  # (timesteps,)
    next_observations: Optional[np.ndarray] = None
    log_probs: Optional[np.ndarray] = None
    values: Optional[np.ndarray] = None


# =============================================================================
# Protocol Definition
# =============================================================================


@runtime_checkable
class DecisionPolicy(Protocol):
    """
    Model-agnostic interface for ANY decision-making approach.

    Any implementation must satisfy this interface to be used in the
    fault handling pipeline. The DecisionGenerator consumes this interface.

    Functional Requirements:
    - Action generation for fault handling decisions
    - Optional training capability (for RL methods)
    - Compatibility with existing Action/Decision models
    - Support for deterministic and stochastic action selection

    Example Implementations:
    - MockPolicy: Random actions for testing
    - RuleBasedPolicy: Expert rule system
    - PPOPolicy: Single-agent RL (Stable-Baselines3)
    - MAPPOPolicy: Multi-agent RL
    - LLMPolicy: LLM-based reasoning
    - HybridPolicy: Rule + RL combination
    """

    @property
    @abstractmethod
    def name(self) -> str:
        """Unique identifier for this policy implementation."""
        ...

    @property
    @abstractmethod
    def policy_type(self) -> PolicyType:
        """Type of policy (rule-based, rl, hybrid, etc.)."""
        ...

    @property
    @abstractmethod
    def requires_training(self) -> bool:
        """Whether this policy needs online training."""
        ...

    @property
    @abstractmethod
    def is_mock(self) -> bool:
        """Whether this is a mock/fallback implementation."""
        ...

    @abstractmethod
    def select_actions(
        self,
        observations: List[np.ndarray],
        deterministic: bool = False,
        **kwargs,
    ) -> ActionResult:
        """
        Generate actions for all agents from observations.

        Args:
            observations: List of observation arrays, one per agent
            deterministic: If True, select most likely action (no exploration)
            **kwargs: Additional policy-specific parameters

        Returns:
            ActionResult containing actions for all agents
        """
        ...

    @abstractmethod
    def update(
        self,
        trajectories: List[Trajectory],
    ) -> TrainingMetrics:
        """
        Update policy from collected experience (for trainable policies).

        Args:
            trajectories: List of trajectories from environment interaction

        Returns:
            TrainingMetrics from the update step

        Note:
            For non-trainable policies (rule-based, LLM), this is a no-op
            that returns zero metrics.
        """
        ...

    def reset(self) -> None:
        """Reset internal state (e.g., recurrent hidden states)."""
        pass

    def save(self, path: str) -> None:
        """Save policy to disk."""
        pass

    def load(self, path: str) -> None:
        """Load policy from disk."""
        pass

    def get_config(self) -> Dict[str, Any]:
        """Get policy configuration for logging/debugging."""
        return {
            "name": self.name,
            "policy_type": self.policy_type.value,
            "requires_training": self.requires_training,
            "is_mock": self.is_mock,
        }


# =============================================================================
# Base Implementation Helper
# =============================================================================


class BaseDecisionPolicy:
    """
    Optional base class providing common functionality.

    Implementations can inherit from this class or implement the protocol directly.
    """

    def __init__(
        self,
        name: str,
        policy_type: PolicyType,
        config: Optional[PolicyConfig] = None,
        requires_training: bool = False,
        is_mock: bool = False,
    ):
        self._name = name
        self._policy_type = policy_type
        self._config = config or PolicyConfig()
        self._requires_training = requires_training
        self._is_mock = is_mock

    @property
    def name(self) -> str:
        return self._name

    @property
    def policy_type(self) -> PolicyType:
        return self._policy_type

    @property
    def requires_training(self) -> bool:
        return self._requires_training

    @property
    def is_mock(self) -> bool:
        return self._is_mock

    @property
    def config(self) -> PolicyConfig:
        return self._config

    def reset(self) -> None:
        """Reset internal state - override in subclass if needed."""
        pass

    def save(self, path: str) -> None:
        """Save policy - override in subclass if needed."""
        import json

        config_path = f"{path}.config.json"
        with open(config_path, "w") as f:
            json.dump(self.get_config(), f)

    def load(self, path: str) -> None:
        """Load policy - override in subclass if needed."""
        pass

    def get_config(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "policy_type": self.policy_type.value,
            "requires_training": self.requires_training,
            "is_mock": self.is_mock,
            "config": self._config.to_dict(),
        }

    # Default no-op update for non-trainable policies
    def update(self, trajectories: List[Trajectory]) -> TrainingMetrics:
        """Default no-op update for non-trainable policies."""
        return TrainingMetrics()
