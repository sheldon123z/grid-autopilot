"""
Configuration management with hot reload support.

This package provides configuration hot reload capabilities for Grid AutoPilot services.

Features:
- Watch configuration files for changes
- Automatic reload without service restart
- Validation before applying changes
- Event-based notifications
- FastAPI integration

Example:
    ```python
    from shared.config import load_config, subscribe_to_changes, start_watching

    # Load configuration with hot reload
    config = load_config("config.yaml")

    # Subscribe to changes
    def on_config_change(event):
        print(f"Config changed: {event.changed_keys}")

    subscribe_to_changes(on_config_change)

    # Start watching
    start_watching()
    ```

For FastAPI integration:
    ```python
    from shared.config.fastapi_integration import create_app_with_hot_reload

    app, config_integration, config = create_app_with_hot_reload(
        "config.yaml",
        title="My Service"
    )
    ```
"""

from .hot_reload import (ConfigChangeEvent, ConfigManager, get_config,
                         get_config_manager, load_config, start_watching,
                         stop_watching, subscribe_to_changes)

__all__ = [
    "ConfigManager",
    "ConfigChangeEvent",
    "get_config_manager",
    "load_config",
    "get_config",
    "subscribe_to_changes",
    "start_watching",
    "stop_watching",
]
