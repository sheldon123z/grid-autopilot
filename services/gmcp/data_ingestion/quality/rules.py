"""Quality rules for data validation.

Defines and executes quality rules for ingested data.
"""

from collections.abc import Callable
from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


class QualityLevel(str, Enum):
    """Quality level classification."""

    GOOD = "good"
    ACCEPTABLE = "acceptable"
    POOR = "poor"
    INVALID = "invalid"


class QualityRule(BaseModel):
    """Quality rule definition."""

    rule_id: str = Field(description="Unique rule ID")
    name: str = Field(description="Rule name")
    description: str = Field(default="", description="Rule description")
    enabled: bool = Field(default=True, description="Whether rule is enabled")
    severity: str = Field(default="warning", description="Rule severity (info/warning/error)")
    params: dict[str, Any] = Field(default_factory=dict, description="Rule parameters")


class QualityRuleEngine:
    """Engine for executing quality rules."""

    def __init__(self):
        """Initialize the rule engine."""
        self._rules: dict[str, QualityRule] = {}
        self._rule_handlers: dict[str, Callable] = {}

        # Register default rules
        self._register_default_rules()

    def _register_default_rules(self) -> None:
        """Register default quality rules."""
        # Value range rule
        self.register_rule(
            QualityRule(
                rule_id="value_range",
                name="Value Range Check",
                description="Check if value is within acceptable range",
                params={"min": -1e9, "max": 1e9},
            ),
            self._check_value_range,
        )

        # Null check rule
        self.register_rule(
            QualityRule(
                rule_id="null_check",
                name="Null Check",
                description="Check for null/missing values",
            ),
            self._check_null,
        )

        # Timestamp rule
        self.register_rule(
            QualityRule(
                rule_id="timestamp_valid",
                name="Timestamp Validation",
                description="Check if timestamp is valid",
            ),
            self._check_timestamp,
        )

    def register_rule(
        self, rule: QualityRule, handler: Callable[[dict[str, Any], QualityRule], bool]
    ) -> None:
        """Register a quality rule.

        Args:
            rule: Quality rule definition
            handler: Function to execute the rule
        """
        self._rules[rule.rule_id] = rule
        self._rule_handlers[rule.rule_id] = handler

    def check(self, data: dict[str, Any]) -> tuple[QualityLevel, list[str]]:
        """Check data against all enabled rules.

        Args:
            data: Data to check

        Returns:
            Tuple of (quality level, list of violations)
        """
        violations = []

        for rule_id, rule in self._rules.items():
            if not rule.enabled:
                continue

            handler = self._rule_handlers.get(rule_id)
            if handler:
                try:
                    passed = handler(data, rule)
                    if not passed:
                        violations.append(f"{rule.name}: check failed")
                except Exception as e:
                    violations.append(f"{rule.name}: error - {str(e)}")

        # Determine quality level
        if not violations:
            return QualityLevel.GOOD, []
        elif len(violations) == 1:
            return QualityLevel.ACCEPTABLE, violations
        elif len(violations) <= 3:
            return QualityLevel.POOR, violations
        else:
            return QualityLevel.INVALID, violations

    def _check_value_range(self, data: dict[str, Any], rule: QualityRule) -> bool:
        """Check if value is within range."""
        value = data.get("value")
        if value is None:
            return True  # Handled by null check

        min_val = rule.params.get("min", float("-inf"))
        max_val = rule.params.get("max", float("inf"))
        return min_val <= value <= max_val

    def _check_null(self, data: dict[str, Any], rule: QualityRule) -> bool:
        """Check for null values."""
        return data.get("value") is not None

    def _check_timestamp(self, data: dict[str, Any], rule: QualityRule) -> bool:
        """Check if timestamp is valid."""
        timestamp = data.get("timestamp")
        return timestamp is not None
