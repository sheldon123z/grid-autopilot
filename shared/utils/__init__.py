"""
Shared utility functions for Grid AutoPilot.

This module provides common utilities used across all GMCP services:

- Kafka: Async Kafka producer/consumer with Avro/JSON serialization
- Logging: JSON structured logging with request ID tracking
- Metrics: Prometheus metrics utilities with decorators
- Config: YAML configuration loading with Pydantic validation

Usage:
    from shared.utils import (
        # Kafka utilities
        AsyncKafkaProducer,
        AsyncKafkaConsumer,
        KafkaConfig,
        Topics,

        # Logging utilities
        configure_logging,
        get_logger,
        set_request_id,
        log_decision,
        RequestContext,

        # Metrics utilities
        init_metrics,
        ServiceMetrics,
        timed,
        counted,

        # Config utilities
        ConfigLoader,
        ConfigManager,
        DatabaseConfig,
        ServiceConfig,
    )
"""

# Kafka utilities
# Config utilities
from shared.utils.config import (ConfigError, ConfigLoader, ConfigManager,
                                 ConfigSource, ConfigValidationError,
                                 DatabaseConfig, Environment)
from shared.utils.config import KafkaConfig as KafkaConfigModel
from shared.utils.config import (LoggingConfig, RedisConfig, ServiceConfig,
                                 deep_merge, expand_env_vars, get_env,
                                 get_env_bool, get_env_float, get_env_int,
                                 get_env_list, load_yaml_file)
from shared.utils.kafka import (AsyncKafkaConsumer, AsyncKafkaProducer,
                                AvroSerializer, ConsumerConfig, JsonSerializer,
                                KafkaConfig, KafkaMessage, MessageSerializer,
                                ProducerConfig, SerializationType, Topics,
                                create_topic_name)
# Logging utilities
from shared.utils.logging import (ConsoleFormatter, JsonFormatter,
                                  LoggerConfig, LogLevel, RequestContext,
                                  clear_log_context, clear_request_id,
                                  configure_logging,
                                  create_request_id_middleware,
                                  generate_request_id, get_logger,
                                  get_request_id, log_decision, log_execution,
                                  set_log_context, set_request_id,
                                  update_log_context)
# Metrics utilities
from shared.utils.metrics import (DefaultBuckets, MetricConfig,
                                  MetricsRegistry, MetricType, ServiceMetrics,
                                  counted, create_metrics_endpoint,
                                  create_metrics_middleware, get_registry,
                                  init_metrics, measure_time, timed)

# Circuit breaker utilities (zero external dependencies — stdlib only)
# Usage: from shared.utils.circuit_breaker import CircuitBreaker, retry_with_backoff

# Service client utilities (lazy import — depends on httpx)
# Usage: from shared.utils.service_client import ServiceClient

__all__ = [
    # Circuit breaker (stdlib only, no external deps)
    "CircuitBreaker",
    "CircuitBreakerError",
    "CircuitState",
    "RetryExhaustedError",
    # Service client (requires httpx, lazy import)
    "ServiceClient",
    "ServiceClientError",
    # Kafka
    "AsyncKafkaConsumer",
    "AsyncKafkaProducer",
    "AvroSerializer",
    "ConsumerConfig",
    "JsonSerializer",
    "KafkaConfig",
    "KafkaMessage",
    "MessageSerializer",
    "ProducerConfig",
    "SerializationType",
    "Topics",
    "create_topic_name",
    # Logging
    "ConsoleFormatter",
    "JsonFormatter",
    "LoggerConfig",
    "LogLevel",
    "RequestContext",
    "clear_log_context",
    "clear_request_id",
    "configure_logging",
    "create_request_id_middleware",
    "generate_request_id",
    "get_logger",
    "get_request_id",
    "log_decision",
    "log_execution",
    "set_log_context",
    "set_request_id",
    "update_log_context",
    # Metrics
    "DefaultBuckets",
    "MetricConfig",
    "MetricsRegistry",
    "MetricType",
    "ServiceMetrics",
    "counted",
    "create_metrics_endpoint",
    "create_metrics_middleware",
    "get_registry",
    "init_metrics",
    "measure_time",
    "timed",
    # Config
    "ConfigError",
    "ConfigLoader",
    "ConfigManager",
    "ConfigSource",
    "ConfigValidationError",
    "DatabaseConfig",
    "Environment",
    "KafkaConfigModel",
    "LoggingConfig",
    "RedisConfig",
    "ServiceConfig",
    "deep_merge",
    "expand_env_vars",
    "get_env",
    "get_env_bool",
    "get_env_float",
    "get_env_int",
    "get_env_list",
    "load_yaml_file",
]
