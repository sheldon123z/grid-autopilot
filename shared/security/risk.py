"""
Risk Controller Service

Identifies and controls high-risk operations with secondary
confirmation workflows and sensitive information handling.
"""

import logging
import re
from datetime import datetime
from enum import Enum
from typing import Any, Callable, Dict, List, Optional, Set

from pydantic import BaseModel, Field

logger = logging.getLogger(__name__)


class RiskLevel(str, Enum):
    """Risk levels for operations."""

    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class RiskCategory(str, Enum):
    """Categories of risk."""

    DATA_MODIFICATION = "data_modification"
    DATA_DELETION = "data_deletion"
    CONFIGURATION_CHANGE = "configuration_change"
    DISPOSAL_EXECUTION = "disposal_execution"
    PERMISSION_CHANGE = "permission_change"
    SYSTEM_OPERATION = "system_operation"


class RiskOperation(BaseModel):
    """Definition of a risky operation."""

    operation_id: str
    name: str
    description: str
    category: RiskCategory
    risk_level: RiskLevel
    requires_confirmation: bool = True
    requires_approval: bool = False
    approver_roles: List[str] = Field(default_factory=list)
    warning_message: Optional[str] = None
    impact_description: Optional[str] = None


class RiskAssessment(BaseModel):
    """Assessment result for an operation."""

    operation: str
    risk_level: RiskLevel
    category: Optional[RiskCategory] = None
    requires_confirmation: bool = False
    requires_approval: bool = False
    warnings: List[str] = Field(default_factory=list)
    recommendations: List[str] = Field(default_factory=list)
    impact_scope: Optional[str] = None
    sensitive_data_detected: bool = False
    masked_content: Optional[str] = None


class ConfirmationRequest(BaseModel):
    """Request for user confirmation."""

    request_id: str = Field(default_factory=lambda: str(datetime.utcnow().timestamp()))
    operation: str
    risk_level: RiskLevel
    message: str
    details: Dict[str, Any] = Field(default_factory=dict)
    warnings: List[str] = Field(default_factory=list)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    expires_at: Optional[datetime] = None
    confirmed: Optional[bool] = None
    confirmed_by: Optional[str] = None
    confirmed_at: Optional[datetime] = None


