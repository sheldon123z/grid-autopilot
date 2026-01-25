"""
Approval workflow for learning updates.

Manages the approval process for automated updates.
"""

import logging
import uuid
from datetime import datetime
from enum import Enum
from typing import Any, Optional

from pydantic import BaseModel, Field

logger = logging.getLogger(__name__)


class ApprovalStatus(str, Enum):
    """Status of an approval request."""

    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"
    AUTO_APPROVED = "auto_approved"
    EXPIRED = "expired"


class UpdateType(str, Enum):
    """Types of updates requiring approval."""

    PROMPT_CHANGE = "prompt_change"
    REGULATION_CHANGE = "regulation_change"
    CASE_ADDITION = "case_addition"
    RULE_MODIFICATION = "rule_modification"
    MODEL_UPDATE = "model_update"


class RequiredReviewer(str, Enum):
    """Types of reviewers required for approval."""

    AI_ENGINEER = "ai_engineer"
    DOMAIN_EXPERT = "domain_expert"
    OPERATIONS_MANAGER = "operations_manager"
    ANY = "any"


class ApprovalRequest(BaseModel):
    """A request for approval."""

    request_id: str
    update_type: UpdateType
    status: ApprovalStatus = ApprovalStatus.PENDING
    description: str
    change_content: dict[str, Any] = Field(default_factory=dict)
    source_data: dict[str, Any] = Field(default_factory=dict)
    required_reviewer: RequiredReviewer
    requested_by: str
    requested_at: datetime = Field(default_factory=datetime.utcnow)
    reviewed_by: Optional[str] = None
    reviewed_at: Optional[datetime] = None
    review_comment: Optional[str] = None
    auto_approve_eligible: bool = False
    expiration_hours: int = 168  # 1 week default
    metadata: dict[str, Any] = Field(default_factory=dict)

    def is_expired(self) -> bool:
        """Check if request is expired."""
        from datetime import timedelta

        expiration = self.requested_at + timedelta(hours=self.expiration_hours)
        return datetime.utcnow() > expiration


class ApprovalConfig(BaseModel):
    """Configuration for approval workflow."""

    enable_auto_approval: bool = Field(True, description="Enable auto-approval for minor changes")
    auto_approve_case_additions: bool = Field(True, description="Auto-approve case additions")
    require_domain_expert_for_regulations: bool = Field(
        True, description="Require domain expert for regulations"
    )
    require_ai_engineer_for_prompts: bool = Field(
        True, description="Require AI engineer for prompts"
    )
    expiration_hours: int = Field(168, description="Hours until request expires")
    reminder_hours: int = Field(24, description="Hours before sending reminder")


