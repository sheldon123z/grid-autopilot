"""
Ticket Validator for ISDP Ticket-Gen Service.

Provides comprehensive validation for operation tickets including
format validation, sequence validation, and safety rule checking.
"""

import re
from abc import ABC, abstractmethod
from datetime import datetime
from enum import Enum
from typing import Any, Optional

from pydantic import BaseModel, Field
from ticket_generator import Ticket, TicketStatus, TicketType


class ValidationSeverity(str, Enum):
    """Validation issue severity level."""

    ERROR = "error"  # Must be fixed before ticket is valid
    WARNING = "warning"  # Should be reviewed but doesn't block
    INFO = "info"  # Informational note


class ValidationIssue(BaseModel):
    """Individual validation issue."""

    severity: ValidationSeverity = Field(..., description="Issue severity")
    field: Optional[str] = Field(default=None, description="Related field name")
    code: str = Field(..., description="Issue code for programmatic handling")
    message: str = Field(..., description="Human-readable message")
    message_zh: Optional[str] = Field(default=None, description="Chinese message")
    suggestion: Optional[str] = Field(default=None, description="Suggested fix")


class ValidationResult(BaseModel):
    """Complete validation result."""

    is_valid: bool = Field(default=True, description="Whether validation passed")
    ticket_id: Optional[str] = Field(default=None, description="Validated ticket ID")
    ticket_type: Optional[TicketType] = Field(default=None, description="Ticket type")
    validated_at: datetime = Field(default_factory=datetime.now)
    issues: list[ValidationIssue] = Field(default_factory=list)

    @property
    def errors(self) -> list[ValidationIssue]:
        """Get only error-level issues."""
        return [i for i in self.issues if i.severity == ValidationSeverity.ERROR]

    @property
    def warnings(self) -> list[ValidationIssue]:
        """Get only warning-level issues."""
        return [i for i in self.issues if i.severity == ValidationSeverity.WARNING]

    @property
    def info(self) -> list[ValidationIssue]:
        """Get only info-level issues."""
        return [i for i in self.issues if i.severity == ValidationSeverity.INFO]

    def add_error(
        self,
        code: str,
        message: str,
        field: Optional[str] = None,
        message_zh: Optional[str] = None,
        suggestion: Optional[str] = None,
    ) -> None:
        """Add an error issue."""
        self.issues.append(
            ValidationIssue(
                severity=ValidationSeverity.ERROR,
                code=code,
                message=message,
                field=field,
                message_zh=message_zh,
                suggestion=suggestion,
            )
        )
        self.is_valid = False

    def add_warning(
        self,
        code: str,
        message: str,
        field: Optional[str] = None,
        message_zh: Optional[str] = None,
        suggestion: Optional[str] = None,
    ) -> None:
        """Add a warning issue."""
        self.issues.append(
            ValidationIssue(
                severity=ValidationSeverity.WARNING,
                code=code,
                message=message,
                field=field,
                message_zh=message_zh,
                suggestion=suggestion,
            )
        )

    def add_info(
        self, code: str, message: str, field: Optional[str] = None, message_zh: Optional[str] = None
    ) -> None:
        """Add an info issue."""
        self.issues.append(
            ValidationIssue(
                severity=ValidationSeverity.INFO,
                code=code,
                message=message,
                field=field,
                message_zh=message_zh,
            )
        )

    def merge(self, other: "ValidationResult") -> None:
        """Merge another validation result into this one."""
        self.issues.extend(other.issues)
        if not other.is_valid:
            self.is_valid = False


class ValidationRule(ABC):
    """
    Abstract base class for validation rules.

    Each rule implements a specific validation check for tickets.
    """

    def __init__(
        self, enabled: bool = True, severity: ValidationSeverity = ValidationSeverity.ERROR
    ):
        """
        Initialize the validation rule.

        Args:
            enabled: Whether the rule is enabled
            severity: Default severity for issues from this rule
        """
        self.enabled = enabled
        self.severity = severity

    @property
    @abstractmethod
    def code(self) -> str:
        """Unique code for this rule."""
        pass

    @property
    @abstractmethod
    def name(self) -> str:
        """Human-readable name for this rule."""
        pass

    @property
    def name_zh(self) -> str:
        """Chinese name for this rule."""
        return self.name

    @abstractmethod
    def validate(self, ticket: Ticket, context: dict[str, Any]) -> list[ValidationIssue]:
        """
        Validate a ticket against this rule.

        Args:
            ticket: Ticket to validate
            context: Additional context for validation

        Returns:
            List of validation issues found
        """
        pass


