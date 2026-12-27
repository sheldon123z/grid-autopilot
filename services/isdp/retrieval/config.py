"""
Configuration for ISDP Retrieval Service.

Provides Pydantic-based configuration models for Milvus vector database,
embedding generation, and service settings with environment variable support.
"""

from enum import Enum, StrEnum
from typing import Optional

from pydantic import BaseModel, Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class SearchMetric(StrEnum):
    """Vector similarity metric enumeration."""

    COSINE = "COSINE"
    L2 = "L2"
    IP = "IP"  # Inner Product


class IndexType(StrEnum):
    """Milvus index type enumeration."""

    HNSW = "HNSW"
    IVF_FLAT = "IVF_FLAT"
    IVF_SQ8 = "IVF_SQ8"
    FLAT = "FLAT"


class MilvusConfig(BaseModel):
    """Milvus vector database configuration."""

    host: str = Field(
        default="localhost",
        description="Milvus server host",
    )
    port: int = Field(
        default=19530,
        ge=1,
        le=65535,
        description="Milvus server port",
    )
    collection_name: str = Field(
        default="isdp_knowledge",
        min_length=1,
        max_length=255,
        description="Default collection name for knowledge documents",
    )
    dim: int = Field(
        default=1024,
        ge=1,
        le=32768,
        description="Embedding dimension (BGE-M3 uses 1024)",
    )
    metric_type: SearchMetric = Field(
        default=SearchMetric.COSINE,
        description="Vector similarity metric",
    )
    index_type: IndexType = Field(
        default=IndexType.HNSW,
        description="Vector index type",
    )
    # HNSW specific parameters
    hnsw_m: int = Field(
        default=16,
        ge=4,
        le=64,
        description="HNSW M parameter (max connections per layer)",
    )
    hnsw_ef_construction: int = Field(
        default=256,
        ge=8,
        le=512,
        description="HNSW ef_construction parameter",
    )
    # Connection settings
    timeout: float = Field(
        default=30.0,
        ge=1.0,
        description="Connection timeout in seconds",
    )
    max_retry: int = Field(
        default=3,
        ge=0,
        le=10,
        description="Maximum retry attempts",
    )


class EmbeddingConfig(BaseModel):
    """Embedding model configuration."""

    model_name: str = Field(
        default="BAAI/bge-m3",
        description="Embedding model name (HuggingFace model ID)",
    )
    batch_size: int = Field(
        default=32,
        ge=1,
        le=256,
        description="Batch size for embedding generation",
    )
    max_length: int = Field(
        default=8192,
        ge=128,
        le=32768,
        description="Maximum sequence length for tokenization",
    )
    normalize_embeddings: bool = Field(
        default=True,
        description="Whether to normalize embeddings to unit length",
    )
    device: str = Field(
        default="cuda",
        description="Device for model inference (cuda/cpu)",
    )
    # Cache settings
    enable_cache: bool = Field(
        default=True,
        description="Enable embedding cache",
    )
    cache_size: int = Field(
        default=10000,
        ge=100,
        le=1000000,
        description="Maximum number of cached embeddings",
    )


class ChunkConfig(BaseModel):
    """Document chunking configuration."""

    chunk_size: int = Field(
        default=512,
        ge=100,
        le=4096,
        description="Target chunk size in characters",
    )
    chunk_overlap: int = Field(
        default=50,
        ge=0,
        le=500,
        description="Overlap between consecutive chunks",
    )
    min_chunk_size: int = Field(
        default=100,
        ge=10,
        le=500,
        description="Minimum chunk size to keep",
    )
    separator: str = Field(
        default="\n\n",
        description="Primary separator for splitting text",
    )


class RerankerConfig(BaseModel):
    """Reranker model configuration."""

    model_name: str = Field(
        default="BAAI/bge-reranker-v2-m3",
        description="Reranker model name",
    )
    batch_size: int = Field(
        default=16,
        ge=1,
        le=64,
        description="Batch size for reranking",
    )
    max_length: int = Field(
        default=1024,
        ge=128,
        le=8192,
        description="Maximum sequence length for reranking",
    )
    device: str = Field(
        default="cuda",
        description="Device for model inference (cuda/cpu)",
    )


