"""
Configuration module for GMCP Digital Twin Service.

Provides service configuration with environment variable support
using Pydantic Settings.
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
    elif url.startswith("postgresql://"):
        return url.replace("postgresql://", "postgresql+asyncpg://", 1)
    return url


class DatabaseConfig(BaseSettings):
    """PostgreSQL database configuration with DATABASE_URL support."""

    # Primary: Use DATABASE_URL if set (12-factor app standard)
    database_url: Optional[str] = Field(
        default=None,
        description="Database URL (overrides postgres_dsn if set)",
    )

    # Fallback: Direct DSN
    postgres_dsn: str = Field(
        default="postgresql+asyncpg://grid_user:grid_password_change_me@localhost:5432/grid_autopilot",
        description="PostgreSQL connection string",
    )
    pool_size: int = Field(default=10, description="Connection pool size")
    pool_overflow: int = Field(default=5, description="Max overflow connections")
    pool_timeout: int = Field(default=30, description="Connection timeout seconds")

    def __init__(self, **data):
        # Check environment variable first
        env_url = os.environ.get("DATABASE_URL") or os.environ.get("DIGITAL_TWIN_DB_DATABASE_URL")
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
        env_prefix = "DIGITAL_TWIN_DB_"


class RedisConfig(BaseSettings):
    """Redis cache configuration."""

    redis_url: str = Field(
        default="redis://localhost:6379/0",
        description="Redis connection URL",
    )
    key_prefix: str = Field(default="digital-twin", description="Cache key prefix")
    default_ttl_seconds: int = Field(default=300, description="Default cache TTL")
    max_connections: int = Field(default=10, description="Max Redis connections")
    socket_timeout: float = Field(default=5.0, description="Socket timeout")

    class Config:
        env_prefix = "DIGITAL_TWIN_REDIS_"


class KafkaConfig(BaseSettings):
    """Kafka consumer configuration."""

    bootstrap_servers: str = Field(
        default="localhost:9092",
        description="Kafka bootstrap servers",
    )
    group_id: str = Field(
        default="digital-twin-consumer",
        description="Consumer group ID",
    )
    state_topics: list[str] = Field(
        default=[
            "gmcp.state.equipment",
            "gmcp.state.measurements",
            "gmcp.alarms.active",
        ],
        description="State event topics to consume",
    )
    auto_offset_reset: str = Field(
        default="latest",
        description="Auto offset reset policy",
    )
    enable_auto_commit: bool = Field(
        default=True,
        description="Enable auto commit",
    )

    class Config:
        env_prefix = "DIGITAL_TWIN_KAFKA_"


class ExternalServicesConfig(BaseSettings):
    """External service URLs and timeouts."""

    topology_url: str = Field(
        default="http://gmcp-topology:8005",
        description="Topology service URL",
    )
    knowledge_url: str = Field(
        default="http://gmcp-knowledge:8007",
        description="Knowledge service URL",
    )
    risk_check_url: str = Field(
        default="http://isdp-risk-check:8012",
        description="Risk-check service URL",
    )
    request_timeout_seconds: float = Field(
        default=10.0,
        description="External service request timeout",
    )

    # Circuit breaker configuration
    circuit_failure_threshold: int = Field(
        default=5,
        description="Failures before circuit opens",
    )
    circuit_success_threshold: int = Field(
        default=3,
        description="Successes before circuit closes",
    )
    circuit_timeout_seconds: float = Field(
        default=30.0,
        description="Time before half-open state",
    )

    class Config:
        env_prefix = "DIGITAL_TWIN_EXT_"


class StorageConfig(BaseSettings):
    """3D asset file storage configuration."""

    asset_storage_path: str = Field(
        default="/data/assets",
        description="Path for 3D asset storage",
    )
    max_asset_size_mb: int = Field(
        default=100,
        description="Maximum asset file size in MB",
    )
    allowed_formats: list[str] = Field(
        default=["gltf", "glb"],
        description="Allowed 3D model formats",
    )
    generate_thumbnails: bool = Field(
        default=True,
        description="Generate asset thumbnails",
    )

    class Config:
        env_prefix = "DIGITAL_TWIN_STORAGE_"


class SimulationConfig(BaseSettings):
    """Simulation engine configuration."""

    max_concurrent_simulations: int = Field(
        default=5,
        description="Maximum concurrent simulations",
    )
    default_frame_rate: int = Field(
        default=60,
        description="Default simulation frame rate (FPS)",
    )
    max_simulation_duration_seconds: int = Field(
        default=3600,
        description="Maximum simulation duration (1 hour)",
    )
    enable_power_flow_integration: bool = Field(
        default=True,
        description="Enable power flow calculation during simulation",
    )
    power_flow_interval_frames: int = Field(
        default=60,
        description="Frames between power flow calculations",
    )

    class Config:
        env_prefix = "DIGITAL_TWIN_SIM_"


class WebSocketConfig(BaseSettings):
    """WebSocket configuration."""

    max_connections_per_scene: int = Field(
        default=100,
        description="Max WebSocket connections per scene",
    )
    ping_interval_seconds: float = Field(
        default=30.0,
        description="WebSocket ping interval",
    )
    ping_timeout_seconds: float = Field(
        default=10.0,
        description="WebSocket ping timeout",
    )
    state_update_batch_interval_ms: int = Field(
        default=100,
        description="Batch interval for state updates",
    )
    max_message_size_bytes: int = Field(
        default=1048576,  # 1MB
        description="Maximum WebSocket message size",
    )

    class Config:
        env_prefix = "DIGITAL_TWIN_WS_"


class ServiceConfig(BaseSettings):
    """Main service configuration."""

    service_name: str = Field(default="gmcp-digital-twin", description="Service name")
    service_version: str = Field(default="1.0.0", description="Service version")
    host: str = Field(default="0.0.0.0", description="Service host")
    port: int = Field(default=8010, description="Service port")
    workers: int = Field(default=4, description="Number of worker processes")
    log_level: str = Field(default="INFO", description="Logging level")
    debug: bool = Field(default=False, description="Debug mode")
    # JWT Authentication
    jwt_secret_key: str = Field(
        default="dev-secret-key-change-in-production",
        env="JWT_SECRET_KEY",
        description="JWT secret key for token verification",
    )

    # CORS configuration
    cors_origins: list[str] = Field(
        default=["*"],
        description="Allowed CORS origins",
    )

    # Sub-configurations
    database: DatabaseConfig = Field(default_factory=DatabaseConfig)
    redis: RedisConfig = Field(default_factory=RedisConfig)
    kafka: KafkaConfig = Field(default_factory=KafkaConfig)
    external_services: ExternalServicesConfig = Field(default_factory=ExternalServicesConfig)
    storage: StorageConfig = Field(default_factory=StorageConfig)
    simulation: SimulationConfig = Field(default_factory=SimulationConfig)
    websocket: WebSocketConfig = Field(default_factory=WebSocketConfig)

    class Config:
        env_prefix = "DIGITAL_TWIN_"
        env_nested_delimiter = "__"

    @field_validator("log_level")
    @classmethod
    def validate_log_level(cls, v: str) -> str:
        """Validate log level is valid."""
        valid_levels = {"DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"}
        v_upper = v.upper()
        if v_upper not in valid_levels:
            raise ValueError(f"log_level must be one of {valid_levels}")
        return v_upper

    def get_database_url(self) -> str:
        """Get database URL for SQLAlchemy."""
        return self.database.url

    def get_redis_config_dict(self) -> dict[str, Any]:
        """Get Redis configuration as dictionary."""
        return {
            "redis_url": self.redis.redis_url,
            "key_prefix": self.redis.key_prefix,
            "default_ttl_seconds": self.redis.default_ttl_seconds,
            "max_connections": self.redis.max_connections,
            "socket_timeout": self.redis.socket_timeout,
        }


@lru_cache()
def get_config() -> ServiceConfig:
    """Get cached service configuration."""
    return ServiceConfig()
