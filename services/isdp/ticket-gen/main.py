"""
ISDP Ticket Generation Service - Main Entry Point.

This service handles the generation and validation of operation tickets,
work tickets, and switching orders for the power grid dispatch system.

Features:
- Operation ticket (操作票) generation
- Work ticket (工作票) generation
- Switching order (倒闸操作票) generation
- Template management and rendering
- Ticket validation against safety rules
"""

import signal
from contextlib import asynccontextmanager
from datetime import datetime
from typing import Any, AsyncGenerator, Optional

import uvicorn
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from config import ServiceSettings, get_settings
from ticket_generator import (
    OperationStep,
    SafetyMeasure,
    Ticket,
    TicketGenerator,
    TicketStatus,
    TicketType,
)
from validator import TicketValidator, ValidationResult, ValidationSeverity
from verification_client import VerificationClient


# =============================================================================
# Request/Response Models
# =============================================================================


class HealthResponse(BaseModel):
    """Health check response."""
    status: str = Field(..., description="Service health status")
    timestamp: str = Field(..., description="Current timestamp")
    version: str = Field(default="1.0.0", description="Service version")
    uptime_seconds: float = Field(default=0.0, description="Service uptime")


class TemplateInfo(BaseModel):
    """Template information."""
    ticket_type: str = Field(..., description="Ticket type")
    template_name: str = Field(..., description="Template name")
    template_name_en: Optional[str] = Field(default=None, description="English name")
    version: str = Field(..., description="Template version")
    category: str = Field(..., description="Template category")
    description: str = Field(default="", description="Template description")
    regulations: list[str] = Field(default_factory=list, description="Related regulations")


class TemplateListResponse(BaseModel):
    """Response for template listing."""
    templates: list[TemplateInfo] = Field(..., description="Available templates")
    total: int = Field(..., description="Total number of templates")


class TemplateFieldInfo(BaseModel):
    """Template field information."""
    name: str = Field(..., description="Field name")
    label: str = Field(..., description="Field label")
    label_en: Optional[str] = Field(default=None, description="English label")
    field_type: str = Field(..., description="Field type")
    required: bool = Field(default=False, description="Is required")
    default_value: Optional[Any] = Field(default=None, description="Default value")
    help_text: Optional[str] = Field(default=None, description="Help text")


class TemplateSectionInfo(BaseModel):
    """Template section information."""
    name: str = Field(..., description="Section name")
    title: str = Field(..., description="Section title")
    title_en: Optional[str] = Field(default=None, description="English title")
    fields: list[TemplateFieldInfo] = Field(..., description="Section fields")


class TemplateDetailResponse(BaseModel):
    """Detailed template response."""
    ticket_type: str = Field(..., description="Ticket type")
    metadata: dict[str, Any] = Field(..., description="Template metadata")
    sections: list[TemplateSectionInfo] = Field(..., description="Template sections")


class StepInput(BaseModel):
    """Input for operation step."""
    content: str = Field(..., min_length=1, description="Step content")
    expected_result: Optional[str] = Field(default=None, description="Expected result")
    is_key_step: bool = Field(default=False, description="Is key step")
    requires_verification: bool = Field(default=False, description="Requires verification")


class SafetyMeasureInput(BaseModel):
    """Input for safety measure."""
    measure_type: str = Field(..., description="Measure type")
    description: str = Field(..., description="Measure description")
    equipment_id: Optional[str] = Field(default=None, description="Related equipment")
    location: Optional[str] = Field(default=None, description="Location")


class GenerateTicketRequest(BaseModel):
    """Request to generate a ticket."""
    ticket_type: TicketType = Field(..., description="Type of ticket to generate")
    title: str = Field(..., min_length=5, max_length=200, description="Ticket title")

    # Time information
    effective_time: Optional[datetime] = Field(default=None, description="Effective time")
    expiry_time: Optional[datetime] = Field(default=None, description="Expiry time")
    scheduled_start: Optional[datetime] = Field(default=None, description="Scheduled start")
    scheduled_end: Optional[datetime] = Field(default=None, description="Scheduled end")

    # Personnel
    operator_name: str = Field(..., description="Operator name")
    operator_id: Optional[str] = Field(default=None, description="Operator ID")
    supervisor_name: str = Field(..., description="Supervisor name")
    supervisor_id: Optional[str] = Field(default=None, description="Supervisor ID")
    dispatcher_name: Optional[str] = Field(default=None, description="Dispatcher name")
    work_leader_name: Optional[str] = Field(default=None, description="Work leader name")
    team_members: Optional[list[str]] = Field(default=None, description="Team members")

    # Equipment
    equipment_name: str = Field(..., description="Equipment name")
    equipment_id: Optional[str] = Field(default=None, description="Equipment ID")
    voltage_level: Optional[str] = Field(default=None, description="Voltage level")
    substation: Optional[str] = Field(default=None, description="Substation")
    bay: Optional[str] = Field(default=None, description="Bay")

    # Operation details
    operation_type: Optional[str] = Field(default=None, description="Operation type")
    operation_purpose: Optional[str] = Field(default=None, description="Operation purpose")
    work_content: Optional[str] = Field(default=None, description="Work content")
    risk_level: Optional[str] = Field(default=None, description="Risk level")
    dispatch_order_number: Optional[str] = Field(default=None, description="Dispatch order number")

    # Steps and measures
    steps: list[StepInput] = Field(default_factory=list, description="Operation steps")
    safety_measures: list[SafetyMeasureInput] = Field(
        default_factory=list, description="Safety measures"
    )

    # Additional
    related_tickets: list[str] = Field(default_factory=list, description="Related ticket IDs")
    metadata: dict[str, Any] = Field(default_factory=dict, description="Additional metadata")


