"""
Encryption Module Unit Tests

Tests cover:
- Key generation and validation
- Encrypt/decrypt round-trip
- Key rotation: old key decrypts, new key encrypts
- Dict field encryption/decryption
- Password-based key derivation
- Error handling: invalid key, corrupted ciphertext, empty input
- Global instance lifecycle
"""

import os
from unittest.mock import patch

import pytest
from cryptography.fernet import Fernet

from shared.security.encryption import (DecryptionError, EncryptionConfig,
                                        EncryptionError, EncryptionManager,
                                        KeyManagementError,
                                        get_encryption_manager,
                                        init_encryption)

# ============================================================================
# Helpers
# ============================================================================


def _make_key():
    """Generate a valid Fernet key."""
    return Fernet.generate_key().decode()


def _make_manager(key=None, previous_keys=None):
    """Create an EncryptionManager with a fresh key."""
    key = key or _make_key()
    config = EncryptionConfig(key=key, previous_keys=previous_keys or [])
    return EncryptionManager(config)


# ============================================================================
# Key Generation and Config
# ============================================================================


class TestKeyGeneration:
    """Tests for key generation and config validation."""

    def test_generate_key_produces_valid_fernet_key(self):
        """Generated key is a valid Fernet key."""
        key = EncryptionManager.generate_key()
        # Should not raise
        Fernet(key.encode())

    def test_generate_key_unique(self):
        """Each call produces a different key."""
        k1 = EncryptionManager.generate_key()
        k2 = EncryptionManager.generate_key()
        assert k1 != k2

    def test_config_valid_key_accepted(self):
        """Valid Fernet key is accepted."""
        key = _make_key()
        config = EncryptionConfig(key=key)
        assert config.key == key

    def test_config_invalid_key_raises(self):
        """Invalid key format raises KeyManagementError."""
        with pytest.raises(KeyManagementError, match="Invalid encryption key format"):
            EncryptionConfig(key="not-a-valid-key!!!")

    def test_config_previous_keys_default_empty(self):
        """previous_keys defaults to empty list."""
        config = EncryptionConfig(key=_make_key())
        assert config.previous_keys == []


# ============================================================================
# Encrypt / Decrypt Round Trip
# ============================================================================


class TestEncryptDecrypt:
    """Tests for basic encrypt/decrypt operations."""

    def test_encrypt_decrypt_roundtrip(self):
        """Encrypted text can be decrypted back."""
        mgr = _make_manager()
        plaintext = "my-secret-api-key-12345"

        encrypted = mgr.encrypt(plaintext)
        assert encrypted != plaintext

        decrypted = mgr.decrypt(encrypted)
        assert decrypted == plaintext

    def test_encrypt_empty_string_returns_empty(self):
        """Encrypting empty string returns empty string."""
        mgr = _make_manager()
        assert mgr.encrypt("") == ""

    def test_decrypt_empty_string_returns_empty(self):
        """Decrypting empty string returns empty string."""
        mgr = _make_manager()
        assert mgr.decrypt("") == ""

    def test_encrypt_unicode(self):
        """Unicode strings encrypt and decrypt correctly."""
        mgr = _make_manager()
        plaintext = "电网自主巡航系统密钥"

        encrypted = mgr.encrypt(plaintext)
        decrypted = mgr.decrypt(encrypted)
        assert decrypted == plaintext

    def test_encrypt_long_string(self):
        """Long strings encrypt and decrypt correctly."""
        mgr = _make_manager()
        plaintext = "x" * 10000

        encrypted = mgr.encrypt(plaintext)
        decrypted = mgr.decrypt(encrypted)
        assert decrypted == plaintext

    def test_encrypt_produces_different_ciphertext(self):
        """Same plaintext produces different ciphertext (due to IV/nonce)."""
        mgr = _make_manager()
        plaintext = "same-text"

        c1 = mgr.encrypt(plaintext)
        c2 = mgr.encrypt(plaintext)
        assert c1 != c2  # Fernet includes timestamp + random IV

    def test_decrypt_with_wrong_key_raises(self):
        """Decrypting with a different key raises DecryptionError."""
        mgr1 = _make_manager()
        mgr2 = _make_manager()

        encrypted = mgr1.encrypt("secret")
        with pytest.raises(DecryptionError):
            mgr2.decrypt(encrypted)

    def test_decrypt_corrupted_ciphertext_raises(self):
        """Corrupted ciphertext raises DecryptionError."""
        mgr = _make_manager()
        with pytest.raises(DecryptionError):
            mgr.decrypt("definitely-not-valid-ciphertext")


