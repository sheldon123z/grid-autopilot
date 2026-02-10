"""
Configuration for FCDS Alarm Fusion Service.

Provides Pydantic v2 configuration models with environment variable support
for alarm processing, correlation, and CEP settings.
"""

import logging
from enum import Enum
from typing import Any, List, Optional, Union

from pydantic import BaseModel, Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class PatternOperator(str, Enum):
    """Pattern matching operators for CEP rules."""

    FOLLOWED_BY = "followed_by"
    AND = "and"
    OR = "or"
    NOT = "not"
    WITHIN = "within"


class AggregationMode(str, Enum):
    """Alarm aggregation modes."""

    COUNT = "count"
    MAX_SEVERITY = "max_severity"
    ROOT_CAUSE = "root_cause"
    TIME_WINDOW = "time_window"


class CorrelationType(str, Enum):
    """Alarm correlation types."""

    TEMPORAL = "temporal"
    SPATIAL = "spatial"
    CAUSAL = "causal"
    TOPOLOGICAL = "topological"


class PatternCondition(BaseModel):
    """A single condition in a CEP pattern."""

    field: str = Field(..., description="Field name to match")
    operator: str = Field(
        default="equals",
        description="Comparison operator (equals, contains, regex, gt, lt, gte, lte)",
    )
    value: Any = Field(..., description="Value to compare against")


class PatternRule(BaseModel):
    """CEP pattern rule definition."""

    rule_id: str = Field(..., description="Unique rule identifier")
    name: str = Field(..., description="Human-readable rule name")
    description: str = Field(default="", description="Rule description")
    enabled: bool = Field(default=True, description="Whether the rule is active")
    priority: int = Field(default=5, ge=1, le=10, description="Rule priority (1=highest)")

    # Pattern definition
    event_types: list[str] = Field(
        default_factory=list, description="Event types this pattern matches"
    )
    conditions: list[PatternCondition] = Field(
        default_factory=list, description="Conditions that must be satisfied"
    )
    sequence_operator: PatternOperator = Field(
        default=PatternOperator.AND, description="Operator for combining multiple events"
    )
    min_occurrences: int = Field(
        default=1, ge=1, description="Minimum occurrences to trigger pattern"
    )

    # Action on match
    action: str = Field(
        default="emit", description="Action to take when pattern matches (emit, suppress, escalate)"
    )
    output_event_type: str = Field(
        default="pattern_match", description="Event type to emit on match"
    )
    properties: dict[str, Any] = Field(
        default_factory=dict, description="Additional properties for the matched event"
    )


class CEPConfig(BaseModel):
    """Complex Event Processing configuration."""

    # Window settings
    window_size_seconds: int = Field(
        default=60, ge=1, le=3600, description="Event window size in seconds"
    )
    slide_interval_seconds: int = Field(
        default=5, ge=1, le=300, description="Window slide interval in seconds"
    )
    max_events_per_window: int = Field(
        default=10000, ge=100, description="Maximum events to retain per window"
    )

    # Pattern rules
    pattern_rules: list[PatternRule] = Field(default_factory=list, description="CEP pattern rules")

    # Processing settings
    enable_pattern_matching: bool = Field(default=True, description="Enable pattern matching")
    pattern_timeout_seconds: float = Field(
        default=30.0, description="Timeout for partial pattern matches"
    )
    dedupe_window_seconds: int = Field(default=5, description="Deduplication window in seconds")


class SeverityLevel(BaseModel):
    """Alarm severity level configuration."""

    name: str = Field(..., description="Severity level name")
    value: int = Field(..., ge=1, le=10, description="Numeric severity value")
    color: str = Field(default="#808080", description="Display color (hex)")
    auto_acknowledge_minutes: int = Field(
        default=0, description="Auto-acknowledge after N minutes (0=disabled)"
    )
    escalation_minutes: int = Field(
        default=0, description="Escalate after N minutes if unacknowledged (0=disabled)"
    )