class GenerateTicketResponse(BaseModel):
    """Response for ticket generation."""
    success: bool = Field(..., description="Whether generation succeeded")
    ticket: Optional[Ticket] = Field(default=None, description="Generated ticket")
    rendered: Optional[str] = Field(default=None, description="Rendered ticket text")
    validation: Optional[ValidationResult] = Field(default=None, description="Validation result")
    external_verification: Optional[dict[str, Any]] = Field(
        default=None,
        description="Optional verification service result",
    )
    message: str = Field(default="", description="Status message")


class ValidateTicketRequest(BaseModel):
    """Request to validate a ticket."""
    ticket: Ticket = Field(..., description="Ticket to validate")
    rules: Optional[list[str]] = Field(default=None, description="Specific rules to run")


class ValidateDataRequest(BaseModel):
    """Request to validate ticket data before generation."""
    ticket_type: TicketType = Field(..., description="Type of ticket")
    data: dict[str, Any] = Field(..., description="Ticket data to validate")


class ValidationResponse(BaseModel):
    """Response for validation requests."""
    is_valid: bool = Field(..., description="Whether validation passed")
    result: ValidationResult = Field(..., description="Validation result")
    summary: dict[str, Any] = Field(..., description="Validation summary")
    external_verification: Optional[dict[str, Any]] = Field(
        default=None,
        description="Optional verification service result",
    )


class RenderTicketRequest(BaseModel):
    """Request to render a ticket."""
    ticket: Ticket = Field(..., description="Ticket to render")
    language: str = Field(default="zh-CN", description="Output language")
    format: str = Field(default="text", description="Output format")


class RenderTicketResponse(BaseModel):
    """Response for ticket rendering."""
    rendered: str = Field(..., description="Rendered ticket content")
    format: str = Field(..., description="Output format")
    language: str = Field(..., description="Output language")


def _map_ticket_type_for_verification(ticket_type: TicketType) -> str:
    """Map ticket-gen types to verification service ticket types."""
    mapping = {
        TicketType.SWITCHING: "switching",
        TicketType.WORK: "maintenance",
        TicketType.OPERATION: "switching",
    }
    return mapping.get(ticket_type, "maintenance")


async def _run_external_verification(
    ticket: Ticket,
    context: Optional[dict[str, Any]] = None,
) -> Optional[dict[str, Any]]:
    """Run external verification if enabled."""
    if _verification_client is None or _settings is None:
        return None

    try:
        ticket_type = _map_ticket_type_for_verification(ticket.ticket_type)
        result = await _verification_client.validate_ticket(
            ticket.model_dump(),
            ticket_type,
            context=context,
        )

        if _settings.verification.auto_complete and result.get("missing_fields"):
            auto_completed = await _verification_client.auto_complete_ticket(
                ticket.model_dump(),
                ticket_type,
                context=context,
            )
            result["auto_complete"] = auto_completed
        return result
    except Exception as exc:
        return {"error": str(exc)}


# =============================================================================
# Application Setup
# =============================================================================


# Global service state
_start_time: Optional[datetime] = None
_settings: Optional[ServiceSettings] = None
_generator: Optional[TicketGenerator] = None
_validator: Optional[TicketValidator] = None
_verification_client: Optional[VerificationClient] = None
_shutdown_requested: bool = False


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """Application lifespan manager."""
    global _start_time, _settings, _generator, _validator, _verification_client

    _start_time = datetime.now()
    _settings = get_settings()
    _generator = TicketGenerator()
    _validator = TicketValidator()
    if _settings.verification.enabled:
        _verification_client = VerificationClient(
            base_url=_settings.verification.base_url,
            timeout_seconds=_settings.verification.timeout_seconds,
        )

    print(f"ISDP Ticket-Gen Service started on {_settings.service.host}:{_settings.service.port}")

    yield

    if _verification_client:
        await _verification_client.close()
    print("Shutting down ISDP Ticket-Gen Service...")


