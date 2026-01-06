"""
Ticket Generator for ISDP Ticket-Gen Service.

Provides ticket generation capabilities including template selection,
data population, step ordering, and ticket numbering.
"""

from datetime import datetime
from enum import Enum
from typing import Any, Optional
from uuid import uuid4

from pydantic import BaseModel, Field, field_validator

from templates import (
    BaseTemplate,
    OperationTicketTemplate,
    SwitchingOrderTemplate,
    WorkTicketTemplate,
)
from template_engine import TemplateEngine


class TicketType(str, Enum):
    """Ticket type enumeration."""
    OPERATION = "operation"       # 操作票
    WORK = "work"                 # 工作票
    SWITCHING = "switching"       # 倒闸操作票


class TicketStatus(str, Enum):
    """Ticket status enumeration."""
    DRAFT = "draft"               # 草稿
    PENDING = "pending"           # 待审核
    APPROVED = "approved"         # 已审核
    IN_PROGRESS = "in_progress"   # 执行中
    COMPLETED = "completed"       # 已完成
    CANCELLED = "cancelled"       # 已取消
    EXPIRED = "expired"           # 已过期


class OperationStep(BaseModel):
    """Individual operation step in a ticket."""
    step_number: int = Field(..., ge=1, description="Step sequence number")
    content: str = Field(..., min_length=1, description="Step content description")
    expected_result: Optional[str] = Field(default=None, description="Expected result")
    equipment_id: Optional[str] = Field(default=None, description="Related equipment ID")
    is_key_step: bool = Field(default=False, description="Whether this is a key step")
    requires_verification: bool = Field(default=False, description="Requires verification")
    execution_time: Optional[datetime] = Field(default=None, description="Actual execution time")
    executor_name: Optional[str] = Field(default=None, description="Step executor name")
    supervisor_confirmed: bool = Field(default=False, description="Supervisor confirmation")
    remarks: Optional[str] = Field(default=None, description="Additional remarks")


class Signature(BaseModel):
    """Signature information."""
    role: str = Field(..., description="Signer role (operator, supervisor, dispatcher)")
    name: str = Field(..., description="Signer name")
    employee_id: Optional[str] = Field(default=None, description="Employee ID")
    signature_time: Optional[datetime] = Field(default=None, description="Signature time")
    signature_data: Optional[str] = Field(default=None, description="Digital signature data")
    is_valid: bool = Field(default=False, description="Whether signature is valid")


class SafetyMeasure(BaseModel):
    """Safety measure in a ticket."""
    measure_type: str = Field(..., description="Type of safety measure")
    description: str = Field(..., description="Measure description")
    equipment_id: Optional[str] = Field(default=None, description="Related equipment")
    location: Optional[str] = Field(default=None, description="Measure location")
    verified: bool = Field(default=False, description="Whether measure is verified")
    verified_by: Optional[str] = Field(default=None, description="Verifier name")
    verified_time: Optional[datetime] = Field(default=None, description="Verification time")