class AggregationRule(BaseModel):
    """Alarm aggregation rule."""

    rule_id: str = Field(..., description="Unique rule identifier")
    name: str = Field(..., description="Human-readable rule name")
    enabled: bool = Field(default=True, description="Whether the rule is active")

    # Grouping criteria
    group_by_fields: list[str] = Field(
        default_factory=lambda: ["device_id", "alarm_type"], description="Fields to group alarms by"
    )

    # Aggregation settings
    mode: AggregationMode = Field(default=AggregationMode.COUNT, description="Aggregation mode")
    time_window_seconds: int = Field(default=60, ge=1, description="Time window for aggregation")
    min_count: int = Field(
        default=3, ge=1, description="Minimum alarm count to trigger aggregation"
    )

    # Storm detection
    storm_threshold: int = Field(
        default=100, ge=10, description="Number of alarms to consider as storm"
    )
    storm_window_seconds: int = Field(default=60, description="Time window for storm detection")


class CorrelationRule(BaseModel):
    """Alarm correlation rule configuration."""

    rule_id: str = Field(..., description="Unique rule identifier")
    name: str = Field(..., description="Human-readable rule name")
    enabled: bool = Field(default=True, description="Whether the rule is active")
    correlation_type: CorrelationType = Field(..., description="Type of correlation")

    # Temporal settings
    time_window_seconds: int = Field(default=30, ge=1, description="Time window for correlation")

    # Matching criteria
    match_fields: list[str] = Field(
        default_factory=list, description="Fields that must match for correlation"
    )

    # Topology settings (for spatial/topological correlation)
    max_hop_distance: int = Field(
        default=2, ge=1, le=10, description="Maximum topology hops for correlation"
    )

    # Output
    create_root_cause: bool = Field(
        default=True, description="Create root cause event when correlation found"
    )


class AlarmConfig(BaseModel):
    """Alarm processing configuration."""

    # Severity levels
    severity_levels: list[SeverityLevel] = Field(
        default_factory=lambda: [
            SeverityLevel(name="critical", value=1, color="#FF0000", escalation_minutes=5),
            SeverityLevel(name="major", value=2, color="#FFA500", escalation_minutes=15),
            SeverityLevel(name="minor", value=3, color="#FFFF00", escalation_minutes=30),
            SeverityLevel(name="warning", value=4, color="#0000FF", auto_acknowledge_minutes=60),
            SeverityLevel(name="info", value=5, color="#808080", auto_acknowledge_minutes=30),
        ],
        description="Alarm severity level definitions",
    )

    # Aggregation rules
    aggregation_rules: list[AggregationRule] = Field(
        default_factory=list, description="Alarm aggregation rules"
    )

    # Correlation rules
    correlation_rules: list[CorrelationRule] = Field(
        default_factory=list, description="Alarm correlation rules"
    )

    # Deduplication settings
    dedupe_enabled: bool = Field(default=True, description="Enable alarm deduplication")
    dedupe_window_seconds: int = Field(default=5, ge=1, description="Deduplication time window")
    dedupe_fields: list[str] = Field(
        default_factory=lambda: ["device_id", "alarm_type", "severity"],
        description="Fields to use for deduplication",
    )

    # Enrichment settings
    enrichment_enabled: bool = Field(
        default=True, description="Enable alarm enrichment with device info"
    )

    # Retention settings
    active_alarm_retention_hours: int = Field(
        default=24, ge=1, description="Hours to retain active alarms in memory"
    )
    cleared_alarm_retention_hours: int = Field(
        default=168, ge=1, description="Hours to retain cleared alarms"  # 7 days
    )


class KafkaConfig(BaseModel):
    """Kafka configuration for alarm events."""

    bootstrap_servers: str = Field(default="localhost:9092", description="Kafka bootstrap servers")
    consumer_group: str = Field(default="fcds-alarm-fusion", description="Consumer group ID")
    input_topic: str = Field(default="fcds.alarms.raw", description="Input topic for raw alarms")
    output_topic: str = Field(
        default="fcds.alarms.correlated", description="Output topic for correlated alarms"
    )
    aggregated_topic: str = Field(
        default="fcds.alarms.aggregated", description="Output topic for aggregated alarms"
    )


