"""
Configuration for ISDP Risk-Check Service.

Provides Pydantic-based configuration models for power flow calculation,
risk assessment, and service settings with environment variable support.
"""

from enum import Enum
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class SolverType(str, Enum):
    """Power flow solver type enumeration."""
    NEWTON_RAPHSON = "newton_raphson"
    FAST_DECOUPLED = "fast_decoupled"
    DC_POWER_FLOW = "dc_power_flow"
    GAUSS_SEIDEL = "gauss_seidel"


class PowerFlowConfig(BaseModel):
    """Power flow calculation configuration."""

    solver: SolverType = Field(
        default=SolverType.NEWTON_RAPHSON,
        description="Power flow solver algorithm",
    )
    tolerance: float = Field(
        default=1e-6,
        ge=1e-12,
        le=1e-3,
        description="Convergence tolerance for iterative solvers",
    )
    max_iterations: int = Field(
        default=100,
        ge=1,
        le=1000,
        description="Maximum number of iterations for convergence",
    )
    enforce_q_limits: bool = Field(
        default=True,
        description="Whether to enforce reactive power limits on generators",
    )
    calculate_losses: bool = Field(
        default=True,
        description="Whether to calculate line losses",
    )
    flat_start: bool = Field(
        default=True,
        description="Use flat start (V=1.0, angle=0) for initial conditions",
    )
    base_mva: float = Field(
        default=100.0,
        gt=0,
        description="System base power in MVA for per-unit calculations",
    )


class VoltageThresholds(BaseModel):
    """Voltage threshold configuration."""

    min_voltage_pu: float = Field(
        default=0.95,
        ge=0.8,
        le=1.0,
        description="Minimum acceptable voltage in per-unit",
    )
    max_voltage_pu: float = Field(
        default=1.05,
        ge=1.0,
        le=1.2,
        description="Maximum acceptable voltage in per-unit",
    )
    critical_low_voltage_pu: float = Field(
        default=0.90,
        ge=0.7,
        le=0.95,
        description="Critical low voltage threshold in per-unit",
    )
    critical_high_voltage_pu: float = Field(
        default=1.10,
        ge=1.05,
        le=1.3,
        description="Critical high voltage threshold in per-unit",
    )


class LoadingThresholds(BaseModel):
    """Equipment loading threshold configuration."""

    normal_loading_pct: float = Field(
        default=80.0,
        ge=50.0,
        le=100.0,
        description="Normal loading threshold in percentage",
    )
    warning_loading_pct: float = Field(
        default=90.0,
        ge=70.0,
        le=100.0,
        description="Warning loading threshold in percentage",
    )
    critical_loading_pct: float = Field(
        default=100.0,
        ge=80.0,
        le=150.0,
        description="Critical loading threshold in percentage",
    )
    emergency_loading_pct: float = Field(
        default=110.0,
        ge=100.0,
        le=200.0,
        description="Emergency loading threshold in percentage (short-term)",
    )


class StabilityThresholds(BaseModel):
    """Stability threshold configuration."""

    min_frequency_hz: float = Field(
        default=49.5,
        ge=45.0,
        le=50.0,
        description="Minimum acceptable frequency in Hz",
    )
    max_frequency_hz: float = Field(
        default=50.5,
        ge=50.0,
        le=55.0,
        description="Maximum acceptable frequency in Hz",
    )
    max_angle_difference_deg: float = Field(
        default=30.0,
        ge=10.0,
        le=90.0,
        description="Maximum voltage angle difference between buses in degrees",
    )
    min_damping_ratio: float = Field(
        default=0.05,
        ge=0.0,
        le=1.0,
        description="Minimum acceptable damping ratio for oscillations",
    )