class Ticket(BaseModel):
    """
    Complete ticket model containing all ticket information.

    Represents a power system operation, work, or switching ticket
    with all required fields, steps, and signatures.
    """
    # Identification
    id: str = Field(default_factory=lambda: str(uuid4()), description="Unique ticket ID")
    ticket_number: str = Field(..., description="Formatted ticket number")
    ticket_type: TicketType = Field(..., description="Type of ticket")
    status: TicketStatus = Field(default=TicketStatus.DRAFT, description="Current status")

    # Basic information
    title: str = Field(..., min_length=5, max_length=200, description="Ticket title")
    description: Optional[str] = Field(default=None, description="Detailed description")

    # Time information
    created_at: datetime = Field(default_factory=datetime.now, description="Creation time")
    updated_at: datetime = Field(default_factory=datetime.now, description="Last update time")
    issue_time: Optional[datetime] = Field(default=None, description="Issue time")
    effective_time: Optional[datetime] = Field(default=None, description="Effective time")
    expiry_time: Optional[datetime] = Field(default=None, description="Expiry time")
    scheduled_start: Optional[datetime] = Field(default=None, description="Scheduled start")
    scheduled_end: Optional[datetime] = Field(default=None, description="Scheduled end")
    actual_start: Optional[datetime] = Field(default=None, description="Actual start time")
    actual_end: Optional[datetime] = Field(default=None, description="Actual end time")

    # Personnel information
    operator_name: str = Field(..., description="Operator name")
    operator_id: Optional[str] = Field(default=None, description="Operator employee ID")
    supervisor_name: str = Field(..., description="Supervisor name")
    supervisor_id: Optional[str] = Field(default=None, description="Supervisor employee ID")
    dispatcher_name: Optional[str] = Field(default=None, description="Dispatcher name")
    dispatcher_id: Optional[str] = Field(default=None, description="Dispatcher employee ID")
    work_leader_name: Optional[str] = Field(default=None, description="Work leader name")
    team_members: Optional[list[str]] = Field(default=None, description="Team member names")

    # Equipment information
    equipment_name: str = Field(..., description="Equipment name")
    equipment_id: Optional[str] = Field(default=None, description="Equipment ID")
    voltage_level: Optional[str] = Field(default=None, description="Voltage level")
    substation: Optional[str] = Field(default=None, description="Substation name")
    bay: Optional[str] = Field(default=None, description="Bay name")

    # Operation details
    operation_type: Optional[str] = Field(default=None, description="Operation type")
    operation_purpose: Optional[str] = Field(default=None, description="Operation purpose")
    work_content: Optional[str] = Field(default=None, description="Work content")
    risk_level: Optional[str] = Field(default=None, description="Risk level")

    # Steps and measures
    steps: list[OperationStep] = Field(default_factory=list, description="Operation steps")
    safety_measures: list[SafetyMeasure] = Field(default_factory=list, description="Safety measures")
    signatures: list[Signature] = Field(default_factory=list, description="Signatures")

    # Additional data
    dispatch_order_number: Optional[str] = Field(default=None, description="Dispatch order number")
    related_tickets: list[str] = Field(default_factory=list, description="Related ticket IDs")
    attachments: list[str] = Field(default_factory=list, description="Attachment file paths")
    metadata: dict[str, Any] = Field(default_factory=dict, description="Additional metadata")

    @field_validator('steps', mode='before')
    @classmethod
    def validate_steps(cls, v: list) -> list:
        """Ensure steps are properly numbered."""
        if not v:
            return v

        # Re-number steps if needed
        result = []
        for i, step in enumerate(v):
            if isinstance(step, dict):
                step['step_number'] = i + 1
                result.append(OperationStep(**step))
            elif isinstance(step, OperationStep):
                step.step_number = i + 1
                result.append(step)
            else:
                result.append(OperationStep(step_number=i + 1, content=str(step)))
        return result

    def add_step(
        self,
        content: str,
        expected_result: Optional[str] = None,
        is_key_step: bool = False,
        **kwargs
    ) -> OperationStep:
        """Add a new operation step."""
        step = OperationStep(
            step_number=len(self.steps) + 1,
            content=content,
            expected_result=expected_result,
            is_key_step=is_key_step,
            **kwargs
        )
        self.steps.append(step)
        self.updated_at = datetime.now()
        return step

    def add_safety_measure(
        self,
        measure_type: str,
        description: str,
        **kwargs
    ) -> SafetyMeasure:
        """Add a safety measure."""
        measure = SafetyMeasure(
            measure_type=measure_type,
            description=description,
            **kwargs
        )
        self.safety_measures.append(measure)
        self.updated_at = datetime.now()
        return measure

    def add_signature(
        self,
        role: str,
        name: str,
        **kwargs
    ) -> Signature:
        """Add a signature."""
        signature = Signature(
            role=role,
            name=name,
            signature_time=datetime.now(),
            **kwargs
        )
        self.signatures.append(signature)
        self.updated_at = datetime.now()
        return signature

    def get_step(self, step_number: int) -> Optional[OperationStep]:
        """Get step by number."""
        for step in self.steps:
            if step.step_number == step_number:
                return step
        return None

    def get_key_steps(self) -> list[OperationStep]:
        """Get all key steps."""
        return [s for s in self.steps if s.is_key_step]

    def is_expired(self) -> bool:
        """Check if ticket has expired."""
        if self.expiry_time is None:
            return False
        return datetime.now() > self.expiry_time

    def get_completion_percentage(self) -> float:
        """Calculate completion percentage based on executed steps."""
        if not self.steps:
            return 0.0
        executed = sum(1 for s in self.steps if s.execution_time is not None)
        return (executed / len(self.steps)) * 100.0

    def to_flat_dict(self) -> dict[str, Any]:
        """Convert to flat dictionary for template rendering."""
        flat = self.model_dump()

        # Flatten steps to string format
        if self.steps:
            step_lines = []
            for step in self.steps:
                line = f"{step.step_number}. {step.content}"
                if step.expected_result:
                    line += f" ({step.expected_result})"
                step_lines.append(line)
            flat['steps'] = '\n'.join(step_lines)
            flat['total_steps'] = len(self.steps)

        # Flatten team members
        if self.team_members:
            flat['team_members'] = '\n'.join(self.team_members)
            flat['team_size'] = len(self.team_members)

        return flat


