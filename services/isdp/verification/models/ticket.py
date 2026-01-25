"""
Ticket models for verification and auto-completion.

Defines ticket structure, field validation, and suggestion models.
"""

from datetime import datetime
from enum import Enum
from typing import Any, Optional

from pydantic import BaseModel, Field


class FieldType(str, Enum):
    """Type of ticket field."""

    TEXT = "text"
    NUMBER = "number"
    DATE = "date"
    DATETIME = "datetime"
    SELECT = "select"
    MULTI_SELECT = "multi_select"
    DEVICE_REF = "device_ref"
    PERSONNEL = "personnel"


class TicketField(BaseModel):
    """Definition of a ticket field."""

    name: str = Field(..., description="Field name/key")
    label: str = Field(..., description="Display label")
    type: FieldType = Field(FieldType.TEXT, description="Field type")
    required: bool = Field(False, description="Whether field is required")
    options: list[str] = Field(default_factory=list, description="Options for select fields")
    validation_regex: Optional[str] = Field(None, description="Regex for validation")
    min_value: Optional[float] = Field(None, description="Minimum value for numbers")
    max_value: Optional[float] = Field(None, description="Maximum value for numbers")
    default_value: Optional[Any] = Field(None, description="Default value")
    depends_on: Optional[str] = Field(None, description="Field this depends on")


class FieldSuggestion(BaseModel):
    """Suggested value for a ticket field."""

    field_name: str = Field(..., description="Name of the field")
    suggested_value: Any = Field(..., description="Suggested value")
    confidence: float = Field(..., ge=0.0, le=1.0, description="Confidence in suggestion")
    source: str = Field(
        ..., description="Source of suggestion (template, history, device_registry)"
    )
    alternatives: list[Any] = Field(default_factory=list, description="Alternative values")
    explanation: Optional[str] = Field(None, description="Why this value was suggested")


class FieldValidationResult(BaseModel):
    """Result of validating a single field."""

    field_name: str = Field(..., description="Name of the field")
    is_valid: bool = Field(..., description="Whether field value is valid")
    current_value: Optional[Any] = Field(None, description="Current field value")
    error_message: Optional[str] = Field(None, description="Error message if invalid")
    suggestion: Optional[FieldSuggestion] = Field(
        None, description="Suggested correction if invalid"
    )


class TicketValidation(BaseModel):
    """Complete ticket validation result."""

    ticket_id: str = Field(..., description="ID of the ticket")
    ticket_type: str = Field(..., description="Type of ticket (maintenance, switching, emergency)")
    is_valid: bool = Field(..., description="Whether ticket is valid overall")
    missing_fields: list[str] = Field(
        default_factory=list, description="Required fields that are missing"
    )
    invalid_fields: list[FieldValidationResult] = Field(
        default_factory=list, description="Fields with invalid values"
    )
    anomalies: list[str] = Field(default_factory=list, description="Detected anomalies")
    suggestions: list[FieldSuggestion] = Field(
        default_factory=list, description="Suggested field values"
    )
    validated_at: datetime = Field(default_factory=datetime.utcnow)

    def get_auto_complete_payload(self) -> dict[str, Any]:
        """Get payload for auto-completing the ticket."""
        payload = {}
        for suggestion in self.suggestions:
            if suggestion.confidence >= 0.7:  # Only include high-confidence suggestions
                payload[suggestion.field_name] = suggestion.suggested_value
        return payload


class OperationStep(BaseModel):
    """A single step in an operation sequence."""

    step_number: int = Field(..., description="Step sequence number")
    action: str = Field(..., description="Action to perform (open, close, verify)")
    target: str = Field(..., description="Target device/equipment")
    parameters: dict[str, Any] = Field(default_factory=dict, description="Action parameters")
    preconditions: list[str] = Field(default_factory=list, description="Required preconditions")
    postconditions: list[str] = Field(default_factory=list, description="Expected postconditions")
    safety_notes: list[str] = Field(default_factory=list, description="Safety notes")
    executed: bool = Field(False, description="Whether step has been executed")


class OperationSequence(BaseModel):
    """A complete operation sequence for a ticket."""

    ticket_id: str = Field(..., description="Associated ticket ID")
    operation_type: str = Field(..., description="Type of operation")
    steps: list[OperationStep] = Field(default_factory=list, description="Ordered operation steps")
    equipment_involved: list[str] = Field(
        default_factory=list, description="All equipment involved"
    )
    isolation_points: list[str] = Field(default_factory=list, description="Isolation points")
    grounding_points: list[str] = Field(default_factory=list, description="Grounding points")
    safety_zone: Optional[str] = Field(None, description="Defined safety zone")
    created_at: datetime = Field(default_factory=datetime.utcnow)

    def get_step(self, step_number: int) -> Optional[OperationStep]:
        """Get a specific step by number."""
        for step in self.steps:
            if step.step_number == step_number:
                return step
        return None

    def get_pending_steps(self) -> list[OperationStep]:
        """Get steps that haven't been executed."""
        return [s for s in self.steps if not s.executed]