class LLMConfig(BaseModel):
    """LLM configuration for RAG generation."""

    model_name: str = Field(
        default="Qwen/Qwen2.5-72B-Instruct",
        description="LLM model name",
    )
    api_base: str = Field(
        default="http://localhost:8101/v1",
        description="vLLM API base URL",
    )
    api_key: str = Field(
        default="EMPTY",
        description="API key (use EMPTY for local vLLM)",
    )
    max_tokens: int = Field(
        default=2048,
        ge=1,
        le=32768,
        description="Maximum tokens to generate",
    )
    temperature: float = Field(
        default=0.7,
        ge=0.0,
        le=2.0,
        description="Sampling temperature",
    )
    top_p: float = Field(
        default=0.9,
        ge=0.0,
        le=1.0,
        description="Top-p sampling parameter",
    )
    timeout: float = Field(
        default=120.0,
        ge=1.0,
        description="Request timeout in seconds",
    )


class RetrievalConfig(BaseModel):
    """Retrieval configuration."""

    top_k: int = Field(
        default=10,
        ge=1,
        le=100,
        description="Number of documents to retrieve",
    )
    rerank_top_k: int = Field(
        default=5,
        ge=1,
        le=50,
        description="Number of documents after reranking",
    )
    score_threshold: float = Field(
        default=0.5,
        ge=0.0,
        le=1.0,
        description="Minimum similarity score threshold",
    )
    enable_hybrid: bool = Field(
        default=True,
        description="Enable hybrid search (dense + sparse)",
    )
    hybrid_alpha: float = Field(
        default=0.7,
        ge=0.0,
        le=1.0,
        description="Weight for dense retrieval in hybrid search (1-alpha for sparse)",
    )
    enable_rerank: bool = Field(
        default=True,
        description="Enable reranking",
    )


class ServiceConfig(BaseModel):
    """Service configuration."""

    host: str = Field(
        default="0.0.0.0",
        description="Service host",
    )
    port: int = Field(
        default=8102,
        ge=1,
        le=65535,
        description="Service port",
    )


class ServiceSettings(BaseSettings):
    """Main service settings with environment variable support."""

    model_config = SettingsConfigDict(
        env_prefix="ISDP_RETRIEVAL_",
        env_nested_delimiter="__",
        case_sensitive=False,
    )

    # Service settings
    service_name: str = Field(
        default="isdp-retrieval",
        description="Service name",
    )
    host: str = Field(
        default="0.0.0.0",
        description="Service host",
    )
    port: int = Field(
        default=8102,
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
        description="Log level",
    )
    environment: str = Field(
        default="development",
        description="Deployment environment",
    )

    # Component configurations
    milvus: MilvusConfig = Field(
        default_factory=MilvusConfig,
        description="Milvus configuration",
    )
    embedding: EmbeddingConfig = Field(
        default_factory=EmbeddingConfig,
        description="Embedding configuration",
    )
    chunk: ChunkConfig = Field(
        default_factory=ChunkConfig,
        description="Chunking configuration",
    )
    reranker: RerankerConfig = Field(
        default_factory=RerankerConfig,
        description="Reranker configuration",
    )
    llm: LLMConfig = Field(
        default_factory=LLMConfig,
        description="LLM configuration",
    )
    retrieval: RetrievalConfig = Field(
        default_factory=RetrievalConfig,
        description="Retrieval configuration",
    )

    # Data paths
    data_dir: str = Field(
        default="./data",
        description="Directory for storing data files",
    )
    cache_dir: str = Field(
        default="./cache",
        description="Directory for cache files",
    )


# Global settings instance
_settings: ServiceSettings | None = None


def get_settings() -> ServiceSettings:
    """Get the service settings singleton."""
    global _settings
    if _settings is None:
        _settings = ServiceSettings()
    return _settings


def reload_settings() -> ServiceSettings:
    """Reload settings from environment."""
    global _settings
    _settings = ServiceSettings()
    return _settings