# Sensitive information patterns
SENSITIVE_PATTERNS = [
    (r"\b\d{15,19}\b", "[CARD_NUMBER]", "Credit card number detected"),
    (r"\b\d{3}-\d{2}-\d{4}\b", "[SSN]", "SSN detected"),
    (r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b", "[EMAIL]", "Email address"),
    (r"(?:password|pwd|secret|token|api[_-]?key)\s*[:=]\s*[^\s,;]+", "[CREDENTIAL]", "Credential detected"),
    (r"\b1[3-9]\d{9}\b", "[PHONE]", "Phone number detected"),
    (r"\b(?:\d{1,3}\.){3}\d{1,3}\b", "[IP_ADDRESS]", "IP address"),
    (r"\b[A-F0-9]{32,}\b", "[HASH_OR_TOKEN]", "Hash or token detected"),
]

# Entity patterns for NER-like detection
ENTITY_PATTERNS = [
    (r"(?:用户|账号|用户名)\s*[:：]\s*(\S+)", "USER"),
    (r"(?:设备|站点|变电站)\s*[:：]\s*(\S+)", "EQUIPMENT"),
    (r"(?:地址|位置)\s*[:：]\s*([^,，。]+)", "LOCATION"),
]


class RiskController:
    """
    Service for risk identification and control.

    Features:
    - High-risk operation identification
    - Secondary confirmation workflow
    - Sensitive information detection and masking
    - Approval workflow management
    """

    def __init__(self):
        """Initialize RiskController."""
        # Registered risk operations
        self._risk_operations: Dict[str, RiskOperation] = {}

        # Pending confirmations
        self._pending_confirmations: Dict[str, ConfirmationRequest] = {}

        # Approval callbacks
        self._approval_callbacks: List[Callable[[ConfirmationRequest], None]] = []

        # Initialize default risk operations
        self._register_default_operations()

    def _register_default_operations(self) -> None:
        """Register default risky operations."""
        default_ops = [
            RiskOperation(
                operation_id="delete_data",
                name="Delete Data",
                description="Permanently delete data from the system",
                category=RiskCategory.DATA_DELETION,
                risk_level=RiskLevel.HIGH,
                requires_confirmation=True,
                warning_message="This operation will permanently delete data and cannot be undone.",
            ),
            RiskOperation(
                operation_id="modify_config",
                name="Modify Configuration",
                description="Change system configuration",
                category=RiskCategory.CONFIGURATION_CHANGE,
                risk_level=RiskLevel.MEDIUM,
                requires_confirmation=True,
                warning_message="This will modify system configuration. Please verify the changes.",
            ),
            RiskOperation(
                operation_id="execute_disposal",
                name="Execute Disposal",
                description="Execute a disposal action",
                category=RiskCategory.DISPOSAL_EXECUTION,
                risk_level=RiskLevel.HIGH,
                requires_confirmation=True,
                requires_approval=True,
                approver_roles=["senior_engineer", "admin"],
                warning_message="This operation will execute a disposal action on equipment.",
                impact_description="May affect equipment operation and service availability.",
            ),
            RiskOperation(
                operation_id="submit_ticket",
                name="Submit Ticket",
                description="Submit a work ticket to external system",
                category=RiskCategory.DATA_MODIFICATION,
                risk_level=RiskLevel.MEDIUM,
                requires_confirmation=True,
                warning_message="This will submit the ticket to the work order system.",
            ),
            RiskOperation(
                operation_id="change_permission",
                name="Change Permission",
                description="Modify user permissions",
                category=RiskCategory.PERMISSION_CHANGE,
                risk_level=RiskLevel.CRITICAL,
                requires_confirmation=True,
                requires_approval=True,
                approver_roles=["admin"],
                warning_message="This will change user access permissions.",
            ),
            RiskOperation(
                operation_id="batch_update",
                name="Batch Update",
                description="Update multiple records at once",
                category=RiskCategory.DATA_MODIFICATION,
                risk_level=RiskLevel.HIGH,
                requires_confirmation=True,
                warning_message="This will update multiple records. Please verify the scope.",
            ),
        ]

        for op in default_ops:
            self._risk_operations[op.operation_id] = op

    def register_operation(self, operation: RiskOperation) -> None:
        """Register a new risk operation."""
        self._risk_operations[operation.operation_id] = operation

    def register_approval_callback(
        self,
        callback: Callable[[ConfirmationRequest], None],
    ) -> None:
        """Register callback for approval requests."""
        self._approval_callbacks.append(callback)

    def assess_operation(
        self,
        operation_id: str,
        context: Optional[Dict[str, Any]] = None,
    ) -> RiskAssessment:
        """
        Assess the risk of an operation.

        Args:
            operation_id: ID of the operation to assess
            context: Additional context for assessment

        Returns:
            Risk assessment result
        """
        context = context or {}

        # Check if operation is registered
        if operation_id in self._risk_operations:
            op = self._risk_operations[operation_id]
            return RiskAssessment(
                operation=operation_id,
                risk_level=op.risk_level,
                category=op.category,
                requires_confirmation=op.requires_confirmation,
                requires_approval=op.requires_approval,
                warnings=[op.warning_message] if op.warning_message else [],
                impact_scope=op.impact_description,
            )

        # Dynamic risk assessment based on operation name patterns
        assessment = RiskAssessment(
            operation=operation_id,
            risk_level=RiskLevel.LOW,
        )

        # Check for high-risk patterns
        high_risk_patterns = ["delete", "remove", "drop", "truncate", "purge"]
        medium_risk_patterns = ["update", "modify", "change", "edit", "alter"]
        critical_risk_patterns = ["execute", "dispatch", "deploy", "permission"]

        op_lower = operation_id.lower()

        if any(p in op_lower for p in critical_risk_patterns):
            assessment.risk_level = RiskLevel.CRITICAL
            assessment.requires_confirmation = True
            assessment.requires_approval = True
        elif any(p in op_lower for p in high_risk_patterns):
            assessment.risk_level = RiskLevel.HIGH
            assessment.requires_confirmation = True
        elif any(p in op_lower for p in medium_risk_patterns):
            assessment.risk_level = RiskLevel.MEDIUM
            assessment.requires_confirmation = True

        return assessment

    def assess_content(
        self,
        content: str,
        mask_sensitive: bool = True,
    ) -> RiskAssessment:
        """
        Assess content for sensitive information.

        Args:
            content: Text content to assess
            mask_sensitive: Whether to mask sensitive data

        Returns:
            Assessment with masked content if applicable
        """
        assessment = RiskAssessment(
            operation="content_assessment",
            risk_level=RiskLevel.LOW,
        )

        masked_content = content
        detected_types: Set[str] = set()

        # Check for sensitive patterns
        for pattern, replacement, description in SENSITIVE_PATTERNS:
            if re.search(pattern, content, re.IGNORECASE):
                detected_types.add(description)
                assessment.sensitive_data_detected = True
                if mask_sensitive:
                    masked_content = re.sub(
                        pattern, replacement, masked_content, flags=re.IGNORECASE
                    )

        # Check for entity patterns
        for pattern, entity_type in ENTITY_PATTERNS:
            matches = re.findall(pattern, content)
            if matches:
                detected_types.add(f"{entity_type} entity")

        if assessment.sensitive_data_detected:
            assessment.risk_level = RiskLevel.MEDIUM
            assessment.warnings = list(detected_types)
            assessment.masked_content = masked_content
            assessment.recommendations.append(
                "Consider masking sensitive information before logging or displaying"
            )

        return assessment

    def mask_sensitive_data(self, content: str) -> tuple[str, List[str]]:
        """
        Mask sensitive data in content.

        Args:
            content: Text to mask

        Returns:
            Tuple of (masked_content, list_of_masked_types)
        """
        masked = content
        masked_types = []

        for pattern, replacement, description in SENSITIVE_PATTERNS:
            if re.search(pattern, masked, re.IGNORECASE):
                masked = re.sub(pattern, replacement, masked, flags=re.IGNORECASE)
                masked_types.append(description)

        return masked, masked_types

    def request_confirmation(
        self,
        operation_id: str,
        user_id: str,
        details: Optional[Dict[str, Any]] = None,
    ) -> ConfirmationRequest:
        """
        Create a confirmation request for a risky operation.

        Args:
            operation_id: ID of the operation
            user_id: User requesting the operation
            details: Additional details about the operation

        Returns:
            Confirmation request object
        """
        assessment = self.assess_operation(operation_id, details)

        op = self._risk_operations.get(operation_id)
        message = op.warning_message if op else f"Please confirm operation: {operation_id}"

        request = ConfirmationRequest(
            operation=operation_id,
            risk_level=assessment.risk_level,
            message=message,
            details=details or {},
            warnings=assessment.warnings,
        )

        self._pending_confirmations[request.request_id] = request

        # Trigger approval callbacks if approval is required
        if assessment.requires_approval:
            for callback in self._approval_callbacks:
                try:
                    callback(request)
                except Exception as e:
                    logger.error(f"Error in approval callback: {e}")

        return request

    def confirm_operation(
        self,
        request_id: str,
        user_id: str,
        confirmed: bool,
    ) -> Optional[ConfirmationRequest]:
        """
        Confirm or reject a pending operation.

        Args:
            request_id: ID of the confirmation request
            user_id: User confirming/rejecting
            confirmed: Whether the operation is confirmed

        Returns:
            Updated confirmation request or None if not found
        """
        if request_id not in self._pending_confirmations:
            return None

        request = self._pending_confirmations[request_id]
        request.confirmed = confirmed
        request.confirmed_by = user_id
        request.confirmed_at = datetime.utcnow()

        logger.info(
            f"Operation {request.operation} "
            f"{'confirmed' if confirmed else 'rejected'} by {user_id}"
        )

        return request

    def get_pending_confirmations(
        self,
        user_id: Optional[str] = None,
    ) -> List[ConfirmationRequest]:
        """Get all pending confirmation requests."""
        pending = [
            r for r in self._pending_confirmations.values()
            if r.confirmed is None
        ]

        # Filter expired
        now = datetime.utcnow()
        pending = [
            r for r in pending
            if r.expires_at is None or r.expires_at > now
        ]

        return pending

    def is_confirmed(self, request_id: str) -> Optional[bool]:
        """Check if a request has been confirmed."""
        request = self._pending_confirmations.get(request_id)
        return request.confirmed if request else None

    def cleanup_expired(self) -> int:
        """Clean up expired confirmation requests."""
        now = datetime.utcnow()
        expired = [
            rid for rid, req in self._pending_confirmations.items()
            if req.expires_at and req.expires_at <= now
        ]

        for rid in expired:
            del self._pending_confirmations[rid]

        return len(expired)
