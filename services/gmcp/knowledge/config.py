"""
Configuration for the GMCP Knowledge Graph Service.

Provides Pydantic configuration models for Neo4j connection,
service settings, and knowledge graph parameters.
"""

from typing import Optional

from pydantic import BaseModel, Field
from pydantic_settings import BaseSettings


class Neo4jConfig(BaseModel):
    """Neo4j database configuration."""

    uri: str = Field(
        default="bolt://localhost:7687",
        description="Neo4j connection URI",
    )
    user: str = Field(
        default="neo4j",
        description="Neo4j username",
    )
    password: str = Field(
        default="password",
        description="Neo4j password",
    )
    database: str = Field(
        default="neo4j",
        description="Neo4j database name",
    )
    max_connection_pool_size: int = Field(
        default=50,
        ge=1,
        description="Maximum connection pool size",
    )
    connection_timeout: float = Field(
        default=30.0,
        ge=1.0,
        description="Connection timeout in seconds",
    )
    connection_acquisition_timeout: float = Field(
        default=60.0,
        ge=1.0,
        description="Connection acquisition timeout in seconds",
    )
    encrypted: bool = Field(
        default=False,
        description="Use encrypted connection",
    )


class ReasoningConfig(BaseModel):
    """Knowledge reasoning configuration."""

    max_path_depth: int = Field(
        default=10,
        ge=1,
        le=20,
        description="Maximum path depth for graph traversal",
    )
    max_results: int = Field(
        default=100,
        ge=1,
        le=1000,
        description="Maximum number of results per query",
    )
    enable_caching: bool = Field(
        default=True,
        description="Enable query result caching",
    )
    cache_ttl_seconds: int = Field(
        default=300,
        ge=60,
        description="Cache time-to-live in seconds",
    )
    inference_timeout: float = Field(
        default=30.0,
        ge=1.0,
        description="Inference operation timeout in seconds",
    )


class KnowledgeGraphConfig(BaseModel):
    """Knowledge graph schema configuration."""

    auto_migrate: bool = Field(
        default=True,
        description="Automatically apply schema migrations on startup",
    )
    create_indexes: bool = Field(
        default=True,
        description="Create indexes on startup",
    )
    validate_schema: bool = Field(
        default=True,
        description="Validate schema on startup",
    )


class ServiceSettings(BaseSettings):
    """Knowledge service settings loaded from environment."""

    # Service settings
    service_name: str = Field(
        default="gmcp-knowledge",
        description="Service name",
    )
    host: str = Field(
        default="0.0.0.0",
        description="Service host",
    )
    port: int = Field(
        default=8007,
        description="Service port",
    )
    debug: bool = Field(
        default=False,
        description="Debug mode",
    )
    # JWT Authentication
    jwt_secret_key: str = Field(
        default="dev-secret-key-change-in-production",
        env="JWT_SECRET_KEY",
        description="JWT secret key for token verification",
    )
    log_level: str = Field(
        default="INFO",
        description="Logging level",
    )
    environment: str = Field(
        default="development",
        description="Deployment environment",
    )

    # Neo4j settings
    neo4j_uri: str = Field(
        default="bolt://localhost:7687",
        description="Neo4j connection URI",
    )
    neo4j_user: str = Field(
        default="neo4j",
        description="Neo4j username",
    )
    neo4j_password: str = Field(
        default="password",
        description="Neo4j password",
    )
    neo4j_database: str = Field(
        default="neo4j",
        description="Neo4j database name",
    )

    # Reasoning settings
    max_path_depth: int = Field(
        default=10,
        ge=1,
        le=20,
        description="Maximum path depth for graph traversal",
    )
    max_results: int = Field(
        default=100,
        ge=1,
        le=1000,
        description="Maximum number of results per query",
    )
    enable_caching: bool = Field(
        default=True,
        description="Enable query result caching",
    )

    class Config:
        env_prefix = "KNOWLEDGE_"
        env_file = ".env"
        env_file_encoding = "utf-8"

    def get_neo4j_config(self) -> Neo4jConfig:
        """Build Neo4j configuration from settings."""
        return Neo4jConfig(
            uri=self.neo4j_uri,
            user=self.neo4j_user,
            password=self.neo4j_password,
            database=self.neo4j_database,
        )

    def get_reasoning_config(self) -> ReasoningConfig:
        """Build reasoning configuration from settings."""
        return ReasoningConfig(
            max_path_depth=self.max_path_depth,
            max_results=self.max_results,
            enable_caching=self.enable_caching,
        )


# Global settings instance
_settings: Optional[ServiceSettings] = None


def get_settings() -> ServiceSettings:
    """Get or create service settings instance."""
    global _settings
    if _settings is None:
        _settings = ServiceSettings()
    return _settings
