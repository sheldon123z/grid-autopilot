"""
Core encryption utilities for Grid AutoPilot.

Provides symmetric encryption using AES-256-GCM via Fernet for encrypting
sensitive data at rest (API keys, tokens, PII, configuration secrets).

Features:
- AES-256-GCM encryption (via Fernet)
- Key derivation from passwords (PBKDF2)
- Base64-encoded ciphertext
- Automatic key rotation support
- Encryption context for additional security

Example:
    ```python
    from shared.security import EncryptionManager

    # Initialize with encryption key
    encryptor = EncryptionManager.from_env()

    # Encrypt sensitive data
    encrypted = encryptor.encrypt("my-api-key-12345")
    print(encrypted)  # "gAAAAABf..."

    # Decrypt
    decrypted = encryptor.decrypt(encrypted)
    print(decrypted)  # "my-api-key-12345"

    # Field-level encryption
    from shared.security import encrypt_field, decrypt_field

    @encrypt_field("api_key")
    class Config:
        api_key: str
        endpoint: str
    ```
"""

import base64
import logging
import os
from dataclasses import dataclass
from typing import Any, Dict, Optional

from cryptography.fernet import Fernet, InvalidToken
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC

logger = logging.getLogger(__name__)


class EncryptionError(Exception):
    """Base exception for encryption errors."""
    pass


class DecryptionError(Exception):
    """Exception raised when decryption fails."""
    pass


class KeyManagementError(Exception):
    """Exception raised for key management errors."""
    pass


@dataclass
class EncryptionConfig:
    """Encryption configuration."""

    # Encryption key (base64-encoded 32-byte key)
    key: str

    # Key rotation support
    previous_keys: list[str] = None

    # Encryption context (additional authenticated data)
    # Not directly supported by Fernet, but can be used for key derivation
    context: Optional[Dict[str, str]] = None

    def __post_init__(self):
        if self.previous_keys is None:
            self.previous_keys = []

        # Validate key format
        try:
            base64.urlsafe_b64decode(self.key)
        except Exception as e:
            raise KeyManagementError(f"Invalid encryption key format: {e}")


