"""
Service configuration for GMCP Time-Series Analysis Service.

This module provides configuration management using Pydantic settings,
supporting environment variables and YAML configuration files.
"""

from enum import Enum
from functools import lru_cache
from typing import List, Optional

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class LogLevel(str, Enum):
    """Log level enumeration."""

    DEBUG = "DEBUG"
    INFO = "INFO"
    WARNING = "WARNING"
    ERROR = "ERROR"
    CRITICAL = "CRITICAL"


class DeviceType(str, Enum):
    """Device type for inference."""

    CPU = "cpu"
    CUDA = "cuda"
    MPS = "mps"


class PositionalEncodingType(str, Enum):
    """Positional encoding type."""

    LEARNED = "learned"
    SINUSOIDAL = "sinusoidal"


class TransformerConfig(BaseSettings):
    """Temporal Transformer model configuration."""

    model_config = SettingsConfigDict(
        env_prefix="TRANSFORMER_",
        extra="ignore",
    )

    input_dim: int = Field(default=64, description="Input feature dimension")
    hidden_dim: int = Field(default=256, description="Hidden layer dimension")
    output_dim: int = Field(default=128, description="Output embedding dimension")
    num_heads: int = Field(default=8, description="Number of attention heads")
    num_layers: int = Field(default=6, description="Number of transformer layers")
    dropout: float = Field(default=0.1, ge=0.0, le=1.0, description="Dropout rate")
    max_seq_length: int = Field(default=512, description="Maximum sequence length")
    positional_encoding: PositionalEncodingType = Field(
        default=PositionalEncodingType.LEARNED, description="Positional encoding type"
    )


class TrainingConfig(BaseSettings):
    """Training configuration."""

    model_config = SettingsConfigDict(
        env_prefix="TRAINING_",
        extra="ignore",
    )

    batch_size: int = Field(default=64, ge=1, description="Training batch size")
    learning_rate: float = Field(default=1e-4, gt=0, description="Learning rate")
    warmup_steps: int = Field(default=1000, ge=0, description="Warmup steps")
    max_epochs: int = Field(default=100, ge=1, description="Maximum epochs")
    early_stopping_patience: int = Field(default=10, ge=1, description="Early stopping patience")
    gradient_clip: float = Field(default=1.0, gt=0, description="Gradient clipping value")


class InferenceConfig(BaseSettings):
    """Inference configuration."""

    model_config = SettingsConfigDict(
        env_prefix="INFERENCE_",
        extra="ignore",
    )

    batch_size: int = Field(default=256, ge=1, description="Inference batch size")
    precision: str = Field(default="fp16", description="Inference precision (fp16/fp32)")
    device: DeviceType = Field(default=DeviceType.CUDA, description="Inference device")
    use_torch_compile: bool = Field(default=False, description="Use torch.compile for optimization")


class StatisticalFeaturesConfig(BaseSettings):
    """Statistical features configuration."""

    model_config = SettingsConfigDict(
        env_prefix="STAT_FEATURES_",
        extra="ignore",
    )

    enabled: bool = Field(default=True, description="Enable statistical features")
    features: List[str] = Field(
        default=[
            "mean",
            "std",
            "min",
            "max",
            "median",
            "skewness",
            "kurtosis",
            "q25",
            "q75",
            "iqr",
        ],
        description="List of statistical features to compute",
    )
    window_sizes: List[int] = Field(
        default=[60, 300, 900], description="Window sizes in seconds (1min, 5min, 15min)"
    )


class SpectralFeaturesConfig(BaseSettings):
    """Spectral features configuration."""

    model_config = SettingsConfigDict(
        env_prefix="SPECTRAL_FEATURES_",
        extra="ignore",
    )

    enabled: bool = Field(default=True, description="Enable spectral features")
    fft_bins: int = Field(default=64, ge=1, description="Number of FFT bins")
    wavelet: str = Field(default="db4", description="Wavelet type for decomposition")
    decomposition_levels: int = Field(default=5, ge=1, description="Wavelet decomposition levels")


class DeepFeaturesConfig(BaseSettings):
    """Deep features configuration."""

    model_config = SettingsConfigDict(
        env_prefix="DEEP_FEATURES_",
        extra="ignore",
    )

    enabled: bool = Field(default=True, description="Enable deep features")
    model: str = Field(default="temporal_transformer", description="Model name")
    embedding_dim: int = Field(default=128, description="Embedding dimension")
    batch_size: int = Field(default=256, ge=1, description="Batch size for inference")


class FeatureExtractionConfig(BaseSettings):
    """Feature extraction configuration."""

    model_config = SettingsConfigDict(
        env_prefix="FEATURE_",
        extra="ignore",
    )

    statistical: StatisticalFeaturesConfig = Field(default_factory=StatisticalFeaturesConfig)
    spectral: SpectralFeaturesConfig = Field(default_factory=SpectralFeaturesConfig)
    deep: DeepFeaturesConfig = Field(default_factory=DeepFeaturesConfig)


