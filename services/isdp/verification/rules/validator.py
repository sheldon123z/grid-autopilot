"""
Specialized validators for sequences and tickets.

Provides high-level validation for operation sequences and work tickets.
"""

import logging
from typing import Any, Optional

from ..models.rule import RuleSeverity, RuleType
from ..models.ticket import (FieldSuggestion, FieldType, FieldValidationResult,
                             OperationSequence, OperationStep, TicketField,
                             TicketValidation)
from ..models.violation import Violation, ViolationReport
from .engine import RuleEngine

logger = logging.getLogger(__name__)


class SequenceValidator:
    """Validates operation sequences against safety rules."""

    def __init__(self, engine: RuleEngine | None = None):
        """Initialize sequence validator.

        Args:
            engine: Rule engine to use. If None, creates new engine.
        """
        self.engine = engine or RuleEngine()

    def validate(
        self,
        sequence: OperationSequence,
        context: dict[str, Any] | None = None,
    ) -> ViolationReport:
        """Validate an operation sequence.

        Args:
            sequence: Operation sequence to validate
            context: Additional context (equipment_type, voltage_level)

        Returns:
            ViolationReport with all detected violations
        """
        violations = []
        context = context or {}

        # Check preconditions for each step
        for step in sequence.steps:
            step_violations = self._check_step_preconditions(step, sequence, context)
            violations.extend(step_violations)

        # Check ordering rules
        ordering_violations = self._check_ordering(sequence, context)
        violations.extend(ordering_violations)

        # Check safety interlocks
        interlock_violations = self._check_interlocks(sequence, context)
        violations.extend(interlock_violations)

        # Check isolation boundaries
        isolation_violations = self._check_isolation(sequence, context)
        violations.extend(isolation_violations)

        # Evaluate rules from engine
        engine_result = self.engine.evaluate(
            data=sequence.model_dump(),
            context=context,
            rule_types=[RuleType.SEQUENCE, RuleType.PRECONDITION, RuleType.INTERLOCK],
        )
        violations.extend(engine_result.violations)

        return ViolationReport(
            ticket_id=sequence.ticket_id,
            verification_type="sequence_validation",
            violations=violations,
            passed=not any(v.severity == RuleSeverity.CRITICAL for v in violations),
            metadata={"steps_checked": len(sequence.steps)},
        )

    def _check_step_preconditions(
        self,
        step: OperationStep,
        sequence: OperationSequence,
        context: dict[str, Any],
    ) -> list[Violation]:
        """Check preconditions for a single step."""
        violations = []

        for precondition in step.preconditions:
            # Check if precondition is satisfied by previous steps
            if not self._is_precondition_met(precondition, step, sequence):
                violations.append(
                    Violation(
                        rule_id=f"precondition_{step.step_number}",
                        rule_name="Step Precondition",
                        severity=RuleSeverity.CRITICAL,
                        message=f"Precondition not met for step {step.step_number}: {precondition}",
                        location=f"Step {step.step_number}",
                        suggestion=f"Ensure precondition '{precondition}' is satisfied before this step",
                    )
                )

        return violations

    def _is_precondition_met(
        self,
        precondition: str,
        step: OperationStep,
        sequence: OperationSequence,
    ) -> bool:
        """Check if a precondition is met by previous steps."""
        # Get all previous steps
        previous_steps = [s for s in sequence.steps if s.step_number < step.step_number]

        # Check if any previous step's postcondition satisfies this precondition
        for prev_step in previous_steps:
            if precondition in prev_step.postconditions:
                return True

            # Also check if the precondition matches a previous action
            if precondition.lower() in f"{prev_step.action} {prev_step.target}".lower():
                return True

        return False

    def _check_ordering(
        self,
        sequence: OperationSequence,
        context: dict[str, Any],
    ) -> list[Violation]:
        """Check operation ordering rules."""
        violations = []

        # Standard ordering rules
        ordering_rules = [
            ("open_breaker", "open_disconnector", "Breakers must be opened before disconnectors"),
            ("close_grounding_switch", "open_disconnector", "Grounding after isolation verified"),
            (
                "verify_deenergized",
                "close_grounding_switch",
                "Verify de-energized before grounding",
            ),
        ]

        for before_action, after_action, message in ordering_rules:
            before_steps = [s for s in sequence.steps if before_action in s.action.lower()]
            after_steps = [s for s in sequence.steps if after_action in s.action.lower()]

            for before_step in before_steps:
                for after_step in after_steps:
                    # Same equipment - check ordering
                    if self._same_equipment(before_step.target, after_step.target):
                        if before_step.step_number > after_step.step_number:
                            violations.append(
                                Violation(
                                    rule_id="ordering_violation",
                                    rule_name="Operation Ordering",
                                    severity=RuleSeverity.CRITICAL,
                                    message=message,
                                    location=f"Steps {after_step.step_number} and {before_step.step_number}",
                                    suggestion=f"Reorder: {before_action} before {after_action}",
                                )
                            )

        return violations

    def _same_equipment(self, target1: str, target2: str) -> bool:
        """Check if two targets refer to related equipment."""
        # Simple check - could be more sophisticated with equipment registry
        target1_parts = set(target1.replace("-", "_").split("_"))
        target2_parts = set(target2.replace("-", "_").split("_"))
        return bool(target1_parts.intersection(target2_parts))

    def _check_interlocks(
        self,
        sequence: OperationSequence,
        context: dict[str, Any],
    ) -> list[Violation]:
        """Check safety interlocks."""
        violations = []

        # Check for grounding without isolation
        has_grounding = any("ground" in s.action.lower() for s in sequence.steps)
        has_isolation = any(
            "isolat" in s.action.lower() or "open" in s.action.lower() for s in sequence.steps
        )

        if has_grounding and not has_isolation:
            violations.append(
                Violation(
                    rule_id="interlock_grounding",
                    rule_name="Grounding Interlock",
                    severity=RuleSeverity.CRITICAL,
                    message="Grounding operation without proper isolation",
                    suggestion="Add isolation steps before grounding",
                )
            )

        return violations

    def _check_isolation(
        self,
        sequence: OperationSequence,
        context: dict[str, Any],
    ) -> list[Violation]:
        """Check isolation boundaries."""
        violations = []

        # Check if isolation points are properly defined
        if not sequence.isolation_points and any(
            "work" in s.action.lower() for s in sequence.steps
        ):
            violations.append(
                Violation(
                    rule_id="isolation_boundary",
                    rule_name="Isolation Boundary",
                    severity=RuleSeverity.WARNING,
                    message="No isolation points defined for work operation",
                    suggestion="Define isolation boundaries before work begins",
                )
            )

        return violations


