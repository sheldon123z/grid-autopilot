"""
Configuration loader for Grid AutoPilot.

Provides YAML configuration loading with environment variable override,
Pydantic validation, and hot reload support.
"""

import os
import threading
import time
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from typing import (
    Any,
    Callable,
    Dict,
    Generic,
    List,
    Optional,
    Type,
    TypeVar,
    Union,
)

import yaml
from pydantic import BaseModel, Field, ValidationError

T = TypeVar("T", bound=BaseModel)


class Environment(Enum):
    """Deployment environment."""

    DEVELOPMENT = "dev"
    TEST = "test"
    STAGING = "staging"
    PRODUCTION = "prod"

    @classmethod
    def from_string(cls, value: str) -> "Environment":
        """Parse environment from string."""
        value = value.lower().strip()
        mapping = {
            "dev": cls.DEVELOPMENT,
            "development": cls.DEVELOPMENT,
            "test": cls.TEST,
            "testing": cls.TEST,
            "staging": cls.STAGING,
            "stg": cls.STAGING,
            "prod": cls.PRODUCTION,
            "production": cls.PRODUCTION,
        }
        if value in mapping:
            return mapping[value]
        raise ValueError(f"Unknown environment: {value}")


class ConfigError(Exception):
    """Configuration error."""

    pass


class ConfigValidationError(ConfigError):
    """Configuration validation error."""

    def __init__(self, message: str, errors: Optional[List[Dict[str, Any]]] = None):
        super().__init__(message)
        self.errors = errors or []


def deep_merge(base: Dict[str, Any], override: Dict[str, Any]) -> Dict[str, Any]:
    """
    Deep merge two dictionaries.

    Values from override take precedence. Nested dicts are merged recursively.
    """
    result = base.copy()

    for key, value in override.items():
        if key in result and isinstance(result[key], dict) and isinstance(value, dict):
            result[key] = deep_merge(result[key], value)
        else:
            result[key] = value

    return result


def expand_env_vars(value: Any) -> Any:
    """
    Recursively expand environment variables in configuration values.

    Supports ${VAR}, ${VAR:-default}, and ${VAR:?error message} syntax.
    """
    if isinstance(value, str):
        return _expand_string(value)
    elif isinstance(value, dict):
        return {k: expand_env_vars(v) for k, v in value.items()}
    elif isinstance(value, list):
        return [expand_env_vars(item) for item in value]
    return value


def _expand_string(value: str) -> str:
    """Expand environment variables in a string."""
    import re

    # Pattern for ${VAR}, ${VAR:-default}, ${VAR:?error}
    pattern = r"\$\{([^}:]+)(?::(-)?([^}]*))?\}"

    def replacer(match):
        var_name = match.group(1)
        modifier = match.group(2)
        default_or_error = match.group(3)

        env_value = os.environ.get(var_name)

        if env_value is not None:
            return env_value

        if modifier == "-":
            # Default value
            return default_or_error if default_or_error else ""
        elif modifier == "?":
            # Required with error message
            error_msg = default_or_error or f"Environment variable {var_name} is required"
            raise ConfigError(error_msg)
        else:
            # No modifier, return empty string
            return ""

    return re.sub(pattern, replacer, value)


def load_yaml_file(file_path: Union[str, Path]) -> Dict[str, Any]:
    """
    Load a YAML file.

    Args:
        file_path: Path to YAML file

    Returns:
        Dictionary with YAML content

    Raises:
        ConfigError: If file cannot be read or parsed
    """
    path = Path(file_path)

    if not path.exists():
        raise ConfigError(f"Configuration file not found: {path}")

    try:
        with open(path, "r", encoding="utf-8") as f:
            content = yaml.safe_load(f)
            return content if content else {}
    except yaml.YAMLError as e:
        raise ConfigError(f"Invalid YAML in {path}: {e}")
    except Exception as e:
        raise ConfigError(f"Failed to read {path}: {e}")


@dataclass
class ConfigSource:
    """A source of configuration data."""

    path: Path
    priority: int = 0
    optional: bool = False
    watch: bool = False

    def __post_init__(self):
        self.path = Path(self.path)


