"""
Rule schema for procedure verification.

Defines the structure of verification rules including conditions,
applicability, and actions.
"""

from datetime import datetime
from enum import Enum
from typing import Any, Optional

from pydantic import BaseModel, Field


class RuleType(str, Enum):
    """Type of verification rule."""

    SEQUENCE = "sequence"  # Operation ordering rules
    PRECONDITION = "precondition"  # Pre-conditions for operations
    INTERLOCK = "interlock"  # Safety interlock rules
    ISOLATION = "isolation"  # Isolation boundary rules
    PARAMETER = "parameter"  # Parameter range rules
    MANDATORY = "mandatory"  # Mandatory field/step rules


class RuleSeverity(str, Enum):
    """Severity level of rule violations."""

    CRITICAL = "critical"  # Must be resolved, blocks operation
    WARNING = "warning"  # Should be reviewed
    INFO = "info"  # Informational only


class RuleCondition(BaseModel):
    """A single condition in a rule."""

    field: str = Field(..., description="Field or attribute to check")
    operator: str = Field(
        ..., description="Comparison operator (eq, ne, gt, lt, in, contains, matches)"
    )
    value: Any = Field(..., description="Value to compare against")
    negate: bool = Field(False, description="Negate the condition result")


class RuleApplicability(BaseModel):
    """Conditions under which a rule applies."""

    equipment_types: list[str] = Field(
        default_factory=list, description="Applicable equipment types"
    )
    voltage_levels: list[str] = Field(
        default_factory=list, description="Applicable voltage levels (e.g., '220kV', '110kV')"
    )
    operation_types: list[str] = Field(
        default_factory=list, description="Applicable operation types"
    )
    conditions: list[RuleCondition] = Field(
        default_factory=list, description="Additional applicability conditions"
    )


class RuleAction(BaseModel):
    """Action to take when rule is violated."""

    type: str = Field(..., description="Action type (block, warn, suggest, escalate)")
    message: str = Field(..., description="Message to display")
    suggestion: Optional[str] = Field(None, description="Suggested corrective action")
    reference: Optional[str] = Field(None, description="Reference to regulation/standard")


class Rule(BaseModel):
    """A verification rule for procedure compliance."""

    id: str = Field(..., description="Unique rule identifier")
    name: str = Field(..., description="Human-readable rule name")
    description: str = Field("", description="Detailed rule description")
    type: RuleType = Field(..., description="Rule type")
    severity: RuleSeverity = Field(RuleSeverity.WARNING, description="Violation severity")
    conditions: list[RuleCondition] = Field(..., description="Conditions that trigger the rule")
    applicability: RuleApplicability = Field(
        default_factory=RuleApplicability, description="When the rule applies"
    )
    action: RuleAction = Field(..., description="Action on violation")
    regulation_ref: Optional[str] = Field(None, description="Reference to source regulation")
    version: str = Field("1.0", description="Rule version")
    enabled: bool = Field(True, description="Whether rule is active")
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

    def is_applicable(self, context: dict[str, Any]) -> bool:
        """Check if rule applies to given context.

        Args:
            context: Operation context with equipment_type, voltage_level, etc.

        Returns:
            True if rule applies
        """
        if not self.enabled:
            return False

        # Check equipment type
        if self.applicability.equipment_types:
            equipment_type = context.get("equipment_type", "")
            if equipment_type not in self.applicability.equipment_types:
                return False

        # Check voltage level
        if self.applicability.voltage_levels:
            voltage_level = context.get("voltage_level", "")
            if voltage_level not in self.applicability.voltage_levels:
                return False

        # Check operation type
        if self.applicability.operation_types:
            operation_type = context.get("operation_type", "")
            if operation_type not in self.applicability.operation_types:
                return False

        # Check additional conditions
        for condition in self.applicability.conditions:
            if not self._evaluate_condition(condition, context):
                return False

        return True

    def _evaluate_condition(self, condition: RuleCondition, context: dict[str, Any]) -> bool:
        """Evaluate a single condition against context."""
        field_value = context.get(condition.field)
        result = False

        if condition.operator == "eq":
            result = field_value == condition.value
        elif condition.operator == "ne":
            result = field_value != condition.value
        elif condition.operator == "gt":
            result = field_value is not None and field_value > condition.value
        elif condition.operator == "lt":
            result = field_value is not None and field_value < condition.value
        elif condition.operator == "gte":
            result = field_value is not None and field_value >= condition.value
        elif condition.operator == "lte":
            result = field_value is not None and field_value <= condition.value
        elif condition.operator == "in":
            result = field_value in condition.value
        elif condition.operator == "contains":
            result = condition.value in (field_value or "")
        elif condition.operator == "matches":
            import re

            result = bool(re.match(condition.value, str(field_value or "")))
        elif condition.operator == "exists":
            result = field_value is not None

        return not result if condition.negate else result

    class Config:
        json_encoders = {datetime: lambda v: v.isoformat()}
