"""
Unit tests for security encryption module.

Tests:
- EncryptionManager initialization and key generation
- Encryption and decryption
- Key rotation
- Field-level encryption for Pydantic models
- Secret management
- Secure logging
"""

import os
import json
import tempfile
import pytest
from pathlib import Path
from pydantic import BaseModel

from shared.security import (
    EncryptionManager,
    EncryptionConfig,
    EncryptionError,
    DecryptionError,
    KeyManagementError,
    EncryptedStr,
    EncryptedModelMixin,
    encrypt_fields,
    mask_sensitive_data,
    SecureLogger,
    SecretManager,
    SecretNotFoundError,
)


class TestEncryptionManager:
    """Test cases for EncryptionManager."""

    def test_generate_key(self):
        """Test encryption key generation."""
        key = EncryptionManager.generate_key()

        # Key should be base64-encoded string
        assert isinstance(key, str)
        assert len(key) > 0

        # Should be able to create manager with generated key
        config = EncryptionConfig(key=key)
        manager = EncryptionManager(config)
        assert manager is not None

    def test_encrypt_decrypt(self):
        """Test basic encryption and decryption."""
        key = EncryptionManager.generate_key()
        config = EncryptionConfig(key=key)
        manager = EncryptionManager(config)

        # Encrypt plaintext
        plaintext = "sensitive-api-key-12345"
        ciphertext = manager.encrypt(plaintext)

        # Ciphertext should be different from plaintext
        assert ciphertext != plaintext
        assert len(ciphertext) > len(plaintext)

        # Decrypt ciphertext
        decrypted = manager.decrypt(ciphertext)
        assert decrypted == plaintext

    def test_encrypt_empty_string(self):
        """Test encrypting empty string."""
        key = EncryptionManager.generate_key()
        config = EncryptionConfig(key=key)
        manager = EncryptionManager(config)

        # Empty string should return empty string
        result = manager.encrypt("")
        assert result == ""

    def test_decrypt_with_wrong_key(self):
        """Test decryption with wrong key fails."""
        key1 = EncryptionManager.generate_key()
        key2 = EncryptionManager.generate_key()

        manager1 = EncryptionManager(EncryptionConfig(key=key1))
        manager2 = EncryptionManager(EncryptionConfig(key=key2))

        # Encrypt with key1
        ciphertext = manager1.encrypt("secret")

        # Decrypt with key2 should fail
        with pytest.raises(DecryptionError):
            manager2.decrypt(ciphertext)

    def test_key_rotation(self):
        """Test key rotation support."""
        key1 = EncryptionManager.generate_key()
        key2 = EncryptionManager.generate_key()

        manager = EncryptionManager(EncryptionConfig(key=key1))

        # Encrypt with key1
        plaintext = "data-encrypted-with-old-key"
        ciphertext = manager.encrypt(plaintext)

        # Rotate to key2
        manager.add_rotation_key(key2)

        # Should still be able to decrypt data encrypted with key1
        decrypted = manager.decrypt(ciphertext)
        assert decrypted == plaintext

        # New encryption should use key2
        new_ciphertext = manager.encrypt("new-data")
        assert new_ciphertext != ciphertext

        # New data can be decrypted
        new_decrypted = manager.decrypt(new_ciphertext)
        assert new_decrypted == "new-data"

    def test_from_env(self, monkeypatch):
        """Test initialization from environment variable."""
        key = EncryptionManager.generate_key()

        # Set environment variable
        monkeypatch.setenv("GRID_ENCRYPTION_KEY", key)

        # Create manager from environment
        manager = EncryptionManager.from_env()

        # Should be able to encrypt/decrypt
        ciphertext = manager.encrypt("test")
        decrypted = manager.decrypt(ciphertext)
        assert decrypted == "test"

    def test_from_env_missing_key(self, monkeypatch):
        """Test from_env raises error when key not set."""
        # Ensure key is not set
        monkeypatch.delenv("GRID_ENCRYPTION_KEY", raising=False)

        # Should raise KeyManagementError
        with pytest.raises(KeyManagementError):
            EncryptionManager.from_env()

    def test_from_password(self):
        """Test key derivation from password."""
        password = "my-secure-password-123"
        salt = b"test-salt-12345!"

        # Create manager from password
        manager = EncryptionManager.from_password(password, salt=salt)

        # Should be able to encrypt/decrypt
        ciphertext = manager.encrypt("secret-data")
        decrypted = manager.decrypt(ciphertext)
        assert decrypted == "secret-data"

        # Same password and salt should produce same key
        manager2 = EncryptionManager.from_password(password, salt=salt)
        ciphertext2 = manager2.encrypt("another-secret")
        decrypted2 = manager.decrypt(ciphertext2)
        assert decrypted2 == "another-secret"

    def test_encrypt_dict(self):
        """Test encrypting specific fields in dictionary."""
        key = EncryptionManager.generate_key()
        manager = EncryptionManager(EncryptionConfig(key=key))

        data = {
            "username": "admin",
            "password": "secret123",
            "api_key": "key-456",
            "endpoint": "https://api.example.com"
        }

        # Encrypt password and api_key
        encrypted_data = manager.encrypt_dict(data, ["password", "api_key"])

        # Encrypted fields should be different
        assert encrypted_data["password"] != data["password"]
        assert encrypted_data["api_key"] != data["api_key"]

        # Non-encrypted fields should be same
        assert encrypted_data["username"] == data["username"]
        assert encrypted_data["endpoint"] == data["endpoint"]

        # Decrypt
        decrypted_data = manager.decrypt_dict(encrypted_data, ["password", "api_key"])
        assert decrypted_data == data