class TicketNumberGenerator:
    """
    Generator for formatted ticket numbers.

    Format: {TYPE}-{YEAR}-{SEQUENCE}
    Example: OP-2024-000123
    """

    # Prefix mapping for ticket types
    TYPE_PREFIXES = {
        TicketType.OPERATION: "OP",
        TicketType.WORK: "WK",
        TicketType.SWITCHING: "SW",
    }

    def __init__(self):
        """Initialize the number generator."""
        self._counters: dict[str, int] = {}

    def generate(
        self,
        ticket_type: TicketType,
        year: Optional[int] = None,
        sequence: Optional[int] = None
    ) -> str:
        """
        Generate a new ticket number.

        Args:
            ticket_type: Type of ticket
            year: Year (defaults to current year)
            sequence: Sequence number (auto-incremented if not provided)

        Returns:
            Formatted ticket number
        """
        if year is None:
            year = datetime.now().year

        prefix = self.TYPE_PREFIXES.get(ticket_type, "TK")
        counter_key = f"{prefix}-{year}"

        if sequence is None:
            # Auto-increment sequence
            if counter_key not in self._counters:
                self._counters[counter_key] = 0
            self._counters[counter_key] += 1
            sequence = self._counters[counter_key]

        return f"{prefix}-{year}-{sequence:06d}"

    def parse(self, ticket_number: str) -> tuple[TicketType, int, int]:
        """
        Parse a ticket number.

        Args:
            ticket_number: Formatted ticket number

        Returns:
            Tuple of (ticket_type, year, sequence)
        """
        parts = ticket_number.split('-')
        if len(parts) != 3:
            raise ValueError(f"Invalid ticket number format: {ticket_number}")

        prefix, year_str, seq_str = parts

        # Find ticket type from prefix
        ticket_type = None
        for t, p in self.TYPE_PREFIXES.items():
            if p == prefix:
                ticket_type = t
                break

        if ticket_type is None:
            raise ValueError(f"Unknown ticket type prefix: {prefix}")

        return ticket_type, int(year_str), int(seq_str)


