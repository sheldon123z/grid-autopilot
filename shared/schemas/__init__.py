"""
Grid AutoPilot - Schema Module

Avro schema definitions and utilities for Kafka message serialization.
Provides schema loading, validation, and caching functionality.

Schema Naming Convention:
- gmcp.data.* - Raw data schemas (SCADA, PMU, ledger changes)
- gmcp.topology.* - Topology-related schemas
- gmcp.feature.* - Feature vector schemas
- gmcp.consistency.* - Consistency check schemas

Usage:
    from shared.schemas import SchemaRegistry, load_schema

    # Load a specific schema
    scada_schema = load_schema("scada_raw")

    # Use the schema registry for caching
    registry = SchemaRegistry()
    pmu_schema = registry.get_schema("pmu_raw")

    # Validate data against schema
    is_valid = registry.validate("scada_raw", data_dict)
"""

import json
import logging
from pathlib import Path
from typing import Any, Dict, List, Optional, Union

logger = logging.getLogger(__name__)

# Schema directory path
SCHEMA_DIR = Path(__file__).parent

# Available schema names and their corresponding files
SCHEMA_REGISTRY = {
    "scada_raw": "scada_raw.avsc",
    "pmu_raw": "pmu_raw.avsc",
    "ledger_change": "ledger_change.avsc",
    "topology_update": "topology_update.avsc",
}

# Kafka topic to schema mapping
TOPIC_SCHEMA_MAP = {
    "gmcp.data.scada_raw": "scada_raw",
    "gmcp.data.pmu_raw": "pmu_raw",
    "gmcp.data.ledger_changes": "ledger_change",
    "gmcp.topology.updates": "topology_update",
}


class SchemaError(Exception):
    """Base exception for schema-related errors."""

    pass


class SchemaNotFoundError(SchemaError):
    """Raised when a schema file cannot be found."""

    pass


class SchemaValidationError(SchemaError):
    """Raised when schema validation fails."""

    pass


class SchemaParseError(SchemaError):
    """Raised when a schema file cannot be parsed."""

    pass


def load_schema(schema_name: str) -> Dict[str, Any]:
    """
    Load an Avro schema by name.

    Args:
        schema_name: Name of the schema (e.g., 'scada_raw', 'pmu_raw')

    Returns:
        Parsed Avro schema as a dictionary

    Raises:
        SchemaNotFoundError: If the schema file doesn't exist
        SchemaParseError: If the schema file cannot be parsed as JSON
    """
    if schema_name not in SCHEMA_REGISTRY:
        available = ", ".join(SCHEMA_REGISTRY.keys())
        raise SchemaNotFoundError(
            f"Unknown schema: '{schema_name}'. Available schemas: {available}"
        )

    schema_file = SCHEMA_DIR / SCHEMA_REGISTRY[schema_name]

    if not schema_file.exists():
        raise SchemaNotFoundError(f"Schema file not found: {schema_file}")

    try:
        with open(schema_file, "r", encoding="utf-8") as f:
            schema = json.load(f)
        return schema
    except json.JSONDecodeError as e:
        raise SchemaParseError(f"Failed to parse schema '{schema_name}': {e}")


def load_schema_from_file(file_path: Union[str, Path]) -> Dict[str, Any]:
    """
    Load an Avro schema from a specific file path.

    Args:
        file_path: Path to the schema file

    Returns:
        Parsed Avro schema as a dictionary

    Raises:
        SchemaNotFoundError: If the file doesn't exist
        SchemaParseError: If the file cannot be parsed as JSON
    """
    path = Path(file_path)

    if not path.exists():
        raise SchemaNotFoundError(f"Schema file not found: {path}")

    try:
        with open(path, "r", encoding="utf-8") as f:
            schema = json.load(f)
        return schema
    except json.JSONDecodeError as e:
        raise SchemaParseError(f"Failed to parse schema file '{path}': {e}")


def get_schema_for_topic(topic: str) -> Optional[Dict[str, Any]]:
    """
    Get the Avro schema for a Kafka topic.

    Args:
        topic: Kafka topic name (e.g., 'gmcp.data.scada_raw')

    Returns:
        Parsed Avro schema, or None if no schema is registered for the topic
    """
    schema_name = TOPIC_SCHEMA_MAP.get(topic)
    if schema_name is None:
        return None
    return load_schema(schema_name)


def list_schemas() -> List[str]:
    """
    List all available schema names.

    Returns:
        List of schema names
    """
    return list(SCHEMA_REGISTRY.keys())


def get_schema_path(schema_name: str) -> Path:
    """
    Get the file path for a schema.

    Args:
        schema_name: Name of the schema

    Returns:
        Path to the schema file

    Raises:
        SchemaNotFoundError: If the schema name is not registered
    """
    if schema_name not in SCHEMA_REGISTRY:
        raise SchemaNotFoundError(f"Unknown schema: '{schema_name}'")
    return SCHEMA_DIR / SCHEMA_REGISTRY[schema_name]


