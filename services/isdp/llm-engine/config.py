"""
Configuration for ISDP LLM Engine Service.

Provides Pydantic v2-based configuration models with environment variable support
for LLM inference, vLLM backend settings, and service configuration.
"""

from enum import Enum
from functools import lru_cache
from typing import Optional

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class ModelBackend(str, Enum):
    """LLM backend type enumeration."""
    VLLM = "vllm"
    MOCK = "mock"
    OPENAI_COMPATIBLE = "openai_compatible"
    TRITON = "triton"


class SamplingStrategy(str, Enum):
    """Sampling strategy enumeration."""
    GREEDY = "greedy"
    TOP_K = "top_k"
    TOP_P = "top_p"
    BEAM_SEARCH = "beam_search"


class LLMConfig(BaseSettings):
    """LLM model configuration."""

    model_config = SettingsConfigDict(
        env_prefix="LLM_",
        case_sensitive=False,
    )

    # Model settings
    model_name: str = Field(
        default="Qwen/Qwen2.5-72B-Instruct",
        description="Model name or path for inference"
    )
    model_path: Optional[str] = Field(
        default=None,
        description="Local path to model weights (overrides model_name if set)"
    )
    tokenizer_path: Optional[str] = Field(
        default=None,
        description="Path to tokenizer (uses model_path if not set)"
    )

    # Generation parameters
    max_tokens: int = Field(
        default=2048,
        ge=1,
        le=32768,
        description="Maximum number of tokens to generate"
    )
    temperature: float = Field(
        default=0.7,
        ge=0.0,
        le=2.0,
        description="Sampling temperature"
    )
    top_p: float = Field(
        default=0.9,
        ge=0.0,
        le=1.0,
        description="Top-p (nucleus) sampling parameter"
    )
    top_k: int = Field(
        default=50,
        ge=0,
        description="Top-k sampling parameter (0 to disable)"
    )
    repetition_penalty: float = Field(
        default=1.05,
        ge=1.0,
        le=2.0,
        description="Repetition penalty for sampling"
    )
    frequency_penalty: float = Field(
        default=0.0,
        ge=0.0,
        le=2.0,
        description="Frequency penalty for sampling"
    )
    presence_penalty: float = Field(
        default=0.0,
        ge=0.0,
        le=2.0,
        description="Presence penalty for sampling"
    )

    # Sampling strategy
    sampling_strategy: SamplingStrategy = Field(
        default=SamplingStrategy.TOP_P,
        description="Sampling strategy to use"
    )

    # Stop tokens
    stop_tokens: list[str] = Field(
        default_factory=lambda: ["<|endoftext|>", "<|im_end|>", "</s>"],
        description="Stop tokens for generation"
    )


class VLLMConfig(BaseSettings):
    """vLLM backend configuration."""

    model_config = SettingsConfigDict(
        env_prefix="VLLM_",
        case_sensitive=False,
    )

    # Server settings
    host: str = Field(
        default="localhost",
        description="vLLM server host"
    )
    port: int = Field(
        default=8000,
        description="vLLM server port"
    )
    api_key: Optional[str] = Field(
        default=None,
        description="API key for vLLM server"
    )

    # Engine settings
    tensor_parallel_size: int = Field(
        default=1,
        ge=1,
        description="Number of GPUs for tensor parallelism"
    )
    gpu_memory_utilization: float = Field(
        default=0.90,
        ge=0.1,
        le=1.0,
        description="GPU memory utilization ratio"
    )
    max_num_seqs: int = Field(
        default=256,
        ge=1,
        description="Maximum number of sequences to process in parallel"
    )
    max_model_len: Optional[int] = Field(
        default=None,
        description="Maximum model context length (uses model default if not set)"
    )

    # Performance settings
    enable_prefix_caching: bool = Field(
        default=True,
        description="Enable prefix caching for repeated prompts"
    )
    enable_chunked_prefill: bool = Field(
        default=False,
        description="Enable chunked prefill for long prompts"
    )
    quantization: Optional[str] = Field(
        default=None,
        description="Quantization method (e.g., 'awq', 'gptq', 'int8')"
    )

    # Request settings
    request_timeout: float = Field(
        default=120.0,
        ge=1.0,
        description="Request timeout in seconds"
    )
    max_retries: int = Field(
        default=3,
        ge=0,
        description="Maximum number of retries for failed requests"
    )


