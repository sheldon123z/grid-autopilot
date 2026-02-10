"""Human-AI 服务配置

Security Notes:
- CORS origins should be explicitly configured via environment variable
- JWT secret key must be changed in production
- All timeout/threshold values have validation constraints
"""
import logging
import os
import warnings
from typing import List

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings


def _convert_database_url(url: str) -> str:
    """Convert database URL to use asyncpg driver."""
    if not url:
        return url
    if url.startswith("postgres://"):
        return url.replace("postgres://", "postgresql+asyncpg://", 1)
    elif url.startswith("postgresql://") and "+asyncpg" not in url:
        return url.replace("postgresql://", "postgresql+asyncpg://", 1)
    return url


def _get_database_url() -> str:
    """Get DATABASE_URL from environment with asyncpg conversion."""
    env_url = os.environ.get("DATABASE_URL")
    if env_url:
        return _convert_database_url(env_url)
    return "postgresql+asyncpg://grid_user:DEV_ONLY_PASSWORD@localhost:5432/grid_autopilot"


# Default insecure JWT key - triggers warning at startup
# WARNING: This default is for LOCAL DEVELOPMENT ONLY
_DEFAULT_JWT_SECRET = "DEV_ONLY_INSECURE_KEY_DO_NOT_USE_IN_PRODUCTION"


class HumanAISettings(BaseSettings):
    """人机协同服务配置

    Security Considerations:
    - OWASP A05:2021 - Security Misconfiguration
    - OWASP A07:2021 - Identification and Authentication Failures
    """

    # 服务配置
    service_name: str = "human-ai"
    service_version: str = "0.1.0"
    debug: bool = False

    # 服务器配置
    host: str = "0.0.0.0"
    port: int = Field(default=8112, ge=1024, le=65535, description="服务端口")

    # CORS配置 - 安全性修复
    # OWASP A05:2021 - Security Misconfiguration
    cors_allowed_origins: List[str] = Field(
        default_factory=lambda: ["http://localhost:3000", "http://localhost:8080"],
        description="CORS允许的源列表，生产环境需要明确指定"
    )
    cors_allow_credentials: bool = Field(
        default=False,
        description="是否允许凭证，仅在指定具体origins时启用"
    )

    # JWT配置 - 安全性修复
    # OWASP A07:2021 - Identification and Authentication Failures
    jwt_secret_key: str = Field(
        default=_DEFAULT_JWT_SECRET,
        description="JWT密钥，生产环境必须更改"
    )

    # 数据库配置 - 支持 DATABASE_URL 环境变量
    database_url: str = Field(
        default_factory=_get_database_url,
        description="PostgreSQL连接URL (支持DATABASE_URL环境变量)"
    )

    # Redis配置
    redis_url: str = Field(
        default="redis://localhost:6379/4",
        description="Redis连接URL"
    )

    # 反馈配置 - 添加边界验证
    feedback_retention_days: int = Field(
        default=90,
        ge=1,
        le=3650,  # 最多保留10年
        description="反馈数据保留天数"
    )

    # 协同配置 - 添加边界验证
    approval_timeout_seconds: int = Field(
        default=300,
        ge=10,      # 最少10秒
        le=86400,   # 最多24小时
        description="审批超时时间(秒)"
    )
    auto_escalate_after_seconds: int = Field(
        default=60,
        ge=5,       # 最少5秒
        le=3600,    # 最多1小时
        description="自动升级等待时间(秒)"
    )
    confidence_threshold: float = Field(
        default=0.7,
        ge=0.0,
        le=1.0,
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

    @field_validator("cors_allowed_origins", mode="before")
    @classmethod
    def parse_cors_origins(cls, v):
        """解析CORS origins，支持逗号分隔的字符串"""
        if isinstance(v, str):
            return [origin.strip() for origin in v.split(",") if origin.strip()]
        return v

    def validate_security_config(self) -> List[str]:
        """验证安全配置，返回警告列表

        Should be called at startup to detect security misconfigurations.
        """
        warnings_list = []

        # 检查JWT密钥
        if self.jwt_secret_key == _DEFAULT_JWT_SECRET:
            warnings_list.append(
                "SECURITY WARNING: Using default JWT secret key. "
                "Set HUMAN_AI_JWT_SECRET_KEY environment variable in production."
            )

        # 检查CORS配置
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


settings = HumanAISettings()


def check_security_config():
    """启动时检查安全配置并打印警告"""
    logger = logging.getLogger(__name__)
    warnings_list = settings.validate_security_config()

    for warning in warnings_list:
        logger.warning(warning)
        warnings.warn(warning, UserWarning)

    return len(warnings_list) == 0
