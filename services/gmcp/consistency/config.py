"""
Configuration for GMCP Consistency Service.

Provides settings for graph-diagram consistency validation.
"""

from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings


class ValidationConfig(BaseSettings):
    """Validation configuration."""

    node_match_threshold: float = Field(
        default=0.85,
        ge=0.0,
        le=1.0,
        description="Threshold for node matching"
    )
    edge_match_threshold: float = Field(
        default=0.80,
        ge=0.0,
        le=1.0,
        description="Threshold for edge matching"
    )
    label_similarity_threshold: float = Field(
        default=0.90,
        ge=0.0,
        le=1.0,
        description="Threshold for label similarity"
    )
    max_validation_time_seconds: float = Field(
        default=30.0,
        description="Maximum validation time"
    )

    class Config:
        env_prefix = "CONSISTENCY_VALIDATION_"


class MatchingConfig(BaseSettings):
    """Entity matching configuration."""

    use_embeddings: bool = Field(
        default=True,
        description="Use embeddings for matching"
    )
    embedding_dim: int = Field(
        default=128,
        description="Embedding dimension"
    )
    similarity_metric: str = Field(
        default="cosine",
        description="Similarity metric (cosine, euclidean)"
    )

    class Config:
        env_prefix = "CONSISTENCY_MATCHING_"


class ServiceConfig(BaseSettings):
    """Main consistency service configuration."""

    service_name: str = Field(default="gmcp-consistency")
    service_version: str = Field(default="1.0.0")
    host: str = Field(default="0.0.0.0")
    port: int = Field(default=8006)
    workers: int = Field(default=2)
    log_level: str = Field(default="INFO")
    debug: bool = Field(default=False)
    # JWT Authentication
    jwt_secret_key: str = Field(
        default="dev-secret-key-change-in-production",
        env="JWT_SECRET_KEY",
        description="JWT secret key for token verification"
    )

    # Performance targets
    target_accuracy: float = Field(
        default=0.95,
        description="Target validation accuracy"
    )
    target_p99_latency_ms: float = Field(
        default=500.0,
        description="Target P99 latency in ms"
    )

    # Sub-configurations
    validation: ValidationConfig = Field(default_factory=ValidationConfig)
    matching: MatchingConfig = Field(default_factory=MatchingConfig)

    class Config:
        env_prefix = "CONSISTENCY_"


@lru_cache()
def get_config() -> ServiceConfig:
    """Get cached service configuration."""
    return ServiceConfig()