class TicketValidator:
    """Validates work tickets for completeness and parameter validity."""

    # Default field definitions for common ticket types
    TICKET_FIELDS = {
        "maintenance": [
            TicketField(
                name="device_id", label="Device ID", type=FieldType.DEVICE_REF, required=True
            ),
            TicketField(
                name="maintenance_type",
                label="Maintenance Type",
                type=FieldType.SELECT,
                required=True,
                options=["routine_inspection", "repair", "testing", "calibration"],
            ),
            TicketField(
                name="scheduled_start",
                label="Scheduled Start",
                type=FieldType.DATETIME,
                required=True,
            ),
            TicketField(
                name="scheduled_end", label="Scheduled End", type=FieldType.DATETIME, required=True
            ),
            TicketField(
                name="responsible_person",
                label="Responsible Person",
                type=FieldType.PERSONNEL,
                required=True,
            ),
            TicketField(
                name="safety_measures", label="Safety Measures", type=FieldType.TEXT, required=True
            ),
        ],
        "switching": [
            TicketField(
                name="operation_type",
                label="Operation Type",
                type=FieldType.SELECT,
                required=True,
                options=["outage", "restoration", "transfer", "emergency"],
            ),
            TicketField(
                name="equipment_list", label="Equipment List", type=FieldType.TEXT, required=True
            ),
            TicketField(
                name="switching_sequence",
                label="Switching Sequence",
                type=FieldType.TEXT,
                required=True,
            ),
            TicketField(
                name="safety_zone", label="Safety Zone", type=FieldType.TEXT, required=True
            ),
            TicketField(
                name="dispatcher", label="Dispatcher", type=FieldType.PERSONNEL, required=True
            ),
        ],
        "emergency": [
            TicketField(
                name="emergency_type",
                label="Emergency Type",
                type=FieldType.SELECT,
                required=True,
                options=["fault", "fire", "natural_disaster", "equipment_failure"],
            ),
            TicketField(
                name="affected_equipment",
                label="Affected Equipment",
                type=FieldType.TEXT,
                required=True,
            ),
            TicketField(
                name="immediate_actions",
                label="Immediate Actions",
                type=FieldType.TEXT,
                required=True,
            ),
            TicketField(
                name="on_scene_coordinator",
                label="On-Scene Coordinator",
                type=FieldType.PERSONNEL,
                required=True,
            ),
        ],
    }

    # Parameter ranges for anomaly detection
    PARAMETER_RANGES = {
        "voltage_kv": {"110kV": (100, 120), "220kV": (200, 240), "500kV": (475, 550)},
        "current_a": (0, 50000),
        "temperature_c": (-40, 200),
        "sf6_pressure_mpa": (0.3, 0.8),
    }

    def __init__(self, engine: RuleEngine | None = None):
        """Initialize ticket validator.

        Args:
            engine: Rule engine to use
        """
        self.engine = engine or RuleEngine()

    def validate(
        self,
        ticket: dict[str, Any],
        ticket_type: str,
        context: dict[str, Any] | None = None,
    ) -> TicketValidation:
        """Validate a ticket for completeness and validity.

        Args:
            ticket: Ticket data dictionary
            ticket_type: Type of ticket (maintenance, switching, emergency)
            context: Additional context

        Returns:
            TicketValidation with results and suggestions
        """
        context = context or {}
        ticket_id = ticket.get("id", ticket.get("ticket_id", "unknown"))

        # Get field definitions
        fields = self.TICKET_FIELDS.get(ticket_type, [])

        # Check for missing required fields
        missing_fields = self._check_missing_fields(ticket, fields)

        # Validate field values
        invalid_fields = self._validate_field_values(ticket, fields)

        # Detect anomalies
        anomalies = self._detect_anomalies(ticket, ticket_type, context)

        # Generate suggestions
        suggestions = self._generate_suggestions(ticket, fields, missing_fields, context)

        # Determine overall validity
        is_valid = len(missing_fields) == 0 and len(invalid_fields) == 0

        return TicketValidation(
            ticket_id=ticket_id,
            ticket_type=ticket_type,
            is_valid=is_valid,
            missing_fields=missing_fields,
            invalid_fields=invalid_fields,
            anomalies=anomalies,
            suggestions=suggestions,
        )

    def _check_missing_fields(
        self,
        ticket: dict[str, Any],
        fields: list[TicketField],
    ) -> list[str]:
        """Check for missing required fields."""
        missing = []
        for field in fields:
            if field.required:
                value = ticket.get(field.name)
                if value is None or value == "" or value == []:
                    missing.append(field.name)
        return missing

    def _validate_field_values(
        self,
        ticket: dict[str, Any],
        fields: list[TicketField],
    ) -> list[FieldValidationResult]:
        """Validate field values against field definitions."""
        invalid = []

        for field in fields:
            value = ticket.get(field.name)
            if value is None:
                continue

            # Check select field options
            if field.type == FieldType.SELECT and field.options:
                if value not in field.options:
                    invalid.append(
                        FieldValidationResult(
                            field_name=field.name,
                            is_valid=False,
                            current_value=value,
                            error_message=f"Invalid option: {value}. Valid options: {field.options}",
                        )
                    )

            # Check numeric ranges
            if field.type == FieldType.NUMBER:
                try:
                    num_value = float(value)
                    if field.min_value is not None and num_value < field.min_value:
                        invalid.append(
                            FieldValidationResult(
                                field_name=field.name,
                                is_valid=False,
                                current_value=value,
                                error_message=f"Value below minimum ({field.min_value})",
                            )
                        )
                    if field.max_value is not None and num_value > field.max_value:
                        invalid.append(
                            FieldValidationResult(
                                field_name=field.name,
                                is_valid=False,
                                current_value=value,
                                error_message=f"Value above maximum ({field.max_value})",
                            )
                        )
                except ValueError:
                    invalid.append(
                        FieldValidationResult(
                            field_name=field.name,
                            is_valid=False,
                            current_value=value,
                            error_message="Not a valid number",
                        )
                    )

            # Check regex validation
            if field.validation_regex:
                import re

                if not re.match(field.validation_regex, str(value)):
                    invalid.append(
                        FieldValidationResult(
                            field_name=field.name,
                            is_valid=False,
                            current_value=value,
                            error_message="Value does not match required format",
                        )
                    )

        return invalid

    def _detect_anomalies(
        self,
        ticket: dict[str, Any],
        ticket_type: str,
        context: dict[str, Any],
    ) -> list[str]:
        """Detect parameter anomalies."""
        anomalies = []

        # Check voltage level consistency
        voltage_level = context.get("voltage_level") or ticket.get("voltage_level")
        if voltage_level:
            voltage_param = ticket.get("voltage_kv")
            if voltage_param:
                expected_range = self.PARAMETER_RANGES["voltage_kv"].get(voltage_level)
                if expected_range:
                    try:
                        v = float(voltage_param)
                        if v < expected_range[0] or v > expected_range[1]:
                            anomalies.append(
                                f"Voltage {v}kV unusual for {voltage_level} equipment "
                                f"(expected {expected_range[0]}-{expected_range[1]}kV)"
                            )
                    except ValueError:
                        pass

        # Check for inconsistent equipment types
        device_id = ticket.get("device_id", "")
        equipment_type = ticket.get("equipment_type", "")
        if device_id and equipment_type:
            # Simple consistency check
            if "CB" in device_id.upper() and "transformer" in equipment_type.lower():
                anomalies.append("Device ID suggests breaker but equipment type is transformer")

        return anomalies

    def _generate_suggestions(
        self,
        ticket: dict[str, Any],
        fields: list[TicketField],
        missing_fields: list[str],
        context: dict[str, Any],
    ) -> list[FieldSuggestion]:
        """Generate field value suggestions."""
        suggestions = []

        for field_name in missing_fields:
            field = next((f for f in fields if f.name == field_name), None)
            if not field:
                continue

            suggestion = self._suggest_value(field, ticket, context)
            if suggestion:
                suggestions.append(suggestion)

        return suggestions

    def _suggest_value(
        self,
        field: TicketField,
        ticket: dict[str, Any],
        context: dict[str, Any],
    ) -> FieldSuggestion | None:
        """Generate a suggestion for a single field."""
        # Use default value if available
        if field.default_value is not None:
            return FieldSuggestion(
                field_name=field.name,
                suggested_value=field.default_value,
                confidence=0.8,
                source="default",
                explanation="Using default value",
            )

        # Use context if available
        if field.name in context:
            return FieldSuggestion(
                field_name=field.name,
                suggested_value=context[field.name],
                confidence=0.9,
                source="context",
                explanation="Value from operation context",
            )

        # For select fields, suggest most common option
        if field.type == FieldType.SELECT and field.options:
            return FieldSuggestion(
                field_name=field.name,
                suggested_value=field.options[0],
                confidence=0.5,
                source="template",
                alternatives=field.options[1:],
                explanation="Suggested from available options",
            )

        return None

    def auto_complete(
        self,
        ticket: dict[str, Any],
        ticket_type: str,
        context: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Auto-complete missing fields in a ticket.

        Args:
            ticket: Ticket data dictionary
            ticket_type: Type of ticket
            context: Additional context

        Returns:
            Updated ticket with auto-completed fields
        """
        validation = self.validate(ticket, ticket_type, context)
        completed_ticket = ticket.copy()

        for suggestion in validation.suggestions:
            if suggestion.confidence >= 0.7:
                completed_ticket[suggestion.field_name] = suggestion.suggested_value

        return completed_ticket