# ============================================================================
# Key Rotation
# ============================================================================


class TestKeyRotation:
    """Tests for key rotation support."""

    def test_rotation_decrypts_old_data(self):
        """After rotation, data encrypted with old key can still be decrypted."""
        old_key = _make_key()
        mgr = _make_manager(key=old_key)

        encrypted_with_old = mgr.encrypt("old-secret")

        # Rotate to new key
        new_key = _make_key()
        mgr.add_rotation_key(new_key)

        # Old data should still decrypt
        decrypted = mgr.decrypt(encrypted_with_old)
        assert decrypted == "old-secret"

    def test_rotation_encrypts_with_new_key(self):
        """After rotation, new data is encrypted with the new key."""
        old_key = _make_key()
        mgr = _make_manager(key=old_key)

        new_key = _make_key()
        mgr.add_rotation_key(new_key)

        encrypted = mgr.encrypt("new-secret")

        # Decrypt with new key directly
        new_fernet = Fernet(new_key.encode())
        decrypted = new_fernet.decrypt(encrypted.encode()).decode()
        assert decrypted == "new-secret"

    def test_multiple_rotations(self):
        """Multiple key rotations preserve access to all older data."""
        key1 = _make_key()
        mgr = _make_manager(key=key1)
        enc1 = mgr.encrypt("secret-1")

        key2 = _make_key()
        mgr.add_rotation_key(key2)
        enc2 = mgr.encrypt("secret-2")

        key3 = _make_key()
        mgr.add_rotation_key(key3)

        # All historical data should decrypt
        assert mgr.decrypt(enc1) == "secret-1"
        assert mgr.decrypt(enc2) == "secret-2"

    def test_init_with_previous_keys(self):
        """Manager initialized with previous_keys supports old data."""
        old_key = _make_key()
        old_fernet = Fernet(old_key.encode())
        encrypted = old_fernet.encrypt(b"old-data").decode()

        new_key = _make_key()
        mgr = _make_manager(key=new_key, previous_keys=[old_key])

        assert mgr.decrypt(encrypted) == "old-data"


# ============================================================================
# Dict Field Encryption
# ============================================================================


class TestDictEncryption:
    """Tests for dict field-level encryption."""

    def test_encrypt_dict_specific_fields(self):
        """Only specified fields are encrypted."""
        mgr = _make_manager()
        data = {"api_key": "secret123", "endpoint": "https://api.example.com"}

        encrypted = mgr.encrypt_dict(data, ["api_key"])

        assert encrypted["api_key"] != "secret123"
        assert encrypted["endpoint"] == "https://api.example.com"

    def test_decrypt_dict_specific_fields(self):
        """Encrypted dict fields can be decrypted."""
        mgr = _make_manager()
        data = {"api_key": "secret123", "endpoint": "https://api.example.com"}

        encrypted = mgr.encrypt_dict(data, ["api_key"])
        decrypted = mgr.decrypt_dict(encrypted, ["api_key"])

        assert decrypted["api_key"] == "secret123"
        assert decrypted["endpoint"] == "https://api.example.com"

    def test_encrypt_dict_missing_field_ignored(self):
        """Fields not in dict are silently ignored."""
        mgr = _make_manager()
        data = {"endpoint": "https://api.example.com"}

        # "api_key" not in data - should not raise
        result = mgr.encrypt_dict(data, ["api_key"])
        assert result == data

    def test_encrypt_dict_empty_field_ignored(self):
        """Empty/None fields are not encrypted."""
        mgr = _make_manager()
        data = {"api_key": "", "token": None, "endpoint": "ok"}

        result = mgr.encrypt_dict(data, ["api_key", "token"])
        assert result["api_key"] == ""  # Empty string passes through
        assert result["token"] is None

    def test_encrypt_dict_does_not_mutate_original(self):
        """encrypt_dict returns a copy, not mutating the original."""
        mgr = _make_manager()
        data = {"api_key": "secret"}

        result = mgr.encrypt_dict(data, ["api_key"])
        assert data["api_key"] == "secret"  # Original unchanged
        assert result["api_key"] != "secret"


