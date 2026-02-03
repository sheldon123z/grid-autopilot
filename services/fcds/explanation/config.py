"""
FCDS Explanation Service Configuration

配置方案解释服务的参数。

Security Notes:
- CORS origins must be explicitly configured in production
- JWT secret key must be changed from default
- All timeout/threshold values have validation constraints
- See OWASP A05:2021 for security misconfiguration guidance
"""

import logging
import warnings
from typing import List, Optional

from pydantic import BaseModel, Field, field_validator


# Default insecure JWT key - triggers warning at startup
# WARNING: This default is for LOCAL DEVELOPMENT ONLY
_DEFAULT_JWT_SECRET = "DEV_ONLY_INSECURE_KEY_DO_NOT_USE_IN_PRODUCTION"


class ExplanationConfig(BaseModel):
    """解释生成配置"""

    use_llm_generation: bool = Field(default=False, description="是否使用LLM生成解释")
    template_based_fallback: bool = Field(default=True, description="LLM失败时使用模板生成")
    max_reasoning_steps: int = Field(
        default=20, ge=1, le=100, description="最大推理步骤数"
    )
    max_risk_factors: int = Field(
        default=10, ge=1, le=50, description="最大风险因素数量"
    )
    max_alternatives: int = Field(
        default=5, ge=1, le=20, description="最大对比方案数量"
    )
    min_confidence_threshold: float = Field(
        default=0.5, ge=0.0, le=1.0, description="最小置信度阈值"
    )


class LLMConfig(BaseModel):
    """LLM配置

    Security Considerations:
    - Timeout values are bounded to prevent resource exhaustion
    - Token limits are validated to prevent abuse
    """

    endpoint: Optional[str] = Field(default=None, description="LLM服务端点")
    model_name: str = Field(default="qwen2.5-72b", description="模型名称")
    temperature: float = Field(default=0.7, ge=0.0, le=2.0, description="生成温度")
    max_tokens: int = Field(
        default=2048,
        ge=1,
        le=32768,  # 防止资源滥用
        description="最大生成token数"
    )
    timeout: float = Field(
        default=30.0,
        ge=1.0,      # 最少1秒
        le=300.0,    # 最多5分钟
        description="请求超时时间（秒）"
    )
    connection_timeout: float = Field(
        default=10.0,
        ge=1.0,
        le=60.0,
        description="连接超时时间（秒）"
    )


class ServiceConfig(BaseModel):
    """服务配置

    Security Considerations:
    - OWASP A05:2021 - Security Misconfiguration
    - OWASP A07:2021 - Identification and Authentication Failures
    """

    host: str = Field(default="0.0.0.0", description="服务主机地址")
    port: int = Field(default=8113, ge=1024, le=65535, description="服务端口")
    log_level: str = Field(default="INFO", description="日志级别")
    enable_cors: bool = Field(default=True, description="启用CORS")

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

    # JWT Authentication
    # OWASP A07:2021 - Identification and Authentication Failures
    jwt_secret_key: str = Field(
        default=_DEFAULT_JWT_SECRET,
        description="JWT secret key for token verification - MUST change in production",
    )

    @field_validator("cors_allowed_origins", mode="before")
    @classmethod
    def parse_cors_origins(cls, v):
        """解析CORS origins，支持逗号分隔的字符串"""
        if isinstance(v, str):
            return [origin.strip() for origin in v.split(",") if origin.strip()]
        return v


class AppConfig(BaseModel):
    """应用总配置"""

    explanation: ExplanationConfig = Field(default_factory=ExplanationConfig)
    llm: LLMConfig = Field(default_factory=LLMConfig)
    service: ServiceConfig = Field(default_factory=ServiceConfig)

    # 外部服务配置
    decision_service_url: Optional[str] = Field(
        default="http://decision:8204", description="决策服务URL"
    )
    diagnosis_service_url: Optional[str] = Field(
        default="http://diagnosis:8203", description="诊断服务URL"
    )
    evaluation_service_url: Optional[str] = Field(
        default="http://situation:8202", description="态势评估服务URL"
    )

    class Config:
        env_prefix = "EXPLANATION_"
        case_sensitive = False

    def validate_security_config(self) -> List[str]:
        """验证安全配置，返回警告列表

        Should be called at startup to detect security misconfigurations.
        """
        warnings_list = []

        # 检查JWT密钥
        if self.service.jwt_secret_key == _DEFAULT_JWT_SECRET:
            warnings_list.append(
                "SECURITY WARNING: Using default JWT secret key. "
                "Set EXPLANATION_SERVICE_JWT_SECRET_KEY environment variable in production."
            )

        # 检查CORS配置
        if "*" in self.service.cors_allowed_origins:
            warnings_list.append(
                "SECURITY WARNING: CORS allows all origins ('*'). "
                "This is insecure, specify explicit origins in production."
            )

        if self.service.cors_allow_credentials and "*" in self.service.cors_allowed_origins:
            warnings_list.append(
                "SECURITY CRITICAL: CORS credentials enabled with wildcard origin. "
                "This combination is rejected by browsers and is a security misconfiguration."
            )

        return warnings_list


# 全局配置实例
config = AppConfig()


def check_security_config() -> bool:
    """启动时检查安全配置并打印警告

    Returns:
        bool: True if no security issues found, False otherwise
    """
    logger = logging.getLogger(__name__)
    warnings_list = config.validate_security_config()

    for warning in warnings_list:
        logger.warning(warning)
        warnings.warn(warning, UserWarning)

    return len(warnings_list) == 0
