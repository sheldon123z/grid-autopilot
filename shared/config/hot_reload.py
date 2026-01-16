"""
Configuration hot reload system.

Watches configuration files for changes and reloads them without service restart.
"""

import asyncio
import logging
import time
from pathlib import Path
from typing import Dict, Any, Callable, Optional, List
from dataclasses import dataclass
from datetime import datetime
import yaml
import json
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler, FileModifiedEvent

logger = logging.getLogger(__name__)


@dataclass
class ConfigChangeEvent:
    """Configuration change event."""

    config_file: str
    old_config: Dict[str, Any]
    new_config: Dict[str, Any]
    changed_keys: List[str]
    timestamp: datetime


class ConfigFileHandler(FileSystemEventHandler):
    """File system event handler for configuration files."""

    def __init__(self, config_manager: "ConfigManager"):
        self.config_manager = config_manager
        self._last_modified = {}
        self._debounce_seconds = 1.0  # Debounce to avoid multiple triggers

    def on_modified(self, event: FileModifiedEvent):
        """Handle file modification events."""
        if event.is_directory:
            return

        # Only process watched config files
        file_path = str(event.src_path)
        if file_path not in self.config_manager._watched_files:
            return

        # Debounce: ignore if modified within last second
        now = time.time()
        last_mod = self._last_modified.get(file_path, 0)
        if now - last_mod < self._debounce_seconds:
            return

        self._last_modified[file_path] = now

        logger.info(f"Configuration file modified: {file_path}")
        self.config_manager._handle_file_change(file_path)