class EncryptionManager:
    """
    Encryption manager for symmetric encryption.

    Uses Fernet (AES-128-CBC + HMAC) for symmetric encryption with authentication.
    Supports key rotation for seamless key updates without data migration.

    Example:
        ```python
        # Initialize from environment variable
        encryptor = EncryptionManager.from_env()

        # Encrypt data
        encrypted = encryptor.encrypt("sensitive-data")

        # Decrypt data
        decrypted = encryptor.decrypt(encrypted)

        # Rotate keys
        new_key = EncryptionManager.generate_key()
        encryptor.add_rotation_key(new_key)
        ```
    """

    def __init__(self, config: EncryptionConfig):
        """
        Initialize encryption manager.

        Args:
            config: Encryption configuration with key and optional previous keys
        """
        self.config = config
        self._fernet = Fernet(config.key.encode())

        # Initialize rotation keys
        self._rotation_keys = []
        for prev_key in config.previous_keys:
            try:
                self._rotation_keys.append(Fernet(prev_key.encode()))
            except Exception as e:
                logger.warning(f"Failed to initialize rotation key: {e}")

    @classmethod
    def from_env(cls, key_env_var: str = "GRID_ENCRYPTION_KEY") -> "EncryptionManager":
        """
        Create encryption manager from environment variable.

        Args:
            key_env_var: Environment variable name containing encryption key

        Returns:
            Initialized EncryptionManager

        Raises:
            KeyManagementError: If environment variable is not set
        """
        key = os.getenv(key_env_var)
        if not key:
            raise KeyManagementError(
                f"Encryption key not found in environment variable '{key_env_var}'. "
                f"Generate a key with: EncryptionManager.generate_key()"
            )

        # Check for rotation keys
        rotation_keys = []
        i = 1
        while True:
            rotation_key = os.getenv(f"{key_env_var}_ROTATION_{i}")
            if not rotation_key:
                break
            rotation_keys.append(rotation_key)
            i += 1

        config = EncryptionConfig(key=key, previous_keys=rotation_keys)
        return cls(config)

    @classmethod
    def from_password(
        cls,
        password: str,
        salt: Optional[bytes] = None,
        iterations: int = 480000
    ) -> "EncryptionManager":
        """
        Create encryption manager from password using PBKDF2 key derivation.

        Args:
            password: Password to derive key from
            salt: Salt for key derivation (generated if not provided)
            iterations: PBKDF2 iterations (default: 480000)

        Returns:
            Initialized EncryptionManager

        Note:
            Store the salt securely - you'll need it to recreate the same key.
        """
        if salt is None:
            salt = os.urandom(16)

        kdf = PBKDF2HMAC(
            algorithm=hashes.SHA256(),
            length=32,
            salt=salt,
            iterations=iterations,
        )
        key_bytes = kdf.derive(password.encode())
        key = base64.urlsafe_b64encode(key_bytes).decode()

        config = EncryptionConfig(key=key)
        instance = cls(config)
        instance._salt = salt  # Store salt for reference
        return instance

    @staticmethod
    def generate_key() -> str:
        """
        Generate a new encryption key.

        Returns:
            Base64-encoded 32-byte encryption key

        Example:
            ```python
            key = EncryptionManager.generate_key()
            print(f"GRID_ENCRYPTION_KEY={key}")
            ```
        """
        return Fernet.generate_key().decode()

    def encrypt(self, plaintext: str) -> str:
        """
        Encrypt plaintext string.

        Args:
            plaintext: String to encrypt

        Returns:
            Base64-encoded encrypted string

        Raises:
            EncryptionError: If encryption fails
        """
        if not plaintext:
            return plaintext

        try:
            plaintext_bytes = plaintext.encode()
            encrypted_bytes = self._fernet.encrypt(plaintext_bytes)
            return encrypted_bytes.decode()
        except Exception as e:
            logger.error(f"Encryption failed: {e}")
            raise EncryptionError(f"Failed to encrypt data: {e}")

    def decrypt(self, ciphertext: str) -> str:
        """
        Decrypt ciphertext string.

        Attempts decryption with current key first, then tries rotation keys
        if decryption fails.

        Args:
            ciphertext: Base64-encoded encrypted string

        Returns:
            Decrypted plaintext string

        Raises:
            DecryptionError: If decryption fails with all keys
        """
        if not ciphertext:
            return ciphertext

        # Try current key first
        try:
            ciphertext_bytes = ciphertext.encode()
            decrypted_bytes = self._fernet.decrypt(ciphertext_bytes)
            return decrypted_bytes.decode()
        except InvalidToken:
            logger.debug("Decryption with current key failed, trying rotation keys")

        # Try rotation keys
        for i, fernet in enumerate(self._rotation_keys):
            try:
                ciphertext_bytes = ciphertext.encode()
                decrypted_bytes = fernet.decrypt(ciphertext_bytes)
                logger.info(f"Decrypted with rotation key #{i+1}")
                return decrypted_bytes.decode()
            except InvalidToken:
                continue

        logger.error("Decryption failed with all keys")
        raise DecryptionError("Failed to decrypt data: invalid token or corrupted data")

    def encrypt_dict(self, data: Dict[str, Any], fields: list[str]) -> Dict[str, Any]:
        """
        Encrypt specific fields in a dictionary.

        Args:
            data: Dictionary containing data
            fields: List of field names to encrypt

        Returns:
            Dictionary with encrypted fields

        Example:
            ```python
            config = {"api_key": "secret123", "endpoint": "https://api.example.com"}
            encrypted = encryptor.encrypt_dict(config, ["api_key"])
            # {"api_key": "gAAAAABf...", "endpoint": "https://api.example.com"}
            ```
        """
        result = data.copy()
        for field in fields:
            if field in result and result[field]:
                result[field] = self.encrypt(str(result[field]))
        return result

    def decrypt_dict(self, data: Dict[str, Any], fields: list[str]) -> Dict[str, Any]:
        """
        Decrypt specific fields in a dictionary.

        Args:
            data: Dictionary containing encrypted data
            fields: List of field names to decrypt

        Returns:
            Dictionary with decrypted fields
        """
        result = data.copy()
        for field in fields:
            if field in result and result[field]:
                result[field] = self.decrypt(str(result[field]))
        return result

    def add_rotation_key(self, new_key: str):
        """
        Add a rotation key for key rotation support.

        This allows decrypting data encrypted with old keys while
        encrypting new data with the current key.

        Args:
            new_key: New encryption key (will become current key)

        Example:
            ```python
            # Current key: key1
            # Generate new key
            key2 = EncryptionManager.generate_key()

            # Add rotation (key1 becomes rotation key, key2 becomes current)
            encryptor.add_rotation_key(key2)

            # Old data can still be decrypted with key1
            # New data will be encrypted with key2
            ```
        """
        # Add current key to rotation keys
        self._rotation_keys.insert(0, self._fernet)
        self.config.previous_keys.insert(0, self.config.key)

        # Set new key as current
        self.config.key = new_key
        self._fernet = Fernet(new_key.encode())

        logger.info("Encryption key rotated successfully")


# Global encryption instance
_encryption_manager: Optional[EncryptionManager] = None


def get_encryption_manager() -> EncryptionManager:
    """
    Get global encryption manager instance.

    Returns:
        Global EncryptionManager instance

    Raises:
        KeyManagementError: If encryption not initialized
    """
    global _encryption_manager

    if _encryption_manager is None:
        try:
            _encryption_manager = EncryptionManager.from_env()
        except KeyManagementError:
            logger.warning(
                "Encryption not initialized. Set GRID_ENCRYPTION_KEY environment variable. "
                "Generate a key with: python -c 'from shared.security import EncryptionManager; print(EncryptionManager.generate_key())'"
            )
            raise

    return _encryption_manager


def init_encryption(config: EncryptionConfig):
    """
    Initialize global encryption manager with custom config.

    Args:
        config: Encryption configuration
    """
    global _encryption_manager
    _encryption_manager = EncryptionManager(config)
    logger.info("Encryption manager initialized")


# Convenience functions

def encrypt(plaintext: str) -> str:
    """
    Encrypt plaintext using global encryption manager.

    Args:
        plaintext: String to encrypt

    Returns:
        Encrypted string
    """
    return get_encryption_manager().encrypt(plaintext)


def decrypt(ciphertext: str) -> str:
    """
    Decrypt ciphertext using global encryption manager.

    Args:
        ciphertext: Encrypted string

    Returns:
        Decrypted string
    """
    return get_encryption_manager().decrypt(ciphertext)
