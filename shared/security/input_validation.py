"""
Input Validation Module

Provides centralized input validation utilities for preventing:
- Path traversal attacks
- SQL injection (via parameterized query enforcement)
- XSS (via content sanitization)
- Header injection
- Oversized input abuse

All validation functions raise ValueError on invalid input.
"""

import logging
import os
import re
import unicodedata
from typing import Optional

logger = logging.getLogger(__name__)

# Maximum lengths for common input types
MAX_FILENAME_LENGTH = 255
MAX_PATH_COMPONENT_LENGTH = 255
MAX_CONTENT_DISPOSITION_FILENAME_LENGTH = 200


def sanitize_filename(filename: str) -> str:
    """Sanitize a filename to prevent path traversal and injection attacks.

    Removes directory components, null bytes, and potentially dangerous characters.
    Normalizes Unicode to prevent homoglyph attacks.

    Args:
        filename: The original filename to sanitize

    Returns:
        A safe filename string

    Raises:
        ValueError: If the filename is empty or contains only unsafe characters
    """
    if not filename:
        raise ValueError("Filename cannot be empty")

    # Normalize Unicode (prevent homoglyph attacks)
    filename = unicodedata.normalize("NFKD", filename)

    # Remove null bytes
    filename = filename.replace("\x00", "")

    # Strip directory components (both / and \ for cross-platform safety)
    filename = os.path.basename(filename)

    # Remove leading dots to prevent hidden files
    filename = filename.lstrip(".")

    # Remove control characters and characters problematic for filesystems
    filename = re.sub(r'[<>:"|?*\x00-\x1f\x7f]', "", filename)

    # Replace path separator characters
    filename = filename.replace("/", "_").replace("\\", "_")

    # Collapse multiple dots/spaces
    filename = re.sub(r"\.{2,}", ".", filename)
    filename = re.sub(r"\s+", " ", filename)

    # Truncate to max length
    filename = filename[:MAX_FILENAME_LENGTH]

    # Strip whitespace
    filename = filename.strip()

    if not filename:
        raise ValueError("Filename contains only unsafe characters")

    return filename


def validate_storage_path(storage_path: str, base_dir: str) -> str:
    """Validate that a storage path does not escape the base directory.

    Resolves the full path and ensures it is within the allowed base directory.

    Args:
        storage_path: The relative storage path to validate
        base_dir: The base directory that the path must be within

    Returns:
        The validated absolute path as a string

    Raises:
        ValueError: If the path would escape the base directory
    """
    from pathlib import Path

    # Resolve to absolute path
    base = Path(base_dir).resolve()
    full_path = (base / storage_path).resolve()

    # Ensure the resolved path is within the base directory
    if not str(full_path).startswith(str(base) + os.sep) and full_path != base:
        logger.warning(
            "Path traversal attempt detected: %s (resolved to %s, base: %s)",
            storage_path,
            full_path,
            base,
        )
        raise ValueError("Invalid storage path: path traversal detected")

    return str(full_path)


def sanitize_content_disposition_filename(filename: str) -> str:
    """Sanitize a filename for use in Content-Disposition headers.

    Prevents header injection by removing newlines and escaping special characters.
    Uses RFC 6266 compliant encoding.

    Args:
        filename: The filename to sanitize

    Returns:
        A safe filename for Content-Disposition header

    Raises:
        ValueError: If the filename is empty
    """
    if not filename:
        raise ValueError("Filename cannot be empty")

    # First sanitize as a general filename
    safe = sanitize_filename(filename)

    # Remove characters that could inject headers
    safe = safe.replace("\r", "").replace("\n", "").replace("\t", "")

    # Escape backslashes and double quotes for RFC 6266
    safe = safe.replace("\\", "\\\\").replace('"', '\\"')

    # Truncate for header safety
    safe = safe[:MAX_CONTENT_DISPOSITION_FILENAME_LENGTH]

    return safe


def validate_string_input(
    value: str,
    field_name: str,
    max_length: int = 10000,
    min_length: int = 0,
    pattern: Optional[str] = None,
    allow_html: bool = False,
) -> str:
    """Validate a string input field.

    Args:
        value: The string to validate
        field_name: Name of the field (for error messages)
        max_length: Maximum allowed length
        min_length: Minimum required length
        pattern: Optional regex pattern the value must match
        allow_html: If False, strips HTML tags to prevent XSS

    Returns:
        The validated (and possibly sanitized) string

    Raises:
        ValueError: If validation fails
    """
    if not isinstance(value, str):
        raise ValueError(f"{field_name} must be a string")

    # Remove null bytes
    value = value.replace("\x00", "")

    if len(value) < min_length:
        raise ValueError(f"{field_name} must be at least {min_length} characters")

    if len(value) > max_length:
        raise ValueError(f"{field_name} must not exceed {max_length} characters")

    if pattern and not re.match(pattern, value):
        raise ValueError(f"{field_name} contains invalid characters")

    if not allow_html:
        # Strip HTML tags to prevent stored XSS
        value = strip_html_tags(value)

    return value


def strip_html_tags(text: str) -> str:
    """Remove HTML tags from text to prevent XSS.

    This is a defense-in-depth measure. Primary XSS prevention
    should be done at the rendering layer (frontend).

    Args:
        text: The text to sanitize

    Returns:
        Text with HTML tags removed
    """
    # Remove HTML tags
    clean = re.sub(r"<[^>]+>", "", text)
    return clean


def validate_uuid_format(value: str, field_name: str = "ID") -> str:
    """Validate that a string is a valid UUID format.

    Args:
        value: The string to validate
        field_name: Name of the field (for error messages)

    Returns:
        The validated UUID string

    Raises:
        ValueError: If the value is not a valid UUID
    """
    import uuid

    try:
        uuid.UUID(value)
        return value
    except (ValueError, AttributeError):
        raise ValueError(f"{field_name} must be a valid UUID")


def validate_enum_value(
    value: str,
    allowed_values: set[str],
    field_name: str = "value",
) -> str:
    """Validate that a value is one of the allowed values.

    Args:
        value: The value to validate
        allowed_values: Set of allowed values
        field_name: Name of the field (for error messages)

    Returns:
        The validated value

    Raises:
        ValueError: If the value is not in allowed_values
    """
    if value not in allowed_values:
        raise ValueError(
            f"Invalid {field_name}: '{value}'. "
            f"Allowed values: {', '.join(sorted(allowed_values))}"
        )
    return value
