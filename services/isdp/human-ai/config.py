"""Human-AI 服务配置"""
from pydantic import Field
from pydantic_settings import BaseSettings


class HumanAISettings(BaseSettings):
    """人机协同服务配置"""

    # 服务配置
    service_name: str = "human-ai"
    service_version: str = "0.1.0"
    debug: bool = False

    # 服务器配置
    host: str = "0.0.0.0"
    port: int = 8112

    # 数据库配置
    database_url: str = Field(
        default="postgresql+asyncpg://postgres:postgres@localhost:5432/human_ai",
        description="PostgreSQL连接URL"
    )

    # Redis配置
    redis_url: str = Field(
        default="redis://localhost:6379/4",
        description="Redis连接URL"
    )

    # 反馈配置
    feedback_retention_days: int = Field(
        default=90,
        description="反馈数据保留天数"
    )

    # 协同配置
    approval_timeout_seconds: int = Field(
        default=300,
        description="审批超时时间(秒)"
    )
    auto_escalate_after_seconds: int = Field(
        default=60,
        description="自动升级等待时间(秒)"
    )
    confidence_threshold: float = Field(
        default=0.7,
        description="自动执行置信度阈值"
    )

    # 通知配置
    notification_webhook_url: str | None = None
    enable_email_notifications: bool = False

    # 遥测配置
    jaeger_endpoint: str | None = None
    enable_tracing: bool = True

    model_config = {
        "env_prefix": "HUMAN_AI_",
        "env_file": ".env",
        "extra": "ignore"
    }


settings = HumanAISettings()