# Create FastAPI application
app = FastAPI(
    title="ISDP Ticket Generation Service",
    description="Generate and validate operation tickets, work tickets, and switching orders",
    version="1.0.0",
    lifespan=lifespan,
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# =============================================================================
# Health Check Endpoints
# =============================================================================


@app.get("/health", response_model=HealthResponse, tags=["Health"])
async def health_check() -> HealthResponse:
    """Health check endpoint."""
    uptime = 0.0
    if _start_time:
        uptime = (datetime.now() - _start_time).total_seconds()

    return HealthResponse(
        status="healthy",
        timestamp=datetime.now().isoformat(),
        version="1.0.0",
        uptime_seconds=uptime,
    )


@app.get("/ready", tags=["Health"])
async def readiness_check() -> dict:
    """Readiness check endpoint."""
    ready = _generator is not None and _validator is not None
    if not ready:
        raise HTTPException(status_code=503, detail="Service not ready")
    return {"ready": True}


# =============================================================================
# Template Endpoints
# =============================================================================


@app.get("/v1/templates", response_model=TemplateListResponse, tags=["Templates"])
async def list_templates() -> TemplateListResponse:
    """
    List available ticket templates.

    Returns information about all available templates including
    operation tickets, work tickets, and switching orders.
    """
    if _generator is None:
        raise HTTPException(status_code=503, detail="Service not initialized")

    templates = _generator.get_available_templates()
    template_infos = []

    for t in templates:
        metadata = t['metadata']
        template_infos.append(TemplateInfo(
            ticket_type=t['ticket_type'],
            template_name=metadata.get('template_name', ''),
            template_name_en=metadata.get('template_name_en'),
            version=metadata.get('version', '1.0.0'),
            category=metadata.get('category', ''),
            description=metadata.get('description', ''),
            regulations=metadata.get('regulations', []),
        ))

    return TemplateListResponse(
        templates=template_infos,
        total=len(template_infos),
    )


@app.get("/v1/templates/{ticket_type}", response_model=TemplateDetailResponse, tags=["Templates"])
async def get_template(ticket_type: TicketType) -> TemplateDetailResponse:
    """
    Get detailed template information.

    Returns the complete template structure including all sections
    and fields for the specified ticket type.
    """
    if _generator is None:
        raise HTTPException(status_code=503, detail="Service not initialized")

    try:
        template = _generator.get_template(ticket_type)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))

    sections = []
    for section in template.sections:
        fields = []
        for field in section.fields:
            fields.append(TemplateFieldInfo(
                name=field.name,
                label=field.label,
                label_en=field.label_en,
                field_type=field.field_type.value,
                required=field.required,
                default_value=field.default_value,
                help_text=field.help_text,
            ))
        sections.append(TemplateSectionInfo(
            name=section.name,
            title=section.title,
            title_en=section.title_en,
            fields=fields,
        ))

    return TemplateDetailResponse(
        ticket_type=ticket_type.value,
        metadata=template.metadata.model_dump(),
        sections=sections,
    )


# =============================================================================
# Generation Endpoints
# =============================================================================


@app.post("/v1/generate", response_model=GenerateTicketResponse, tags=["Generation"])
async def generate_ticket(
    request: GenerateTicketRequest,
    validate: bool = Query(default=True, description="Validate after generation"),
    render: bool = Query(default=True, description="Render ticket to text"),
    language: str = Query(default="zh-CN", description="Render language"),
) -> GenerateTicketResponse:
    """
    Generate a new operation ticket.

    Creates a ticket with the specified data, optionally validates it,
    and renders it to the requested format.
    """
    if _generator is None or _validator is None:
        raise HTTPException(status_code=503, detail="Service not initialized")

    try:
        # Convert request to ticket data
        ticket_data = request.model_dump(exclude_none=True)

        # Convert steps
        if request.steps:
            ticket_data['steps'] = [
                {
                    'content': s.content,
                    'expected_result': s.expected_result,
                    'is_key_step': s.is_key_step,
                    'requires_verification': s.requires_verification,
                }
                for s in request.steps
            ]

        # Convert safety measures
        if request.safety_measures:
            ticket_data['safety_measures'] = [
                {
                    'measure_type': m.measure_type,
                    'description': m.description,
                    'equipment_id': m.equipment_id,
                    'location': m.location,
                }
                for m in request.safety_measures
            ]

        # Generate ticket
        ticket = _generator.generate(request.ticket_type, ticket_data)

        # Validate if requested
        validation_result = None
        external_verification = None
        if validate:
            validation_result = _validator.validate(ticket)
            external_verification = await _run_external_verification(
                ticket,
                context={"source": "ticket-gen", "ticket_type": request.ticket_type.value},
            )
            if not validation_result.is_valid:
                return GenerateTicketResponse(
                    success=False,
                    ticket=ticket,
                    validation=validation_result,
                    external_verification=external_verification,
                    message="Ticket generated but validation failed",
                )

        # Render if requested
        rendered_text = None
        if render:
            rendered_text = _generator.render(ticket, language=language)

        return GenerateTicketResponse(
            success=True,
            ticket=ticket,
            rendered=rendered_text,
            validation=validation_result,
            external_verification=external_verification,
            message="Ticket generated successfully",
        )

    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Generation error: {str(e)}")