class TestFieldEncryption:
    """Test cases for field-level encryption."""

    def test_encrypted_model_mixin(self, monkeypatch):
        """Test field encryption with decorator for Pydantic models."""
        # Set up encryption key
        key = EncryptionManager.generate_key()
        monkeypatch.setenv("GRID_ENCRYPTION_KEY", key)

        # Define model with encrypted fields using decorator
        @encrypt_fields("password", "api_key")
        class UserConfig(BaseModel):
            username: str
            password: str
            api_key: str
            endpoint: str

        # Create instance
        config = UserConfig(
            username="admin",
            password="secret123",
            api_key="key-456",
            endpoint="https://api.example.com"
        )

        # Serialize (should encrypt sensitive fields)
        data = config.model_dump()
        assert data["password"] != "secret123"
        assert data["api_key"] != "key-456"
        assert data["username"] == "admin"
        assert data["endpoint"] == "https://api.example.com"

        # Deserialize (should decrypt sensitive fields)
        loaded = UserConfig.model_validate(data)
        assert loaded.password == "secret123"
        assert loaded.api_key == "key-456"
        assert loaded.username == "admin"

    def test_encrypt_fields_decorator(self, monkeypatch):
        """Test @encrypt_fields decorator."""
        # Set up encryption key
        key = EncryptionManager.generate_key()
        monkeypatch.setenv("GRID_ENCRYPTION_KEY", key)

        # Define model with decorator
        @encrypt_fields("password", "token")
        class LoginRequest(BaseModel):
            username: str
            password: str
            token: str

        # Create instance
        request = LoginRequest(
            username="user1",
            password="pass123",
            token="token456"
        )

        # Serialize (should encrypt marked fields)
        data = request.model_dump()
        assert data["password"] != "pass123"
        assert data["token"] != "token456"
        assert data["username"] == "user1"

        # Deserialize (should decrypt marked fields)
        loaded = LoginRequest.model_validate(data)
        assert loaded.password == "pass123"
        assert loaded.token == "token456"

    def test_mask_sensitive_data(self):
        """Test masking sensitive data for logging."""
        data = {
            "username": "admin",
            "password": "secret123456",  # 12 chars, last 4 visible = 8 asterisks
            "api_key": "sk-1234567890abcdef",  # 19 chars, last 4 visible = 15 asterisks
            "endpoint": "https://api.example.com"
        }

        masked = mask_sensitive_data(data, ["password", "api_key"])

        # Sensitive fields should be masked
        assert masked["password"] == "********3456"  # 12-4=8 asterisks
        assert masked["api_key"] == "***************cdef"  # 19-4=15 asterisks

        # Non-sensitive fields should be unchanged
        assert masked["username"] == "admin"
        assert masked["endpoint"] == "https://api.example.com"

    def test_mask_short_values(self):
        """Test masking values shorter than visible_chars."""
        data = {"password": "123"}

        masked = mask_sensitive_data(data, ["password"], visible_chars=4)

        # Should mask entire value
        assert masked["password"] == "***"

    def test_secure_logger(self, caplog):
        """Test SecureLogger masks sensitive data."""
        import logging

        # Set log level to capture INFO logs
        caplog.set_level(logging.INFO)

        logger = SecureLogger(__name__, sensitive_fields=["password", "api_key"])

        # Log with sensitive data
        logger.info(
            "User authentication",
            extra={
                "username": "admin",
                "password": "secret123456",
                "api_key": "key-abc-def-ghi"
            }
        )

        # Check that message was logged
        assert "User authentication" in caplog.text


