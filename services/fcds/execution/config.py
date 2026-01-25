"""
FCDS Execution Service Configuration

Configuration for execution monitoring, timeouts, and notification settings.
"""

from pydantic import BaseModel, Field


class ExecutionConfig(BaseModel):
    """Execution behavior configuration."""

    max_concurrent_executions: int = Field(
        default=10, ge=1, le=100, description="Maximum concurrent executions"
    )
    step_timeout_seconds: int = Field(
        default=300, ge=10, le=3600, description="Timeout for individual step execution"
    )
    enable_auto_rollback: bool = Field(
        default=True, description="Enable automatic rollback on failure"
    )
    max_retry_attempts: int = Field(
        default=3, ge=0, le=10, description="Maximum retry attempts for failed steps"
    )

    class Config:
        frozen = True


class NotificationConfig(BaseModel):
    """Notification configuration."""

    notify_on_failure: bool = Field(default=True, description="Send notifications on execution failure")
    notify_on_completion: bool = Field(
        default=False, description="Send notifications on successful completion"
    )
    notification_webhook: str | None = Field(
        default=None, description="Webhook URL for notifications"
    )

    class Config:
        frozen = True


class ServiceConfig(BaseModel):
    """FCDS Execution service configuration."""

    # Service settings
    service_name: str = Field(default="execution", description="Service name")
    service_version: str = Field(default="0.1.0", description="Service version")
    host: str = Field(default="0.0.0.0", description="Service host")
    port: int = Field(default=8114, ge=1024, le=65535, description="Service port")
    debug: bool = Field(default=False, description="Enable debug mode")
    log_level: str = Field(default="INFO", description="Logging level")

    # JWT Authentication
    jwt_secret_key: str = Field(
        default="dev-secret-key-change-in-production",
        env="JWT_SECRET_KEY",
        description="JWT secret key for token verification",
    )

    # Execution configuration
    execution: ExecutionConfig = Field(default_factory=ExecutionConfig)

    # Notification configuration
    notification: NotificationConfig = Field(default_factory=NotificationConfig)

    # Storage settings
    enable_persistence: bool = Field(default=True, description="Enable execution record persistence")
    max_history_days: int = Field(default=30, ge=1, le=365, description="Days to keep execution history")

    class Config:
        frozen = True


# Global configuration instance
config = ServiceConfig()
