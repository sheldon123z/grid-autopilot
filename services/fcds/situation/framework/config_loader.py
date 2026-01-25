"""
Configuration Loader for Situation Awareness Models.

Supports loading model configuration from YAML files and environment variables.
"""

import logging
import os
from pathlib import Path
from typing import Any, Dict, Optional

try:
    import yaml

    YAML_AVAILABLE = True
except ImportError:
    YAML_AVAILABLE = False
    logging.warning("PyYAML not installed, YAML config loading disabled")

from .base import SituationAwarenessModel
from .registry import ModelRegistry, get_model

logger = logging.getLogger(__name__)


# =============================================================================
# Configuration Schema
# =============================================================================

DEFAULT_CONFIG = {
    "backend": "mock",  # Default to mock
    "fallback_to_mock": True,
    "model_config": {
        "hidden_dim": 64,
        "num_layers": 3,
        "num_heads": 4,
        "dropout": 0.1,
    },
}


# =============================================================================
# Configuration Loader
# =============================================================================


class ConfigLoader:
    """
    Load model configuration from multiple sources.

    Priority (highest to lowest):
    1. Environment variables
    2. YAML config file
    3. Default config
    """

    @staticmethod
    def load_from_yaml(config_path: str) -> Dict[str, Any]:
        """Load configuration from YAML file."""
        if not YAML_AVAILABLE:
            raise RuntimeError("PyYAML not installed. Install with: pip install pyyaml")

        path = Path(config_path)
        if not path.exists():
            raise FileNotFoundError(f"Config file not found: {config_path}")

        with open(path, "r") as f:
            config = yaml.safe_load(f)

        logger.info(f"Loaded config from {config_path}")
        return config

    @staticmethod
    def load_from_env() -> Dict[str, Any]:
        """Load configuration from environment variables."""
        config = {}

        # Backend selection
        if "SITUATION_MODEL_BACKEND" in os.environ:
            config["backend"] = os.environ["SITUATION_MODEL_BACKEND"]

        # Fallback control
        if "SITUATION_MODEL_FALLBACK" in os.environ:
            config["fallback_to_mock"] = os.environ["SITUATION_MODEL_FALLBACK"].lower() == "true"

        # Model config
        model_config = {}
        if "SITUATION_MODEL_HIDDEN_DIM" in os.environ:
            model_config["hidden_dim"] = int(os.environ["SITUATION_MODEL_HIDDEN_DIM"])
        if "SITUATION_MODEL_NUM_LAYERS" in os.environ:
            model_config["num_layers"] = int(os.environ["SITUATION_MODEL_NUM_LAYERS"])
        if "SITUATION_MODEL_NUM_HEADS" in os.environ:
            model_config["num_heads"] = int(os.environ["SITUATION_MODEL_NUM_HEADS"])
        if "SITUATION_MODEL_DROPOUT" in os.environ:
            model_config["dropout"] = float(os.environ["SITUATION_MODEL_DROPOUT"])
        if "SITUATION_MODEL_DEVICE" in os.environ:
            model_config["device"] = os.environ["SITUATION_MODEL_DEVICE"]

        # ONNX-specific
        if "SITUATION_MODEL_ONNX_PATH" in os.environ:
            model_config["model_path"] = os.environ["SITUATION_MODEL_ONNX_PATH"]
        if "SITUATION_MODEL_ONNX_PROVIDER" in os.environ:
            model_config["execution_provider"] = os.environ["SITUATION_MODEL_ONNX_PROVIDER"]

        if model_config:
            config["model_config"] = model_config

        if config:
            logger.info(f"Loaded config from environment: {list(config.keys())}")

        return config

    @staticmethod
    def merge_configs(*configs: Dict[str, Any]) -> Dict[str, Any]:
        """
        Merge multiple config dicts (later configs override earlier ones).

        Args:
            *configs: Config dictionaries to merge

        Returns:
            Merged configuration
        """
        result = {}
        for config in configs:
            for key, value in config.items():
                if key == "model_config" and key in result:
                    # Merge model_config recursively
                    result[key] = {**result[key], **value}
                else:
                    result[key] = value
        return result

    @classmethod
    def load_config(
        cls,
        config_path: Optional[str] = None,
        use_env: bool = True,
    ) -> Dict[str, Any]:
        """
        Load configuration from all sources and merge.

        Args:
            config_path: Optional path to YAML config file
            use_env: Whether to use environment variables

        Returns:
            Merged configuration dict
        """
        # Start with defaults
        config = DEFAULT_CONFIG.copy()

        # Load from YAML if provided
        if config_path:
            try:
                yaml_config = cls.load_from_yaml(config_path)
                config = cls.merge_configs(config, yaml_config)
            except Exception as e:
                logger.warning(f"Failed to load YAML config: {e}")

        # Load from environment (highest priority)
        if use_env:
            env_config = cls.load_from_env()
            if env_config:
                config = cls.merge_configs(config, env_config)

        return config


