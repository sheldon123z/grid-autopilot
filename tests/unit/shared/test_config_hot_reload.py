"""
Unit tests for configuration hot reload system.
"""

import pytest
import tempfile
import time
from pathlib import Path
import yaml
import json

from shared.config.hot_reload import ConfigManager, ConfigChangeEvent


class TestConfigManager:
    """Test suite for ConfigManager."""

    @pytest.fixture
    def temp_config_file(self):
        """Create temporary YAML config file."""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
            config = {
                "service_name": "test-service",
                "port": 8000,
                "database": {
                    "host": "localhost",
                    "port": 5432
                },
                "log_level": "INFO"
            }
            yaml.dump(config, f)
            temp_path = f.name

        yield temp_path

        # Cleanup
        Path(temp_path).unlink(missing_ok=True)

    @pytest.fixture
    def temp_json_config_file(self):
        """Create temporary JSON config file."""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
            config = {
                "service_name": "test-service",
                "port": 9000
            }
            json.dump(config, f)
            temp_path = f.name

        yield temp_path

        # Cleanup
        Path(temp_path).unlink(missing_ok=True)

    def test_load_yaml_config(self, temp_config_file):
        """Test loading YAML configuration."""
        manager = ConfigManager()
        config = manager.load_config(temp_config_file, watch=False)

        assert config["service_name"] == "test-service"
        assert config["port"] == 8000
        assert config["database"]["host"] == "localhost"
        assert config["log_level"] == "INFO"

    def test_load_json_config(self, temp_json_config_file):
        """Test loading JSON configuration."""
        manager = ConfigManager()
        config = manager.load_config(temp_json_config_file, watch=False)

        assert config["service_name"] == "test-service"
        assert config["port"] == 9000

    def test_get_config(self, temp_config_file):
        """Test getting configuration."""
        manager = ConfigManager()
        manager.load_config(temp_config_file, config_name="test", watch=False)

        config = manager.get_config("test")
        assert config["service_name"] == "test-service"

    def test_get_config_not_found(self):
        """Test getting non-existent configuration."""
        manager = ConfigManager()

        with pytest.raises(KeyError):
            manager.get_config("nonexistent")

    def test_load_config_file_not_found(self):
        """Test loading non-existent config file."""
        manager = ConfigManager()

        with pytest.raises(FileNotFoundError):
            manager.load_config("/nonexistent/config.yaml")

    def test_find_changed_keys_simple(self):
        """Test finding changed keys in flat config."""
        manager = ConfigManager()

        old = {"a": 1, "b": 2, "c": 3}
        new = {"a": 1, "b": 20, "d": 4}

        changed = manager._find_changed_keys(old, new)

        assert "b" in changed  # Value changed
        assert "c" in changed  # Key deleted
        assert "d" in changed  # Key added
        assert "a" not in changed  # Unchanged

    def test_find_changed_keys_nested(self):
        """Test finding changed keys in nested config."""
        manager = ConfigManager()

        old = {
            "database": {
                "host": "localhost",
                "port": 5432
            },
            "cache": {
                "enabled": True
            }
        }
        new = {
            "database": {
                "host": "remotehost",
                "port": 5432
            },
            "cache": {
                "enabled": True
            }
        }

        changed = manager._find_changed_keys(old, new)

        assert "database.host" in changed
        assert "database.port" not in changed
        assert "cache.enabled" not in changed

    def test_subscribe_and_notify(self, temp_config_file):
        """Test subscribing to config changes and receiving notifications."""
        manager = ConfigManager()
        manager.load_config(temp_config_file, config_name="test", watch=True)

        # Subscribe to changes
        received_events = []

        def callback(event: ConfigChangeEvent):
            received_events.append(event)

        manager.subscribe(callback)

        # Trigger manual reload by modifying file
        time.sleep(0.1)  # Ensure file timestamp changes
        with open(temp_config_file, 'w') as f:
            yaml.dump({
                "service_name": "test-service",
                "port": 8001,  # Changed
                "database": {
                    "host": "localhost",
                    "port": 5432
                },
                "log_level": "DEBUG"  # Changed
            }, f)

        # Manually trigger reload (since we're not watching in this test)
        success = manager._handle_file_change(temp_config_file)

        assert success
        assert len(received_events) == 1

        event = received_events[0]
        assert "port" in event.changed_keys
        assert "log_level" in event.changed_keys
        assert event.old_config["port"] == 8000
        assert event.new_config["port"] == 8001

    def test_validator_rejects_invalid_config(self, temp_config_file):
        """Test that validator rejects invalid configuration."""
        manager = ConfigManager()
        manager.load_config(temp_config_file, config_name="test", watch=True)

        # Add validator that requires port > 0
        def validator(config):
            return config.get("port", 0) > 0

        manager.add_validator("test", validator)

        # Try to update with invalid config (port = -1)
        with open(temp_config_file, 'w') as f:
            yaml.dump({
                "service_name": "test-service",
                "port": -1,  # Invalid
                "log_level": "INFO"
            }, f)

        # Should reject changes
        success = manager._handle_file_change(temp_config_file)

        assert not success
        # Old config should be preserved
        current_config = manager.get_config("test")
        assert current_config["port"] == 8000

    def test_validator_accepts_valid_config(self, temp_config_file):
        """Test that validator accepts valid configuration."""
        manager = ConfigManager()
        manager.load_config(temp_config_file, config_name="test", watch=True)

        # Add validator
        def validator(config):
            return config.get("port", 0) > 0

        manager.add_validator("test", validator)

        # Update with valid config
        with open(temp_config_file, 'w') as f:
            yaml.dump({
                "service_name": "test-service",
                "port": 8080,  # Valid
                "log_level": "INFO"
            }, f)

        success = manager._handle_file_change(temp_config_file)

        assert success
        current_config = manager.get_config("test")
        assert current_config["port"] == 8080

    def test_unsubscribe(self, temp_config_file):
        """Test unsubscribing from config changes."""
        manager = ConfigManager()
        manager.load_config(temp_config_file, config_name="test", watch=True)

        received_events = []

        def callback(event: ConfigChangeEvent):
            received_events.append(event)

        # Subscribe
        manager.subscribe(callback)

        # Trigger change
        with open(temp_config_file, 'w') as f:
            yaml.dump({"service_name": "test-service", "port": 8001}, f)

        manager._handle_file_change(temp_config_file)
        assert len(received_events) == 1

        # Unsubscribe
        manager.unsubscribe(callback)

        # Trigger another change
        with open(temp_config_file, 'w') as f:
            yaml.dump({"service_name": "test-service", "port": 8002}, f)

        manager._handle_file_change(temp_config_file)

        # Should not receive new event
        assert len(received_events) == 1

    def test_reload_config_manually(self, temp_config_file):
        """Test manual configuration reload."""
        manager = ConfigManager()
        manager.load_config(temp_config_file, config_name="test", watch=True)

        # Modify file
        with open(temp_config_file, 'w') as f:
            yaml.dump({
                "service_name": "test-service-updated",
                "port": 9000
            }, f)

        # Manual reload
        success = manager.reload_config("test")

        assert success
        config = manager.get_config("test")
        assert config["service_name"] == "test-service-updated"
        assert config["port"] == 9000

    def test_reload_config_not_watched(self):
        """Test reloading config that's not being watched."""
        manager = ConfigManager()

        # Create config but don't watch it
        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
            yaml.dump({"test": "value"}, f)
            temp_path = f.name

        try:
            manager.load_config(temp_path, config_name="test", watch=False)

            # Try to reload (should fail since not watching)
            success = manager.reload_config("test")
            assert not success
        finally:
            Path(temp_path).unlink(missing_ok=True)

    def test_multiple_configs(self):
        """Test managing multiple configurations."""
        manager = ConfigManager()

        # Create two temp config files
        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f1:
            yaml.dump({"name": "config1"}, f1)
            path1 = f1.name

        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f2:
            yaml.dump({"name": "config2"}, f2)
            path2 = f2.name

        try:
            # Load both configs
            config1 = manager.load_config(path1, "conf1", watch=False)
            config2 = manager.load_config(path2, "conf2", watch=False)

            assert config1["name"] == "config1"
            assert config2["name"] == "config2"

            # Get each config independently
            assert manager.get_config("conf1")["name"] == "config1"
            assert manager.get_config("conf2")["name"] == "config2"

        finally:
            Path(path1).unlink(missing_ok=True)
            Path(path2).unlink(missing_ok=True)

    def test_no_change_detection(self, temp_config_file):
        """Test that no changes are detected when config is identical."""
        manager = ConfigManager()
        manager.load_config(temp_config_file, config_name="test", watch=True)

        received_events = []

        def callback(event: ConfigChangeEvent):
            received_events.append(event)

        manager.subscribe(callback)

        # "Modify" file with identical content
        current_config = manager.get_config("test")
        with open(temp_config_file, 'w') as f:
            yaml.dump(current_config, f)

        manager._handle_file_change(temp_config_file)

        # Should not notify (no actual changes)
        assert len(received_events) == 0


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
