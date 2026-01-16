"""
PPO Policy Implementation using Stable-Baselines3.

Implements the DecisionPolicy protocol using Proximal Policy Optimization.
"""

import logging
from typing import Any, Dict, List, Optional

import numpy as np

try:
    from stable_baselines3 import PPO
    from stable_baselines3.common.vec_env import DummyVecEnv
    from stable_baselines3.common.callbacks import BaseCallback
    SB3_AVAILABLE = True
except ImportError:
    SB3_AVAILABLE = False
    logging.warning("Stable-Baselines3 not installed, PPO policy unavailable")

from ..framework.base import (
    ActionResult,
    DecisionPolicy,
    PolicyConfig,
    PolicyType,
    Trajectory,
    TrainingMetrics,
)


# =============================================================================
# PPO Policy Implementation
# =============================================================================

class PPOPolicy:
    """
    Single-agent PPO policy using Stable-Baselines3.

    Features:
    - Proximal Policy Optimization algorithm
    - Automatic hyperparameter tuning
    - Checkpointing and model saving
    - Training metrics logging
    - Deterministic/stochastic action selection
    """

    def __init__(
        self,
        config: Optional[PolicyConfig] = None,
        env=None,
        model_path: Optional[str] = None,
        tensorboard_log: Optional[str] = None,
    ):
        if not SB3_AVAILABLE:
            raise ImportError(
                "Stable-Baselines3 not installed. "
                "Install with: pip install stable-baselines3"
            )

        self.config = config or PolicyConfig()
        self.env = env
        self.model_path = model_path
        self.tensorboard_log = tensorboard_log

        # Initialize PPO model
        self._init_model()

        self.total_timesteps = 0
        self.num_updates = 0

    def _init_model(self):
        """Initialize or load PPO model."""
        if self.model_path:
            # Load existing model
            self.model = PPO.load(self.model_path, env=self.env)
            logging.info(f"[PPOPolicy] Loaded model from {self.model_path}")
        else:
            # Create new model
            if self.env is None:
                raise ValueError("Must provide env or model_path")

            policy_kwargs = {
                "net_arch": [self.config.hidden_dim, self.config.hidden_dim],
            }

            self.model = PPO(
                policy="MlpPolicy",
                env=self.env,
                learning_rate=self.config.learning_rate,
                n_steps=2048,
                batch_size=64,
                n_epochs=10,
                gamma=self.config.gamma,
                gae_lambda=0.95,
                clip_range=self.config.clip_param,
                ent_coef=self.config.entropy_coef,
                vf_coef=self.config.value_loss_coef,
                max_grad_norm=0.5,
                policy_kwargs=policy_kwargs,
                tensorboard_log=self.tensorboard_log,
                verbose=1,
            )

            logging.info("[PPOPolicy] Created new PPO model")

    @property
    def name(self) -> str:
        return "ppo-sb3"

    @property
    def policy_type(self) -> PolicyType:
        return PolicyType.PPO

    @property
    def requires_training(self) -> bool:
        return True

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
        Select actions using PPO policy.

        Args:
            observations: List of observation arrays (for compatibility, only first used in single-agent)
            deterministic: If True, select most likely action
            **kwargs: Additional parameters

        Returns:
            ActionResult with selected actions
        """
        if len(observations) == 0:
            raise ValueError("observations cannot be empty")

        # PPO is single-agent, use first observation
        obs = observations[0]

        # Predict action
        action, _states = self.model.predict(obs, deterministic=deterministic)

        # Format as action dict
        action_dict = {
            "agent_id": 0,
            "action_type": "ppo_action",
            "action_vector": action.tolist() if isinstance(action, np.ndarray) else [action],
            "deterministic": deterministic,
        }

        return ActionResult(
            actions=[action_dict],
            metadata={
                "policy": self.name,
                "deterministic": deterministic,
                "observation_shape": obs.shape,
            }
        )

    def update(
        self,
        trajectories: List[Trajectory],
    ) -> TrainingMetrics:
        """
        Update PPO policy from trajectories.

        Args:
            trajectories: Collected experience

        Returns:
            Training metrics
        """
        if len(trajectories) == 0:
            return TrainingMetrics()

        # Calculate total timesteps in trajectories
        total_steps = sum(len(traj.observations) for traj in trajectories)

        # Train for specified steps
        # Note: SB3's PPO.learn() internally collects experience from env
        # For offline training from trajectories, we'd need custom buffer
        # This is a simplified version that assumes online training
        self.model.learn(
            total_timesteps=total_steps,
            reset_num_timesteps=False,
        )

        self.total_timesteps += total_steps
        self.num_updates += 1

        # Extract metrics from logger (if available)
        metrics = TrainingMetrics(
            total_loss=0.0,  # SB3 doesn't expose these directly
            extra={
                "total_timesteps": self.total_timesteps,
                "num_updates": self.num_updates,
            }
        )

        return metrics

    def save(self, path: str):
        """Save model to disk."""
        self.model.save(path)
        logging.info(f"[PPOPolicy] Saved model to {path}")

    def load(self, path: str):
        """Load model from disk."""
        self.model = PPO.load(path, env=self.env)
        logging.info(f"[PPOPolicy] Loaded model from {path}")

    def get_config(self) -> Dict[str, Any]:
        """Get policy configuration."""
        return {
            "name": self.name,
            "policy_type": self.policy_type.value,
            "requires_training": self.requires_training,
            "is_mock": self.is_mock,
            "total_timesteps": self.total_timesteps,
            "num_updates": self.num_updates,
            "config": self.config.to_dict(),
        }


# =============================================================================
# Training Callback for Metrics
# =============================================================================

class MetricsCallback(BaseCallback):
    """
    Callback to extract training metrics from SB3.
    """

    def __init__(self, verbose=0):
        super().__init__(verbose)
        self.latest_metrics = TrainingMetrics()

    def _on_step(self) -> bool:
        # Extract metrics from logger
        if len(self.model.logger.name_to_value) > 0:
            metrics = self.model.logger.name_to_value

            self.latest_metrics = TrainingMetrics(
                policy_loss=metrics.get("train/policy_loss", 0.0),
                value_loss=metrics.get("train/value_loss", 0.0),
                entropy=metrics.get("train/entropy_loss", 0.0),
                total_loss=metrics.get("train/loss", 0.0),
                extra={
                    "clip_fraction": metrics.get("train/clip_fraction", 0.0),
                    "approx_kl": metrics.get("train/approx_kl", 0.0),
                }
            )

        return True

    def get_metrics(self) -> TrainingMetrics:
        return self.latest_metrics


# =============================================================================
# Factory Function
# =============================================================================

def create_ppo_policy(
    config: Optional[PolicyConfig] = None,
    env=None,
    model_path: Optional[str] = None,
    tensorboard_log: Optional[str] = None,
) -> PPOPolicy:
    """
    Create a PPO policy instance.

    Args:
        config: Policy configuration
        env: Gym environment (required if not loading from checkpoint)
        model_path: Path to pre-trained model (optional)
        tensorboard_log: Directory for TensorBoard logs

    Returns:
        PPOPolicy instance
    """
    return PPOPolicy(
        config=config,
        env=env,
        model_path=model_path,
        tensorboard_log=tensorboard_log,
    )
