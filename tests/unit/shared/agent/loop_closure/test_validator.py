# -*- coding: utf-8 -*-
"""
Unit tests for ResultValidator.

Tests cover:
- Completeness checks (required fields)
- Consistency checks (numerical ranges)
- Confidence threshold checks
- JSON schema validation
- Combined validation
"""

import pytest
import sys
from pathlib import Path

# Add shared module path
sys.path.insert(0, str((Path(__file__).parents[6] / "shared").resolve()))

from agent.loop_closure.validator import (
    ResultValidator,
    ValidationError,
    ValidationResult,
)


class TestCompletenessCheck:
    """Tests for check_completeness method."""

    @pytest.fixture
    def validator(self):
        return ResultValidator()

    def test_all_fields_present(self, validator):
        """Should pass when all required fields are present."""
        data = {"name": "test", "value": 123, "active": True}
        result = validator.check_completeness(data, ["name", "value", "active"])

        assert result.is_valid
        assert len(result.errors) == 0

    def test_missing_field(self, validator):
        """Should fail when required field is missing."""
        data = {"name": "test"}
        result = validator.check_completeness(data, ["name", "value"])

        assert not result.is_valid
        assert len(result.errors) == 1
        assert result.errors[0].field == "value"
        assert result.errors[0].check_type == "completeness"

    def test_empty_string_field(self, validator):
        """Should fail for empty strings by default."""
        data = {"name": "", "value": 123}
        result = validator.check_completeness(data, ["name", "value"])

        assert not result.is_valid
        assert result.errors[0].field == "name"

    def test_empty_string_allowed(self, validator):
        """Should pass for empty strings when allow_empty=True."""
        data = {"name": "", "value": 123}
        result = validator.check_completeness(
            data, ["name", "value"], allow_empty=True
        )

        assert result.is_valid

    def test_nested_field_dot_notation(self, validator):
        """Should support dot notation for nested fields."""
        data = {
            "result": {
                "confidence": 0.9,
                "data": {"items": [1, 2, 3]},
            }
        }
        result = validator.check_completeness(
            data, ["result.confidence", "result.data.items"]
        )

        assert result.is_valid

    def test_nested_field_missing(self, validator):
        """Should fail for missing nested fields."""
        data = {"result": {"confidence": 0.9}}
        result = validator.check_completeness(data, ["result.data.items"])

        assert not result.is_valid
        assert result.errors[0].field == "result.data.items"


class TestConsistencyCheck:
    """Tests for check_consistency method."""

    @pytest.fixture
    def validator(self):
        return ResultValidator()

    def test_value_in_range(self, validator):
        """Should pass when value is within range."""
        data = {"confidence": 0.85}
        result = validator.check_consistency(
            data, {"confidence": {"min": 0.0, "max": 1.0}}
        )

        assert result.is_valid

    def test_value_below_minimum(self, validator):
        """Should fail when value is below minimum."""
        data = {"confidence": -0.1}
        result = validator.check_consistency(
            data, {"confidence": {"min": 0.0, "max": 1.0}}
        )

        assert not result.is_valid
        assert result.errors[0].field == "confidence"
        assert "below minimum" in result.errors[0].message

    def test_value_above_maximum(self, validator):
        """Should fail when value is above maximum."""
        data = {"risk_level": 10}
        result = validator.check_consistency(
            data, {"risk_level": {"min": 1, "max": 5}}
        )

        assert not result.is_valid
        assert result.errors[0].field == "risk_level"
        assert "above maximum" in result.errors[0].message

    def test_type_check_integer(self, validator):
        """Should validate integer type."""
        data = {"count": "not a number"}
        result = validator.check_consistency(
            data, {"count": {"type": "int", "min": 0}}
        )

        assert not result.is_valid
        assert "integer" in result.errors[0].message

    def test_missing_field_skipped(self, validator):
        """Should skip validation for missing fields."""
        data = {}
        result = validator.check_consistency(
            data, {"confidence": {"min": 0.0, "max": 1.0}}
        )

        # Missing field is not a consistency error (completeness handles that)
        assert result.is_valid

    def test_default_rules(self, validator):
        """Should use default rules when none provided."""
        data = {
            "confidence": 0.5,
            "risk_level": 3,
            "probability": 1.5,  # Out of range
        }
        result = validator.check_consistency(data)

        assert not result.is_valid
        assert any(e.field == "probability" for e in result.errors)