class FormatRule(ValidationRule):
    """
    Format validation rule.

    Validates that field values match expected formats using regex patterns.
    """

    def __init__(
        self, field: str, pattern: str, message: str, message_zh: Optional[str] = None, **kwargs
    ):
        """
        Initialize format validation rule.

        Args:
            field: Field name to validate
            pattern: Regex pattern to match
            message: Error message if validation fails
            message_zh: Chinese error message
        """
        super().__init__(**kwargs)
        self.field = field
        self.pattern = re.compile(pattern)
        self.message = message
        self.message_zh = message_zh

    @property
    def code(self) -> str:
        return f"FORMAT_{self.field.upper()}"

    @property
    def name(self) -> str:
        return f"Format validation for {self.field}"

    def validate(self, ticket: Ticket, context: dict[str, Any]) -> list[ValidationIssue]:
        if not self.enabled:
            return []

        value = getattr(ticket, self.field, None)
        if value is None:
            return []  # None values should be caught by required field validation

        if not self.pattern.match(str(value)):
            return [
                ValidationIssue(
                    severity=self.severity,
                    field=self.field,
                    code=self.code,
                    message=self.message,
                    message_zh=self.message_zh,
                    suggestion=f"Value should match pattern: {self.pattern.pattern}",
                )
            ]

        return []


class RequiredFieldRule(ValidationRule):
    """
    Required field validation rule.

    Validates that required fields are present and not empty.
    """

    def __init__(self, fields: list[str], **kwargs):
        """
        Initialize required field rule.

        Args:
            fields: List of required field names
        """
        super().__init__(**kwargs)
        self.fields = fields

    @property
    def code(self) -> str:
        return "REQUIRED_FIELD"

    @property
    def name(self) -> str:
        return "Required field validation"

    @property
    def name_zh(self) -> str:
        return "必填字段验证"

    def validate(self, ticket: Ticket, context: dict[str, Any]) -> list[ValidationIssue]:
        if not self.enabled:
            return []

        issues = []
        for field in self.fields:
            value = getattr(ticket, field, None)
            if value is None or (isinstance(value, str) and not value.strip()):
                issues.append(
                    ValidationIssue(
                        severity=self.severity,
                        field=field,
                        code=f"{self.code}_{field.upper()}",
                        message=f"Field '{field}' is required",
                        message_zh=f"字段 '{field}' 是必填项",
                        suggestion=f"Please provide a value for {field}",
                    )
                )

        return issues


