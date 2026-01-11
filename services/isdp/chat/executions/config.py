"""Execution configuration loader."""

from typing import Optional

from pydantic import BaseModel, Field

from shared.utils.config import ConfigError, ConfigManager


class ExecutionConfig(BaseModel):
    """Configuration for execution tracking."""

    retention_hours: int = Field(default=24, ge=1)
    event_buffer_size: int = Field(default=500, ge=10)
    max_concurrent_per_user: int = Field(default=3, ge=1)
    max_concurrent_per_session: int = Field(default=1, ge=1)
    cleanup_interval_seconds: int = Field(default=300, ge=30)


_manager = ConfigManager(base_path="configs")
_manager.register("execution", ExecutionConfig)

_execution_config: Optional[ExecutionConfig] = None


def get_execution_config() -> ExecutionConfig:
    """Get execution configuration from config files."""
    global _execution_config
    if _execution_config is None:
        try:
            _execution_config = _manager.load("execution")
        except ConfigError:
            _execution_config = ExecutionConfig()
    return _execution_config


def reload_execution_config() -> ExecutionConfig:
    """Reload execution configuration."""
    global _execution_config
    try:
        _execution_config = _manager.load("execution")
    except ConfigError:
        _execution_config = ExecutionConfig()
    return _execution_config