class TestConfidenceCheck:
    """Tests for check_confidence method."""

    @pytest.fixture
    def validator(self):
        return ResultValidator(default_confidence_threshold=0.7)

    def test_confidence_above_threshold(self, validator):
        """Should pass when confidence is above threshold."""
        data = {"confidence": 0.8}
        result = validator.check_confidence(data, threshold=0.7)

        assert result.is_valid
        assert result.metadata["actual"] == 0.8

    def test_confidence_below_threshold(self, validator):
        """Should fail when confidence is below threshold."""
        data = {"confidence": 0.5}
        result = validator.check_confidence(data, threshold=0.7)

        assert not result.is_valid
        assert len(result.errors) == 1
        assert "below threshold" in result.errors[0].message

    def test_uses_default_threshold(self, validator):
        """Should use default threshold when not specified."""
        data = {"confidence": 0.6}
        result = validator.check_confidence(data)

        assert not result.is_valid  # 0.6 < 0.7 default

    def test_custom_confidence_field(self, validator):
        """Should support custom confidence field name."""
        data = {"reliability_score": 0.9}
        result = validator.check_confidence(
            data, threshold=0.7, confidence_field="reliability_score"
        )

        assert result.is_valid

    def test_missing_confidence_is_warning(self, validator):
        """Should warn but not fail when confidence field is missing."""
        data = {}
        result = validator.check_confidence(data)

        assert result.is_valid
        assert len(result.warnings) > 0


class TestSchemaCheck:
    """Tests for check_schema method."""

    @pytest.fixture
    def validator(self):
        return ResultValidator()

    def test_valid_schema(self, validator):
        """Should pass when data matches schema."""
        schema = {
            "type": "object",
            "properties": {
                "name": {"type": "string"},
                "count": {"type": "integer"},
            },
            "required": ["name"],
        }
        data = {"name": "test", "count": 5}
        result = validator.check_schema(data, schema)

        assert result.is_valid

    def test_invalid_schema_type(self, validator):
        """Should fail when type doesn't match schema."""
        schema = {
            "type": "object",
            "properties": {
                "count": {"type": "integer"},
            },
        }
        data = {"count": "not an integer"}
        result = validator.check_schema(data, schema)

        assert not result.is_valid

    def test_missing_required_property(self, validator):
        """Should fail when required property is missing."""
        schema = {
            "type": "object",
            "required": ["name", "value"],
            "properties": {
                "name": {"type": "string"},
                "value": {"type": "number"},
            },
        }
        data = {"name": "test"}
        result = validator.check_schema(data, schema)

        assert not result.is_valid


class TestCombinedValidation:
    """Tests for validate method combining all checks."""

    @pytest.fixture
    def validator(self):
        return ResultValidator(default_confidence_threshold=0.7)

    def test_all_checks_pass(self, validator):
        """Should pass when all checks pass."""
        data = {
            "summary": "Analysis complete",
            "findings": ["Item 1", "Item 2"],
            "confidence": 0.85,
        }
        result = validator.validate(
            data,
            result_type="research",  # Uses DEFAULT_REQUIRED_FIELDS
            confidence_threshold=0.7,
        )

        # Note: "sources" is also required for research but missing
        # This test shows partial validation
        assert not result.is_valid  # sources is missing

    def test_custom_required_fields(self, validator):
        """Should use custom required fields over defaults."""
        data = {
            "answer": "The result is 42",
            "confidence": 0.9,
        }
        result = validator.validate(
            data,
            required_fields=["answer", "confidence"],
        )

        assert result.is_valid

    def test_collects_all_errors(self, validator):
        """Should collect errors from all checks."""
        data = {
            "confidence": 0.3,  # Below threshold
            "risk_level": 10,  # Out of range
            # Missing required 'summary'
        }
        result = validator.validate(
            data,
            required_fields=["summary"],
            consistency_rules={"risk_level": {"min": 1, "max": 5}},
            confidence_threshold=0.7,
        )

        assert not result.is_valid
        assert len(result.errors) >= 3  # At least 3 errors

    def test_custom_validators(self):
        """Should run custom validators."""

        def is_valid_equipment(value):
            return value.startswith("EQ-")

        validator = ResultValidator(
            custom_validators={"equipment_id": is_valid_equipment}
        )

        data = {"equipment_id": "INVALID"}
        result = validator.validate(data)

        assert not result.is_valid
        assert any(e.check_type == "custom" for e in result.errors)


class TestValidationError:
    """Tests for ValidationError dataclass."""

    def test_str_representation(self):
        """Should format error message nicely."""
        error = ValidationError(
            message="Value out of range",
            field_name="confidence",
            check_type="consistency",
            expected=">= 0.7",
            actual=0.5,
        )

        error_str = str(error)
        assert "Value out of range" in error_str
        assert "confidence" in error_str
        assert ">= 0.7" in error_str
        assert "0.5" in error_str
