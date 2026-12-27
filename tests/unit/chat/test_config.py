"""Tests for chat service configuration."""

from services.isdp.chat.config import (DatabaseConfig, LLMEngineConfig,
                                       ServiceSettings, get_settings,
                                       reload_settings)


class TestDatabaseConfig:
    """Test cases for DatabaseConfig."""

    def test_default_values(self):
        """Test default database configuration."""
        config = DatabaseConfig()

        assert config.host == "localhost"
        assert config.port == 5432
        assert config.database == "gmcp"
        assert config.user == "gmcp"
        assert config.min_connections == 5
        assert config.max_connections == 20

    def test_dsn_property(self):
        """Test DSN property generation."""
        config = DatabaseConfig(
            host="db.example.com",
            port=5433,
            database="testdb",
            user="testuser",
            password="testpass",
        )

        assert config.dsn == "postgresql://testuser:testpass@db.example.com:5433/testdb"


class TestLLMEngineConfig:
    """Test cases for LLMEngineConfig."""

    def test_default_values(self):
        """Test default LLM engine configuration."""
        config = LLMEngineConfig()

        assert config.base_url == "http://localhost:8101"
        assert config.timeout == 120.0
        assert config.max_retries == 3
        assert config.model is None

    def test_custom_values(self):
        """Test custom LLM engine configuration."""
        config = LLMEngineConfig(
            base_url="http://llm.example.com:8080",
            timeout=60.0,
            model="qwen-72b",
        )

        assert config.base_url == "http://llm.example.com:8080"
        assert config.timeout == 60.0
        assert config.model == "qwen-72b"


class TestServiceSettings:
    """Test cases for ServiceSettings."""

    def test_default_values(self):
        """Test default service settings."""
        settings = ServiceSettings()

        assert settings.service_name == "isdp-chat"
        assert settings.host == "0.0.0.0"
        assert settings.port == 8102
        assert settings.debug is False
        assert settings.log_level == "INFO"
        assert settings.max_history_messages == 50
        assert "调度助手" in settings.default_system_prompt

    def test_nested_config(self):
        """Test nested configuration objects."""
        settings = ServiceSettings()

        assert isinstance(settings.database, DatabaseConfig)
        assert isinstance(settings.llm_engine, LLMEngineConfig)

    def test_get_settings_singleton(self):
        """Test settings singleton behavior."""
        settings1 = get_settings()
        settings2 = get_settings()

        assert settings1 is settings2

    def test_reload_settings(self):
        """Test settings reload creates new instance."""
        settings1 = get_settings()
        settings2 = reload_settings()

        assert settings1 is not settings2
