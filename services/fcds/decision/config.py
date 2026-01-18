"""
FCDS Decision Service Configuration

Configures MAPPO agents, environment simulation, and service settings.
"""

from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field


class MAPPOConfig(BaseModel):
    """Multi-Agent Proximal Policy Optimization configuration."""

    hidden_dim: int = Field(default=256, description="Hidden layer dimension")
    num_agents: int = Field(default=4, description="Number of coordinating agents")
    gamma: float = Field(default=0.99, description="Discount factor")
    lr_actor: float = Field(default=3e-4, description="Actor learning rate")
    lr_critic: float = Field(default=1e-3, description="Critic learning rate")
    clip_param: float = Field(default=0.2, description="PPO clipping parameter")
    max_grad_norm: float = Field(default=0.5, description="Max gradient norm")
    entropy_coef: float = Field(default=0.01, description="Entropy coefficient")
    value_loss_coef: float = Field(default=0.5, description="Value loss coefficient")
    update_epochs: int = Field(default=10, description="PPO update epochs")

    class Config:
        frozen = True


class EnvironmentConfig(BaseModel):
    """Grid environment simulation configuration."""

    max_steps: int = Field(default=50, description="Maximum steps per episode")
    reward_scale: float = Field(default=1.0, description="Reward scaling factor")
    observation_dim: int = Field(default=128, description="Observation space dimension")
    action_dim: int = Field(default=32, description="Action space dimension")
    num_substations: int = Field(default=10, description="Number of substations")
    num_lines: int = Field(default=20, description="Number of transmission lines")
    voltage_levels: list[str] = Field(
        default_factory=lambda: ["500kV", "220kV", "110kV"],
        description="Voltage levels in the grid"
    )

    class Config:
        frozen = True


class DecisionMode(str, Enum):
    """Decision generation mode."""

    FAST = "fast"  # Quick decisions for simple faults
    NORMAL = "normal"  # Standard decision process
    COMPREHENSIVE = "comprehensive"  # Deep analysis for complex faults


class ServiceConfig(BaseModel):
    """FCDS Decision service configuration."""

    host: str = Field(default="0.0.0.0", description="Service host")
    port: int = Field(default=8080, description="Service port")
    log_level: str = Field(default="INFO", description="Logging level")

    # JWT Authentication
    jwt_secret_key: str = Field(
        default="dev-secret-key-change-in-production",
        env="JWT_SECRET_KEY",
        description="JWT secret key for token verification"
    )

    # MAPPO configuration
    mappo: MAPPOConfig = Field(default_factory=MAPPOConfig)

    # Environment configuration
    environment: EnvironmentConfig = Field(default_factory=EnvironmentConfig)

    # Decision configuration
    decision_mode: DecisionMode = Field(
        default=DecisionMode.NORMAL,
        description="Decision generation mode"
    )
    max_decision_steps: int = Field(
        default=10,
        description="Maximum steps in a decision plan"
    )
    safety_threshold: float = Field(
        default=0.95,
        description="Minimum safety score for decisions"
    )

    # Model paths (mock for now)
    model_path: Optional[str] = Field(
        default=None,
        description="Path to pre-trained MAPPO model"
    )

    # Validation settings
    enable_validation: bool = Field(
        default=True,
        description="Enable action validation"
    )
    strict_mode: bool = Field(
        default=True,
        description="Strict validation mode"
    )

    class Config:
        frozen = True


# Global configuration instance
config = ServiceConfig()
