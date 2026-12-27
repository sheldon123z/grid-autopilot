"""
Secret management utilities for Grid AutoPilot.

Provides utilities for loading secrets from environment variables, files,
and external secret management systems (AWS Secrets Manager, Azure Key Vault, etc.).

Example:
    ```python
    from shared.security import SecretManager

    # Load secrets from environment
    secrets = SecretManager.from_env()

    # Get secret (with fallback)
    api_key = secrets.get("OPENAI_API_KEY", default="fallback-key")

    # Get required secret (raises if not found)
    db_password = secrets.require("DATABASE_PASSWORD")

    # Load secrets from file
    secrets = SecretManager.from_file(".env")
    ```
"""

import json
import logging
import os
from pathlib import Path
from typing import Dict, Optional

logger = logging.getLogger(__name__)


class SecretNotFoundError(Exception):
    """Exception raised when a required secret is not found."""

    pass


class InsecureDefaultError(Exception):
    """Exception raised when a secret has an insecure default value in production."""

    pass


# Patterns that indicate a value is a placeholder or insecure default
_INSECURE_DEFAULT_PATTERNS = [
    "DEV_ONLY",
    "INSECURE",
    "changeme",
    "your-secret",
    "your_secret",
    "placeholder",
    "default-key",
    "test-key",
    "example",
    "xxx",
    "todo",
]


class SecretManager:
    """
    Secret management for configuration and credentials.

    Supports loading secrets from:
    - Environment variables
    - JSON files
    - .env files

    Future support planned for:
    - AWS Secrets Manager
    - Azure Key Vault
    - HashiCorp Vault

    Example:
        ```python
        # From environment
        secrets = SecretManager.from_env()

        # From file
        secrets = SecretManager.from_file("secrets.json")

        # Get secret
        api_key = secrets.get("API_KEY")

        # Require secret (raises if not found)
        db_pass = secrets.require("DB_PASSWORD")

        # Get with default
        endpoint = secrets.get("ENDPOINT", "http://localhost:8000")
        ```
    """

    def __init__(self, secrets: dict[str, str]):
        """
        Initialize secret manager with secrets dictionary.

        Args:
            secrets: Dictionary mapping secret names to values
        """
        self._secrets = secrets.copy()

    @classmethod
    def from_env(cls, prefix: str | None = None) -> "SecretManager":
        """
        Load secrets from environment variables.

        Args:
            prefix: Optional prefix to filter environment variables
                   (e.g., "GRID_" will load only GRID_* variables)

        Returns:
            SecretManager instance with environment secrets

        Example:
            ```python
            # Load all environment variables
            secrets = SecretManager.from_env()

            # Load only GRID_* variables
            secrets = SecretManager.from_env(prefix="GRID_")
            ```
        """
        secrets = {}

        for key, value in os.environ.items():
            if prefix is None or key.startswith(prefix):
                secrets[key] = value

        logger.info(f"Loaded {len(secrets)} secrets from environment")
        return cls(secrets)

    @classmethod
    def from_file(cls, file_path: str) -> "SecretManager":
        """
        Load secrets from file (.json or .env format).

        Args:
            file_path: Path to secrets file

        Returns:
            SecretManager instance with file secrets

        Raises:
            FileNotFoundError: If file doesn't exist
            ValueError: If file format is not supported

        Example:
            ```python
            # Load from JSON file
            secrets = SecretManager.from_file("secrets.json")

            # Load from .env file
            secrets = SecretManager.from_file(".env")
            ```
        """
        path = Path(file_path)

        if not path.exists():
            raise FileNotFoundError(f"Secrets file not found: {file_path}")

        # Determine file format
        if path.suffix == ".json":
            with open(path) as f:
                secrets = json.load(f)
        elif path.suffix == ".env" or path.name == ".env":
            secrets = cls._load_env_file(path)
        else:
            raise ValueError(f"Unsupported file format: {path.suffix}")

        logger.info(f"Loaded {len(secrets)} secrets from file: {file_path}")
        return cls(secrets)

    @staticmethod
    def _load_env_file(path: Path) -> dict[str, str]:
        """
        Load secrets from .env file.

        Args:
            path: Path to .env file

        Returns:
            Dictionary of secrets
        """
        secrets = {}

        with open(path) as f:
            for line_num, line in enumerate(f, 1):
                line = line.strip()

                # Skip empty lines and comments
                if not line or line.startswith("#"):
                    continue

                # Parse KEY=VALUE format
                if "=" in line:
                    key, value = line.split("=", 1)
                    key = key.strip()
                    value = value.strip()

                    # Remove quotes if present
                    if (
                        value.startswith('"')
                        and value.endswith('"')
                        or value.startswith("'")
                        and value.endswith("'")
                    ):
                        value = value[1:-1]

                    secrets[key] = value
                else:
                    logger.warning(f"Invalid line {line_num} in .env file: {line}")

        return secrets

    @classmethod
    def from_dict(cls, secrets: dict[str, str]) -> "SecretManager":
        """
        Create secret manager from dictionary.

        Args:
            secrets: Dictionary of secrets

        Returns:
            SecretManager instance
        """
        return cls(secrets)

    def get(self, key: str, default: str | None = None) -> str | None:
        """
        Get secret value by key.

        Args:
            key: Secret key
            default: Default value if secret not found

        Returns:
            Secret value or default

        Example:
            ```python
            api_key = secrets.get("API_KEY", "default-key")
            ```
        """
        value = self._secrets.get(key, default)

        if value is None:
            logger.debug(f"Secret not found: {key}")

        return value

    def require(self, key: str) -> str:
        """
        Get required secret value by key.

        Args:
            key: Secret key

        Returns:
            Secret value

        Raises:
            SecretNotFoundError: If secret not found

        Example:
            ```python
            db_password = secrets.require("DATABASE_PASSWORD")
            ```
        """
        value = self._secrets.get(key)

        if value is None:
            raise SecretNotFoundError(
                f"Required secret not found: {key}. "
                f"Set environment variable or add to secrets file."
            )

        return value

    def require_secure(self, key: str, min_length: int = 16) -> str:
        """
        Get required secret and validate it is not an insecure default.

        Use this for security-critical secrets like JWT keys, API keys,
        and database passwords. In production, insecure defaults will
        raise an error.

        Args:
            key: Secret key
            min_length: Minimum length for the secret value

        Returns:
            Secret value

        Raises:
            SecretNotFoundError: If secret not found
            InsecureDefaultError: If the value appears to be a placeholder or
                                  insecure default in non-development environments

        Example:
            ```python
            jwt_secret = secrets.require_secure("JWT_SECRET_KEY", min_length=32)
            ```
        """
        value = self.require(key)

        # Check for insecure defaults
        is_production = os.getenv("ENVIRONMENT", "").lower() in (
            "production",
            "prod",
            "staging",
            "stage",
        )
        value_lower = value.lower()

        for pattern in _INSECURE_DEFAULT_PATTERNS:
            if pattern.lower() in value_lower:
                if is_production:
                    raise InsecureDefaultError(
                        f"Secret '{key}' contains insecure default pattern "
                        f"'{pattern}' in production environment. "
                        f"Set a proper secret value."
                    )
                logger.warning(
                    "Secret '%s' contains insecure default pattern '%s'. "
                    "This is acceptable in development but MUST be changed "
                    "for production.",
                    key,
                    pattern,
                )
                break

        # Check minimum length for production
        if is_production and len(value) < min_length:
            raise InsecureDefaultError(
                f"Secret '{key}' is too short ({len(value)} chars, "
                f"minimum {min_length}). Use a stronger secret."
            )

        return value

    def get_all(self, prefix: str | None = None) -> dict[str, str]:
        """
        Get all secrets, optionally filtered by prefix.

        Args:
            prefix: Optional prefix to filter secrets

        Returns:
            Dictionary of secrets

        Example:
            ```python
            # Get all secrets
            all_secrets = secrets.get_all()

            # Get all GRID_* secrets
            grid_secrets = secrets.get_all(prefix="GRID_")
            ```
        """
        if prefix is None:
            return self._secrets.copy()

        return {key: value for key, value in self._secrets.items() if key.startswith(prefix)}

    def set(self, key: str, value: str):
        """
        Set secret value.

        Args:
            key: Secret key
            value: Secret value

        Example:
            ```python
            secrets.set("NEW_SECRET", "value")
            ```
        """
        self._secrets[key] = value
        logger.debug(f"Set secret: {key}")

    def delete(self, key: str):
        """
        Delete secret.

        Args:
            key: Secret key to delete

        Example:
            ```python
            secrets.delete("OLD_SECRET")
            ```
        """
        if key in self._secrets:
            del self._secrets[key]
            logger.debug(f"Deleted secret: {key}")

    def has(self, key: str) -> bool:
        """
        Check if secret exists.

        Args:
            key: Secret key

        Returns:
            True if secret exists, False otherwise

        Example:
            ```python
            if secrets.has("API_KEY"):
                print("API key is configured")
            ```
        """
        return key in self._secrets

    def keys(self) -> list[str]:
        """
        Get list of all secret keys.

        Returns:
            List of secret keys

        Example:
            ```python
            print("Configured secrets:", secrets.keys())
            ```
        """
        return list(self._secrets.keys())

    def __len__(self) -> int:
        """Get number of secrets."""
        return len(self._secrets)

    def __contains__(self, key: str) -> bool:
        """Check if secret exists (supports 'in' operator)."""
        return key in self._secrets

    def __repr__(self) -> str:
        """String representation (masks values)."""
        masked_secrets = dict.fromkeys(self._secrets.keys(), "***")
        return f"SecretManager({masked_secrets})"


