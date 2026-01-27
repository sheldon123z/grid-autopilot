"""Data validator for ingestion pipeline.

Provides data validation functionality.
"""

from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


class ValidationLevel(str, Enum):
    """Severity level of validation result."""

    INFO = "info"
    WARNING = "warning"
    ERROR = "error"


class ValidationResult(BaseModel):
    """Result of a validation check."""

    valid: bool = Field(description="Whether data passed validation")
    level: ValidationLevel = Field(
        default=ValidationLevel.INFO, description="Validation level"
    )
    message: str | None = Field(default=None, description="Validation message")
    field: str | None = Field(default=None, description="Field that failed validation")


class DataValidator:
    """Data validator for ingested data."""

    def __init__(self, rules: dict[str, Any] | None = None):
        """Initialize the data validator.

        Args:
            rules: Validation rules configuration
        """
        self.rules = rules or {}

    def validate(self, data: dict[str, Any]) -> list[ValidationResult]:
        """Validate the input data.

        Args:
            data: Data dictionary to validate

        Returns:
            List of validation results
        """
        results = []

        # Check required fields
        for field in self.rules.get("required_fields", []):
            if field not in data:
                results.append(
                    ValidationResult(
                        valid=False,
                        level=ValidationLevel.ERROR,
                        message=f"Required field missing: {field}",
                        field=field,
                    )
                )

        # Check field types
        for field, expected_type in self.rules.get("field_types", {}).items():
            if field in data:
                actual_type = type(data[field]).__name__
                if actual_type != expected_type:
                    results.append(
                        ValidationResult(
                            valid=False,
                            level=ValidationLevel.WARNING,
                            message=f"Type mismatch: expected {expected_type}, got {actual_type}",
                            field=field,
                        )
                    )

        # Check value ranges
        for field, range_config in self.rules.get("value_ranges", {}).items():
            if field in data:
                value = data[field]
                if isinstance(value, (int, float)):
                    min_val = range_config.get("min")
                    max_val = range_config.get("max")
                    if min_val is not None and value < min_val:
                        results.append(
                            ValidationResult(
                                valid=False,
                                level=ValidationLevel.ERROR,
                                message=f"Value {value} below minimum {min_val}",
                                field=field,
                            )
                        )
                    if max_val is not None and value > max_val:
                        results.append(
                            ValidationResult(
                                valid=False,
                                level=ValidationLevel.ERROR,
                                message=f"Value {value} above maximum {max_val}",
                                field=field,
                            )
                        )

        # If no issues found, add success result
        if not results:
            results.append(
                ValidationResult(
                    valid=True,
                    level=ValidationLevel.INFO,
                    message="All validations passed",
                )
            )

        return results

    def is_valid(self, data: dict[str, Any]) -> bool:
        """Check if data is valid.

        Args:
            data: Data dictionary to validate

        Returns:
            True if data passes all validations
        """
        results = self.validate(data)
        return all(r.valid or r.level != ValidationLevel.ERROR for r in results)