class RiskConfig(BaseModel):
    """Risk assessment configuration."""

    voltage_thresholds: VoltageThresholds = Field(
        default_factory=VoltageThresholds,
        description="Voltage threshold settings",
    )
    loading_thresholds: LoadingThresholds = Field(
        default_factory=LoadingThresholds,
        description="Equipment loading threshold settings",
    )
    stability_thresholds: StabilityThresholds = Field(
        default_factory=StabilityThresholds,
        description="Stability threshold settings",
    )

    # Safety margins
    voltage_margin_pu: float = Field(
        default=0.02,
        ge=0.0,
        le=0.1,
        description="Safety margin for voltage limits in per-unit",
    )
    loading_margin_pct: float = Field(
        default=5.0,
        ge=0.0,
        le=20.0,
        description="Safety margin for loading limits in percentage",
    )

    # Risk weights for multi-factor scoring
    voltage_weight: float = Field(
        default=0.30,
        ge=0.0,
        le=1.0,
        description="Weight for voltage-related risks in overall score",
    )
    loading_weight: float = Field(
        default=0.35,
        ge=0.0,
        le=1.0,
        description="Weight for loading-related risks in overall score",
    )
    stability_weight: float = Field(
        default=0.25,
        ge=0.0,
        le=1.0,
        description="Weight for stability-related risks in overall score",
    )
    contingency_weight: float = Field(
        default=0.10,
        ge=0.0,
        le=1.0,
        description="Weight for contingency analysis risks in overall score",
    )


class ContingencyConfig(BaseModel):
    """Contingency analysis configuration."""

    enable_n1_analysis: bool = Field(
        default=True,
        description="Enable N-1 contingency analysis",
    )
    enable_n2_analysis: bool = Field(
        default=False,
        description="Enable N-2 contingency analysis (more computationally intensive)",
    )
    max_contingencies: int = Field(
        default=100,
        ge=1,
        le=10000,
        description="Maximum number of contingencies to analyze",
    )
    parallel_workers: int = Field(
        default=4,
        ge=1,
        le=32,
        description="Number of parallel workers for contingency analysis",
    )
    timeout_seconds: float = Field(
        default=30.0,
        ge=1.0,
        le=300.0,
        description="Timeout for each contingency calculation in seconds",
    )
    exclude_elements: List[str] = Field(
        default_factory=list,
        description="List of element IDs to exclude from contingency analysis",
    )


class ServiceSettings(BaseSettings):
    """Main service settings with environment variable support."""

    model_config = SettingsConfigDict(
        env_prefix="ISDP_RISK_CHECK_",
        env_nested_delimiter="__",
        case_sensitive=False,
    )

    # Service settings
    service_name: str = Field(default="isdp-risk-check", description="Service name")
    host: str = Field(default="0.0.0.0", description="Service host")
    port: int = Field(default=8010, description="Service port")
    debug: bool = Field(default=False, description="Debug mode")
    # JWT Authentication
    jwt_secret_key: str = Field(
        default="dev-secret-key-change-in-production",
        env="JWT_SECRET_KEY",
        description="JWT secret key for token verification"
    )
    log_level: str = Field(default="INFO", description="Log level")
    log_format: str = Field(default="json", description="Log format (json or console)")
    environment: str = Field(default="development", description="Deployment environment")

    # Component configurations
    power_flow: PowerFlowConfig = Field(
        default_factory=PowerFlowConfig,
        description="Power flow calculation configuration",
    )
    risk: RiskConfig = Field(
        default_factory=RiskConfig,
        description="Risk assessment configuration",
    )
    contingency: ContingencyConfig = Field(
        default_factory=ContingencyConfig,
        description="Contingency analysis configuration",
    )

    # Cache settings
    cache_ttl_seconds: int = Field(
        default=60,
        ge=0,
        description="Cache TTL for power flow results in seconds",
    )

    # Processing settings
    request_timeout_seconds: float = Field(
        default=60.0,
        ge=1.0,
        le=300.0,
        description="Maximum request processing time in seconds",
    )
    worker_count: int = Field(
        default=4,
        ge=1,
        le=32,
        description="Number of worker processes",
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
