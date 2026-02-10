"""
JSONB schema validation layer.

Provides lightweight validation for JSONB columns stored in PostgreSQL,
using JSON Schema (via the ``jsonschema`` library when available) or
a built-in structural validator as fallback.
"""

import logging
from typing import Any, Optional

logger = logging.getLogger(__name__)

# Try to use jsonschema if available; fall back to structural checks.
try:
    import jsonschema as _jsonschema  # type: ignore[import-untyped]

    _HAS_JSONSCHEMA = True
except ImportError:
    _HAS_JSONSCHEMA = False


# ---------------------------------------------------------------------------
# Schema registry
# ---------------------------------------------------------------------------

_registry: dict[str, dict] = {}


def register_schema(name: str, schema: dict) -> None:
    """Register a JSON Schema under *name* for later validation.

    Args:
        name: Unique identifier (e.g. ``"chat_message_metadata"``).
        schema: A JSON Schema dict (draft-07 or later).
    """
    _registry[name] = schema
    logger.debug("Registered JSONB schema: %s", name)


def get_schema(name: str) -> Optional[dict]:
    """Return the registered schema or ``None``."""
    return _registry.get(name)


def list_schemas() -> list[str]:
    """Return all registered schema names."""
    return list(_registry.keys())


# ---------------------------------------------------------------------------
# Validation
# ---------------------------------------------------------------------------


class JsonbValidationError(Exception):
    """Raised when a JSONB value does not conform to its schema."""

    def __init__(self, message: str, path: str = "", schema_name: str = ""):
        self.path = path
        self.schema_name = schema_name
        super().__init__(message)


def validate(data: Any, schema: dict) -> list[str]:
    """Validate *data* against a JSON Schema.

    Returns a list of error messages (empty if valid).

    Uses ``jsonschema.validate`` if the library is installed, otherwise
    falls back to a basic structural check.
    """
    if _HAS_JSONSCHEMA:
        return _validate_jsonschema(data, schema)
    return _validate_structural(data, schema)


def validate_by_name(data: Any, schema_name: str) -> list[str]:
    """Validate *data* against a previously registered schema.

    Raises ``KeyError`` if the schema name is not registered.
    """
    schema = _registry.get(schema_name)
    if schema is None:
        raise KeyError(f"No JSONB schema registered under '{schema_name}'")
    return validate(data, schema)


# ---------------------------------------------------------------------------
# jsonschema-based validator
# ---------------------------------------------------------------------------


def _validate_jsonschema(data: Any, schema: dict) -> list[str]:
    validator_cls = _jsonschema.Draft7Validator
    validator = validator_cls(schema)
    errors = sorted(validator.iter_errors(data), key=lambda e: list(e.absolute_path))
    return [
        f"{'.'.join(str(p) for p in e.absolute_path) or '(root)'}: {e.message}"
        for e in errors
    ]


# ---------------------------------------------------------------------------
# Structural fallback (no external dependency)
# ---------------------------------------------------------------------------


def _validate_structural(data: Any, schema: dict) -> list[str]:
    """Basic type and required-field validation without jsonschema."""
    errors: list[str] = []
    _check_node(data, schema, path="", errors=errors)
    return errors


def _check_node(data: Any, schema: dict, path: str, errors: list[str]) -> None:
    expected_type = schema.get("type")

    if expected_type == "object":
        if not isinstance(data, dict):
            errors.append(f"{path or '(root)'}: expected object, got {type(data).__name__}")
            return
        for req in schema.get("required", []):
            if req not in data:
                errors.append(f"{path}.{req}" if path else req + ": required field missing")
        props = schema.get("properties", {})
        for key, sub_schema in props.items():
            if key in data:
                sub_path = f"{path}.{key}" if path else key
                _check_node(data[key], sub_schema, sub_path, errors)

    elif expected_type == "array":
        if not isinstance(data, list):
            errors.append(f"{path or '(root)'}: expected array, got {type(data).__name__}")
            return
        items_schema = schema.get("items")
        if items_schema:
            for i, item in enumerate(data):
                _check_node(item, items_schema, f"{path}[{i}]", errors)

    elif expected_type == "string":
        if not isinstance(data, str):
            errors.append(f"{path or '(root)'}: expected string, got {type(data).__name__}")

    elif expected_type == "number":
        if not isinstance(data, (int, float)):
            errors.append(f"{path or '(root)'}: expected number, got {type(data).__name__}")

    elif expected_type == "integer":
        if not isinstance(data, int):
            errors.append(f"{path or '(root)'}: expected integer, got {type(data).__name__}")

    elif expected_type == "boolean":
        if not isinstance(data, bool):
            errors.append(f"{path or '(root)'}: expected boolean, got {type(data).__name__}")
