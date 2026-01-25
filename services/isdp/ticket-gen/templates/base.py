"""
Base template classes for ticket generation.

Provides the foundation for all ticket templates with common fields,
validation, and rendering capabilities.
"""

from abc import ABC, abstractmethod
from datetime import datetime
from enum import Enum
from typing import Any, Optional

from pydantic import BaseModel, Field


class FieldType(str, Enum):
    """Template field type enumeration."""

    TEXT = "text"
    NUMBER = "number"
    DATE = "date"
    DATETIME = "datetime"
    TIME = "time"
    SELECT = "select"
    MULTISELECT = "multiselect"
    CHECKBOX = "checkbox"
    SIGNATURE = "signature"
    TEXTAREA = "textarea"


class FieldConstraint(BaseModel):
    """Field constraint definition."""

    min_length: Optional[int] = Field(default=None, description="Minimum text length")
    max_length: Optional[int] = Field(default=None, description="Maximum text length")
    min_value: Optional[float] = Field(default=None, description="Minimum numeric value")
    max_value: Optional[float] = Field(default=None, description="Maximum numeric value")
    pattern: Optional[str] = Field(default=None, description="Regex pattern for validation")
    allowed_values: Optional[list[str]] = Field(default=None, description="List of allowed values")


class TemplateField(BaseModel):
    """Definition of a single template field."""

    name: str = Field(..., description="Field name/identifier")
    label: str = Field(..., description="Display label (Chinese)")
    label_en: Optional[str] = Field(default=None, description="Display label (English)")
    field_type: FieldType = Field(default=FieldType.TEXT, description="Field type")
    required: bool = Field(default=False, description="Whether field is required")
    default_value: Optional[Any] = Field(default=None, description="Default value")
    placeholder: Optional[str] = Field(default=None, description="Placeholder text")
    help_text: Optional[str] = Field(default=None, description="Help text for the field")
    constraint: Optional[FieldConstraint] = Field(default=None, description="Field constraints")
    order: int = Field(default=0, description="Display order within section")

    def validate_value(self, value: Any) -> tuple[bool, Optional[str]]:
        """
        Validate a value against field constraints.

        Returns:
            Tuple of (is_valid, error_message)
        """
        if value is None:
            if self.required:
                return False, f"Field '{self.label}' is required"
            return True, None

        if self.constraint is None:
            return True, None

        # Text length validation
        if isinstance(value, str):
            if self.constraint.min_length and len(value) < self.constraint.min_length:
                return (
                    False,
                    f"Field '{self.label}' must be at least {self.constraint.min_length} characters",
                )
            if self.constraint.max_length and len(value) > self.constraint.max_length:
                return (
                    False,
                    f"Field '{self.label}' must be at most {self.constraint.max_length} characters",
                )

        # Numeric range validation
        if isinstance(value, (int, float)):
            if self.constraint.min_value is not None and value < self.constraint.min_value:
                return False, f"Field '{self.label}' must be at least {self.constraint.min_value}"
            if self.constraint.max_value is not None and value > self.constraint.max_value:
                return False, f"Field '{self.label}' must be at most {self.constraint.max_value}"

        # Allowed values validation
        if self.constraint.allowed_values and value not in self.constraint.allowed_values:
            return (
                False,
                f"Field '{self.label}' must be one of: {', '.join(self.constraint.allowed_values)}",
            )

        return True, None


class TemplateSection(BaseModel):
    """Definition of a template section containing multiple fields."""

    name: str = Field(..., description="Section name/identifier")
    title: str = Field(..., description="Section title (Chinese)")
    title_en: Optional[str] = Field(default=None, description="Section title (English)")
    description: Optional[str] = Field(default=None, description="Section description")
    fields: list[TemplateField] = Field(default_factory=list, description="Fields in this section")
    order: int = Field(default=0, description="Display order")
    collapsible: bool = Field(default=False, description="Whether section can be collapsed")
    visible: bool = Field(default=True, description="Whether section is visible")

    def get_field(self, field_name: str) -> Optional[TemplateField]:
        """Get a field by name."""
        for field in self.fields:
            if field.name == field_name:
                return field
        return None

    def get_required_fields(self) -> list[TemplateField]:
        """Get all required fields in this section."""
        return [f for f in self.fields if f.required]