class SequenceRule(ValidationRule):
    """
    Sequence validation rule.

    Validates that operation steps are properly ordered and numbered.
    """

    @property
    def code(self) -> str:
        return "SEQUENCE"

    @property
    def name(self) -> str:
        return "Step sequence validation"

    @property
    def name_zh(self) -> str:
        return "步骤顺序验证"

    def validate(self, ticket: Ticket, context: dict[str, Any]) -> list[ValidationIssue]:
        if not self.enabled:
            return []

        issues = []

        if not ticket.steps:
            issues.append(
                ValidationIssue(
                    severity=ValidationSeverity.WARNING,
                    field="steps",
                    code="SEQUENCE_EMPTY",
                    message="Ticket has no operation steps",
                    message_zh="操作票没有操作步骤",
                    suggestion="Add at least one operation step",
                )
            )
            return issues

        # Check step numbering
        for i, step in enumerate(ticket.steps):
            expected_number = i + 1
            if step.step_number != expected_number:
                issues.append(
                    ValidationIssue(
                        severity=self.severity,
                        field="steps",
                        code="SEQUENCE_GAP",
                        message=f"Step numbering error: expected {expected_number}, got {step.step_number}",
                        message_zh=f"步骤编号错误: 期望 {expected_number}, 实际 {step.step_number}",
                        suggestion="Renumber steps sequentially starting from 1",
                    )
                )

        # Check for empty step content
        for step in ticket.steps:
            if not step.content or not step.content.strip():
                issues.append(
                    ValidationIssue(
                        severity=self.severity,
                        field="steps",
                        code="SEQUENCE_EMPTY_STEP",
                        message=f"Step {step.step_number} has empty content",
                        message_zh=f"步骤 {step.step_number} 内容为空",
                        suggestion="Provide content for all steps",
                    )
                )

        # Check maximum steps
        max_steps = context.get("max_steps", 100)
        if len(ticket.steps) > max_steps:
            issues.append(
                ValidationIssue(
                    severity=ValidationSeverity.WARNING,
                    field="steps",
                    code="SEQUENCE_TOO_MANY",
                    message=f"Ticket has {len(ticket.steps)} steps, exceeds maximum of {max_steps}",
                    message_zh=f"操作票有 {len(ticket.steps)} 步, 超过最大值 {max_steps}",
                    suggestion="Consider splitting into multiple tickets",
                )
            )

        return issues


class SafetyRule(ValidationRule):
    """
    Safety validation rule.

    Validates safety-related requirements for power system operations.
    """

    def __init__(
        self,
        require_safety_measures: bool = True,
        minimum_measures: int = 3,
        prohibited_operations: Optional[list[str]] = None,
        high_risk_equipment: Optional[list[str]] = None,
        **kwargs,
    ):
        """
        Initialize safety validation rule.

        Args:
            require_safety_measures: Whether safety measures are required
            minimum_measures: Minimum number of safety measures
            prohibited_operations: List of prohibited operation keywords
            high_risk_equipment: List of high-risk equipment types
        """
        super().__init__(**kwargs)
        self.require_safety_measures = require_safety_measures
        self.minimum_measures = minimum_measures
        self.prohibited_operations = prohibited_operations or []
        self.high_risk_equipment = high_risk_equipment or []

    @property
    def code(self) -> str:
        return "SAFETY"

    @property
    def name(self) -> str:
        return "Safety measure validation"

    @property
    def name_zh(self) -> str:
        return "安全措施验证"

    def validate(self, ticket: Ticket, context: dict[str, Any]) -> list[ValidationIssue]:
        if not self.enabled:
            return []

        issues = []

        # Check safety measures count
        if self.require_safety_measures:
            if len(ticket.safety_measures) < self.minimum_measures:
                issues.append(
                    ValidationIssue(
                        severity=ValidationSeverity.WARNING,
                        field="safety_measures",
                        code="SAFETY_INSUFFICIENT_MEASURES",
                        message=f"Ticket has only {len(ticket.safety_measures)} safety measures, "
                        f"minimum recommended is {self.minimum_measures}",
                        message_zh=f"操作票只有 {len(ticket.safety_measures)} 项安全措施, "
                        f"建议至少 {self.minimum_measures} 项",
                        suggestion="Add additional safety measures",
                    )
                )

        # Check for prohibited operations in steps
        for step in ticket.steps:
            for prohibited in self.prohibited_operations:
                if prohibited in step.content:
                    issues.append(
                        ValidationIssue(
                            severity=self.severity,
                            field="steps",
                            code="SAFETY_PROHIBITED_OPERATION",
                            message=f"Step {step.step_number} contains prohibited operation: {prohibited}",
                            message_zh=f"步骤 {step.step_number} 包含禁止操作: {prohibited}",
                            suggestion="Remove prohibited operation or obtain special approval",
                        )
                    )

        # Check high-risk equipment
        for equip_type in self.high_risk_equipment:
            if ticket.equipment_name and equip_type in ticket.equipment_name:
                # High-risk equipment requires additional verification
                if not any(s.is_valid for s in ticket.signatures if s.role == "dispatcher"):
                    issues.append(
                        ValidationIssue(
                            severity=ValidationSeverity.WARNING,
                            field="equipment_name",
                            code="SAFETY_HIGH_RISK_EQUIPMENT",
                            message=f"High-risk equipment '{equip_type}' requires dispatcher approval",
                            message_zh=f"高风险设备 '{equip_type}' 需要调度员审批",
                            suggestion="Ensure dispatcher signature is obtained",
                        )
                    )
                break

        # Check work ticket type for high-risk operations
        if ticket.ticket_type == TicketType.WORK:
            if ticket.risk_level in ["特高风险", "高风险"]:
                # High-risk work requires more verifications
                if not ticket.work_leader_name:
                    issues.append(
                        ValidationIssue(
                            severity=self.severity,
                            field="work_leader_name",
                            code="SAFETY_NO_WORK_LEADER",
                            message="High-risk work requires a designated work leader",
                            message_zh="高风险作业需要指定工作负责人",
                            suggestion="Assign a qualified work leader",
                        )
                    )

                if not ticket.team_members or len(ticket.team_members) < 2:
                    issues.append(
                        ValidationIssue(
                            severity=self.severity,
                            field="team_members",
                            code="SAFETY_INSUFFICIENT_TEAM",
                            message="High-risk work requires at least 2 team members",
                            message_zh="高风险作业需要至少2名班组成员",
                            suggestion="Add more team members",
                        )
                    )

        return issues