class TicketGenerator:
    """
    Main ticket generator service.

    Provides ticket creation, template rendering, and management.
    """

    def __init__(self):
        """Initialize the ticket generator."""
        self._templates: dict[TicketType, BaseTemplate] = {
            TicketType.OPERATION: OperationTicketTemplate(),
            TicketType.WORK: WorkTicketTemplate(),
            TicketType.SWITCHING: SwitchingOrderTemplate(),
        }
        self._number_generator = TicketNumberGenerator()
        self._template_engine = TemplateEngine(strict_mode=False)

    def get_template(self, ticket_type: TicketType) -> BaseTemplate:
        """Get template for a ticket type."""
        if ticket_type not in self._templates:
            raise ValueError(f"No template found for ticket type: {ticket_type}")
        return self._templates[ticket_type]

    def generate(
        self,
        ticket_type: TicketType,
        data: dict[str, Any],
        auto_number: bool = True
    ) -> Ticket:
        """
        Generate a new ticket.

        Args:
            ticket_type: Type of ticket to generate
            data: Ticket data dictionary
            auto_number: Whether to auto-generate ticket number

        Returns:
            Generated Ticket object
        """
        # Generate ticket number if not provided
        if auto_number and 'ticket_number' not in data:
            data['ticket_number'] = self._number_generator.generate(ticket_type)

        # Set default times
        now = datetime.now()
        if 'issue_time' not in data:
            data['issue_time'] = now
        if 'effective_time' not in data:
            data['effective_time'] = now

        # Ensure required fields
        data['ticket_type'] = ticket_type

        # Create ticket
        ticket = Ticket(**data)

        return ticket

    def generate_from_template(
        self,
        ticket_type: TicketType,
        field_values: dict[str, Any]
    ) -> Ticket:
        """
        Generate ticket using template field values.

        Args:
            ticket_type: Type of ticket
            field_values: Dictionary of template field values

        Returns:
            Generated Ticket object
        """
        template = self.get_template(ticket_type)

        # Validate data against template
        is_valid, errors = template.validate_data(field_values)
        if not is_valid:
            raise ValueError(f"Invalid field values: {errors}")

        # Map template fields to ticket model
        ticket_data = self._map_template_to_ticket(field_values)

        return self.generate(ticket_type, ticket_data)

    def _map_template_to_ticket(self, field_values: dict[str, Any]) -> dict[str, Any]:
        """Map template field values to Ticket model fields."""
        # Direct mapping for common fields
        mapping = {
            'ticket_number': 'ticket_number',
            'title': 'title',
            'issue_time': 'issue_time',
            'effective_time': 'effective_time',
            'expiry_time': 'expiry_time',
            'operator_name': 'operator_name',
            'operator_id': 'operator_id',
            'supervisor_name': 'supervisor_name',
            'supervisor_id': 'supervisor_id',
            'dispatcher_name': 'dispatcher_name',
            'equipment_name': 'equipment_name',
            'equipment_id': 'equipment_id',
            'voltage_level': 'voltage_level',
            'substation': 'substation',
            'bay': 'bay',
            'operation_type': 'operation_type',
            'operation_purpose': 'operation_purpose',
            'risk_level': 'risk_level',
            'dispatch_order_number': 'dispatch_order_number',
        }

        result = {}
        for template_field, ticket_field in mapping.items():
            if template_field in field_values:
                result[ticket_field] = field_values[template_field]

        # Handle special fields
        if 'work_task' in field_values:
            result['work_content'] = field_values['work_task']

        if 'work_leader' in field_values:
            result['work_leader_name'] = field_values['work_leader']

        if 'team_members' in field_values:
            members = field_values['team_members']
            if isinstance(members, str):
                result['team_members'] = [m.strip() for m in members.split('\n') if m.strip()]
            else:
                result['team_members'] = members

        # Handle steps
        if 'steps' in field_values:
            steps_data = field_values['steps']
            if isinstance(steps_data, str):
                # Parse steps from text format
                result['steps'] = self._parse_steps_text(steps_data)
            elif isinstance(steps_data, list):
                result['steps'] = steps_data

        return result

    def _parse_steps_text(self, steps_text: str) -> list[dict[str, Any]]:
        """Parse steps from text format."""
        steps = []
        for line in steps_text.split('\n'):
            line = line.strip()
            if not line:
                continue

            # Remove numbering prefix if present
            import re
            match = re.match(r'^(\d+)\.\s*(.+)$', line)
            if match:
                content = match.group(2)
            else:
                content = line

            # Extract expected result if present
            expected_result = None
            result_match = re.match(r'^(.+?)\s*[（(](.+?)[）)]$', content)
            if result_match:
                content = result_match.group(1).strip()
                expected_result = result_match.group(2).strip()

            steps.append({
                'content': content,
                'expected_result': expected_result,
            })

        return steps

    def render(
        self,
        ticket: Ticket,
        language: str = "zh-CN",
        format_type: str = "text"
    ) -> str:
        """
        Render a ticket to string format.

        Args:
            ticket: Ticket to render
            language: Output language
            format_type: Output format (text, html, pdf)

        Returns:
            Rendered ticket string
        """
        template = self.get_template(ticket.ticket_type)
        data = ticket.to_flat_dict()
        return template.render(data, language)

    def get_available_templates(self) -> list[dict[str, Any]]:
        """Get list of available templates with metadata."""
        templates = []
        for ticket_type, template in self._templates.items():
            templates.append({
                'ticket_type': ticket_type.value,
                'metadata': template.metadata.model_dump(),
                'sections': [s.model_dump() for s in template.sections],
            })
        return templates

    def get_template_fields(self, ticket_type: TicketType) -> list[dict[str, Any]]:
        """Get all fields for a template."""
        template = self.get_template(ticket_type)
        return [f.model_dump() for f in template.get_all_fields()]

    def validate_ticket_data(
        self,
        ticket_type: TicketType,
        data: dict[str, Any]
    ) -> tuple[bool, list[str]]:
        """Validate ticket data against template."""
        template = self.get_template(ticket_type)
        return template.validate_data(data)