class ConfigLoader(Generic[T]):
    """
    Configuration loader with Pydantic validation.

    Supports:
    - YAML file loading
    - Environment variable override
    - Multiple config sources with priority
    - Hot reload via file watching
    - Pydantic model validation

    Usage:
        class AppConfig(BaseModel):
            host: str = "localhost"
            port: int = 8000
            debug: bool = False

        loader = ConfigLoader(
            model=AppConfig,
            sources=[
                ConfigSource(path="configs/base/app.yaml"),
                ConfigSource(path="configs/dev/app.yaml", optional=True),
            ],
            env_prefix="APP_",
        )

        config = loader.load()
    """

    def __init__(
        self,
        model: Type[T],
        sources: Optional[List[ConfigSource]] = None,
        env_prefix: str = "",
        env_nested_delimiter: str = "__",
        expand_env_in_values: bool = True,
    ):
        self.model = model
        self.sources = sorted(sources or [], key=lambda s: s.priority)
        self.env_prefix = env_prefix.upper()
        self.env_nested_delimiter = env_nested_delimiter
        self.expand_env_in_values = expand_env_in_values

        self._config: Optional[T] = None
        self._raw_config: Dict[str, Any] = {}
        self._lock = threading.RLock()
        self._watchers: List[Callable[[T], None]] = []
        self._watch_thread: Optional[threading.Thread] = None
        self._stop_watch = threading.Event()

    def load(self, reload: bool = False) -> T:
        """
        Load and validate configuration.

        Args:
            reload: Force reload even if already loaded

        Returns:
            Validated configuration model instance

        Raises:
            ConfigValidationError: If configuration is invalid
        """
        with self._lock:
            if self._config is not None and not reload:
                return self._config

            raw = self._load_raw()
            self._raw_config = raw
            self._config = self._validate(raw)
            return self._config

    def _load_raw(self) -> Dict[str, Any]:
        """Load raw configuration from all sources."""
        config: Dict[str, Any] = {}

        # Load from YAML sources
        for source in self.sources:
            try:
                if source.path.exists():
                    source_config = load_yaml_file(source.path)
                    config = deep_merge(config, source_config)
                elif not source.optional:
                    raise ConfigError(f"Required config file not found: {source.path}")
            except ConfigError:
                if not source.optional:
                    raise

        # Apply environment variable overrides
        config = self._apply_env_overrides(config)

        # Expand environment variables in values
        if self.expand_env_in_values:
            config = expand_env_vars(config)

        return config

    def _apply_env_overrides(self, config: Dict[str, Any]) -> Dict[str, Any]:
        """Apply environment variable overrides to configuration."""
        result = config.copy()

        for key, value in os.environ.items():
            if not key.startswith(self.env_prefix):
                continue

            # Remove prefix and convert to lowercase
            config_key = key[len(self.env_prefix) :].lower()

            # Handle nested keys (e.g., DATABASE__HOST -> database.host)
            parts = config_key.split(self.env_nested_delimiter.lower())

            # Navigate/create nested structure
            current = result
            for part in parts[:-1]:
                if part not in current:
                    current[part] = {}
                elif not isinstance(current[part], dict):
                    current[part] = {}
                current = current[part]

            # Set the value (with type coercion attempt)
            current[parts[-1]] = self._coerce_value(value)

        return result

    def _coerce_value(self, value: str) -> Any:
        """Attempt to coerce string value to appropriate type."""
        # Boolean
        if value.lower() in ("true", "yes", "1", "on"):
            return True
        if value.lower() in ("false", "no", "0", "off"):
            return False

        # None
        if value.lower() in ("null", "none", ""):
            return None

        # Number
        try:
            if "." in value:
                return float(value)
            return int(value)
        except ValueError:
            pass

        # JSON (for complex types)
        if value.startswith(("{", "[")):
            try:
                import json

                return json.loads(value)
            except json.JSONDecodeError:
                pass

        return value

    def _validate(self, raw: Dict[str, Any]) -> T:
        """Validate configuration against Pydantic model."""
        try:
            return self.model.model_validate(raw)
        except ValidationError as e:
            errors = [
                {
                    "loc": ".".join(str(loc) for loc in err["loc"]),
                    "msg": err["msg"],
                    "type": err["type"],
                }
                for err in e.errors()
            ]
            raise ConfigValidationError(
                f"Configuration validation failed: {e.error_count()} errors",
                errors=errors,
            )

    def get(self) -> T:
        """Get current configuration, loading if necessary."""
        if self._config is None:
            return self.load()
        return self._config

    def reload(self) -> T:
        """Reload configuration from sources."""
        old_config = self._config
        new_config = self.load(reload=True)

        # Notify watchers
        if old_config is not None:
            for watcher in self._watchers:
                try:
                    watcher(new_config)
                except Exception:
                    pass  # Don't let watcher errors break reload

        return new_config

    def watch(self, callback: Callable[[T], None]) -> None:
        """
        Register a callback for configuration changes.

        Args:
            callback: Function to call when config changes
        """
        self._watchers.append(callback)

    def start_watching(self, interval: float = 5.0) -> None:
        """
        Start background thread to watch for config file changes.

        Args:
            interval: Check interval in seconds
        """
        if self._watch_thread is not None:
            return

        watchable_sources = [s for s in self.sources if s.watch and s.path.exists()]
        if not watchable_sources:
            return

        self._stop_watch.clear()

        def watch_loop():
            mtimes = {s.path: s.path.stat().st_mtime for s in watchable_sources}

            while not self._stop_watch.is_set():
                time.sleep(interval)

                try:
                    for source in watchable_sources:
                        if not source.path.exists():
                            continue

                        current_mtime = source.path.stat().st_mtime
                        if current_mtime > mtimes.get(source.path, 0):
                            mtimes[source.path] = current_mtime
                            self.reload()
                            break
                except Exception:
                    pass

        self._watch_thread = threading.Thread(target=watch_loop, daemon=True)
        self._watch_thread.start()

    def stop_watching(self) -> None:
        """Stop the background config watching thread."""
        if self._watch_thread is not None:
            self._stop_watch.set()
            self._watch_thread.join(timeout=10.0)
            self._watch_thread = None