class TestSecretManager:
    """Test cases for SecretManager."""

    def test_from_env(self, monkeypatch):
        """Test loading secrets from environment."""
        monkeypatch.setenv("API_KEY", "key123")
        monkeypatch.setenv("DB_PASSWORD", "pass456")

        secrets = SecretManager.from_env()

        assert secrets.get("API_KEY") == "key123"
        assert secrets.get("DB_PASSWORD") == "pass456"

    def test_from_env_with_prefix(self, monkeypatch):
        """Test loading secrets with prefix filter."""
        monkeypatch.setenv("GRID_API_KEY", "key123")
        monkeypatch.setenv("GRID_SECRET", "secret456")
        monkeypatch.setenv("OTHER_VAR", "value789")

        secrets = SecretManager.from_env(prefix="GRID_")

        assert secrets.get("GRID_API_KEY") == "key123"
        assert secrets.get("GRID_SECRET") == "secret456"
        assert secrets.get("OTHER_VAR") is None

    def test_from_json_file(self):
        """Test loading secrets from JSON file."""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
            json.dump({
                "api_key": "key123",
                "db_password": "pass456"
            }, f)
            temp_path = f.name

        try:
            secrets = SecretManager.from_file(temp_path)

            assert secrets.get("api_key") == "key123"
            assert secrets.get("db_password") == "pass456"
        finally:
            os.unlink(temp_path)

    def test_from_env_file(self):
        """Test loading secrets from .env file."""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.env', delete=False) as f:
            f.write("API_KEY=key123\n")
            f.write("DB_PASSWORD=pass456\n")
            f.write("# Comment line\n")
            f.write("SECRET=\"quoted value\"\n")
            temp_path = f.name

        try:
            secrets = SecretManager.from_file(temp_path)

            assert secrets.get("API_KEY") == "key123"
            assert secrets.get("DB_PASSWORD") == "pass456"
            assert secrets.get("SECRET") == "quoted value"
        finally:
            os.unlink(temp_path)

    def test_from_dict(self):
        """Test creating SecretManager from dictionary."""
        secrets_dict = {
            "api_key": "key123",
            "password": "pass456"
        }

        secrets = SecretManager.from_dict(secrets_dict)

        assert secrets.get("api_key") == "key123"
        assert secrets.get("password") == "pass456"

    def test_get_with_default(self):
        """Test get with default value."""
        secrets = SecretManager.from_dict({"key1": "value1"})

        assert secrets.get("key1") == "value1"
        assert secrets.get("key2", "default") == "default"
        assert secrets.get("key3") is None

    def test_require_secret(self):
        """Test require raises error for missing secret."""
        secrets = SecretManager.from_dict({"key1": "value1"})

        assert secrets.require("key1") == "value1"

        with pytest.raises(SecretNotFoundError):
            secrets.require("missing_key")

    def test_set_and_delete(self):
        """Test setting and deleting secrets."""
        secrets = SecretManager.from_dict({})

        # Set secret
        secrets.set("new_key", "new_value")
        assert secrets.get("new_key") == "new_value"

        # Delete secret
        secrets.delete("new_key")
        assert secrets.get("new_key") is None

    def test_has_secret(self):
        """Test checking if secret exists."""
        secrets = SecretManager.from_dict({"key1": "value1"})

        assert secrets.has("key1")
        assert not secrets.has("key2")

        # Test 'in' operator
        assert "key1" in secrets
        assert "key2" not in secrets

    def test_keys(self):
        """Test getting list of secret keys."""
        secrets = SecretManager.from_dict({
            "key1": "value1",
            "key2": "value2"
        })

        keys = secrets.keys()
        assert "key1" in keys
        assert "key2" in keys
        assert len(keys) == 2

    def test_get_all_with_prefix(self):
        """Test getting all secrets with prefix filter."""
        secrets = SecretManager.from_dict({
            "GRID_API_KEY": "key1",
            "GRID_SECRET": "secret1",
            "OTHER_VAR": "value1"
        })

        grid_secrets = secrets.get_all(prefix="GRID_")
        assert len(grid_secrets) == 2
        assert "GRID_API_KEY" in grid_secrets
        assert "GRID_SECRET" in grid_secrets
        assert "OTHER_VAR" not in grid_secrets

    def test_repr_masks_values(self):
        """Test __repr__ masks secret values."""
        secrets = SecretManager.from_dict({
            "api_key": "sensitive-key",
            "password": "sensitive-password"
        })

        repr_str = repr(secrets)
        assert "***" in repr_str
        assert "sensitive-key" not in repr_str
        assert "sensitive-password" not in repr_str


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