# =============================================================================
# Model Factory with Config
# =============================================================================


def create_model_from_config(
    config_path: Optional[str] = None,
    backend: Optional[str] = None,
    **overrides,
) -> SituationAwarenessModel:
    """
    Create a model instance from configuration.

    Args:
        config_path: Optional path to YAML config file
        backend: Override backend selection
        **overrides: Override any config parameters

    Returns:
        Model instance

    Example:
        # From YAML config
        model = create_model_from_config("config/situation_model.yaml")

        # From environment + overrides
        model = create_model_from_config(
            backend="pyg-gat",
            hidden_dim=128,
            device="cuda",
        )
    """
    # Load base config
    config = ConfigLoader.load_config(config_path)

    # Apply overrides
    if backend:
        config["backend"] = backend

    if overrides:
        config["model_config"] = {**config.get("model_config", {}), **overrides}

    # Log final config
    logger.info(f"Creating model with backend: {config['backend']}")
    logger.info(f"Model config: {config['model_config']}")

    # Create model
    model = get_model(
        backend=config["backend"],
        config=config["model_config"],
        fallback_to_mock=config.get("fallback_to_mock", True),
    )

    logger.info(f"Created model: {model.name} (is_mock={model.is_mock})")
    return model


# =============================================================================
# Hot-Swap Model Manager
# =============================================================================


class ModelManager:
    """
    Manage model lifecycle with hot-swapping support.

    Allows switching between backends at runtime without service restart.
    """

    def __init__(self, config_path: Optional[str] = None):
        self.config_path = config_path
        self.current_model: Optional[SituationAwarenessModel] = None
        self.current_backend: Optional[str] = None

    def load_model(
        self,
        backend: Optional[str] = None,
        config: Optional[Dict[str, Any]] = None,
        **overrides,
    ) -> SituationAwarenessModel:
        """
        Load a new model, replacing the current one.

        Args:
            backend: Backend to use
            config: Full config dict (alternative to config_path)
            **overrides: Override config parameters

        Returns:
            Loaded model
        """
        if config is None:
            config = ConfigLoader.load_config(self.config_path)

        if backend:
            config["backend"] = backend

        if overrides:
            config["model_config"] = {**config.get("model_config", {}), **overrides}

        # Create new model
        model = get_model(
            backend=config["backend"],
            config=config["model_config"],
            fallback_to_mock=config.get("fallback_to_mock", True),
        )

        # Replace current model
        old_backend = self.current_backend
        self.current_model = model
        self.current_backend = config["backend"]

        logger.info(f"Swapped model: {old_backend} -> {self.current_backend}")
        return model

    def get_model(self) -> SituationAwarenessModel:
        """Get current model, loading default if not set."""
        if self.current_model is None:
            self.load_model()
        return self.current_model

    def reload(self) -> SituationAwarenessModel:
        """Reload model from config (picks up any config changes)."""
        return self.load_model(backend=self.current_backend)

    def switch_backend(self, backend: str, **overrides) -> SituationAwarenessModel:
        """Switch to a different backend."""
        return self.load_model(backend=backend, **overrides)

    def get_available_backends(self) -> list[str]:
        """Get list of available backends."""
        return ModelRegistry.list_backends()


# =============================================================================
# Global Model Manager Instance
# =============================================================================

# Global instance for convenience
_global_manager: Optional[ModelManager] = None


def get_global_model_manager(config_path: Optional[str] = None) -> ModelManager:
    """Get or create global model manager."""
    global _global_manager
    if _global_manager is None:
        _global_manager = ModelManager(config_path)
    return _global_manager


def get_current_model() -> SituationAwarenessModel:
    """Get current model from global manager."""
    return get_global_model_manager().get_model()
