"""
Rule evaluation engine.

Core engine for evaluating verification rules against operation data.
"""

import logging
from typing import Any, Optional

from ..models.rule import Rule, RuleCondition, RuleSeverity, RuleType
from ..models.violation import Violation, ViolationReport
from .parser import RuleParser

logger = logging.getLogger(__name__)


class RuleEngine:
    """Engine for evaluating verification rules."""

    def __init__(self, parser: Optional[RuleParser] = None):
        """Initialize rule engine.

        Args:
            parser: Rule parser with loaded rules. If None, creates new parser.
        """
        self.parser = parser or RuleParser()
        self._conflict_cache: dict[tuple[str, str], bool] = {}

    def load_rules(self) -> int:
        """Load rules from disk.

        Returns:
            Number of rules loaded
        """
        rules = self.parser.load_all()
        return len(rules)

    @property
    def rules(self) -> list[Rule]:
        """Get all loaded rules."""
        return self.parser.rules

    def evaluate(
        self,
        data: dict[str, Any],
        context: dict[str, Any],
        rule_types: Optional[list[RuleType]] = None,
    ) -> ViolationReport:
        """Evaluate all applicable rules against data.

        Args:
            data: Data to verify (ticket, sequence, etc.)
            context: Context for rule applicability (equipment_type, voltage_level)
            rule_types: Optional filter for rule types to evaluate

        Returns:
            ViolationReport with all detected violations
        """
        violations = []

        for rule in self.rules:
            # Filter by type if specified
            if rule_types and rule.type not in rule_types:
                continue

            # Check if rule applies to this context
            if not rule.is_applicable(context):
                continue

            # Evaluate rule conditions
            violation = self._evaluate_rule(rule, data, context)
            if violation:
                violations.append(violation)

        return ViolationReport(
            verification_type="rule_engine",
            violations=violations,
            passed=not any(v.severity == RuleSeverity.CRITICAL for v in violations),
            metadata={"rules_evaluated": len(self.rules), "context": context},
        )

    def _evaluate_rule(
        self,
        rule: Rule,
        data: dict[str, Any],
        context: dict[str, Any],
    ) -> Optional[Violation]:
        """Evaluate a single rule.

        Args:
            rule: Rule to evaluate
            data: Data to check
            context: Evaluation context

        Returns:
            Violation if rule is violated, None otherwise
        """
        # Merge data and context for condition evaluation
        eval_data = {**context, **data}

        # All conditions must be true for rule to be satisfied
        # If any condition fails, it's a violation
        all_conditions_met = True
        failed_condition = None

        for condition in rule.conditions:
            if not self._evaluate_condition(condition, eval_data):
                all_conditions_met = False
                failed_condition = condition
                break

        # Rule is violated if conditions are NOT met
        # (conditions define what MUST be true)
        if not all_conditions_met:
            return Violation(
                rule_id=rule.id,
                rule_name=rule.name,
                severity=rule.severity,
                message=rule.action.message,
                location=self._get_location(failed_condition, data) if failed_condition else None,
                context={
                    "failed_condition": failed_condition.model_dump() if failed_condition else None
                },
                suggestion=rule.action.suggestion,
                regulation_ref=rule.regulation_ref,
            )

        return None

    def _evaluate_condition(
        self,
        condition: RuleCondition,
        data: dict[str, Any],
    ) -> bool:
        """Evaluate a single condition.

        Args:
            condition: Condition to evaluate
            data: Data to check against

        Returns:
            True if condition is satisfied
        """
        # Support nested field access with dot notation
        value = self._get_nested_value(data, condition.field)
        result = False

        try:
            if condition.operator == "eq":
                result = value == condition.value
            elif condition.operator == "ne":
                result = value != condition.value
            elif condition.operator == "gt":
                result = value is not None and float(value) > float(condition.value)
            elif condition.operator == "lt":
                result = value is not None and float(value) < float(condition.value)
            elif condition.operator == "gte":
                result = value is not None and float(value) >= float(condition.value)
            elif condition.operator == "lte":
                result = value is not None and float(value) <= float(condition.value)
            elif condition.operator == "in":
                result = value in condition.value
            elif condition.operator == "not_in":
                result = value not in condition.value
            elif condition.operator == "contains":
                result = condition.value in (value or "")
            elif condition.operator == "not_contains":
                result = condition.value not in (value or "")
            elif condition.operator == "starts_with":
                result = str(value or "").startswith(condition.value)
            elif condition.operator == "ends_with":
                result = str(value or "").endswith(condition.value)
            elif condition.operator == "matches":
                import re

                result = bool(re.match(condition.value, str(value or "")))
            elif condition.operator == "exists":
                result = value is not None
            elif condition.operator == "not_exists":
                result = value is None
            elif condition.operator == "is_empty":
                result = value is None or value == "" or value == []
            elif condition.operator == "is_not_empty":
                result = value is not None and value != "" and value != []
            elif condition.operator == "before":
                # For sequence ordering: value should come before condition.value
                result = self._check_before(value, condition.value, data)
            elif condition.operator == "after":
                # For sequence ordering: value should come after condition.value
                result = self._check_after(value, condition.value, data)
            else:
                logger.warning(f"Unknown operator: {condition.operator}")
                result = False
        except (ValueError, TypeError) as e:
            logger.debug(f"Condition evaluation error: {e}")
            result = False

        return not result if condition.negate else result

    def _get_nested_value(self, data: dict[str, Any], field: str) -> Any:
        """Get value from nested dictionary using dot notation.

        Args:
            data: Data dictionary
            field: Field path like "step.action" or "equipment.voltage"

        Returns:
            Field value or None if not found
        """
        parts = field.split(".")
        value = data

        for part in parts:
            if isinstance(value, dict):
                value = value.get(part)
            elif isinstance(value, list) and part.isdigit():
                idx = int(part)
                value = value[idx] if 0 <= idx < len(value) else None
            else:
                return None

        return value

    def _get_location(self, condition: RuleCondition, data: dict[str, Any]) -> Optional[str]:
        """Get location string for a condition failure."""
        field = condition.field

        # Try to extract step number if present
        if "step" in field.lower() or "steps" in data:
            steps = data.get("steps", [])
            for i, step in enumerate(steps):
                if isinstance(step, dict):
                    if (
                        condition.field in step
                        or self._get_nested_value(step, condition.field) is not None
                    ):
                        return f"Step {i + 1}"

        return f"Field: {field}"

    def _check_before(self, value: Any, target: Any, data: dict[str, Any]) -> bool:
        """Check if value comes before target in a sequence."""
        steps = data.get("steps", [])
        value_idx = -1
        target_idx = -1

        for i, step in enumerate(steps):
            if isinstance(step, dict):
                step_action = step.get("action", "")
                step_target = step.get("target", "")
                step_id = f"{step_action}_{step_target}"

                if step_id == value or step_action == value:
                    value_idx = i
                if step_id == target or step_action == target:
                    target_idx = i

        return value_idx != -1 and target_idx != -1 and value_idx < target_idx

    def _check_after(self, value: Any, target: Any, data: dict[str, Any]) -> bool:
        """Check if value comes after target in a sequence."""
        return self._check_before(target, value, data)

    def check_conflicts(self) -> list[tuple[str, str, str]]:
        """Check for conflicting rules.

        Returns:
            List of (rule1_id, rule2_id, conflict_description) tuples
        """
        conflicts = []

        rules = self.rules
        for i, rule1 in enumerate(rules):
            for rule2 in rules[i + 1 :]:
                conflict = self._detect_conflict(rule1, rule2)
                if conflict:
                    conflicts.append((rule1.id, rule2.id, conflict))

        return conflicts

    def _detect_conflict(self, rule1: Rule, rule2: Rule) -> Optional[str]:
        """Detect if two rules conflict.

        Args:
            rule1: First rule
            rule2: Second rule

        Returns:
            Conflict description or None
        """
        # Check cache
        cache_key = (rule1.id, rule2.id)
        if cache_key in self._conflict_cache:
            return None

        # Rules conflict if they have overlapping applicability but contradicting conditions
        # This is a simplified check - full conflict detection would be more complex

        # Check if rules have the same type and overlapping applicability
        if rule1.type != rule2.type:
            self._conflict_cache[cache_key] = False
            return None

        # Check for direct contradictions in conditions
        for c1 in rule1.conditions:
            for c2 in rule2.conditions:
                if c1.field == c2.field:
                    # Check for contradicting operators
                    if c1.operator == "eq" and c2.operator == "ne" and c1.value == c2.value:
                        return f"Contradicting conditions on field '{c1.field}'"
                    if c1.operator == "gt" and c2.operator == "lte" and c1.value >= c2.value:
                        return f"Overlapping range conditions on field '{c1.field}'"

        self._conflict_cache[cache_key] = False
        return None