class RedisConfig(BaseModel):
    """Redis configuration for alarm state."""

    host: str = Field(default="localhost", description="Redis host")
    port: int = Field(default=6379, description="Redis port")
    db: int = Field(default=1, description="Redis database number")
    password: Optional[str] = Field(default=None, description="Redis password")
    key_prefix: str = Field(default="fcds:alarm:", description="Key prefix for alarm data")


class TopologyClientConfig(BaseModel):
    """Configuration for topology service client."""

    base_url: str = Field(default="http://localhost:8010", description="Topology service base URL")
    timeout_seconds: float = Field(default=5.0, description="Request timeout in seconds")
    cache_ttl_seconds: int = Field(default=300, description="Topology cache TTL in seconds")


class WebSocketConfig(BaseModel):
    """WebSocket configuration for real-time streaming."""

    heartbeat_interval_seconds: int = Field(
        default=30, description="Heartbeat interval for WebSocket connections"
    )
    max_connections: int = Field(
        default=100, description="Maximum concurrent WebSocket connections"
    )
    message_queue_size: int = Field(default=1000, description="Message queue size per connection")


class ServiceSettings(BaseSettings):
    """Main service settings with environment variable support."""

    model_config = SettingsConfigDict(
        env_prefix="FCDS_ALARM_FUSION_",
        env_nested_delimiter="__",
        case_sensitive=False,
    )

    # Service settings
    service_name: str = Field(default="fcds-alarm-fusion", description="Service name")
    host: str = Field(default="0.0.0.0", description="Service host")
    port: int = Field(default=8020, description="Service port")
    debug: bool = Field(default=False, description="Debug mode")
    # JWT Authentication
    jwt_secret_key: str = Field(
        default="dev-secret-key-change-in-production",
        env="JWT_SECRET_KEY",
        description="JWT secret key for token verification",
    )

    # CORS配置 - 安全性修复
    enable_cors: bool = Field(default=True, description="Enable CORS")
    cors_allowed_origins: List[str] = Field(
        default=["http://localhost:3000", "http://localhost:5173"],
        description="CORS allowed origins - must be explicit in production",
    )
    cors_allow_credentials: bool = Field(
        default=True, description="Allow credentials in CORS"
    )

    log_level: str = Field(default="INFO", description="Log level")
    log_format: str = Field(default="json", description="Log format (json or console)")
    environment: str = Field(default="development", description="Deployment environment")

    # Component configurations
    cep: CEPConfig = Field(default_factory=CEPConfig, description="CEP configuration")
    alarm: AlarmConfig = Field(default_factory=AlarmConfig, description="Alarm configuration")
    kafka: KafkaConfig = Field(default_factory=KafkaConfig, description="Kafka configuration")
    redis: RedisConfig = Field(default_factory=RedisConfig, description="Redis configuration")
    topology_client: TopologyClientConfig = Field(
        default_factory=TopologyClientConfig, description="Topology service client configuration"
    )
    websocket: WebSocketConfig = Field(
        default_factory=WebSocketConfig, description="WebSocket configuration"
    )

    # Processing settings
    batch_size: int = Field(default=100, description="Processing batch size")
    processing_interval_ms: int = Field(
        default=100, description="Processing interval in milliseconds"
    )
    worker_count: int = Field(default=4, description="Number of worker tasks")

    @field_validator("cors_allowed_origins", mode="before")
    @classmethod
    def parse_cors_origins(cls, v: Union[str, List[str]]) -> List[str]:
        """Parse CORS origins, supports comma-separated string."""
        if isinstance(v, str):
            return [origin.strip() for origin in v.split(",") if origin.strip()]
        return v

    def model_post_init(self, __context: Any) -> None:
        """Validate configuration after initialization."""
        logger = logging.getLogger(__name__)

        # Check CORS configuration
        if "*" in self.cors_allowed_origins:
            logger.warning(
                "SECURITY WARNING: CORS allows all origins ('*'). "
                "Configure explicit origins for production."
            )

        if self.cors_allow_credentials and "*" in self.cors_allowed_origins:
            logger.error(
                "SECURITY CRITICAL: CORS credentials enabled with wildcard origin. "
                "This is insecure and may not work in browsers."
            )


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
