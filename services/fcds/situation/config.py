"""
Configuration for FCDS Situation Awareness Service
"""

from typing import Dict

from pydantic import BaseModel, Field


class STGNNConfig(BaseModel):
    """Spatio-Temporal Graph Neural Network configuration"""

    hidden_dim: int = Field(default=128, description="Hidden dimension size")
    num_layers: int = Field(default=3, description="Number of GNN layers")
    temporal_window: int = Field(default=12, description="Temporal window size (time steps)")
    num_heads: int = Field(default=4, description="Number of attention heads")
    dropout: float = Field(default=0.1, description="Dropout rate")

    # Temporal attention parameters
    temporal_hidden_dim: int = Field(default=64, description="Temporal attention hidden dimension")

    # Spatial attention parameters
    spatial_hidden_dim: int = Field(default=64, description="Spatial attention hidden dimension")


class SituationConfig(BaseModel):
    """Situation evaluation configuration"""

    # Risk level thresholds
    risk_thresholds: Dict[str, float] = Field(
        default={
            "normal": 0.3,
            "attention": 0.5,
            "warning": 0.7,
            "critical": 0.85,
            "emergency": 0.95,
        },
        description="Risk level thresholds",
    )

    # Update intervals (seconds)
    update_interval: int = Field(default=5, description="Situation update interval in seconds")
    prediction_interval: int = Field(
        default=60, description="Prediction update interval in seconds"
    )

    # Feature weights for multi-factor scoring
    feature_weights: Dict[str, float] = Field(
        default={
            "topology": 0.25,
            "measurement": 0.25,
            "alarm": 0.30,
            "trend": 0.20,
        },
        description="Feature weights for situation scoring",
    )

    # Prediction horizons (minutes)
    prediction_horizons: Dict[str, int] = Field(
        default={
            "immediate": 5,
            "short_term": 15,
            "long_term": 60,
        },
        description="Prediction time horizons in minutes",
    )


class ServiceConfig(BaseModel):
    """Service configuration"""

    host: str = Field(default="0.0.0.0", description="Service host")
    port: int = Field(default=8202, description="Service port")

    # JWT Authentication
    jwt_secret_key: str = Field(
        default="dev-secret-key-change-in-production",
        env="JWT_SECRET_KEY",
        description="JWT secret key for token verification",
    )

    # CORS Configuration
    cors_allowed_origins: list[str] = Field(
        default=["http://localhost:3000", "http://localhost:5173"],
        description="Allowed CORS origins",
    )
    cors_allow_credentials: bool = Field(
        default=True, description="Allow credentials in CORS requests"
    )

    # Model configuration
    stgnn: STGNNConfig = Field(default_factory=STGNNConfig)
    situation: SituationConfig = Field(default_factory=SituationConfig)

    # Logging
    log_level: str = Field(default="INFO", description="Logging level")

    # Performance
    max_workers: int = Field(default=4, description="Max worker threads")
    request_timeout: int = Field(default=30, description="Request timeout in seconds")


# Global configuration instance
config = ServiceConfig()
