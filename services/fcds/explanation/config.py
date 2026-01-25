"""
FCDS Explanation Service Configuration

配置方案解释服务的参数。
"""

from typing import Optional

from pydantic import BaseModel, Field


class ExplanationConfig(BaseModel):
    """解释生成配置"""

    use_llm_generation: bool = Field(default=False, description="是否使用LLM生成解释")
    template_based_fallback: bool = Field(default=True, description="LLM失败时使用模板生成")
    max_reasoning_steps: int = Field(default=20, ge=1, description="最大推理步骤数")
    max_risk_factors: int = Field(default=10, ge=1, description="最大风险因素数量")
    max_alternatives: int = Field(default=5, ge=1, description="最大对比方案数量")
    min_confidence_threshold: float = Field(default=0.5, ge=0.0, le=1.0, description="最小置信度阈值")


class LLMConfig(BaseModel):
    """LLM配置"""

    endpoint: Optional[str] = Field(default=None, description="LLM服务端点")
    model_name: str = Field(default="qwen2.5-72b", description="模型名称")
    temperature: float = Field(default=0.7, ge=0.0, le=2.0, description="生成温度")
    max_tokens: int = Field(default=2048, ge=1, description="最大生成token数")
    timeout: float = Field(default=30.0, description="请求超时时间（秒）")


class ServiceConfig(BaseModel):
    """服务配置"""

    host: str = Field(default="0.0.0.0", description="服务主机地址")
    port: int = Field(default=8113, ge=1024, le=65535, description="服务端口")
    log_level: str = Field(default="INFO", description="日志级别")
    enable_cors: bool = Field(default=True, description="启用CORS")

    # JWT Authentication
    jwt_secret_key: str = Field(
        default="dev-secret-key-change-in-production",
        env="JWT_SECRET_KEY",
        description="JWT secret key for token verification",
    )


class AppConfig(BaseModel):
    """应用总配置"""

    explanation: ExplanationConfig = Field(default_factory=ExplanationConfig)
    llm: LLMConfig = Field(default_factory=LLMConfig)
    service: ServiceConfig = Field(default_factory=ServiceConfig)

    # 外部服务配置
    decision_service_url: Optional[str] = Field(
        default="http://decision:8080", description="决策服务URL"
    )
    diagnosis_service_url: Optional[str] = Field(
        default="http://diagnosis:8080", description="诊断服务URL"
    )
    evaluation_service_url: Optional[str] = Field(
        default="http://evaluation:8080", description="评估服务URL"
    )

    class Config:
        env_prefix = "EXPLANATION_"
        case_sensitive = False


# 全局配置实例
config = AppConfig()