class ApprovalWorkflow:
    """Manages approval workflow for learning updates.

    Routes updates to appropriate reviewers based on type:
    - Prompt changes -> AI engineer
    - Regulation changes -> Domain expert
    - Minor case additions -> Auto-approve
    """

    def __init__(self, config: Optional[ApprovalConfig] = None):
        """Initialize approval workflow.

        Args:
            config: Workflow configuration
        """
        self.config = config or ApprovalConfig()
        self._requests: dict[str, ApprovalRequest] = {}
        self._callbacks: list[callable] = []

    def create_request(
        self,
        update_type: UpdateType,
        description: str,
        change_content: dict[str, Any],
        source_data: Optional[dict[str, Any]] = None,
        requested_by: str = "system",
        metadata: Optional[dict[str, Any]] = None,
    ) -> ApprovalRequest:
        """Create an approval request.

        Args:
            update_type: Type of update
            description: Description of the change
            change_content: The actual change content
            source_data: Source data that led to this change
            requested_by: Who requested the change
            metadata: Additional metadata

        Returns:
            Created approval request
        """
        # Determine required reviewer
        required_reviewer = self._determine_reviewer(update_type)

        # Check for auto-approval eligibility
        auto_approve = self._check_auto_approval(update_type)

        request = ApprovalRequest(
            request_id=f"apr_{uuid.uuid4().hex[:12]}",
            update_type=update_type,
            description=description,
            change_content=change_content,
            source_data=source_data or {},
            required_reviewer=required_reviewer,
            requested_by=requested_by,
            auto_approve_eligible=auto_approve,
            expiration_hours=self.config.expiration_hours,
            metadata=metadata or {},
        )

        # Auto-approve if eligible
        if auto_approve and self.config.enable_auto_approval:
            request.status = ApprovalStatus.AUTO_APPROVED
            request.reviewed_by = "auto"
            request.reviewed_at = datetime.utcnow()
            request.review_comment = "Automatically approved based on update type"
            logger.info(f"Request {request.request_id} auto-approved")
        else:
            self._notify_reviewers(request)

        self._requests[request.request_id] = request
        return request

    def approve(
        self,
        request_id: str,
        reviewer: str,
        comment: Optional[str] = None,
    ) -> bool:
        """Approve a request.

        Args:
            request_id: Request to approve
            reviewer: Person approving
            comment: Optional comment

        Returns:
            True if approved
        """
        if request_id not in self._requests:
            return False

        request = self._requests[request_id]

        if request.status != ApprovalStatus.PENDING:
            logger.warning(f"Request {request_id} is not pending")
            return False

        if request.is_expired():
            request.status = ApprovalStatus.EXPIRED
            return False

        # Validate reviewer type
        if not self._validate_reviewer(request.required_reviewer, reviewer):
            logger.warning(f"Reviewer {reviewer} not authorized for {request.required_reviewer}")
            return False

        request.status = ApprovalStatus.APPROVED
        request.reviewed_by = reviewer
        request.reviewed_at = datetime.utcnow()
        request.review_comment = comment

        logger.info(f"Request {request_id} approved by {reviewer}")
        self._trigger_callbacks(request, "approved")

        return True

    def reject(
        self,
        request_id: str,
        reviewer: str,
        reason: str,
    ) -> bool:
        """Reject a request.

        Args:
            request_id: Request to reject
            reviewer: Person rejecting
            reason: Rejection reason

        Returns:
            True if rejected
        """
        if request_id not in self._requests:
            return False

        request = self._requests[request_id]

        if request.status != ApprovalStatus.PENDING:
            return False

        request.status = ApprovalStatus.REJECTED
        request.reviewed_by = reviewer
        request.reviewed_at = datetime.utcnow()
        request.review_comment = reason

        logger.info(f"Request {request_id} rejected by {reviewer}: {reason}")
        self._trigger_callbacks(request, "rejected")

        return True

    def get_pending_requests(
        self,
        update_type: Optional[UpdateType] = None,
        reviewer_type: Optional[RequiredReviewer] = None,
    ) -> list[ApprovalRequest]:
        """Get pending approval requests.

        Args:
            update_type: Filter by update type
            reviewer_type: Filter by required reviewer

        Returns:
            List of pending requests
        """
        pending = [r for r in self._requests.values() if r.status == ApprovalStatus.PENDING]

        # Check for expired requests
        for request in pending:
            if request.is_expired():
                request.status = ApprovalStatus.EXPIRED

        pending = [r for r in pending if r.status == ApprovalStatus.PENDING]

        if update_type:
            pending = [r for r in pending if r.update_type == update_type]

        if reviewer_type:
            pending = [r for r in pending if r.required_reviewer == reviewer_type]

        return pending

    def get_request(self, request_id: str) -> Optional[ApprovalRequest]:
        """Get a request by ID.

        Args:
            request_id: Request identifier

        Returns:
            Request or None
        """
        return self._requests.get(request_id)

    def get_request_history(
        self,
        limit: int = 100,
        status: Optional[ApprovalStatus] = None,
    ) -> list[ApprovalRequest]:
        """Get request history.

        Args:
            limit: Maximum requests to return
            status: Filter by status

        Returns:
            List of requests
        """
        requests = list(self._requests.values())

        if status:
            requests = [r for r in requests if r.status == status]

        # Sort by requested_at descending
        requests.sort(key=lambda r: r.requested_at, reverse=True)

        return requests[:limit]

    def register_callback(self, callback: callable) -> None:
        """Register a callback for approval events.

        Args:
            callback: Callback function(request, event_type)
        """
        self._callbacks.append(callback)

    def _determine_reviewer(self, update_type: UpdateType) -> RequiredReviewer:
        """Determine required reviewer for update type."""
        if update_type == UpdateType.PROMPT_CHANGE:
            if self.config.require_ai_engineer_for_prompts:
                return RequiredReviewer.AI_ENGINEER
        elif update_type == UpdateType.REGULATION_CHANGE:
            if self.config.require_domain_expert_for_regulations:
                return RequiredReviewer.DOMAIN_EXPERT
        elif update_type == UpdateType.RULE_MODIFICATION:
            return RequiredReviewer.DOMAIN_EXPERT
        elif update_type == UpdateType.MODEL_UPDATE:
            return RequiredReviewer.AI_ENGINEER
        elif update_type == UpdateType.CASE_ADDITION:
            return RequiredReviewer.ANY

        return RequiredReviewer.ANY

    def _check_auto_approval(self, update_type: UpdateType) -> bool:
        """Check if update type is eligible for auto-approval."""
        if not self.config.enable_auto_approval:
            return False

        if update_type == UpdateType.CASE_ADDITION:
            return self.config.auto_approve_case_additions

        return False

    def _validate_reviewer(
        self,
        required: RequiredReviewer,
        reviewer: str,
    ) -> bool:
        """Validate that reviewer can approve this type."""
        # In production, this would check against user roles
        # For now, accept any reviewer
        if required == RequiredReviewer.ANY:
            return True

        # Simple role matching (in production, use proper RBAC)
        if required == RequiredReviewer.AI_ENGINEER:
            return "ai_engineer" in reviewer.lower() or "admin" in reviewer.lower()
        if required == RequiredReviewer.DOMAIN_EXPERT:
            return (
                "domain_expert" in reviewer.lower()
                or "expert" in reviewer.lower()
                or "admin" in reviewer.lower()
            )
        if required == RequiredReviewer.OPERATIONS_MANAGER:
            return "manager" in reviewer.lower() or "admin" in reviewer.lower()

        return True

    def _notify_reviewers(self, request: ApprovalRequest) -> None:
        """Notify appropriate reviewers of pending request."""
        # In production, this would send notifications
        logger.info(
            f"Notification: Request {request.request_id} pending for {request.required_reviewer}"
        )

    def _trigger_callbacks(self, request: ApprovalRequest, event_type: str) -> None:
        """Trigger registered callbacks."""
        for callback in self._callbacks:
            try:
                callback(request, event_type)
            except Exception as e:
                logger.error(f"Callback error: {e}")
