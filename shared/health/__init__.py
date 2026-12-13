"""
Health Check Module.

Provides standardized health checks for all services.
"""

from .health_check import (  # Dependency health gating (Task #29); Deep health checks (Task #24)
    CheckResult,
    CheckStatus,
    DependencyGate,
    DependencySpec,
    GateResult,
    HealthChecker,
    HealthReport,
    HealthStatus,
    check_always_pass,
    check_file_exists,
    check_http_endpoint,
    check_kafka,
    check_llm_endpoint,
    check_milvus,
    check_neo4j,
    check_port_listening,
    check_postgres,
    check_redis,
)

__all__ = [
    "HealthChecker",
    "HealthStatus",
    "CheckStatus",
    "HealthReport",
    "CheckResult",
    "check_always_pass",
    "check_file_exists",
    "check_port_listening",
    "check_http_endpoint",
    # Deep health checks
    "check_postgres",
    "check_redis",
    "check_kafka",
    "check_llm_endpoint",
    "check_milvus",
    "check_neo4j",
    # Dependency health gating
    "DependencyGate",
    "DependencySpec",
    "GateResult",
]