class ConfigManager:
    """
    Centralized configuration manager for multi-config scenarios.

    Usage:
        manager = ConfigManager(
            base_path="configs",
            environment=Environment.DEVELOPMENT,
        )

        # Register config models
        manager.register("database", DatabaseConfig)
        manager.register("kafka", KafkaConfig)
        manager.register("logging", LoggingConfig)

        # Load all configs
        manager.load_all()

        # Access configs
        db_config = manager.get("database")
    """

    def __init__(
        self,
        base_path: Union[str, Path],
        environment: Optional[Environment] = None,
        env_prefix: str = "GMCP_",
    ):
        self.base_path = Path(base_path)
        self.environment = environment or Environment.from_string(
            os.environ.get("GMCP_ENV", "dev")
        )
        self.env_prefix = env_prefix

        self._loaders: Dict[str, ConfigLoader] = {}
        self._configs: Dict[str, Any] = {}

    def register(
        self,
        name: str,
        model: Type[BaseModel],
        filename: Optional[str] = None,
        watch: bool = False,
    ) -> None:
        """
        Register a configuration model.

        Args:
            name: Configuration name (e.g., "database", "kafka")
            model: Pydantic model class for validation
            filename: Optional custom filename (default: {name}.yaml)
            watch: Whether to watch for file changes
        """
        filename = filename or f"{name}.yaml"

        sources = [
            # Base configuration
            ConfigSource(
                path=self.base_path / "base" / filename,
                priority=0,
                optional=True,
                watch=watch,
            ),
            # Environment-specific configuration
            ConfigSource(
                path=self.base_path / self.environment.value / filename,
                priority=1,
                optional=True,
                watch=watch,
            ),
        ]

        loader = ConfigLoader(
            model=model,
            sources=sources,
            env_prefix=f"{self.env_prefix}{name.upper()}_",
        )

        self._loaders[name] = loader

    def load(self, name: str) -> Any:
        """Load a specific configuration."""
        if name not in self._loaders:
            raise ConfigError(f"Configuration not registered: {name}")

        config = self._loaders[name].load()
        self._configs[name] = config
        return config

    def load_all(self) -> Dict[str, Any]:
        """Load all registered configurations."""
        for name in self._loaders:
            self.load(name)
        return self._configs

    def get(self, name: str) -> Any:
        """Get a loaded configuration."""
        if name in self._configs:
            return self._configs[name]
        return self.load(name)

    def reload(self, name: Optional[str] = None) -> None:
        """Reload configuration(s)."""
        if name:
            if name in self._loaders:
                self._configs[name] = self._loaders[name].reload()
        else:
            for name in self._loaders:
                self._configs[name] = self._loaders[name].reload()

    def start_watching_all(self, interval: float = 5.0) -> None:
        """Start watching all registered configurations."""
        for loader in self._loaders.values():
            loader.start_watching(interval)

    def stop_watching_all(self) -> None:
        """Stop watching all configurations."""
        for loader in self._loaders.values():
            loader.stop_watching()