class AnomalyDetectionConfig(BaseSettings):
    """Anomaly detection configuration."""

    model_config = SettingsConfigDict(
        env_prefix="ANOMALY_",
        extra="ignore",
    )

    threshold: float = Field(default=0.5, ge=0.0, le=1.0, description="Anomaly threshold")
    min_duration: int = Field(default=3, ge=1, description="Minimum anomaly duration (samples)")
    sensitivity: float = Field(default=0.8, ge=0.0, le=1.0, description="Detection sensitivity")


class PreprocessingConfig(BaseSettings):
    """Preprocessing configuration."""

    model_config = SettingsConfigDict(
        env_prefix="PREPROCESS_",
        extra="ignore",
    )

    # Imputation settings
    imputation_method: str = Field(default="linear", description="Imputation method")
    max_gap_size: int = Field(default=10, ge=1, description="Maximum gap size to interpolate")

    # Outlier detection settings
    outlier_method: str = Field(default="zscore", description="Outlier detection method")
    zscore_threshold: float = Field(default=3.0, gt=0, description="Z-score threshold")
    iqr_multiplier: float = Field(default=1.5, gt=0, description="IQR multiplier")

    # Alignment settings
    target_frequency: str = Field(default="1s", description="Target resampling frequency")
    alignment_tolerance: str = Field(default="100ms", description="Alignment tolerance")


class KafkaConfig(BaseSettings):
    """Kafka configuration."""

    model_config = SettingsConfigDict(
        env_prefix="KAFKA_",
        extra="ignore",
    )

    bootstrap_servers: str = Field(default="localhost:9092", description="Kafka bootstrap servers")
    consumer_group: str = Field(default="gmcp-time-series", description="Consumer group ID")
    input_topic: str = Field(default="gmcp.timeseries.raw", description="Input topic")
    output_topic: str = Field(default="gmcp.timeseries.features", description="Output topic")
    auto_offset_reset: str = Field(default="latest", description="Auto offset reset policy")


class RedisConfig(BaseSettings):
    """Redis configuration."""

    model_config = SettingsConfigDict(
        env_prefix="REDIS_",
        extra="ignore",
    )

    host: str = Field(default="localhost", description="Redis host")
    port: int = Field(default=6379, ge=1, le=65535, description="Redis port")
    db: int = Field(default=0, ge=0, description="Redis database number")
    password: Optional[str] = Field(default=None, description="Redis password")
    cache_ttl: int = Field(default=3600, ge=0, description="Cache TTL in seconds")


class ServiceConfig(BaseSettings):
    """Main service configuration."""

    model_config = SettingsConfigDict(
        env_prefix="GMCP_TS_",
        extra="ignore",
    )

    # Service settings
    service_name: str = Field(default="gmcp-time-series", description="Service name")
    service_version: str = Field(default="1.0.0", description="Service version")
    host: str = Field(default="0.0.0.0", description="Service host")
    port: int = Field(default=8002, ge=1, le=65535, description="Service port")
    workers: int = Field(default=4, ge=1, description="Number of workers")
    log_level: LogLevel = Field(default=LogLevel.INFO, description="Log level")
    debug: bool = Field(default=False, description="Debug mode")

    # JWT Authentication
    jwt_secret_key: str = Field(
        default="dev-secret-key-change-in-production",
        env="JWT_SECRET_KEY",
        description="JWT secret key for token verification",
    )

    # Performance settings
    max_batch_size: int = Field(default=256, ge=1, description="Maximum batch size")
    request_timeout: float = Field(default=30.0, gt=0, description="Request timeout in seconds")

    # Model settings
    model_path: Optional[str] = Field(default=None, description="Path to model weights")

    # Sub-configurations
    transformer: TransformerConfig = Field(default_factory=TransformerConfig)
    training: TrainingConfig = Field(default_factory=TrainingConfig)
    inference: InferenceConfig = Field(default_factory=InferenceConfig)
    feature_extraction: FeatureExtractionConfig = Field(default_factory=FeatureExtractionConfig)
    anomaly_detection: AnomalyDetectionConfig = Field(default_factory=AnomalyDetectionConfig)
    preprocessing: PreprocessingConfig = Field(default_factory=PreprocessingConfig)
    kafka: KafkaConfig = Field(default_factory=KafkaConfig)
    redis: RedisConfig = Field(default_factory=RedisConfig)


@lru_cache()
def get_config() -> ServiceConfig:
    """Get cached service configuration."""
    return ServiceConfig()


def get_transformer_config_dict() -> dict:
    """Get transformer configuration as dictionary for model initialization."""
    config = get_config()
    return {
        "input_dim": config.transformer.input_dim,
        "hidden_dim": config.transformer.hidden_dim,
        "output_dim": config.transformer.output_dim,
        "num_heads": config.transformer.num_heads,
        "num_layers": config.transformer.num_layers,
        "dropout": config.transformer.dropout,
        "max_seq_length": config.transformer.max_seq_length,
        "positional_encoding": config.transformer.positional_encoding.value,
    }