# Global secret manager instance
_secret_manager: SecretManager | None = None


def get_secret_manager() -> SecretManager:
    """
    Get global secret manager instance.

    Returns:
        Global SecretManager instance (loaded from environment)

    Example:
        ```python
        from shared.security import get_secret_manager

        secrets = get_secret_manager()
        api_key = secrets.get("API_KEY")
        ```
    """
    global _secret_manager

    if _secret_manager is None:
        _secret_manager = SecretManager.from_env()

    return _secret_manager


def init_secret_manager(secrets: dict[str, str] = None, file_path: str = None):
    """
    Initialize global secret manager.

    Args:
        secrets: Dictionary of secrets (if provided)
        file_path: Path to secrets file (if provided)

    Example:
        ```python
        # Initialize from dictionary
        init_secret_manager(secrets={"API_KEY": "key123"})

        # Initialize from file
        init_secret_manager(file_path="secrets.json")
        ```
    """
    global _secret_manager

    if secrets is not None:
        _secret_manager = SecretManager.from_dict(secrets)
    elif file_path is not None:
        _secret_manager = SecretManager.from_file(file_path)
    else:
        _secret_manager = SecretManager.from_env()

    logger.info(f"Secret manager initialized with {len(_secret_manager)} secrets")


# Convenience functions


def get_secret(key: str, default: str | None = None) -> str | None:
    """
    Get secret using global secret manager.

    Args:
        key: Secret key
        default: Default value if not found

    Returns:
        Secret value or default
    """
    return get_secret_manager().get(key, default)


def require_secret(key: str) -> str:
    """
    Get required secret using global secret manager.

    Args:
        key: Secret key

    Returns:
        Secret value

    Raises:
        SecretNotFoundError: If secret not found
    """
    return get_secret_manager().require(key)