# Common configuration models
class DatabaseConfig(BaseModel):
    """Database configuration model."""

    host: str = Field(default="localhost", description="Database host")
    port: int = Field(default=5432, description="Database port")
    database: str = Field(default="gmcp", description="Database name")
    user: str = Field(default="gmcp", description="Database user")
    password: str = Field(default="", description="Database password")
    min_connections: int = Field(default=5, description="Minimum connection pool size")
    max_connections: int = Field(default=20, description="Maximum connection pool size")
    ssl_mode: str = Field(default="prefer", description="SSL mode")

    @property
    def dsn(self) -> str:
        """Get database connection string."""
        return f"postgresql://{self.user}:{self.password}@{self.host}:{self.port}/{self.database}"

    @property
    def async_dsn(self) -> str:
        """Get async database connection string."""
        return f"postgresql+asyncpg://{self.user}:{self.password}@{self.host}:{self.port}/{self.database}"


class KafkaConfig(BaseModel):
    """Kafka configuration model."""

    bootstrap_servers: str = Field(
        default="localhost:9092", description="Kafka bootstrap servers"
    )
    schema_registry_url: Optional[str] = Field(
        default=None, description="Schema registry URL"
    )
    security_protocol: str = Field(default="PLAINTEXT", description="Security protocol")
    sasl_mechanism: Optional[str] = Field(default=None, description="SASL mechanism")
    sasl_username: Optional[str] = Field(default=None, description="SASL username")
    sasl_password: Optional[str] = Field(default=None, description="SASL password")


class RedisConfig(BaseModel):
    """Redis configuration model."""

    host: str = Field(default="localhost", description="Redis host")
    port: int = Field(default=6379, description="Redis port")
    db: int = Field(default=0, description="Redis database number")
    password: Optional[str] = Field(default=None, description="Redis password")
    ssl: bool = Field(default=False, description="Use SSL")
    max_connections: int = Field(default=10, description="Maximum connections")

    @property
    def url(self) -> str:
        """Get Redis URL."""
        auth = f":{self.password}@" if self.password else ""
        protocol = "rediss" if self.ssl else "redis"
        return f"{protocol}://{auth}{self.host}:{self.port}/{self.db}"


class LoggingConfig(BaseModel):
    """Logging configuration model."""

    level: str = Field(default="INFO", description="Log level")
    format: str = Field(default="json", description="Log format (json or console)")
    include_timestamp: bool = Field(default=True, description="Include timestamps")
    include_hostname: bool = Field(default=True, description="Include hostname")


class ServiceConfig(BaseModel):
    """Base service configuration model."""

    name: str = Field(description="Service name")
    host: str = Field(default="0.0.0.0", description="Service host")
    port: int = Field(default=8000, description="Service port")
    debug: bool = Field(default=False, description="Debug mode")
    workers: int = Field(default=1, description="Number of workers")

    database: Optional[DatabaseConfig] = Field(default=None, description="Database config")
    kafka: Optional[KafkaConfig] = Field(default=None, description="Kafka config")
    redis: Optional[RedisConfig] = Field(default=None, description="Redis config")
    logging: LoggingConfig = Field(default_factory=LoggingConfig, description="Logging config")


def get_env(key: str, default: Optional[str] = None, required: bool = False) -> Optional[str]:
    """
    Get environment variable with optional default.

    Args:
        key: Environment variable name
        default: Default value if not set
        required: Whether the variable is required

    Returns:
        Environment variable value or default

    Raises:
        ConfigError: If required variable is not set
    """
    value = os.environ.get(key, default)
    if required and value is None:
        raise ConfigError(f"Required environment variable not set: {key}")
    return value


def get_env_bool(key: str, default: bool = False) -> bool:
    """Get boolean environment variable."""
    value = os.environ.get(key, "").lower()
    if value in ("true", "yes", "1", "on"):
        return True
    if value in ("false", "no", "0", "off"):
        return False
    return default


def get_env_int(key: str, default: int = 0) -> int:
    """Get integer environment variable."""
    value = os.environ.get(key)
    if value is None:
        return default
    try:
        return int(value)
    except ValueError:
        return default


def get_env_float(key: str, default: float = 0.0) -> float:
    """Get float environment variable."""
    value = os.environ.get(key)
    if value is None:
        return default
    try:
        return float(value)
    except ValueError:
        return default


def get_env_list(key: str, default: Optional[List[str]] = None, delimiter: str = ",") -> List[str]:
    """Get list environment variable."""
    value = os.environ.get(key)
    if value is None:
        return default or []
    return [item.strip() for item in value.split(delimiter) if item.strip()]