@app.post("/v1/render", response_model=RenderTicketResponse, tags=["Generation"])
async def render_ticket(request: RenderTicketRequest) -> RenderTicketResponse:
    """
    Render an existing ticket to text format.

    Takes a ticket object and renders it using the appropriate template.
    """
    if _generator is None:
        raise HTTPException(status_code=503, detail="Service not initialized")

    try:
        rendered = _generator.render(
            request.ticket,
            language=request.language,
            format_type=request.format,
        )

        return RenderTicketResponse(
            rendered=rendered,
            format=request.format,
            language=request.language,
        )

    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Render error: {str(e)}")


# =============================================================================
# Validation Endpoints
# =============================================================================


@app.post("/v1/validate", response_model=ValidationResponse, tags=["Validation"])
async def validate_ticket(request: ValidateTicketRequest) -> ValidationResponse:
    """
    Validate a ticket.

    Runs all configured validation rules against the ticket and
    returns a comprehensive validation result.
    """
    if _validator is None:
        raise HTTPException(status_code=503, detail="Service not initialized")

    try:
        result = _validator.validate(request.ticket, rules=request.rules)
        summary = _validator.get_validation_summary(result)
        external_verification = await _run_external_verification(
            request.ticket,
            context={"source": "ticket-gen", "ticket_type": request.ticket.ticket_type.value},
        )

        return ValidationResponse(
            is_valid=result.is_valid,
            result=result,
            summary=summary,
            external_verification=external_verification,
        )

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Validation error: {str(e)}")


@app.post("/v1/validate/data", response_model=ValidationResponse, tags=["Validation"])
async def validate_data(request: ValidateDataRequest) -> ValidationResponse:
    """
    Validate ticket data before generation.

    Pre-validates ticket data to catch errors before attempting
    to generate a full ticket.
    """
    if _validator is None:
        raise HTTPException(status_code=503, detail="Service not initialized")

    try:
        result = _validator.validate_data(request.data, request.ticket_type)
        summary = _validator.get_validation_summary(result)
        external_verification = None
        if _verification_client and _settings:
            try:
                external_verification = await _verification_client.validate_ticket(
                    request.data,
                    _map_ticket_type_for_verification(request.ticket_type),
                    context={"source": "ticket-gen", "pre_validation": True},
                )
            except Exception as exc:
                external_verification = {"error": str(exc)}

        return ValidationResponse(
            is_valid=result.is_valid,
            result=result,
            summary=summary,
            external_verification=external_verification,
        )

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Validation error: {str(e)}")


@app.get("/v1/validation/rules", tags=["Validation"])
async def list_validation_rules() -> dict:
    """
    List available validation rules.

    Returns information about all configured validation rules
    that can be used for ticket validation.
    """
    if _validator is None:
        raise HTTPException(status_code=503, detail="Service not initialized")

    rules = []
    for rule in _validator.get_rules():
        rules.append({
            'code': rule.code,
            'name': rule.name,
            'name_zh': rule.name_zh,
            'enabled': rule.enabled,
            'severity': rule.severity.value,
        })

    return {
        'rules': rules,
        'total': len(rules),
    }


# =============================================================================
# Signal Handlers and Main
# =============================================================================


def handle_shutdown(signum: int, frame) -> None:
    """Handle shutdown signals."""
    global _shutdown_requested
    print(f"Received signal {signum}, initiating shutdown...")
    _shutdown_requested = True


def main() -> None:
    """Main entry point."""
    # Register signal handlers
    signal.signal(signal.SIGTERM, handle_shutdown)
    signal.signal(signal.SIGINT, handle_shutdown)

    settings = get_settings()

    uvicorn.run(
        "main:app",
        host=settings.service.host,
        port=settings.service.port,
        reload=settings.service.debug,
        log_level=settings.service.log_level.lower(),
        workers=1 if settings.service.debug else settings.service.worker_count,
    )


if __name__ == "__main__":
    main()
