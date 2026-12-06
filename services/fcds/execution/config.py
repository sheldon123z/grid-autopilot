"""
FCDS Execution Service Configuration

Configuration for execution monitoring, timeouts, and notification settings.

Security Notes:
- CORS origins must be explicitly configured in production
- JWT secret key must be changed from default
- All timeout/threshold values have validation constraints
- See OWASP A05:2021 for security misconfiguration guidance
"""

import logging
import warnings
from typing import List

from pydantic import BaseModel, Field, field_validator

# Default insecure JWT key - triggers warning at startup
# WARNING: This default is for LOCAL DEVELOPMENT ONLY
_DEFAULT_JWT_SECRET = "DEV_ONLY_INSECURE_KEY_DO_NOT_USE_IN_PRODUCTION"


class ExecutionConfig(BaseModel):
    """Execution behavior configuration.

    Security Considerations:
    - All timeout and retry values are bounded to prevent resource exhaustion
    - Concurrent execution limits prevent DoS attacks
    """

    max_concurrent_executions: int = Field(
        default=10, ge=1, le=100, description="Maximum concurrent executions"
    )
    step_timeout_seconds: int = Field(
        default=300, ge=10, le=3600, description="Timeout for individual step execution"
    )
    execution_timeout_seconds: int = Field(
        default=1800,
        ge=60,
        le=86400,
        description="Total execution timeout (30min default, max 24h)",
    )
    enable_auto_rollback: bool = Field(
        default=True, description="Enable automatic rollback on failure"
    )
    max_retry_attempts: int = Field(
        default=3, ge=0, le=10, description="Maximum retry attempts for failed steps"
    )
    retry_delay_seconds: float = Field(
        default=5.0, ge=0.1, le=60.0, description="Delay between retries"
    )

    class Config:
        frozen = True


class NotificationConfig(BaseModel):
    """Notification configuration."""

    notify_on_failure: bool = Field(
        default=True, description="Send notifications on execution failure"
    )
    notify_on_completion: bool = Field(
        default=False, description="Send notifications on successful completion"
    )
    notification_webhook: str | None = Field(
        default=None, description="Webhook URL for notifications"
    )
    notification_timeout_seconds: float = Field(
        default=10.0, ge=1.0, le=60.0, description="Timeout for notification requests"
    )

    class Config:
        frozen = True


class ServiceConfig(BaseModel):
    """FCDS Execution service configuration.

    Security Considerations:
    - OWASP A05:2021 - Security Misconfiguration
    - OWASP A07:2021 - Identification and Authentication Failures
    """

    # Service settings
    service_name: str = Field(default="execution", description="Service name")
    service_version: str = Field(default="0.1.0", description="Service version")
    host: str = Field(default="0.0.0.0", description="Service host")
    port: int = Field(default=8114, ge=1024, le=65535, description="Service port")
    debug: bool = Field(default=False, description="Enable debug mode")
    log_level: str = Field(default="INFO", description="Logging level")

    # CORS配置 - 安全性修复
    # OWASP A05:2021 - Security Misconfiguration
    enable_cors: bool = Field(default=True, description="Enable CORS")
    cors_allowed_origins: list[str] = Field(
        default_factory=lambda: ["http://localhost:3000", "http://localhost:8080"],
        description="CORS allowed origins - must be explicit in production",
    )
    cors_allow_credentials: bool = Field(
        default=False, description="Allow credentials - only enable with specific origins"
    )

    # JWT Authentication
    # OWASP A07:2021 - Identification and Authentication Failures
    jwt_secret_key: str = Field(
        default=_DEFAULT_JWT_SECRET,
        description="JWT secret key for token verification - MUST change in production",
    )

    # Execution configuration
    execution: ExecutionConfig = Field(default_factory=ExecutionConfig)

    # Notification configuration
    notification: NotificationConfig = Field(default_factory=NotificationConfig)

    # Storage settings
    enable_persistence: bool = Field(
        default=True, description="Enable execution record persistence"
    )
    max_history_days: int = Field(
        default=30, ge=1, le=365, description="Days to keep execution history"
    )

    class Config:
        frozen = True

    @field_validator("cors_allowed_origins", mode="before")
    @classmethod
    def parse_cors_origins(cls, v):
        """Parse CORS origins, supports comma-separated string"""
        if isinstance(v, str):
            return [origin.strip() for origin in v.split(",") if origin.strip()]
        return v

    def validate_security_config(self) -> list[str]:
        """Validate security configuration, returns list of warnings.

        Should be called at startup to detect security misconfigurations.
        """
        warnings_list = []

        # Check JWT key
        if self.jwt_secret_key == _DEFAULT_JWT_SECRET:
            warnings_list.append(
                "SECURITY WARNING: Using default JWT secret key. "
                "Set EXECUTION_JWT_SECRET_KEY environment variable in production."
            )

        # Check CORS configuration
        if "*" in self.cors_allowed_origins:
            warnings_list.append(
                "SECURITY WARNING: CORS allows all origins ('*'). "
                "This is insecure, specify explicit origins in production."
            )

        if self.cors_allow_credentials and "*" in self.cors_allowed_origins:
            warnings_list.append(
                "SECURITY CRITICAL: CORS credentials enabled with wildcard origin. "
                "This combination is rejected by browsers and is a security misconfiguration."
            )

        return warnings_list


# Global configuration instance
config = ServiceConfig()


def check_security_config() -> bool:
    """Check security configuration at startup and print warnings.

    Returns:
        bool: True if no security issues found, False otherwise
    """
    logger = logging.getLogger(__name__)
    warnings_list = config.validate_security_config()

    for warning in warnings_list:
        logger.warning(warning)
        warnings.warn(warning, UserWarning)

    return len(warnings_list) == 0