class ConfigManager:
    """
    Configuration hot reload manager.

    Features:
    - Watch multiple configuration files
    - Automatic reload on file changes
    - Validation before applying changes
    - Event notifications for subscribers
    - Rollback on validation failures

    Example:
        ```python
        # Initialize config manager
        config_manager = ConfigManager()

        # Load and watch config file
        config = config_manager.load_config("config.yaml")

        # Subscribe to config changes
        def on_config_change(event: ConfigChangeEvent):
            print(f"Config changed: {event.changed_keys}")
            # Update service state

        config_manager.subscribe(on_config_change)

        # Start watching for changes
        config_manager.start_watching()
        ```
    """

    def __init__(self):
        self._configs: Dict[str, Dict[str, Any]] = {}
        self._watched_files: Dict[str, str] = {}  # file_path -> config_name
        self._subscribers: List[Callable[[ConfigChangeEvent], None]] = []
        self._validators: Dict[str, Callable[[Dict[str, Any]], bool]] = {}
        self._observer: Optional[Observer] = None
        self._watching = False

    def load_config(
        self,
        config_path: str,
        config_name: Optional[str] = None,
        watch: bool = True
    ) -> Dict[str, Any]:
        """
        Load configuration from file.

        Args:
            config_path: Path to configuration file (YAML or JSON)
            config_name: Name for this configuration (default: filename without extension)
            watch: Whether to watch this file for changes

        Returns:
            Configuration dictionary

        Raises:
            FileNotFoundError: If config file doesn't exist
            ValueError: If config format is invalid
        """
        config_path = str(Path(config_path).resolve())

        if not Path(config_path).exists():
            raise FileNotFoundError(f"Configuration file not found: {config_path}")

        # Determine config name
        if config_name is None:
            config_name = Path(config_path).stem

        # Load configuration
        config = self._load_file(config_path)

        # Store configuration
        self._configs[config_name] = config

        # Watch file if requested
        if watch:
            self._watched_files[config_path] = config_name
            logger.info(f"Watching configuration file: {config_path}")

        logger.info(f"Loaded configuration '{config_name}' from {config_path}")
        return config

    def get_config(self, config_name: str) -> Dict[str, Any]:
        """
        Get current configuration.

        Args:
            config_name: Name of configuration

        Returns:
            Configuration dictionary

        Raises:
            KeyError: If configuration not found
        """
        if config_name not in self._configs:
            raise KeyError(f"Configuration '{config_name}' not found")

        return self._configs[config_name].copy()

    def reload_config(self, config_name: str) -> bool:
        """
        Manually reload configuration from file.

        Args:
            config_name: Name of configuration to reload

        Returns:
            True if reload successful, False otherwise
        """
        # Find config file
        config_path = None
        for path, name in self._watched_files.items():
            if name == config_name:
                config_path = path
                break

        if config_path is None:
            logger.error(f"Cannot reload '{config_name}': not watching any file for this config")
            return False

        return self._handle_file_change(config_path)

    def subscribe(self, callback: Callable[[ConfigChangeEvent], None]):
        """
        Subscribe to configuration change events.

        Args:
            callback: Function to call when configuration changes
        """
        self._subscribers.append(callback)
        logger.debug(f"Added config change subscriber: {callback.__name__}")

    def unsubscribe(self, callback: Callable[[ConfigChangeEvent], None]):
        """
        Unsubscribe from configuration change events.

        Args:
            callback: Function to remove from subscribers
        """
        if callback in self._subscribers:
            self._subscribers.remove(callback)
            logger.debug(f"Removed config change subscriber: {callback.__name__}")

    def add_validator(
        self,
        config_name: str,
        validator: Callable[[Dict[str, Any]], bool]
    ):
        """
        Add validation function for configuration.

        Validator is called before applying config changes.
        If validator returns False, changes are rejected.

        Args:
            config_name: Name of configuration
            validator: Function that validates config and returns True/False
        """
        self._validators[config_name] = validator
        logger.debug(f"Added validator for config '{config_name}'")

    def start_watching(self):
        """Start watching configuration files for changes."""
        if self._watching:
            logger.warning("Already watching configuration files")
            return

        if not self._watched_files:
            logger.warning("No configuration files to watch")
            return

        # Create observer
        self._observer = Observer()
        event_handler = ConfigFileHandler(self)

        # Watch directories containing config files
        watched_dirs = set()
        for config_path in self._watched_files.keys():
            config_dir = str(Path(config_path).parent)
            if config_dir not in watched_dirs:
                self._observer.schedule(event_handler, config_dir, recursive=False)
                watched_dirs.add(config_dir)
                logger.info(f"Watching directory: {config_dir}")

        # Start observer
        self._observer.start()
        self._watching = True
        logger.info("Configuration hot reload enabled")

    def stop_watching(self):
        """Stop watching configuration files."""
        if not self._watching:
            return

        if self._observer:
            self._observer.stop()
            self._observer.join()
            self._observer = None

        self._watching = False
        logger.info("Configuration hot reload disabled")

    def _load_file(self, file_path: str) -> Dict[str, Any]:
        """
        Load configuration from file.

        Supports YAML and JSON formats.
        """
        with open(file_path, 'r', encoding='utf-8') as f:
            if file_path.endswith('.yaml') or file_path.endswith('.yml'):
                return yaml.safe_load(f) or {}
            elif file_path.endswith('.json'):
                return json.load(f)
            else:
                raise ValueError(f"Unsupported config format: {file_path}")

    def _handle_file_change(self, file_path: str) -> bool:
        """
        Handle configuration file change.

        Returns:
            True if change applied successfully, False otherwise
        """
        config_name = self._watched_files.get(file_path)
        if not config_name:
            return False

        try:
            # Load new configuration
            new_config = self._load_file(file_path)

            # Get old configuration
            old_config = self._configs.get(config_name, {})

            # Find changed keys
            changed_keys = self._find_changed_keys(old_config, new_config)

            if not changed_keys:
                logger.debug(f"No changes in configuration '{config_name}'")
                return True

            # Validate new configuration
            validator = self._validators.get(config_name)
            if validator:
                if not validator(new_config):
                    logger.error(f"Validation failed for configuration '{config_name}', rejecting changes")
                    return False

            # Apply new configuration
            self._configs[config_name] = new_config

            # Create change event
            event = ConfigChangeEvent(
                config_file=file_path,
                old_config=old_config,
                new_config=new_config,
                changed_keys=changed_keys,
                timestamp=datetime.now()
            )

            # Notify subscribers
            self._notify_subscribers(event)

            logger.info(f"Reloaded configuration '{config_name}': {len(changed_keys)} keys changed")
            logger.debug(f"Changed keys: {', '.join(changed_keys)}")

            return True

        except Exception as e:
            logger.error(f"Failed to reload configuration from {file_path}: {e}", exc_info=True)
            return False

    def _find_changed_keys(
        self,
        old: Dict[str, Any],
        new: Dict[str, Any],
        prefix: str = ""
    ) -> List[str]:
        """
        Find changed keys between two configurations.

        Returns list of changed key paths (e.g., "database.host", "logging.level").
        """
        changed = []

        # Check all keys in new config
        for key, new_value in new.items():
            full_key = f"{prefix}{key}" if prefix else key

            if key not in old:
                # New key
                changed.append(full_key)
            elif isinstance(new_value, dict) and isinstance(old[key], dict):
                # Recursively check nested dicts
                nested_changes = self._find_changed_keys(old[key], new_value, f"{full_key}.")
                changed.extend(nested_changes)
            elif new_value != old[key]:
                # Value changed
                changed.append(full_key)

        # Check for deleted keys
        for key in old:
            if key not in new:
                full_key = f"{prefix}{key}" if prefix else key
                changed.append(full_key)

        return changed

    def _notify_subscribers(self, event: ConfigChangeEvent):
        """Notify all subscribers of configuration change."""
        for subscriber in self._subscribers:
            try:
                subscriber(event)
            except Exception as e:
                logger.error(f"Error in config change subscriber {subscriber.__name__}: {e}", exc_info=True)


# Global config manager instance
_global_config_manager: Optional[ConfigManager] = None


def get_config_manager() -> ConfigManager:
    """
    Get global configuration manager instance.

    Returns:
        Global ConfigManager instance
    """
    global _global_config_manager
    if _global_config_manager is None:
        _global_config_manager = ConfigManager()
    return _global_config_manager


# Convenience functions

def load_config(
    config_path: str,
    config_name: Optional[str] = None,
    watch: bool = True
) -> Dict[str, Any]:
    """
    Load configuration using global config manager.

    Args:
        config_path: Path to configuration file
        config_name: Name for this configuration
        watch: Whether to watch for changes

    Returns:
        Configuration dictionary
    """
    manager = get_config_manager()
    return manager.load_config(config_path, config_name, watch)


def get_config(config_name: str) -> Dict[str, Any]:
    """
    Get configuration using global config manager.

    Args:
        config_name: Name of configuration

    Returns:
        Configuration dictionary
    """
    manager = get_config_manager()
    return manager.get_config(config_name)


def subscribe_to_changes(callback: Callable[[ConfigChangeEvent], None]):
    """
    Subscribe to configuration changes using global config manager.

    Args:
        callback: Function to call on config changes
    """
    manager = get_config_manager()
    manager.subscribe(callback)


def start_watching():
    """Start watching configurations using global config manager."""
    manager = get_config_manager()
    manager.start_watching()


def stop_watching():
    """Stop watching configurations using global config manager."""
    manager = get_config_manager()
    manager.stop_watching()
