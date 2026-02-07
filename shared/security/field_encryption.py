"""
Field-level encryption utilities for Pydantic models and dataclasses.

Provides decorators and mixins to automatically encrypt/decrypt specific fields
when serializing/deserializing data models.

Example:
    ```python
    from pydantic import BaseModel
    from shared.security import EncryptedField, encrypt_model

    class UserConfig(BaseModel):
        username: str
        api_key: EncryptedField
        endpoint: str

    # Encryption happens automatically
    config = UserConfig(
        username="admin",
        api_key="secret-key-12345",
        endpoint="https://api.example.com"
    )

    # Serialize (api_key is encrypted)
    data = config.model_dump()
    print(data["api_key"])  # "gAAAAABf..."

    # Deserialize (api_key is decrypted)
    loaded = UserConfig.model_validate(data)
    print(loaded.api_key)  # "secret-key-12345"
    ```
"""

import logging
from functools import wraps
from typing import Any, Optional, get_origin

from .encryption import DecryptionError, EncryptionError, get_encryption_manager

logger = logging.getLogger(__name__)


# Type markers for encrypted fields.
# These are distinct types (not just str aliases) so that annotation checks
# like `annotation is EncryptedStr` work correctly and do not match plain `str`.


class EncryptedStr(str):
    """Marker type for fields that should be encrypted at rest.

    Use this as a type annotation to mark sensitive string fields.
    Works with EncryptedModelMixin for automatic encrypt/decrypt.
    """

    pass


class EncryptedField(str):
    """Alias for EncryptedStr. Marker type for encrypted fields."""

    pass


class EncryptedModelMixin:
    """
    Mixin for Pydantic models with automatic field encryption.

    Add this mixin to automatically encrypt fields annotated with EncryptedStr
    when serializing and decrypt them when deserializing.

    Example:
        ```python
        from pydantic import BaseModel
        from shared.security import EncryptedModelMixin, EncryptedStr

        class UserConfig(BaseModel, EncryptedModelMixin):
            username: str
            password: EncryptedStr
            api_key: EncryptedStr

        config = UserConfig(username="admin", password="pass123", api_key="key456")
        data = config.model_dump()
        # password and api_key are encrypted in data
        ```
    """

    @classmethod
    def get_encrypted_fields(cls) -> list[str]:
        """
        Get list of field names that should be encrypted.

        Returns:
            List of field names with EncryptedStr annotation
        """
        encrypted_fields = []
        for field_name, field_info in cls.model_fields.items():
            annotation = field_info.annotation

            # Check if field is EncryptedStr or Optional[EncryptedStr]
            if annotation is EncryptedStr:
                encrypted_fields.append(field_name)
            elif get_origin(annotation) is Optional:
                args = annotation.__args__ if hasattr(annotation, "__args__") else []
                if EncryptedStr in args:
                    encrypted_fields.append(field_name)

        return encrypted_fields

    def model_dump(self, **kwargs) -> dict[str, Any]:
        """
        Dump model to dict with encrypted fields.

        Overrides BaseModel.model_dump to encrypt sensitive fields.
        """
        data = super().model_dump(**kwargs)

        # Encrypt sensitive fields
        encryptor = get_encryption_manager()
        for field_name in self.get_encrypted_fields():
            if field_name in data and data[field_name]:
                try:
                    data[field_name] = encryptor.encrypt(str(data[field_name]))
                except EncryptionError as e:
                    logger.error(f"Failed to encrypt field '{field_name}': {e}")
                    # Don't include unencrypted sensitive data
                    data[field_name] = None

        return data

    @classmethod
    def model_validate(cls, obj: Any, **kwargs):
        """
        Validate and create model from dict with decryption.

        Overrides BaseModel.model_validate to decrypt sensitive fields.
        """
        if isinstance(obj, dict):
            obj = obj.copy()

            # Decrypt sensitive fields
            encryptor = get_encryption_manager()
            for field_name in cls.get_encrypted_fields():
                if field_name in obj and obj[field_name]:
                    try:
                        obj[field_name] = encryptor.decrypt(str(obj[field_name]))
                    except DecryptionError as e:
                        logger.error(f"Failed to decrypt field '{field_name}': {e}")
                        # Set to None if decryption fails
                        obj[field_name] = None

        return super().model_validate(obj, **kwargs)


