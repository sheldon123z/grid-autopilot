"""
Configuration management for Grid AutoPilot services.

This package provides:
1. Base configuration classes for all microservices
2. Configuration hot reload capabilities
3. FastAPI integration utilities

Base Configuration (Recommended):
    ```python
    from shared.config import BaseServiceSettings, preprocess_env_list

    # Pre-process list environment variables
    preprocess_env_list(["CORS_ORIGINS"])

    class MyServiceSettings(BaseServiceSettings):
        SERVICE_NAME: str = "my-service"
        PORT: int = 8001
        BATCH_SIZE: int = 100

    settings = MyServiceSettings()
    ```

Hot Reload (Optional):
    ```python
    from shared.config import load_config, subscribe_to_changes, start_watching

    config = load_config("config.yaml")
    subscribe_to_changes(lambda e: print(f"Changed: {e.changed_keys}"))
    start_watching()
    ```

FastAPI Integration:
    ```python
    from shared.config.fastapi_integration import create_app_with_hot_reload

    app, config_integration, config = create_app_with_hot_reload(
        "config.yaml",
        title="My Service"
    )
    ```
"""

# Base configuration classes (primary API)
from .base import (BaseServiceSettings, DatabaseSettings, KafkaSettings,
                   RedisSettings, preprocess_database_url, preprocess_env_list)
# Hot reload functionality
from .hot_reload import (ConfigChangeEvent, ConfigManager, get_config,
                         get_config_manager, load_config, start_watching,
                         stop_watching, subscribe_to_changes)

__all__ = [
    # Base configuration classes
    "BaseServiceSettings",
    "DatabaseSettings",
    "RedisSettings",
    "KafkaSettings",
    "preprocess_env_list",
    "preprocess_database_url",
    # Hot reload
    "ConfigManager",
    "ConfigChangeEvent",
    "get_config_manager",
    "load_config",
    "get_config",
    "subscribe_to_changes",
    "start_watching",
    "stop_watching",
]
