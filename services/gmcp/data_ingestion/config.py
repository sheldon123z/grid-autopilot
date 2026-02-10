"""
Configuration for GMCP Data Ingestion Service.

Provides Pydantic-based configuration models with environment variable support.
"""

from enum import Enum
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class SourceType(str, Enum):
    """Data source type enumeration."""

    IEC104 = "iec104"
    IEC61850 = "iec61850"
    MQTT = "mqtt"
    DEBEZIUM_POSTGRES = "debezium_postgres"
    DEBEZIUM_MYSQL = "debezium_mysql"
    OPC_UA = "opc_ua"


class SourceState(str, Enum):
    """Data source connection state."""

    UNKNOWN = "unknown"
    CONNECTING = "connecting"
    CONNECTED = "connected"
    DISCONNECTED = "disconnected"
    ERROR = "error"


class DataMappingConfig(BaseModel):
    """Data point mapping configuration."""

    point_type: str = Field(..., description="Point type (e.g., single_point, measured_value)")
    ioa_range: List[int] = Field(default_factory=list, description="IOA address range [start, end]")
    target_type: str = Field(..., description="Target measurement type")
    unit: str = Field(default="", description="Measurement unit")
    scale_factor: float = Field(default=1.0, description="Scale factor for value conversion")


class ValueRangeConfig(BaseModel):
    """Value range configuration for quality check."""

    min_value: float = Field(..., alias="min", description="Minimum acceptable value")
    max_value: float = Field(..., alias="max", description="Maximum acceptable value")


class QualityRuleConfig(BaseModel):
    """Quality rule configuration."""

    rule: str = Field(..., description="Rule type (e.g., value_range_check, rate_of_change)")
    params: Dict[str, Any] = Field(default_factory=dict, description="Rule parameters")


class IEC104ConnectionConfig(BaseModel):
    """IEC 104 connection configuration."""

    host: str = Field(..., description="Remote host address")
    port: int = Field(default=2404, description="Remote port")
    common_address: int = Field(default=1, description="Common ASDU address")


class IEC61850ConnectionConfig(BaseModel):
    """IEC 61850 connection configuration."""

    host: str = Field(..., description="Remote host address")
    port: int = Field(default=102, description="Remote port")
    ap_title: Optional[str] = Field(default=None, description="Application process title")


class MQTTConnectionConfig(BaseModel):
    """MQTT connection configuration."""

    host: str = Field(..., description="MQTT broker host")
    port: int = Field(default=1883, description="MQTT broker port")
    username: Optional[str] = Field(default=None, description="MQTT username")
    password: Optional[str] = Field(default=None, description="MQTT password")
    client_id: Optional[str] = Field(default=None, description="MQTT client ID")
    topics: List[str] = Field(default_factory=list, description="Topics to subscribe")


class DatabaseConnectionConfig(BaseModel):
    """Database CDC connection configuration."""

    host: str = Field(..., description="Database host")
    port: int = Field(default=5432, description="Database port")
    database: str = Field(..., description="Database name")
    user: str = Field(..., description="Database user")
    password: str = Field(..., description="Database password")


class TableConfig(BaseModel):
    """Table configuration for CDC."""

    schema_name: str = Field(default="public", alias="schema", description="Database schema")
    table: str = Field(..., description="Table name")
    columns: List[str] = Field(default_factory=list, description="Columns to capture")
    primary_key: str = Field(default="id", description="Primary key column")


class SourceOptionsConfig(BaseModel):
    """Common source options."""

    reconnect_interval: str = Field(default="10s", description="Reconnection interval")
    heartbeat_interval: str = Field(default="30s", description="Heartbeat interval")
    max_retry: int = Field(default=3, description="Maximum retry attempts")


class DataSourceConfig(BaseModel):
    """Data source configuration."""

    id: str = Field(..., description="Unique source identifier")
    type: SourceType = Field(..., description="Source type")
    name: str = Field(..., description="Human-readable source name")
    enabled: bool = Field(default=True, description="Whether the source is enabled")
    connection: Dict[str, Any] = Field(default_factory=dict, description="Connection configuration")
    options: SourceOptionsConfig = Field(
        default_factory=SourceOptionsConfig, description="Source options"
    )
    data_mapping: List[DataMappingConfig] = Field(
        default_factory=list, description="Data point mappings"
    )
    quality_rules: List[QualityRuleConfig] = Field(
        default_factory=list, description="Quality rules"
    )
    tables: List[TableConfig] = Field(default_factory=list, description="Tables for CDC sources")