def encrypt_fields(*field_names: str):
    """
    Decorator to mark specific fields for encryption in Pydantic models.

    This decorator adds custom validators and serializers to automatically
    encrypt/decrypt specified fields.

    Args:
        *field_names: Names of fields to encrypt

    Example:
        ```python
        from pydantic import BaseModel
        from shared.security import encrypt_fields

        @encrypt_fields("password", "api_key")
        class UserConfig(BaseModel):
            username: str
            password: str
            api_key: str

        config = UserConfig(username="admin", password="pass", api_key="key")
        data = config.model_dump()
        # password and api_key are encrypted in data
        ```
    """

    def decorator(cls):
        # Store encrypted field names
        cls._encrypted_fields = set(field_names)

        # Create custom model_dump
        original_model_dump = cls.model_dump

        @wraps(original_model_dump)
        def model_dump_with_encryption(self, **kwargs):
            data = original_model_dump(self, **kwargs)

            # Encrypt fields
            encryptor = get_encryption_manager()
            for field_name in cls._encrypted_fields:
                if field_name in data and data[field_name]:
                    try:
                        data[field_name] = encryptor.encrypt(str(data[field_name]))
                    except EncryptionError as e:
                        logger.error(f"Failed to encrypt field '{field_name}': {e}")
                        data[field_name] = None

            return data

        cls.model_dump = model_dump_with_encryption

        # Create custom model_validate
        original_model_validate = cls.model_validate

        @classmethod
        @wraps(original_model_validate)
        def model_validate_with_decryption(cls_inner, obj: Any, **kwargs):
            if isinstance(obj, dict):
                obj = obj.copy()

                # Decrypt fields
                encryptor = get_encryption_manager()
                for field_name in cls._encrypted_fields:
                    if field_name in obj and obj[field_name]:
                        try:
                            obj[field_name] = encryptor.decrypt(str(obj[field_name]))
                        except DecryptionError as e:
                            logger.error(f"Failed to decrypt field '{field_name}': {e}")
                            obj[field_name] = None

            return original_model_validate(obj, **kwargs)

        cls.model_validate = model_validate_with_decryption

        return cls

    return decorator


def mask_sensitive_data(
    data: dict, fields: list[str], mask_char: str = "*", visible_chars: int = 4
) -> dict:
    """
    Mask sensitive fields in a dictionary for logging/display.

    Args:
        data: Dictionary containing sensitive data
        fields: List of field names to mask
        mask_char: Character to use for masking (default: "*")
        visible_chars: Number of characters to leave visible at end (default: 4)

    Returns:
        Dictionary with masked sensitive fields

    Example:
        ```python
        data = {"username": "admin", "api_key": "sk-1234567890abcdef"}
        masked = mask_sensitive_data(data, ["api_key"])
        print(masked)
        # {"username": "admin", "api_key": "**************cdef"}
        ```
    """
    result = data.copy()
    for field in fields:
        if field in result and result[field]:
            value = str(result[field])
            if len(value) > visible_chars:
                masked = mask_char * (len(value) - visible_chars) + value[-visible_chars:]
                result[field] = masked
            else:
                result[field] = mask_char * len(value)
    return result


class SecureLogger:
    """
    Logger wrapper that automatically masks sensitive data.

    Wraps standard Python logger to mask sensitive fields before logging.

    Example:
        ```python
        from shared.security import SecureLogger

        logger = SecureLogger(__name__, sensitive_fields=["password", "api_key"])
        logger.info("User config", extra={"username": "admin", "password": "secret"})
        # Logs: User config {"username": "admin", "password": "******"}
        ```
    """

    def __init__(
        self,
        logger_name: str,
        sensitive_fields: Optional[list[str]] = None,
        mask_char: str = "*",
        visible_chars: int = 4,
    ):
        """
        Initialize secure logger.

        Args:
            logger_name: Name of the logger (usually __name__)
            sensitive_fields: List of field names to mask (default: common sensitive fields)
            mask_char: Character to use for masking
            visible_chars: Number of characters to leave visible
        """
        self.logger = logging.getLogger(logger_name)
        self.sensitive_fields = sensitive_fields or [
            "password",
            "api_key",
            "secret",
            "token",
            "access_token",
            "refresh_token",
            "private_key",
            "encryption_key",
        ]
        self.mask_char = mask_char
        self.visible_chars = visible_chars

    def _mask_data(self, data: Any) -> Any:
        """Mask sensitive data recursively."""
        if isinstance(data, dict):
            return mask_sensitive_data(
                data, self.sensitive_fields, self.mask_char, self.visible_chars
            )
        elif isinstance(data, list):
            return [self._mask_data(item) for item in data]
        else:
            return data

    def debug(self, msg: str, *args, extra: Optional[dict] = None, **kwargs):
        """Log debug message with masked sensitive data."""
        if extra:
            extra = self._mask_data(extra)
        self.logger.debug(msg, *args, extra=extra, **kwargs)

    def info(self, msg: str, *args, extra: Optional[dict] = None, **kwargs):
        """Log info message with masked sensitive data."""
        if extra:
            extra = self._mask_data(extra)
        self.logger.info(msg, *args, extra=extra, **kwargs)

    def warning(self, msg: str, *args, extra: Optional[dict] = None, **kwargs):
        """Log warning message with masked sensitive data."""
        if extra:
            extra = self._mask_data(extra)
        self.logger.warning(msg, *args, extra=extra, **kwargs)

    def error(self, msg: str, *args, extra: Optional[dict] = None, **kwargs):
        """Log error message with masked sensitive data."""
        if extra:
            extra = self._mask_data(extra)
        self.logger.error(msg, *args, extra=extra, **kwargs)

    def critical(self, msg: str, *args, extra: Optional[dict] = None, **kwargs):
        """Log critical message with masked sensitive data."""
        if extra:
            extra = self._mask_data(extra)
        self.logger.critical(msg, *args, extra=extra, **kwargs)