class TemplateMetadata(BaseModel):
    """Metadata for a ticket template."""

    template_id: str = Field(..., description="Unique template identifier")
    template_name: str = Field(..., description="Template name (Chinese)")
    template_name_en: Optional[str] = Field(default=None, description="Template name (English)")
    version: str = Field(default="1.0.0", description="Template version")
    category: str = Field(..., description="Template category")
    description: str = Field(default="", description="Template description")
    regulations: list[str] = Field(
        default_factory=list, description="Related regulations and standards"
    )
    created_at: datetime = Field(default_factory=datetime.now)
    updated_at: datetime = Field(default_factory=datetime.now)


class BaseTemplate(ABC):
    """
    Abstract base class for all ticket templates.

    Provides common functionality for template definition, validation,
    and rendering according to power grid documentation standards.
    """

    def __init__(self):
        """Initialize the template."""
        self._metadata: Optional[TemplateMetadata] = None
        self._sections: list[TemplateSection] = []
        self._initialize()

    @abstractmethod
    def _initialize(self) -> None:
        """Initialize template metadata and sections. Must be implemented by subclasses."""
        pass

    @property
    def metadata(self) -> TemplateMetadata:
        """Get template metadata."""
        if self._metadata is None:
            raise ValueError("Template metadata not initialized")
        return self._metadata

    @property
    def sections(self) -> list[TemplateSection]:
        """Get all template sections."""
        return sorted(self._sections, key=lambda s: s.order)

    def get_section(self, section_name: str) -> Optional[TemplateSection]:
        """Get a section by name."""
        for section in self._sections:
            if section.name == section_name:
                return section
        return None

    def get_all_fields(self) -> list[TemplateField]:
        """Get all fields from all sections."""
        fields = []
        for section in self._sections:
            fields.extend(section.fields)
        return fields

    def get_required_fields(self) -> list[TemplateField]:
        """Get all required fields."""
        return [f for f in self.get_all_fields() if f.required]

    def validate_data(self, data: dict[str, Any]) -> tuple[bool, list[str]]:
        """
        Validate data against template requirements.

        Args:
            data: Dictionary of field values

        Returns:
            Tuple of (is_valid, list_of_errors)
        """
        errors = []

        for field in self.get_all_fields():
            value = data.get(field.name)
            is_valid, error = field.validate_value(value)
            if not is_valid and error:
                errors.append(error)

        return len(errors) == 0, errors

    def get_default_values(self) -> dict[str, Any]:
        """Get dictionary of default values for all fields."""
        defaults = {}
        for field in self.get_all_fields():
            if field.default_value is not None:
                defaults[field.name] = field.default_value
        return defaults

    def to_dict(self) -> dict[str, Any]:
        """Convert template to dictionary representation."""
        return {
            "metadata": self.metadata.model_dump(),
            "sections": [s.model_dump() for s in self.sections],
        }

    @abstractmethod
    def render(self, data: dict[str, Any], language: str = "zh-CN") -> str:
        """
        Render the template with provided data.

        Args:
            data: Dictionary of field values
            language: Output language code

        Returns:
            Rendered template as string
        """
        pass

    def _create_header_section(self) -> TemplateSection:
        """Create standard header section with common fields."""
        return TemplateSection(
            name="header",
            title="票据信息",
            title_en="Ticket Information",
            order=0,
            fields=[
                TemplateField(
                    name="ticket_number",
                    label="票号",
                    label_en="Ticket Number",
                    field_type=FieldType.TEXT,
                    required=True,
                    constraint=FieldConstraint(pattern=r"^[A-Z]{2,4}-\d{4}-\d{6}$"),
                    order=1,
                ),
                TemplateField(
                    name="title",
                    label="标题",
                    label_en="Title",
                    field_type=FieldType.TEXT,
                    required=True,
                    constraint=FieldConstraint(min_length=5, max_length=200),
                    order=2,
                ),
                TemplateField(
                    name="issue_time",
                    label="签发时间",
                    label_en="Issue Time",
                    field_type=FieldType.DATETIME,
                    required=True,
                    order=3,
                ),
                TemplateField(
                    name="effective_time",
                    label="生效时间",
                    label_en="Effective Time",
                    field_type=FieldType.DATETIME,
                    required=True,
                    order=4,
                ),
                TemplateField(
                    name="expiry_time",
                    label="失效时间",
                    label_en="Expiry Time",
                    field_type=FieldType.DATETIME,
                    required=True,
                    order=5,
                ),
            ],
        )

    def _create_personnel_section(self) -> TemplateSection:
        """Create standard personnel section."""
        return TemplateSection(
            name="personnel",
            title="人员信息",
            title_en="Personnel Information",
            order=1,
            fields=[
                TemplateField(
                    name="operator_name",
                    label="操作人",
                    label_en="Operator",
                    field_type=FieldType.TEXT,
                    required=True,
                    order=1,
                ),
                TemplateField(
                    name="operator_id",
                    label="操作人工号",
                    label_en="Operator ID",
                    field_type=FieldType.TEXT,
                    required=True,
                    order=2,
                ),
                TemplateField(
                    name="supervisor_name",
                    label="监护人",
                    label_en="Supervisor",
                    field_type=FieldType.TEXT,
                    required=True,
                    order=3,
                ),
                TemplateField(
                    name="supervisor_id",
                    label="监护人工号",
                    label_en="Supervisor ID",
                    field_type=FieldType.TEXT,
                    required=True,
                    order=4,
                ),
                TemplateField(
                    name="dispatcher_name",
                    label="调度员",
                    label_en="Dispatcher",
                    field_type=FieldType.TEXT,
                    required=False,
                    order=5,
                ),
            ],
        )

    def _create_equipment_section(self) -> TemplateSection:
        """Create standard equipment section."""
        return TemplateSection(
            name="equipment",
            title="设备信息",
            title_en="Equipment Information",
            order=2,
            fields=[
                TemplateField(
                    name="equipment_name",
                    label="设备名称",
                    label_en="Equipment Name",
                    field_type=FieldType.TEXT,
                    required=True,
                    order=1,
                ),
                TemplateField(
                    name="equipment_id",
                    label="设备编号",
                    label_en="Equipment ID",
                    field_type=FieldType.TEXT,
                    required=True,
                    order=2,
                ),
                TemplateField(
                    name="voltage_level",
                    label="电压等级",
                    label_en="Voltage Level",
                    field_type=FieldType.SELECT,
                    required=True,
                    constraint=FieldConstraint(
                        allowed_values=["500kV", "220kV", "110kV", "35kV", "10kV", "380V"]
                    ),
                    order=3,
                ),
                TemplateField(
                    name="substation",
                    label="变电站/线路",
                    label_en="Substation/Line",
                    field_type=FieldType.TEXT,
                    required=True,
                    order=4,
                ),
                TemplateField(
                    name="bay",
                    label="间隔",
                    label_en="Bay",
                    field_type=FieldType.TEXT,
                    required=False,
                    order=5,
                ),
            ],
        )

    def _create_signature_section(self) -> TemplateSection:
        """Create standard signature section."""
        return TemplateSection(
            name="signatures",
            title="签名确认",
            title_en="Signature Confirmation",
            order=99,
            fields=[
                TemplateField(
                    name="operator_signature",
                    label="操作人签名",
                    label_en="Operator Signature",
                    field_type=FieldType.SIGNATURE,
                    required=True,
                    order=1,
                ),
                TemplateField(
                    name="operator_sign_time",
                    label="操作人签名时间",
                    label_en="Operator Sign Time",
                    field_type=FieldType.DATETIME,
                    required=True,
                    order=2,
                ),
                TemplateField(
                    name="supervisor_signature",
                    label="监护人签名",
                    label_en="Supervisor Signature",
                    field_type=FieldType.SIGNATURE,
                    required=True,
                    order=3,
                ),
                TemplateField(
                    name="supervisor_sign_time",
                    label="监护人签名时间",
                    label_en="Supervisor Sign Time",
                    field_type=FieldType.DATETIME,
                    required=True,
                    order=4,
                ),
                TemplateField(
                    name="dispatcher_signature",
                    label="调度员签名",
                    label_en="Dispatcher Signature",
                    field_type=FieldType.SIGNATURE,
                    required=False,
                    order=5,
                ),
                TemplateField(
                    name="dispatcher_sign_time",
                    label="调度员签名时间",
                    label_en="Dispatcher Sign Time",
                    field_type=FieldType.DATETIME,
                    required=False,
                    order=6,
                ),
            ],
        )
