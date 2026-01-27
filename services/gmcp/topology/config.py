"""
Configuration module for GMCP Topology Service.

Defines service configuration with environment variable support.
"""

import os
from functools import lru_cache
from typing import Any, Optional

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings


def _convert_database_url(url: str) -> str:
    """Convert database URL to use asyncpg driver."""
    if not url:
        return url
    if url.startswith("postgres://"):
        return url.replace("postgres://", "postgresql+asyncpg://", 1)
    elif url.startswith("postgresql://") and "+asyncpg" not in url:
        return url.replace("postgresql://", "postgresql+asyncpg://", 1)
    return url


class GNNConfig(BaseSettings):
    """GNN model configuration."""

    node_feature_dim: int = Field(default=64, description="Node feature dimension")
    hidden_dim: int = Field(default=256, description="Hidden layer dimension")
    embedding_dim: int = Field(default=128, description="Output embedding dimension")
    num_attention_heads: int = Field(default=8, description="Number of GAT attention heads")
    num_layers: int = Field(default=6, description="Number of GNN layers")
    dropout: float = Field(default=0.1, description="Dropout rate")
    num_node_types: int = Field(default=10, description="Number of node types")
    node_type_embed_dim: int = Field(default=32, description="Node type embedding dimension")

    class Config:
        env_prefix = "TOPOLOGY_GNN_"


class DatabaseConfig(BaseSettings):
    """Database configuration with DATABASE_URL support."""

    # Primary: Use DATABASE_URL if set (12-factor app standard)
    database_url: Optional[str] = Field(
        default=None,
        description="Database URL (overrides postgres_dsn if set)",
    )

    neo4j_uri: str = Field(default="bolt://localhost:7687", description="Neo4j connection URI")
    neo4j_user: str = Field(default="neo4j", description="Neo4j username")
    # WARNING: Must be set via environment variable in production
    neo4j_password: str = Field(default="DEV_ONLY_PASSWORD", description="Neo4j password")
    postgres_dsn: str = Field(
        default="postgresql+asyncpg://grid_user:DEV_ONLY_PASSWORD@localhost:5432/grid_autopilot",
        description="PostgreSQL connection string",
    )
    milvus_host: str = Field(default="localhost", description="Milvus host")
    milvus_port: int = Field(default=19530, description="Milvus port")
    redis_url: str = Field(default="redis://localhost:6379", description="Redis connection URL")

    def __init__(self, **data):
        # Check environment variable first
        env_url = os.environ.get("DATABASE_URL") or os.environ.get("TOPOLOGY_DB_DATABASE_URL")
        if env_url and "database_url" not in data:
            data["database_url"] = _convert_database_url(env_url)
        super().__init__(**data)

    @property
    def url(self) -> str:
        """Get the effective database URL."""
        if self.database_url:
            return _convert_database_url(self.database_url)
        return self.postgres_dsn

    class Config:
        env_prefix = "TOPOLOGY_DB_"


class ModelConfig(BaseSettings):
    """Model inference configuration."""

    model_path: str = Field(
        default="/models/topology_gnn.pt",
        description="Path to trained GNN model",
    )
    link_predictor_path: str = Field(
        default="/models/link_predictor.pt",
        description="Path to link predictor model",
    )
    change_detector_path: str = Field(
        default="/models/change_detector.pt",
        description="Path to change detector model",
    )
    device: str = Field(default="cuda", description="Inference device (cuda/cpu)")
    batch_size: int = Field(default=32, description="Inference batch size")
    max_nodes: int = Field(default=10000, description="Maximum nodes per graph")
    max_edges: int = Field(default=50000, description="Maximum edges per graph")

    class Config:
        env_prefix = "TOPOLOGY_MODEL_"


class ServiceConfig(BaseSettings):
    """Main service configuration."""

    service_name: str = Field(default="gmcp-topology", description="Service name")
    service_version: str = Field(default="0.1.0", description="Service version")
    host: str = Field(default="0.0.0.0", description="Service host")
    port: int = Field(default=8005, description="Service port")
    workers: int = Field(default=4, description="Number of worker processes")
    log_level: str = Field(default="INFO", description="Logging level")
    debug: bool = Field(default=False, description="Debug mode")

    # JWT Authentication
    # WARNING: Must be set via environment variable in production!
    jwt_secret_key: str = Field(
        default="DEV_ONLY_INSECURE_KEY_DO_NOT_USE_IN_PRODUCTION",
        env="JWT_SECRET_KEY",
        description="JWT secret key for token verification",
    )

    # Performance targets
    target_accuracy: float = Field(default=0.95, description="Target accuracy threshold")
    target_p99_latency_ms: float = Field(default=50.0, description="Target P99 latency in ms")
    target_throughput: int = Field(default=100, description="Target graphs per second")

    # Sub-configurations
    gnn: GNNConfig = Field(default_factory=GNNConfig)
    database: DatabaseConfig = Field(default_factory=DatabaseConfig)
    model: ModelConfig = Field(default_factory=ModelConfig)

    # Node type mapping
    node_type_map: dict[str, int] = Field(
        default={
            "substation": 0,
            "busbar": 1,
            "switch": 2,
            "transformer": 3,
            "line_segment": 4,
            "generator": 5,
            "load": 6,
            "capacitor": 7,
            "reactor": 8,
            "virtual": 9,
        },
        description="Mapping from node type names to indices",
    )

    # Change detection configuration
    num_change_types: int = Field(
        default=5,
        description="Number of topology change types",
    )
    num_node_classes: int = Field(
        default=10,
        description="Number of node classification classes",
    )

    class Config:
        env_prefix = "TOPOLOGY_"
        env_nested_delimiter = "__"

    @field_validator("log_level")
    @classmethod
    def validate_log_level(cls, v: str) -> str:
        valid_levels = {"DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"}
        v_upper = v.upper()
        if v_upper not in valid_levels:
            raise ValueError(f"log_level must be one of {valid_levels}")
        return v_upper

    def get_gnn_config_dict(self) -> dict[str, Any]:
        """Get GNN configuration as a dictionary for model initialization."""
        return {
            "node_feature_dim": self.gnn.node_feature_dim,
            "hidden_dim": self.gnn.hidden_dim,
            "embedding_dim": self.gnn.embedding_dim,
            "num_attention_heads": self.gnn.num_attention_heads,
            "num_layers": self.gnn.num_layers,
            "dropout": self.gnn.dropout,
            "num_node_types": self.gnn.num_node_types,
            "node_type_embed_dim": self.gnn.node_type_embed_dim,
        }


@lru_cache()
def get_config() -> ServiceConfig:
    """Get cached service configuration."""
    return ServiceConfig()
