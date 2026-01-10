"""
FastAPI router for verification endpoints.

Provides REST API for procedure validation, ticket verification, and regulation lookup.
"""

from typing import Any, Optional

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from ..models.ticket import OperationSequence, TicketValidation
from ..models.violation import ViolationReport
from ..rules.engine import RuleEngine
from ..rules.validator import SequenceValidator, TicketValidator
from ..rules.interpreter import LLMInterpreter, InterpretationResult

router = APIRouter(prefix="/api/v1/verification", tags=["verification"])

# Singleton instances
_rule_engine: Optional[RuleEngine] = None
_sequence_validator: Optional[SequenceValidator] = None
_ticket_validator: Optional[TicketValidator] = None
_interpreter: Optional[LLMInterpreter] = None


def get_rule_engine() -> RuleEngine:
    """Get or create rule engine singleton."""
    global _rule_engine
    if _rule_engine is None:
        _rule_engine = RuleEngine()
        _rule_engine.load_rules()
    return _rule_engine


def get_sequence_validator() -> SequenceValidator:
    """Get or create sequence validator singleton."""
    global _sequence_validator
    if _sequence_validator is None:
        _sequence_validator = SequenceValidator(get_rule_engine())
    return _sequence_validator


def get_ticket_validator() -> TicketValidator:
    """Get or create ticket validator singleton."""
    global _ticket_validator
    if _ticket_validator is None:
        _ticket_validator = TicketValidator(get_rule_engine())
    return _ticket_validator


def get_interpreter() -> LLMInterpreter:
    """Get or create LLM interpreter singleton."""
    global _interpreter
    if _interpreter is None:
        _interpreter = LLMInterpreter()
    return _interpreter


# Request/Response models
class ValidateSequenceRequest(BaseModel):
    """Request for sequence validation."""

    sequence: OperationSequence
    context: dict[str, Any] = Field(default_factory=dict)


class ValidateTicketRequest(BaseModel):
    """Request for ticket validation."""

    ticket: dict[str, Any]
    ticket_type: str = Field(..., description="Type of ticket (maintenance, switching, emergency)")
    context: dict[str, Any] = Field(default_factory=dict)


class AutoCompleteRequest(BaseModel):
    """Request for ticket auto-completion."""

    ticket: dict[str, Any]
    ticket_type: str
    context: dict[str, Any] = Field(default_factory=dict)


class InterpretRequest(BaseModel):
    """Request for regulation interpretation."""

    context: dict[str, Any]
    question: str
    regulations: list[dict[str, str]] = Field(default_factory=list)


class RegulationSearchRequest(BaseModel):
    """Request for regulation search."""

    query: str
    category: Optional[str] = None
    limit: int = Field(10, ge=1, le=100)


class RegulationResponse(BaseModel):
    """Response for regulation search."""

    id: str
    title: str
    text: str
    category: str
    version: str
    effective_date: str


# Endpoints
@router.post("/validate", response_model=dict)
async def validate_sequence(request: ValidateSequenceRequest) -> dict:
    """Validate an operation sequence against safety rules.

    Args:
        request: Validation request with sequence and context

    Returns:
        Validation result with any violations
    """
    validator = get_sequence_validator()
    result = validator.validate(request.sequence, request.context)
    return result.to_dict_for_api()


@router.post("/validate-ticket", response_model=dict)
async def validate_ticket(request: ValidateTicketRequest) -> dict:
    """Validate a work ticket for completeness and validity.

    Args:
        request: Validation request with ticket data

    Returns:
        Validation result with suggestions
    """
    validator = get_ticket_validator()
    result = validator.validate(
        request.ticket,
        request.ticket_type,
        request.context,
    )
    return result.model_dump()


@router.post("/auto-complete", response_model=dict)
async def auto_complete_ticket(request: AutoCompleteRequest) -> dict:
    """Auto-complete missing fields in a ticket.

    Args:
        request: Auto-complete request

    Returns:
        Completed ticket data
    """
    validator = get_ticket_validator()
    completed = validator.auto_complete(
        request.ticket,
        request.ticket_type,
        request.context,
    )
    return {
        "completed_ticket": completed,
        "fields_added": [k for k in completed if k not in request.ticket],
    }


@router.post("/interpret", response_model=InterpretationResult)
async def interpret_regulation(request: InterpretRequest) -> InterpretationResult:
    """Get LLM interpretation of regulations for a specific context.

    Args:
        request: Interpretation request

    Returns:
        Interpretation result with guidance
    """
    interpreter = get_interpreter()
    result = await interpreter.interpret(
        request.context,
        request.question,
        request.regulations,
    )
    return result


@router.get("/regulations", response_model=list[RegulationResponse])
async def search_regulations(
    query: str,
    category: Optional[str] = None,
    limit: int = 10,
) -> list[RegulationResponse]:
    """Search regulations by keyword.

    Args:
        query: Search query
        category: Optional category filter
        limit: Maximum results to return

    Returns:
        List of matching regulations
    """
    # TODO: Implement actual regulation database search
    # For now, return mock data
    return [
        RegulationResponse(
            id="REG-001",
            title="Switching Order Procedures",
            text="All switching orders must follow the five-step verification process...",
            category="switching",
            version="2.0",
            effective_date="2024-01-01",
        ),
        RegulationResponse(
            id="REG-002",
            title="Safety Zone Requirements",
            text="Work safety zones must be established before any maintenance...",
            category="safety",
            version="1.5",
            effective_date="2023-06-15",
        ),
    ]


@router.get("/rules")
async def list_rules(
    rule_type: Optional[str] = None,
    enabled_only: bool = True,
) -> dict:
    """List available verification rules.

    Args:
        rule_type: Optional filter by rule type
        enabled_only: Only return enabled rules

    Returns:
        List of rules
    """
    engine = get_rule_engine()
    rules = engine.rules

    if rule_type:
        from ..models.rule import RuleType
        try:
            type_enum = RuleType(rule_type)
            rules = [r for r in rules if r.type == type_enum]
        except ValueError:
            raise HTTPException(status_code=400, detail=f"Invalid rule type: {rule_type}")

    if enabled_only:
        rules = [r for r in rules if r.enabled]

    return {
        "count": len(rules),
        "rules": [
            {
                "id": r.id,
                "name": r.name,
                "type": r.type.value,
                "severity": r.severity.value,
                "enabled": r.enabled,
            }
            for r in rules
        ],
    }


@router.get("/health")
async def health_check() -> dict:
    """Health check endpoint."""
    engine = get_rule_engine()
    return {
        "status": "healthy",
        "rules_loaded": len(engine.rules),
    }