class TimeRule(ValidationRule):
    """
    Time validation rule.

    Validates time-related fields and scheduling.
    """

    @property
    def code(self) -> str:
        return "TIME"

    @property
    def name(self) -> str:
        return "Time validation"

    @property
    def name_zh(self) -> str:
        return "时间验证"

    def validate(self, ticket: Ticket, context: dict[str, Any]) -> list[ValidationIssue]:
        if not self.enabled:
            return []

        issues = []
        now = datetime.now()

        # Check expiry
        if ticket.expiry_time:
            if ticket.expiry_time < now and ticket.status not in [
                TicketStatus.COMPLETED,
                TicketStatus.CANCELLED,
                TicketStatus.EXPIRED,
            ]:
                issues.append(
                    ValidationIssue(
                        severity=self.severity,
                        field="expiry_time",
                        code="TIME_EXPIRED",
                        message="Ticket has expired",
                        message_zh="操作票已过期",
                        suggestion="Cancel and create a new ticket",
                    )
                )

        # Check effective time is before expiry time
        if ticket.effective_time and ticket.expiry_time:
            if ticket.effective_time >= ticket.expiry_time:
                issues.append(
                    ValidationIssue(
                        severity=self.severity,
                        field="effective_time",
                        code="TIME_INVALID_RANGE",
                        message="Effective time must be before expiry time",
                        message_zh="生效时间必须早于失效时间",
                        suggestion="Adjust the time range",
                    )
                )

        # Check scheduled times
        if ticket.scheduled_start and ticket.scheduled_end:
            if ticket.scheduled_start >= ticket.scheduled_end:
                issues.append(
                    ValidationIssue(
                        severity=self.severity,
                        field="scheduled_start",
                        code="TIME_INVALID_SCHEDULE",
                        message="Scheduled start must be before scheduled end",
                        message_zh="计划开始时间必须早于计划结束时间",
                        suggestion="Adjust the scheduled times",
                    )
                )

        # Check if issue time is in the future
        if ticket.issue_time and ticket.issue_time > now:
            issues.append(
                ValidationIssue(
                    severity=ValidationSeverity.WARNING,
                    field="issue_time",
                    code="TIME_FUTURE_ISSUE",
                    message="Issue time is in the future",
                    message_zh="签发时间在未来",
                    suggestion="Verify the issue time is correct",
                )
            )

        return issues


