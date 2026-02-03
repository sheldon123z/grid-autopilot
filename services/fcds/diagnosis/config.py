"""
FCDS Fault Diagnosis Service Configuration

配置故障诊断服务的模型参数、推理策略和服务参数。
"""

import logging
from typing import Any, List, Optional, Union

from pydantic import BaseModel, Field, field_validator


class DiagnosisConfig(BaseModel):
    """故障诊断配置"""

    model_path: str = Field(default="models/fault_diagnosis_v1.pth", description="故障诊断模型路径")
    confidence_threshold: float = Field(default=0.75, ge=0.0, le=1.0, description="诊断置信度阈值")
    min_evidence_count: int = Field(default=3, ge=1, description="最小证据数量要求")
    location_precision: float = Field(default=100.0, description="故障定位精度（米）")
    enable_explanation: bool = Field(default=True, description="是否生成诊断解释")


class InferenceConfig(BaseModel):
    """推理策略配置"""

    use_neural: bool = Field(default=True, description="使用神经网络推理")
    use_symbolic: bool = Field(default=True, description="使用符号推理")
    fusion_weight_neural: float = Field(default=0.6, ge=0.0, le=1.0, description="神经推理权重")
    fusion_weight_symbolic: float = Field(default=0.4, ge=0.0, le=1.0, description="符号推理权重")
    max_inference_time: float = Field(default=5.0, description="最大推理时间（秒）")
    batch_size: int = Field(default=32, description="批处理大小")


class ServiceConfig(BaseModel):
    """服务配置"""

    host: str = Field(default="0.0.0.0", description="服务主机地址")
    port: int = Field(default=8080, ge=1024, le=65535, description="服务端口")
    log_level: str = Field(default="INFO", description="日志级别")
    enable_cors: bool = Field(default=True, description="启用CORS")
    cors_allowed_origins: List[str] = Field(
        default=["http://localhost:3000", "http://localhost:5173"],
        description="CORS allowed origins - must be explicit in production",
    )
    cors_allow_credentials: bool = Field(
        default=True, description="Allow credentials in CORS"
    )
    max_workers: int = Field(default=4, description="最大工作线程数")
    history_retention_days: int = Field(default=30, description="诊断历史保留天数")

    # JWT Authentication
    jwt_secret_key: str = Field(
        default="dev-secret-key-change-in-production",
        env="JWT_SECRET_KEY",
        description="JWT secret key for token verification",
    )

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


class AppConfig(BaseModel):
    """应用总配置"""

    diagnosis: DiagnosisConfig = Field(default_factory=DiagnosisConfig)
    inference: InferenceConfig = Field(default_factory=InferenceConfig)
    service: ServiceConfig = Field(default_factory=ServiceConfig)

    # 外部服务配置
    alarm_fusion_url: Optional[str] = Field(
        default="http://alarm-fusion:8080", description="告警汇聚服务URL"
    )
    situation_url: Optional[str] = Field(
        default="http://situation:8080", description="态势感知服务URL"
    )
    knowledge_graph_url: Optional[str] = Field(
        default="http://knowledge:8080", description="知识图谱服务URL"
    )

    class Config:
        env_prefix = "DIAGNOSIS_"
        case_sensitive = False


# 全局配置实例
config = AppConfig()