class CacheConfig(BaseSettings):
    """Cache configuration for LLM responses."""

    model_config = SettingsConfigDict(
        env_prefix="LLM_CACHE_",
        case_sensitive=False,
    )

    enabled: bool = Field(
        default=True,
        description="Enable response caching"
    )
    redis_host: str = Field(
        default="localhost",
        description="Redis host for caching"
    )
    redis_port: int = Field(
        default=6379,
        description="Redis port"
    )
    redis_db: int = Field(
        default=1,
        description="Redis database number"
    )
    redis_password: Optional[str] = Field(
        default=None,
        description="Redis password"
    )
    ttl_seconds: int = Field(
        default=3600,
        ge=60,
        description="Cache TTL in seconds"
    )
    max_cache_size_mb: int = Field(
        default=1024,
        ge=100,
        description="Maximum cache size in MB"
    )


class PromptConfig(BaseSettings):
    """Prompt template configuration."""

    model_config = SettingsConfigDict(
        env_prefix="LLM_PROMPT_",
        case_sensitive=False,
    )

    template_dir: str = Field(
        default="prompt_templates",
        description="Directory containing prompt templates"
    )
    default_system_prompt: str = Field(
        default=(
            "You are an expert AI assistant specialized in power grid scheduling "
            "and operations. You have deep knowledge of electricity grid management, "
            "equipment operations, safety protocols, and regulatory requirements."
        ),
        description="Default system prompt for chat completions"
    )
    max_prompt_length: int = Field(
        default=8192,
        ge=256,
        description="Maximum prompt length in tokens"
    )
    enable_prompt_caching: bool = Field(
        default=True,
        description="Enable caching of compiled prompt templates"
    )


class RateLimitConfig(BaseSettings):
    """Rate limiting configuration."""

    model_config = SettingsConfigDict(
        env_prefix="LLM_RATELIMIT_",
        case_sensitive=False,
    )

    enabled: bool = Field(
        default=True,
        description="Enable rate limiting"
    )
    requests_per_minute: int = Field(
        default=60,
        ge=1,
        description="Maximum requests per minute per client"
    )
    tokens_per_minute: int = Field(
        default=100000,
        ge=1000,
        description="Maximum tokens per minute per client"
    )
    concurrent_requests: int = Field(
        default=10,
        ge=1,
        description="Maximum concurrent requests per client"
    )


class ServiceConfig(BaseSettings):
    """Main LLM Engine service configuration."""

    model_config = SettingsConfigDict(
        env_prefix="LLM_ENGINE_",
        env_nested_delimiter="__",
        case_sensitive=False,
    )

    # Service settings
    service_name: str = Field(
        default="isdp-llm-engine",
        description="Service name"
    )
    service_version: str = Field(
        default="1.0.0",
        description="Service version"
    )
    host: str = Field(
        default="0.0.0.0",
        description="Service host"
    )
    port: int = Field(
        default=8101,
        description="Service port"
    )
    workers: int = Field(
        default=4,
        ge=1,
        description="Number of worker processes"
    )
    log_level: str = Field(
        default="INFO",
        description="Log level"
    )
    log_format: str = Field(
        default="json",
        description="Log format (json or console)"
    )
    debug: bool = Field(
        default=False,
        description="Debug mode"
    )
    # JWT Authentication
    jwt_secret_key: str = Field(
        default="dev-secret-key-change-in-production",
        env="JWT_SECRET_KEY",
        description="JWT secret key for token verification"
    )
    environment: str = Field(
        default="development",
        description="Deployment environment"
    )

    # Backend settings
    backend: ModelBackend = Field(
        default=ModelBackend.MOCK,
        description="LLM backend type"
    )

    # Sub-configurations
    llm: LLMConfig = Field(
        default_factory=LLMConfig,
        description="LLM model configuration"
    )
    vllm: VLLMConfig = Field(
        default_factory=VLLMConfig,
        description="vLLM backend configuration"
    )
    cache: CacheConfig = Field(
        default_factory=CacheConfig,
        description="Cache configuration"
    )
    prompt: PromptConfig = Field(
        default_factory=PromptConfig,
        description="Prompt template configuration"
    )
    rate_limit: RateLimitConfig = Field(
        default_factory=RateLimitConfig,
        description="Rate limiting configuration"
    )

    # Performance targets
    target_p50_latency_ms: float = Field(
        default=500.0,
        description="Target P50 latency in milliseconds"
    )
    target_p99_latency_ms: float = Field(
        default=2000.0,
        description="Target P99 latency in milliseconds"
    )
    target_throughput_tps: float = Field(
        default=10.0,
        description="Target throughput in tokens per second"
    )


# Global configuration instance
_config: Optional[ServiceConfig] = None


@lru_cache()
def get_config() -> ServiceConfig:
    """Get cached service configuration."""
    return ServiceConfig()


def reload_config() -> ServiceConfig:
    """Reload configuration from environment."""
    global _config
    get_config.cache_clear()
    _config = ServiceConfig()
    return _config