class SignatureRule(ValidationRule):
    """
    Signature validation rule.

    Validates signature requirements.
    """

    def __init__(
        self,
        require_operator: bool = True,
        require_supervisor: bool = True,
        require_dispatcher: bool = False,
        **kwargs,
    ):
        """
        Initialize signature validation rule.

        Args:
            require_operator: Whether operator signature is required
            require_supervisor: Whether supervisor signature is required
            require_dispatcher: Whether dispatcher signature is required
        """
        super().__init__(**kwargs)
        self.require_operator = require_operator
        self.require_supervisor = require_supervisor
        self.require_dispatcher = require_dispatcher

    @property
    def code(self) -> str:
        return "SIGNATURE"

    @property
    def name(self) -> str:
        return "Signature validation"

    @property
    def name_zh(self) -> str:
        return "签名验证"

    def validate(self, ticket: Ticket, context: dict[str, Any]) -> list[ValidationIssue]:
        if not self.enabled:
            return []

        # Only check signatures for tickets that require them
        if ticket.status in [TicketStatus.DRAFT, TicketStatus.PENDING]:
            return []

        issues = []
        signatures_by_role = {s.role: s for s in ticket.signatures}

        if self.require_operator and "operator" not in signatures_by_role:
            issues.append(
                ValidationIssue(
                    severity=self.severity,
                    field="signatures",
                    code="SIGNATURE_MISSING_OPERATOR",
                    message="Operator signature is required",
                    message_zh="需要操作人签名",
                    suggestion="Obtain operator signature",
                )
            )

        if self.require_supervisor and "supervisor" not in signatures_by_role:
            issues.append(
                ValidationIssue(
                    severity=self.severity,
                    field="signatures",
                    code="SIGNATURE_MISSING_SUPERVISOR",
                    message="Supervisor signature is required",
                    message_zh="需要监护人签名",
                    suggestion="Obtain supervisor signature",
                )
            )

        if self.require_dispatcher and "dispatcher" not in signatures_by_role:
            issues.append(
                ValidationIssue(
                    severity=self.severity,
                    field="signatures",
                    code="SIGNATURE_MISSING_DISPATCHER",
                    message="Dispatcher signature is required",
                    message_zh="需要调度员签名",
                    suggestion="Obtain dispatcher signature",
                )
            )

        # Check signature validity
        for sig in ticket.signatures:
            if not sig.is_valid:
                issues.append(
                    ValidationIssue(
                        severity=ValidationSeverity.WARNING,
                        field="signatures",
                        code="SIGNATURE_INVALID",
                        message=f"Signature from {sig.role} ({sig.name}) is not valid",
                        message_zh=f"{sig.role} ({sig.name}) 的签名无效",
                        suggestion="Verify and re-sign",
                    )
                )

        return issues