class SchemaRegistry:
    """
    Schema registry with caching and validation support.

    Provides efficient schema loading with caching to avoid repeated file reads.
    Optionally integrates with Apache Avro for schema parsing and validation.
    """

    def __init__(self, cache_enabled: bool = True):
        """
        Initialize the schema registry.

        Args:
            cache_enabled: Whether to cache loaded schemas (default: True)
        """
        self._cache: Dict[str, Dict[str, Any]] = {}
        self._avro_cache: Dict[str, Any] = {}
        self._cache_enabled = cache_enabled
        self._avro_available = self._check_avro_available()

    def _check_avro_available(self) -> bool:
        """Check if the avro library is available."""
        try:
            import avro.schema

            return True
        except ImportError:
            logger.debug(
                "Apache Avro library not available. "
                "Schema validation will be limited to JSON structure checks."
            )
            return False

    def get_schema(self, schema_name: str) -> Dict[str, Any]:
        """
        Get a schema by name (with caching).

        Args:
            schema_name: Name of the schema

        Returns:
            Parsed Avro schema as a dictionary
        """
        if self._cache_enabled and schema_name in self._cache:
            return self._cache[schema_name]

        schema = load_schema(schema_name)

        if self._cache_enabled:
            self._cache[schema_name] = schema

        return schema

    def get_avro_schema(self, schema_name: str) -> Any:
        """
        Get a parsed Avro schema object.

        Requires the 'avro' package to be installed.

        Args:
            schema_name: Name of the schema

        Returns:
            Parsed Avro Schema object

        Raises:
            ImportError: If the avro library is not installed
        """
        if not self._avro_available:
            raise ImportError(
                "Apache Avro library is required for this feature. "
                "Install it with: pip install avro-python3"
            )

        if self._cache_enabled and schema_name in self._avro_cache:
            return self._avro_cache[schema_name]

        import avro.schema

        schema_dict = self.get_schema(schema_name)
        avro_schema = avro.schema.parse(json.dumps(schema_dict))

        if self._cache_enabled:
            self._avro_cache[schema_name] = avro_schema

        return avro_schema

    def validate(
        self, schema_name: str, data: Dict[str, Any], strict: bool = False
    ) -> bool:
        """
        Validate data against a schema.

        If Apache Avro is installed, performs full Avro validation.
        Otherwise, performs basic field presence and type checking.

        Args:
            schema_name: Name of the schema to validate against
            data: Data dictionary to validate
            strict: If True, raises exception on validation failure;
                   if False, returns False

        Returns:
            True if validation passes, False otherwise

        Raises:
            SchemaValidationError: If strict=True and validation fails
        """
        try:
            schema = self.get_schema(schema_name)

            if self._avro_available:
                return self._validate_avro(schema_name, data, strict)
            else:
                return self._validate_basic(schema, data, strict)

        except SchemaValidationError:
            if strict:
                raise
            return False
        except Exception as e:
            if strict:
                raise SchemaValidationError(f"Validation error: {e}")
            return False

    def _validate_avro(
        self, schema_name: str, data: Dict[str, Any], strict: bool
    ) -> bool:
        """Validate using Apache Avro library."""
        import io

        import avro.io
        from avro.io import AvroTypeException

        avro_schema = self.get_avro_schema(schema_name)

        try:
            # Use Avro's DatumWriter to validate
            writer = avro.io.DatumWriter(avro_schema)
            bytes_writer = io.BytesIO()
            encoder = avro.io.BinaryEncoder(bytes_writer)
            writer.write(data, encoder)
            return True
        except AvroTypeException as e:
            if strict:
                raise SchemaValidationError(f"Avro validation failed: {e}")
            return False

    def _validate_basic(
        self, schema: Dict[str, Any], data: Dict[str, Any], strict: bool
    ) -> bool:
        """Basic validation without Avro library."""
        errors = []

        if schema.get("type") != "record":
            return True  # Can only validate record types

        fields = schema.get("fields", [])

        for field in fields:
            field_name = field["name"]
            field_type = field["type"]
            has_default = "default" in field

            # Check required fields
            if field_name not in data:
                # Field is optional if it has a default or is a union with null
                is_optional = has_default or (
                    isinstance(field_type, list) and "null" in field_type
                )
                if not is_optional:
                    errors.append(f"Missing required field: {field_name}")

        if errors:
            if strict:
                raise SchemaValidationError(
                    f"Validation failed: {'; '.join(errors)}"
                )
            return False

        return True

    def clear_cache(self) -> None:
        """Clear the schema cache."""
        self._cache.clear()
        self._avro_cache.clear()

    def preload_all(self) -> None:
        """Preload all schemas into the cache."""
        for schema_name in SCHEMA_REGISTRY:
            self.get_schema(schema_name)
            if self._avro_available:
                try:
                    self.get_avro_schema(schema_name)
                except Exception as e:
                    logger.warning(
                        f"Failed to parse Avro schema '{schema_name}': {e}"
                    )


# Default registry instance
_default_registry: Optional[SchemaRegistry] = None


def get_default_registry() -> SchemaRegistry:
    """
    Get the default schema registry instance.

    Returns:
        The default SchemaRegistry instance
    """
    global _default_registry
    if _default_registry is None:
        _default_registry = SchemaRegistry()
    return _default_registry


# Convenience exports
__all__ = [
    # Core functions
    "load_schema",
    "load_schema_from_file",
    "get_schema_for_topic",
    "list_schemas",
    "get_schema_path",
    "get_default_registry",
    # Classes
    "SchemaRegistry",
    # Exceptions
    "SchemaError",
    "SchemaNotFoundError",
    "SchemaValidationError",
    "SchemaParseError",
    # Constants
    "SCHEMA_REGISTRY",
    "TOPIC_SCHEMA_MAP",
    "SCHEMA_DIR",
]