# ============================================================================
# Password-Based Key Derivation
# ============================================================================


class TestPasswordDerivation:
    """Tests for password-based key derivation."""

    def test_from_password_creates_manager(self):
        """from_password creates a working EncryptionManager."""
        mgr = EncryptionManager.from_password("my-strong-password")

        encrypted = mgr.encrypt("secret")
        assert mgr.decrypt(encrypted) == "secret"

    def test_same_password_same_salt_produces_same_key(self):
        """Same password + salt produces the same key."""
        salt = os.urandom(16)
        mgr1 = EncryptionManager.from_password("password", salt=salt)
        mgr2 = EncryptionManager.from_password("password", salt=salt)

        encrypted = mgr1.encrypt("data")
        assert mgr2.decrypt(encrypted) == "data"

    def test_different_password_different_key(self):
        """Different passwords produce different keys."""
        salt = os.urandom(16)
        mgr1 = EncryptionManager.from_password("password1", salt=salt)
        mgr2 = EncryptionManager.from_password("password2", salt=salt)

        encrypted = mgr1.encrypt("data")
        with pytest.raises(DecryptionError):
            mgr2.decrypt(encrypted)


# ============================================================================
# from_env
# ============================================================================


class TestFromEnv:
    """Tests for environment-based initialization."""

    def test_from_env_success(self):
        """from_env with valid env var creates manager."""
        key = _make_key()
        with patch.dict(os.environ, {"GRID_ENCRYPTION_KEY": key}):
            mgr = EncryptionManager.from_env()
            encrypted = mgr.encrypt("test")
            assert mgr.decrypt(encrypted) == "test"

    def test_from_env_missing_key_raises(self):
        """from_env without env var raises KeyManagementError."""
        with patch.dict(os.environ, {}, clear=True):
            # Ensure the env var is not set
            os.environ.pop("GRID_ENCRYPTION_KEY", None)
            with pytest.raises(KeyManagementError, match="not found"):
                EncryptionManager.from_env()

    def test_from_env_with_rotation_keys(self):
        """from_env reads rotation keys from numbered env vars."""
        key = _make_key()
        rot1 = _make_key()
        env = {
            "GRID_ENCRYPTION_KEY": key,
            "GRID_ENCRYPTION_KEY_ROTATION_1": rot1,
        }
        with patch.dict(os.environ, env, clear=False):
            mgr = EncryptionManager.from_env()
            assert len(mgr._rotation_keys) == 1


# ============================================================================
# Global Instance
# ============================================================================


class TestGlobalInstance:
    """Tests for global encryption instance management."""

    def teardown_method(self):
        """Reset global state."""
        import shared.security.encryption as enc_module

        enc_module._encryption_manager = None

    def test_init_encryption_sets_global(self):
        """init_encryption sets the global manager."""
        key = _make_key()
        config = EncryptionConfig(key=key)
        init_encryption(config)

        mgr = get_encryption_manager()
        assert mgr is not None
        encrypted = mgr.encrypt("test")
        assert mgr.decrypt(encrypted) == "test"

    def test_get_encryption_manager_without_init_raises(self):
        """get_encryption_manager without env key raises."""
        with patch.dict(os.environ, {}, clear=True):
            os.environ.pop("GRID_ENCRYPTION_KEY", None)
            with pytest.raises(KeyManagementError):
                get_encryption_manager()
