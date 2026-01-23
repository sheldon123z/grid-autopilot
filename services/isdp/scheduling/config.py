"""Service configuration for ISDP Scheduling Service.

This module defines configuration classes for the scheduling service,
including agent settings, scheduler parameters, and service configuration.
"""

from typing import Optional

from pydantic import BaseModel, Field, field_validator
from pydantic_settings import BaseSettings


class AgentConfig(BaseModel):
    """Configuration for the LLM-based scheduling agent.

    Attributes:
        llm_endpoint: URL of the LLM inference service.
        llm_model: Model name/ID to use for inference.
        max_iterations: Maximum number of planning iterations.
        temperature: Sampling temperature for LLM generation.
        timeout_seconds: Timeout for each LLM call.
        retry_attempts: Number of retry attempts on failure.
    """

    llm_endpoint: str = Field(
        default="http://localhost:8000/v1",
        description="LLM inference service endpoint"
    )
    llm_model: str = Field(
        default="qwen2.5-72b",
        description="Model identifier for scheduling agent"
    )
    max_iterations: int = Field(
        default=10,
        ge=1,
        le=100,
        description="Maximum planning iterations"
    )
    temperature: float = Field(
        default=0.7,
        ge=0.0,
        le=2.0,
        description="LLM sampling temperature"
    )
    timeout_seconds: int = Field(
        default=30,
        ge=5,
        le=300,
        description="Timeout for LLM calls in seconds"
    )
    retry_attempts: int = Field(
        default=3,
        ge=0,
        le=10,
        description="Number of retry attempts"
    )


class OptimizationParams(BaseModel):
    """Parameters for plan optimization.

    Attributes:
        objective: Optimization objective (minimize_time, minimize_risk, balanced).
        time_weight: Weight for time optimization in balanced mode.
        risk_weight: Weight for risk minimization in balanced mode.
        resource_weight: Weight for resource optimization.
        max_solver_time: Maximum time for solver in seconds.
    """

    objective: str = Field(
        default="balanced",
        description="Optimization objective"
    )
    time_weight: float = Field(
        default=0.4,
        ge=0.0,
        le=1.0,
        description="Weight for time optimization"
    )
    risk_weight: float = Field(
        default=0.4,
        ge=0.0,
        le=1.0,
        description="Weight for risk minimization"
    )
    resource_weight: float = Field(
        default=0.2,
        ge=0.0,
        le=1.0,
        description="Weight for resource optimization"
    )
    max_solver_time: int = Field(
        default=60,
        ge=1,
        le=600,
        description="Maximum solver time in seconds"
    )

    @field_validator("objective")
    @classmethod
    def validate_objective(cls, v: str) -> str:
        valid_objectives = {"minimize_time", "minimize_risk", "balanced"}
        if v not in valid_objectives:
            raise ValueError(f"Objective must be one of {valid_objectives}")
        return v


class SchedulerConfig(BaseModel):
    """Configuration for the scheduler component.

    Attributes:
        time_window_hours: Default planning time window in hours.
        min_task_duration_minutes: Minimum task duration in minutes.
        max_parallel_tasks: Maximum number of parallel tasks.
        buffer_time_minutes: Buffer time between tasks.
        optimization_params: Parameters for plan optimization.
    """

    time_window_hours: int = Field(
        default=24,
        ge=1,
        le=168,
        description="Planning time window in hours"
    )
    min_task_duration_minutes: int = Field(
        default=15,
        ge=5,
        le=60,
        description="Minimum task duration"
    )
    max_parallel_tasks: int = Field(
        default=5,
        ge=1,
        le=20,
        description="Maximum parallel tasks"
    )
    buffer_time_minutes: int = Field(
        default=10,
        ge=0,
        le=60,
        description="Buffer time between tasks"
    )
    optimization_params: OptimizationParams = Field(
        default_factory=OptimizationParams,
        description="Optimization parameters"
    )


class ServiceConfig(BaseSettings):
    """Service-level configuration.

    Loads configuration from environment variables with ISDP_SCHEDULING_ prefix.

    Attributes:
        host: Service host address.
        port: Service port number.
        debug: Enable debug mode.
        log_level: Logging level.
        agent: Agent configuration.
        scheduler: Scheduler configuration.
    """

    host: str = Field(
        default="0.0.0.0",
        description="Service host address"
    )
    port: int = Field(
        default=8080,
        ge=1,
        le=65535,
        description="Service port"
    )
    debug: bool = Field(
        default=False,
        description="Enable debug mode"
    )
    # JWT Authentication
    jwt_secret_key: str = Field(
        default="dev-secret-key-change-in-production",
        env="JWT_SECRET_KEY",
        description="JWT secret key for token verification"
    )
    log_level: str = Field(
        default="INFO",
        description="Logging level"
    )

    # Nested configurations
    agent: AgentConfig = Field(
        default_factory=AgentConfig,
        description="Agent configuration"
    )
    scheduler: SchedulerConfig = Field(
        default_factory=SchedulerConfig,
        description="Scheduler configuration"
    )

    # External service endpoints
    topology_service_url: str = Field(
        default="http://gmcp-topology:8080",
        description="Topology service endpoint"
    )
    risk_check_service_url: str = Field(
        default="http://isdp-risk-check:8080",
        description="Risk check service endpoint"
    )
    knowledge_service_url: str = Field(
        default="http://gmcp-knowledge:8080",
        description="Knowledge graph service endpoint"
    )

    class Config:
        env_prefix = "ISDP_SCHEDULING_"
        env_nested_delimiter = "__"


# Global configuration instance
_config: Optional[ServiceConfig] = None


def get_config() -> ServiceConfig:
    """Get the global configuration instance.

    Returns:
        ServiceConfig: The global configuration instance.
    """
    global _config
    if _config is None:
        _config = ServiceConfig()
    return _config


def reset_config() -> None:
    """Reset the global configuration instance.

    Used primarily for testing purposes.
    """
    global _config
    _config = None