class KafkaConfig(BaseModel):
    """Kafka configuration."""

    bootstrap_servers: str = Field(default="localhost:9092", description="Kafka bootstrap servers")
    schema_registry_url: Optional[str] = Field(default=None, description="Schema registry URL")
    security_protocol: str = Field(default="PLAINTEXT", description="Security protocol")
    sasl_mechanism: Optional[str] = Field(default=None, description="SASL mechanism")
    sasl_username: Optional[str] = Field(default=None, description="SASL username")
    sasl_password: Optional[str] = Field(default=None, description="SASL password")

    # Producer settings
    acks: str = Field(default="all", description="Producer acks setting")
    compression_type: str = Field(default="gzip", description="Compression type")
    batch_size: int = Field(default=16384, description="Batch size in bytes")
    linger_ms: int = Field(default=5, description="Linger time in ms")

    # Topic settings
    topic_prefix: str = Field(default="gmcp.data", description="Topic name prefix")
    scada_topic: str = Field(default="gmcp.data.scada_raw", description="SCADA data topic")
    pmu_topic: str = Field(default="gmcp.data.pmu_raw", description="PMU data topic")
    ledger_topic: str = Field(
        default="gmcp.data.ledger_changes", description="Ledger changes topic"
    )


class MinIOConfig(BaseModel):
    """MinIO file storage configuration."""

    endpoint: str = Field(default="localhost:9000", description="MinIO endpoint")
    access_key: str = Field(default="", description="Access key")
    secret_key: str = Field(default="", description="Secret key")
    secure: bool = Field(default=False, description="Use HTTPS")
    bucket_name: str = Field(default="gmcp-data", description="Default bucket name")
    region: str = Field(default="us-east-1", description="Region")


class RedisConfig(BaseModel):
    """Redis configuration for caching."""

    host: str = Field(default="localhost", description="Redis host")
    port: int = Field(default=6379, description="Redis port")
    db: int = Field(default=0, description="Redis database number")
    password: Optional[str] = Field(default=None, description="Redis password")
    max_connections: int = Field(default=10, description="Maximum connections")


class QualityConfig(BaseModel):
    """Data quality configuration."""

    value_range: Dict[str, ValueRangeConfig] = Field(
        default_factory=lambda: {
            "voltage": ValueRangeConfig(min=0, max=500),
            "current": ValueRangeConfig(min=0, max=5000),
            "active_power": ValueRangeConfig(min=-10000, max=10000),
            "reactive_power": ValueRangeConfig(min=-5000, max=5000),
            "frequency": ValueRangeConfig(min=45, max=55),
        },
        description="Value range configurations by measurement type",
    )
    rate_of_change: Dict[str, Dict[str, float]] = Field(
        default_factory=lambda: {
            "voltage": {"max_rate_per_second": 10.0},
            "current": {"max_rate_per_second": 100.0},
            "frequency": {"max_rate_per_second": 0.5},
        },
        description="Rate of change limits by measurement type",
    )
    consistency: Dict[str, float] = Field(
        default_factory=lambda: {"std_threshold": 0.1},
        description="Consistency check configuration",
    )


class ServiceSettings(BaseSettings):
    """Main service settings with environment variable support."""

    model_config = SettingsConfigDict(
        env_prefix="GMCP_DATA_INGESTION_",
        env_nested_delimiter="__",
        case_sensitive=False,
    )

    # Service settings
    service_name: str = Field(default="gmcp-data-ingestion", description="Service name")
    host: str = Field(default="0.0.0.0", description="Service host")
    port: int = Field(default=8001, description="Service port")
    debug: bool = Field(default=False, description="Debug mode")
    log_level: str = Field(default="INFO", description="Log level")
    log_format: str = Field(default="json", description="Log format (json or console)")
    environment: str = Field(default="development", description="Deployment environment")

    # JWT Authentication
    jwt_secret_key: str = Field(
        default="dev-secret-key-change-in-production",
        env="JWT_SECRET_KEY",
        description="JWT secret key for token verification",
    )

    # Component configurations
    kafka: KafkaConfig = Field(default_factory=KafkaConfig, description="Kafka configuration")
    minio: MinIOConfig = Field(default_factory=MinIOConfig, description="MinIO configuration")
    redis: RedisConfig = Field(default_factory=RedisConfig, description="Redis configuration")
    quality: QualityConfig = Field(
        default_factory=QualityConfig, description="Quality configuration"
    )

    # Data sources (typically loaded from YAML files)
    sources: List[DataSourceConfig] = Field(
        default_factory=list, description="Data source configurations"
    )

    # Processing settings
    batch_size: int = Field(default=100, description="Processing batch size")
    flush_interval_seconds: float = Field(default=1.0, description="Flush interval in seconds")
    max_queue_size: int = Field(default=10000, description="Maximum queue size")
    worker_count: int = Field(default=4, description="Number of worker tasks")


# Global settings instance
_settings: Optional[ServiceSettings] = None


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
