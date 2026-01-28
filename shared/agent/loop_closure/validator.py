# -*- coding: utf-8 -*-
"""
Result Validation for Agent Outputs.

Provides comprehensive validation of agent outputs including completeness,
consistency, confidence thresholds, and schema compliance.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field as dataclass_field
from typing import Any, Callable, Optional

try:
    import jsonschema
    HAS_JSONSCHEMA = True
except ImportError:
    HAS_JSONSCHEMA = False


@dataclass
class ValidationError(Exception):
    """
    Detailed validation error with context.

    Attributes:
        message: Human-readable error message
        field_name: The field that failed validation (if applicable)
        check_type: The type of check that failed
        expected: What was expected
        actual: What was actually found
        details: Additional context
    """

    message: str
    field_name: Optional[str] = None
    check_type: str = "unknown"
    expected: Optional[Any] = None
    actual: Optional[Any] = None
    details: dict[str, Any] = dataclass_field(default_factory=dict)

    # Alias for backwards compatibility
    @property
    def field(self) -> Optional[str]:
        return self.field_name

    def __str__(self) -> str:
        parts = [self.message]
        if self.field_name:
            parts.append(f"Field: {self.field_name}")
        if self.expected is not None:
            parts.append(f"Expected: {self.expected}")
        if self.actual is not None:
            parts.append(f"Actual: {self.actual}")
        return " | ".join(parts)


@dataclass
class ValidationResult:
    """
    Result of a validation check.

    Attributes:
        is_valid: Whether the validation passed
        errors: List of validation errors
        warnings: List of non-fatal warnings
        metadata: Additional validation metadata
    """

    is_valid: bool
    errors: list[ValidationError] = dataclass_field(default_factory=list)
    warnings: list[str] = dataclass_field(default_factory=list)
    metadata: dict[str, Any] = dataclass_field(default_factory=dict)


class ResultValidator:
    """
    Comprehensive validator for agent outputs.

    Supports multiple validation modes:
    - Completeness: Required fields present
    - Consistency: Numerical data within bounds
    - Confidence: Meets threshold
    - Schema: JSON schema compliance

    Example:
        validator = ResultValidator()
        result = validator.validate(
            data={"answer": "...", "confidence": 0.8},
            required_fields=["answer", "confidence"],
            confidence_threshold=0.7,
        )
        if not result.is_valid:
            for error in result.errors:
                print(error)
    """

    # Default required fields for different result types
    DEFAULT_REQUIRED_FIELDS = {
        "research": ["summary", "findings", "sources"],
        "diagnosis": ["fault_type", "root_cause", "confidence"],
        "solution": ["steps", "estimated_time", "risk_level"],
        "knowledge": ["answer", "sources", "relevance_score"],
        "brainstorm": ["ideas", "evaluation_scores", "recommendation"],
    }

    def __init__(
        self,
        default_confidence_threshold: float = 0.7,
        custom_validators: Optional[dict[str, Callable[[Any], bool]]] = None,
    ):
        """
        Initialize the validator.

        Args:
            default_confidence_threshold: Default confidence threshold (0.0-1.0)
            custom_validators: Map of field names to custom validation functions
        """
        self.default_confidence_threshold = default_confidence_threshold
        self.custom_validators = custom_validators or {}

    def check_completeness(
        self,
        data: dict[str, Any],
        required_fields: list[str],
        allow_empty: bool = False,
    ) -> ValidationResult:
        """
        Check that all required fields are present and non-empty.

        Args:
            data: Dictionary to validate
            required_fields: List of required field names (supports dot notation)
            allow_empty: If True, allow empty strings/lists

        Returns:
            ValidationResult with any missing field errors
        """
        errors = []
        warnings = []

        for field_path in required_fields:
            # Support nested fields with dot notation
            value = self._get_nested_value(data, field_path)

            if value is None:
                errors.append(
                    ValidationError(
                        message=f"Required field '{field_path}' is missing",
                        field_name=field_path,
                        check_type="completeness",
                        expected="present",
                        actual="missing",
                    )
                )
            elif not allow_empty and self._is_empty(value):
                errors.append(
                    ValidationError(
                        message=f"Required field '{field_path}' is empty",
                        field_name=field_path,
                        check_type="completeness",
                        expected="non-empty value",
                        actual="empty",
                    )
                )

        return ValidationResult(
            is_valid=len(errors) == 0,
            errors=errors,
            warnings=warnings,
            metadata={"checked_fields": required_fields},
        )

    def check_consistency(
        self,
        data: dict[str, Any],
        rules: Optional[dict[str, dict[str, Any]]] = None,
    ) -> ValidationResult:
        """
        Check numerical data consistency.

        Args:
            data: Dictionary to validate
            rules: Validation rules per field, e.g.:
                {
                    "confidence": {"min": 0.0, "max": 1.0},
                    "risk_level": {"min": 1, "max": 5, "type": "int"},
                    "voltage": {"min": 0, "max": 500000, "unit": "V"},
                }

        Returns:
            ValidationResult with any consistency errors
        """
        if rules is None:
            # Default rules for common grid autopilot fields
            rules = {
                "confidence": {"min": 0.0, "max": 1.0},
                "risk_level": {"min": 1, "max": 5},
                "priority": {"min": 1, "max": 5},
                "probability": {"min": 0.0, "max": 1.0},
                "score": {"min": 0.0, "max": 100.0},
            }

        errors = []
        warnings = []

        for field_name, rule in rules.items():
            value = self._get_nested_value(data, field_name)
            if value is None:
                continue  # Not present, skip (completeness check handles this)

            # Type check
            expected_type = rule.get("type")
            if expected_type == "int" and not isinstance(value, int):
                try:
                    value = int(value)
                except (ValueError, TypeError):
                    errors.append(
                        ValidationError(
                            message=f"Field '{field_name}' must be an integer",
                            field_name=field_name,
                            check_type="consistency",
                            expected="integer",
                            actual=type(value).__name__,
                        )
                    )
                    continue
            elif expected_type == "float" and not isinstance(value, (int, float)):
                errors.append(
                    ValidationError(
                        message=f"Field '{field_name}' must be a number",
                        field_name=field_name,
                        check_type="consistency",
                        expected="number",
                        actual=type(value).__name__,
                    )
                )
                continue

            # Range check
            min_val = rule.get("min")
            max_val = rule.get("max")

            if min_val is not None and value < min_val:
                errors.append(
                    ValidationError(
                        message=f"Field '{field_name}' below minimum",
                        field_name=field_name,
                        check_type="consistency",
                        expected=f">= {min_val}",
                        actual=value,
                    )
                )

            if max_val is not None and value > max_val:
                errors.append(
                    ValidationError(
                        message=f"Field '{field_name}' above maximum",
                        field_name=field_name,
                        check_type="consistency",
                        expected=f"<= {max_val}",
                        actual=value,
                    )
                )

        return ValidationResult(
            is_valid=len(errors) == 0,
            errors=errors,
            warnings=warnings,
            metadata={"checked_rules": list(rules.keys())},
        )

    def check_confidence(
        self,
        data: dict[str, Any],
        threshold: Optional[float] = None,
        confidence_field: str = "confidence",
    ) -> ValidationResult:
        """
        Check that confidence score meets threshold.

        Args:
            data: Dictionary containing confidence score
            threshold: Minimum confidence threshold (default: 0.7)
            confidence_field: Name of the confidence field

        Returns:
            ValidationResult with confidence check result
        """
        threshold = threshold or self.default_confidence_threshold
        errors = []
        warnings = []

        confidence = self._get_nested_value(data, confidence_field)

        if confidence is None:
            warnings.append(
                f"Confidence field '{confidence_field}' not found, cannot validate"
            )
            return ValidationResult(
                is_valid=True,  # Not a failure if field is missing
                errors=errors,
                warnings=warnings,
                metadata={"threshold": threshold, "actual": None},
            )

        try:
            confidence = float(confidence)
        except (ValueError, TypeError):
            errors.append(
                ValidationError(
                    message=f"Confidence field '{confidence_field}' must be numeric",
                    field_name=confidence_field,
                    check_type="confidence",
                    expected="numeric value",
                    actual=type(confidence).__name__,
                )
            )
            return ValidationResult(
                is_valid=False,
                errors=errors,
                warnings=warnings,
            )

        if confidence < threshold:
            errors.append(
                ValidationError(
                    message=f"Confidence {confidence:.2f} below threshold {threshold}",
                    field_name=confidence_field,
                    check_type="confidence",
                    expected=f">= {threshold}",
                    actual=confidence,
                )
            )

        return ValidationResult(
            is_valid=len(errors) == 0,
            errors=errors,
            warnings=warnings,
            metadata={"threshold": threshold, "actual": confidence},
        )

    def check_schema(
        self,
        data: dict[str, Any],
        schema: dict[str, Any],
    ) -> ValidationResult:
        """
        Validate against a JSON schema.

        Args:
            data: Dictionary to validate
            schema: JSON schema dictionary

        Returns:
            ValidationResult with schema validation errors
        """
        errors = []
        warnings = []

        if not HAS_JSONSCHEMA:
            warnings.append(
                "jsonschema not installed, schema validation skipped. "
                "Install with: pip install jsonschema"
            )
            return ValidationResult(
                is_valid=True,
                errors=errors,
                warnings=warnings,
            )

        try:
            jsonschema.validate(instance=data, schema=schema)
        except jsonschema.ValidationError as e:
            errors.append(
                ValidationError(
                    message=e.message,
                    field_name=".".join(str(p) for p in e.absolute_path),
                    check_type="schema",
                    expected=str(e.schema),
                    actual=e.instance,
                    details={"schema_path": list(e.absolute_schema_path)},
                )
            )
        except jsonschema.SchemaError as e:
            errors.append(
                ValidationError(
                    message=f"Invalid schema: {e.message}",
                    check_type="schema",
                    details={"schema_error": str(e)},
                )
            )

        return ValidationResult(
            is_valid=len(errors) == 0,
            errors=errors,
            warnings=warnings,
        )

    def validate(
        self,
        data: dict[str, Any],
        required_fields: Optional[list[str]] = None,
        result_type: Optional[str] = None,
        confidence_threshold: Optional[float] = None,
        consistency_rules: Optional[dict[str, dict[str, Any]]] = None,
        schema: Optional[dict[str, Any]] = None,
        custom_checks: Optional[list[Callable[[dict], ValidationResult]]] = None,
    ) -> ValidationResult:
        """
        Run all applicable validations on the data.

        Args:
            data: Dictionary to validate
            required_fields: List of required fields (overrides result_type defaults)
            result_type: Type of result for default required fields
            confidence_threshold: Minimum confidence threshold
            consistency_rules: Custom consistency rules
            schema: JSON schema for validation
            custom_checks: List of custom validation functions

        Returns:
            Combined ValidationResult from all checks
        """
        all_errors: list[ValidationError] = []
        all_warnings: list[str] = []
        all_metadata: dict[str, Any] = {}

        # Determine required fields
        if required_fields is None and result_type:
            required_fields = self.DEFAULT_REQUIRED_FIELDS.get(result_type, [])

        # Completeness check
        if required_fields:
            result = self.check_completeness(data, required_fields)
            all_errors.extend(result.errors)
            all_warnings.extend(result.warnings)
            all_metadata["completeness"] = result.metadata

        # Consistency check
        result = self.check_consistency(data, consistency_rules)
        all_errors.extend(result.errors)
        all_warnings.extend(result.warnings)
        all_metadata["consistency"] = result.metadata

        # Confidence check
        result = self.check_confidence(data, confidence_threshold)
        all_errors.extend(result.errors)
        all_warnings.extend(result.warnings)
        all_metadata["confidence"] = result.metadata

        # Schema check
        if schema:
            result = self.check_schema(data, schema)
            all_errors.extend(result.errors)
            all_warnings.extend(result.warnings)
            all_metadata["schema"] = {"validated": True}

        # Custom validators
        for field_name, validator_fn in self.custom_validators.items():
            value = self._get_nested_value(data, field_name)
            if value is not None:
                try:
                    if not validator_fn(value):
                        all_errors.append(
                            ValidationError(
                                message=f"Custom validation failed for '{field_name}'",
                                field_name=field_name,
                                check_type="custom",
                            )
                        )
                except Exception as e:
                    all_errors.append(
                        ValidationError(
                            message=f"Custom validator error for '{field_name}': {e}",
                            field_name=field_name,
                            check_type="custom",
                            details={"exception": str(e)},
                        )
                    )

        # Additional custom checks
        if custom_checks:
            for check_fn in custom_checks:
                try:
                    result = check_fn(data)
                    all_errors.extend(result.errors)
                    all_warnings.extend(result.warnings)
                except Exception as e:
                    all_warnings.append(f"Custom check failed with error: {e}")

        return ValidationResult(
            is_valid=len(all_errors) == 0,
            errors=all_errors,
            warnings=all_warnings,
            metadata=all_metadata,
        )

    def _get_nested_value(
        self,
        data: dict[str, Any],
        path: str,
    ) -> Optional[Any]:
        """Get a nested value using dot notation path."""
        keys = path.split(".")
        current = data

        for key in keys:
            if isinstance(current, dict):
                current = current.get(key)
            elif isinstance(current, list) and key.isdigit():
                idx = int(key)
                current = current[idx] if 0 <= idx < len(current) else None
            else:
                return None

            if current is None:
                return None

        return current

    def _is_empty(self, value: Any) -> bool:
        """Check if a value is considered empty."""
        if value is None:
            return True
        if isinstance(value, str):
            return len(value.strip()) == 0
        if isinstance(value, (list, dict)):
            return len(value) == 0
        return False