class TicketValidator:
    """
    Main ticket validator service.

    Coordinates multiple validation rules and produces comprehensive results.
    """

    def __init__(self):
        """Initialize the ticket validator with default rules."""
        self._rules: list[ValidationRule] = []
        self._initialize_default_rules()

    def _initialize_default_rules(self) -> None:
        """Initialize default validation rules."""
        # Required field rules
        self._rules.append(
            RequiredFieldRule(
                fields=[
                    "ticket_number",
                    "title",
                    "operator_name",
                    "supervisor_name",
                    "equipment_name",
                ]
            )
        )

        # Format rules
        self._rules.append(
            FormatRule(
                field="ticket_number",
                pattern=r"^[A-Z]{2,4}-\d{4}-\d{6}$",
                message="Ticket number must be in format XX-YYYY-NNNNNN",
                message_zh="票号格式必须为 XX-YYYY-NNNNNN",
            )
        )

        # Sequence rule
        self._rules.append(SequenceRule())

        # Time rule
        self._rules.append(TimeRule())

        # Safety rule
        self._rules.append(
            SafetyRule(
                require_safety_measures=True,
                minimum_measures=3,
                prohibited_operations=["带电作业", "高压试验", "解除安全联锁"],
                high_risk_equipment=["主变压器", "断路器", "母线", "电抗器"],
            )
        )

        # Signature rule
        self._rules.append(SignatureRule())

    def add_rule(self, rule: ValidationRule) -> None:
        """Add a validation rule."""
        self._rules.append(rule)

    def remove_rule(self, rule_code: str) -> bool:
        """Remove a validation rule by code."""
        for i, rule in enumerate(self._rules):
            if rule.code == rule_code:
                self._rules.pop(i)
                return True
        return False

    def get_rules(self) -> list[ValidationRule]:
        """Get all validation rules."""
        return self._rules.copy()

    def validate(
        self,
        ticket: Ticket,
        context: Optional[dict[str, Any]] = None,
        rules: Optional[list[str]] = None,
    ) -> ValidationResult:
        """
        Validate a ticket against all configured rules.

        Args:
            ticket: Ticket to validate
            context: Additional validation context
            rules: Specific rule codes to run (None for all)

        Returns:
            ValidationResult with all issues found
        """
        if context is None:
            context = {}

        result = ValidationResult(
            ticket_id=ticket.id,
            ticket_type=ticket.ticket_type,
        )

        for rule in self._rules:
            # Skip if specific rules requested and this isn't one of them
            if rules is not None and rule.code not in rules:
                continue

            if not rule.enabled:
                continue

            try:
                issues = rule.validate(ticket, context)
                for issue in issues:
                    result.issues.append(issue)
                    if issue.severity == ValidationSeverity.ERROR:
                        result.is_valid = False
            except Exception as e:
                # Rule execution error - add as error issue
                result.add_error(
                    code=f"{rule.code}_ERROR",
                    message=f"Rule execution error: {str(e)}",
                    field=None,
                    message_zh=f"规则执行错误: {str(e)}",
                )

        return result

    def validate_data(self, data: dict[str, Any], ticket_type: TicketType) -> ValidationResult:
        """
        Validate raw ticket data before creating a Ticket object.

        Args:
            data: Ticket data dictionary
            ticket_type: Type of ticket

        Returns:
            ValidationResult
        """
        result = ValidationResult(ticket_type=ticket_type)

        # Check required fields based on ticket type
        required_fields = ["title", "operator_name", "supervisor_name", "equipment_name"]

        if ticket_type == TicketType.SWITCHING:
            required_fields.extend(["dispatch_order_number"])

        if ticket_type == TicketType.WORK:
            required_fields.extend(["work_content", "work_leader_name"])

        for field in required_fields:
            if field not in data or not data[field]:
                result.add_error(
                    code=f"REQUIRED_FIELD_{field.upper()}",
                    message=f"Field '{field}' is required",
                    field=field,
                    message_zh=f"字段 '{field}' 是必填项",
                )

        # Check time fields
        if "effective_time" in data and "expiry_time" in data:
            eff_time = data["effective_time"]
            exp_time = data["expiry_time"]
            if isinstance(eff_time, datetime) and isinstance(exp_time, datetime):
                if eff_time >= exp_time:
                    result.add_error(
                        code="TIME_INVALID_RANGE",
                        message="Effective time must be before expiry time",
                        field="effective_time",
                        message_zh="生效时间必须早于失效时间",
                    )

        return result

    def get_validation_summary(self, result: ValidationResult) -> dict[str, Any]:
        """
        Get a summary of validation results.

        Args:
            result: ValidationResult to summarize

        Returns:
            Summary dictionary
        """
        return {
            "is_valid": result.is_valid,
            "total_issues": len(result.issues),
            "error_count": len(result.errors),
            "warning_count": len(result.warnings),
            "info_count": len(result.info),
            "validated_at": result.validated_at.isoformat(),
            "issues_by_field": self._group_issues_by_field(result),
            "issues_by_code": self._group_issues_by_code(result),
        }

    def _group_issues_by_field(self, result: ValidationResult) -> dict[str, list[dict[str, Any]]]:
        """Group issues by field."""
        grouped: dict[str, list[dict[str, Any]]] = {}
        for issue in result.issues:
            field = issue.field or "_general"
            if field not in grouped:
                grouped[field] = []
            grouped[field].append(issue.model_dump())
        return grouped

    def _group_issues_by_code(self, result: ValidationResult) -> dict[str, int]:
        """Count issues by code."""
        counts: dict[str, int] = {}
        for issue in result.issues:
            counts[issue.code] = counts.get(issue.code, 0) + 1
        return counts
