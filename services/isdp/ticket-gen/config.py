"""
Configuration for ISDP Ticket Generation Service.

Provides Pydantic-based configuration models with environment variable support.
"""

from enum import Enum
from pathlib import Path
from typing import Optional

from pydantic import BaseModel, Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Language(str, Enum):
    """Supported languages for ticket generation."""
    ZH_CN = "zh-CN"
    EN_US = "en-US"


class TemplateConfig(BaseModel):
    """Template configuration."""
    template_dir: Path = Field(
        default=Path(__file__).parent / "templates",
        description="Directory containing ticket templates"
    )
    default_language: Language = Field(
        default=Language.ZH_CN,
        description="Default language for ticket generation"
    )
    cache_templates: bool = Field(
        default=True,
        description="Whether to cache compiled templates"
    )
    strict_mode: bool = Field(
        default=True,
        description="Raise error on undefined template variables"
    )


class ValidationConfig(BaseModel):
    """Ticket validation configuration."""
    required_fields: list[str] = Field(
        default_factory=lambda: [
            "ticket_number",
            "title",
            "equipment_name",
            "operator_name",
            "supervisor_name",
            "issue_time",
        ],
        description="Required fields for ticket validation"
    )
    format_rules: dict[str, str] = Field(
        default_factory=lambda: {
            "ticket_number": r"^[A-Z]{2,4}-\d{4}-\d{6}$",
            "issue_time": r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}",
            "phone_number": r"^1[3-9]\d{9}$",
        },
        description="Regex patterns for field format validation"
    )
    max_steps: int = Field(
        default=100,
        description="Maximum number of steps allowed in a ticket"
    )
    require_signatures: bool = Field(
        default=True,
        description="Whether signatures are required for ticket approval"
    )
    allow_empty_steps: bool = Field(
        default=False,
        description="Whether to allow empty operation steps"
    )


class SignatureConfig(BaseModel):
    """Signature configuration."""
    require_operator_signature: bool = Field(
        default=True,
        description="Require operator signature"
    )
    require_supervisor_signature: bool = Field(
        default=True,
        description="Require supervisor signature"
    )
    require_dispatcher_signature: bool = Field(
        default=True,
        description="Require dispatcher signature"
    )
    signature_expiry_hours: int = Field(
        default=24,
        description="Hours until signature expires"
    )


class SafetyConfig(BaseModel):
    """Safety check configuration."""
    require_safety_measures: bool = Field(
        default=True,
        description="Require safety measures in ticket"
    )
    minimum_safety_measures: int = Field(
        default=3,
        description="Minimum number of safety measures required"
    )
    prohibited_operations: list[str] = Field(
        default_factory=lambda: [
            "带电作业",
            "高压试验",
            "解除安全联锁",
        ],
        description="Operations that require special approval"
    )
    high_risk_equipment_types: list[str] = Field(
        default_factory=lambda: [
            "主变压器",
            "断路器",
            "母线",
            "电抗器",
        ],
        description="Equipment types requiring extra verification"
    )


class ServiceConfig(BaseModel):
    """Service runtime configuration."""
    host: str = Field(
        default="0.0.0.0",
        description="Service host address"
    )
    port: int = Field(
        default=8010,
        description="Service port"
    )
    debug: bool = Field(
        default=False,
        description="Debug mode"
    )
    # JWT Authentication
    jwt_secret_key: str = Field(
        default="dev-secret-key-change-in-production",
        env="JWT_SECRET_KEY",
        description="JWT secret key for token verification"
    )
    log_level: str = Field(
        default="INFO",
        description="Log level"
    )
    worker_count: int = Field(
        default=4,
        description="Number of worker processes"
    )


class StorageConfig(BaseModel):
    """Storage configuration for generated tickets."""
    storage_type: str = Field(
        default="filesystem",
        description="Storage type (filesystem, minio, database)"
    )
    storage_path: Path = Field(
        default=Path("/var/lib/isdp/tickets"),
        description="Base path for ticket storage"
    )
    archive_after_days: int = Field(
        default=365,
        description="Archive tickets after N days"
    )
    retention_years: int = Field(
        default=10,
        description="Retention period in years"
    )


class VerificationIntegrationConfig(BaseModel):
    """External verification service integration."""
    enabled: bool = Field(
        default=False,
        description="Enable external procedure verification integration",
    )
    base_url: str = Field(
        default="http://localhost:8020",
        description="Verification service base URL",
    )
    timeout_seconds: float = Field(
        default=5.0,
        description="Verification request timeout in seconds",
    )
    auto_complete: bool = Field(
        default=False,
        description="Auto-complete missing fields using verification service",
    )


class ServiceSettings(BaseSettings):
    """Main service settings with environment variable support."""

    model_config = SettingsConfigDict(
        env_prefix="ISDP_TICKET_GEN_",
        env_nested_delimiter="__",
        case_sensitive=False,
    )

    # Service identification
    service_name: str = Field(
        default="isdp-ticket-gen",
        description="Service name"
    )
    version: str = Field(
        default="1.0.0",
        description="Service version"
    )
    environment: str = Field(
        default="development",
        description="Deployment environment"
    )

    # Component configurations
    service: ServiceConfig = Field(
        default_factory=ServiceConfig,
        description="Service runtime configuration"
    )
    template: TemplateConfig = Field(
        default_factory=TemplateConfig,
        description="Template configuration"
    )
    validation: ValidationConfig = Field(
        default_factory=ValidationConfig,
        description="Validation configuration"
    )
    signature: SignatureConfig = Field(
        default_factory=SignatureConfig,
        description="Signature configuration"
    )
    safety: SafetyConfig = Field(
        default_factory=SafetyConfig,
        description="Safety check configuration"
    )
    storage: StorageConfig = Field(
        default_factory=StorageConfig,
        description="Storage configuration"
    )
    verification: VerificationIntegrationConfig = Field(
        default_factory=VerificationIntegrationConfig,
        description="Verification service integration",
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
