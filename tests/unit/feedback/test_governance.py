"""Unit tests for governance components."""

import pytest

from shared.feedback.governance.approval import (ApprovalConfig,
                                                 ApprovalStatus,
                                                 ApprovalWorkflow,
                                                 RequiredReviewer, UpdateType)
from shared.feedback.governance.audit import AuditAction, LearningAudit


class TestApprovalWorkflow:
    """Tests for ApprovalWorkflow."""

    @pytest.fixture
    def workflow(self):
        """Create an approval workflow."""
        return ApprovalWorkflow()

    def test_create_request(self, workflow):
        """Test creating an approval request."""
        request = workflow.create_request(
            update_type=UpdateType.PROMPT_CHANGE,
            description="Update fault diagnosis prompt",
            change_content={"prompt": "new prompt text"},
            requested_by="system",
        )

        assert request.update_type == UpdateType.PROMPT_CHANGE
        assert request.status == ApprovalStatus.PENDING
        assert request.required_reviewer == RequiredReviewer.AI_ENGINEER

    def test_auto_approve_case_addition(self):
        """Test auto-approval of case additions."""
        config = ApprovalConfig(
            enable_auto_approval=True,
            auto_approve_case_additions=True,
        )
        workflow = ApprovalWorkflow(config=config)

        request = workflow.create_request(
            update_type=UpdateType.CASE_ADDITION,
            description="Add new case",
            change_content={"case_id": "123"},
        )

        assert request.status == ApprovalStatus.AUTO_APPROVED

    def test_approve_request(self, workflow):
        """Test approving a request."""
        request = workflow.create_request(
            update_type=UpdateType.PROMPT_CHANGE,
            description="Test change",
            change_content={},
        )

        result = workflow.approve(
            request.request_id,
            reviewer="admin",
            comment="Looks good",
        )

        assert result is True
        assert workflow.get_request(request.request_id).status == ApprovalStatus.APPROVED

    def test_reject_request(self, workflow):
        """Test rejecting a request."""
        request = workflow.create_request(
            update_type=UpdateType.REGULATION_CHANGE,
            description="Test change",
            change_content={},
        )

        result = workflow.reject(
            request.request_id,
            reviewer="admin",
            reason="Not ready",
        )

        assert result is True
        assert workflow.get_request(request.request_id).status == ApprovalStatus.REJECTED

    def test_get_pending_requests(self, workflow):
        """Test getting pending requests."""
        workflow.create_request(
            update_type=UpdateType.PROMPT_CHANGE,
            description="Change 1",
            change_content={},
        )
        workflow.create_request(
            update_type=UpdateType.REGULATION_CHANGE,
            description="Change 2",
            change_content={},
        )

        pending = workflow.get_pending_requests()
        assert len(pending) == 2

        # Filter by type
        prompts = workflow.get_pending_requests(update_type=UpdateType.PROMPT_CHANGE)
        assert len(prompts) == 1

    def test_request_history(self, workflow):
        """Test getting request history."""
        r1 = workflow.create_request(
            update_type=UpdateType.PROMPT_CHANGE,
            description="Change 1",
            change_content={},
        )
        workflow.approve(r1.request_id, "admin")

        r2 = workflow.create_request(
            update_type=UpdateType.PROMPT_CHANGE,
            description="Change 2",
            change_content={},
        )
        workflow.reject(r2.request_id, "admin", "No")

        history = workflow.get_request_history()
        assert len(history) == 2

        approved = workflow.get_request_history(status=ApprovalStatus.APPROVED)
        assert len(approved) == 1


class TestLearningAudit:
    """Tests for LearningAudit."""

    @pytest.fixture
    def audit(self):
        """Create an audit trail."""
        return LearningAudit()

    def test_record_entry(self, audit):
        """Test recording an audit entry."""
        entry = audit.record(
            action=AuditAction.PROMPT_VERSION_CREATED,
            actor="user-1",
            entity_type="prompt",
            entity_id="prompt-123",
            description="Created new prompt version",
        )

        assert entry.action == AuditAction.PROMPT_VERSION_CREATED
        assert entry.actor == "user-1"
        assert entry.entity_id == "prompt-123"

    def test_record_with_state(self, audit):
        """Test recording with before/after state."""
        entry = audit.record(
            action=AuditAction.RULE_UPDATED,
            actor="system",
            entity_type="rule",
            entity_id="rule-456",
            description="Updated rule",
            before_state={"text": "old"},
            after_state={"text": "new"},
        )

        assert entry.before_state == {"text": "old"}
        assert entry.after_state == {"text": "new"}

    def test_query_by_action(self, audit):
        """Test querying by action type."""
        audit.record(
            action=AuditAction.CASE_INGESTED,
            actor="user-1",
            entity_type="case",
            entity_id="c1",
            description="Case 1",
        )
        audit.record(
            action=AuditAction.CASE_APPROVED,
            actor="user-1",
            entity_type="case",
            entity_id="c1",
            description="Approved",
        )

        ingested = audit.query(action=AuditAction.CASE_INGESTED)
        assert len(ingested) == 1

    def test_query_by_entity(self, audit):
        """Test querying by entity."""
        audit.record(
            action=AuditAction.PROMPT_VERSION_CREATED,
            actor="user-1",
            entity_type="prompt",
            entity_id="p1",
            description="Created",
        )
        audit.record(
            action=AuditAction.PROMPT_VERSION_ACTIVATED,
            actor="user-1",
            entity_type="prompt",
            entity_id="p1",
            description="Activated",
        )
        audit.record(
            action=AuditAction.PROMPT_VERSION_CREATED,
            actor="user-1",
            entity_type="prompt",
            entity_id="p2",
            description="Created",
        )

        p1_entries = audit.query(entity_id="p1")
        assert len(p1_entries) == 2

    def test_entity_history(self, audit):
        """Test getting entity history."""
        audit.record(
            action=AuditAction.CASE_INGESTED,
            actor="user-1",
            entity_type="case",
            entity_id="case-1",
            description="Ingested",
        )
        audit.record(
            action=AuditAction.CASE_APPROVED,
            actor="admin",
            entity_type="case",
            entity_id="case-1",
            description="Approved",
        )

        history = audit.get_entity_history("case", "case-1")
        assert len(history) == 2

    def test_actor_activity(self, audit):
        """Test getting actor activity."""
        audit.record(
            action=AuditAction.FEEDBACK_COLLECTED,
            actor="user-A",
            entity_type="feedback",
            entity_id="f1",
            description="Feedback 1",
        )
        audit.record(
            action=AuditAction.FEEDBACK_COLLECTED,
            actor="user-A",
            entity_type="feedback",
            entity_id="f2",
            description="Feedback 2",
        )
        audit.record(
            action=AuditAction.FEEDBACK_COLLECTED,
            actor="user-B",
            entity_type="feedback",
            entity_id="f3",
            description="Feedback 3",
        )

        activity = audit.get_actor_activity("user-A")
        assert len(activity) == 2

    def test_statistics(self, audit):
        """Test getting audit statistics."""
        for i in range(5):
            audit.record(
                action=AuditAction.FEEDBACK_COLLECTED,
                actor=f"user-{i % 2}",
                entity_type="feedback",
                entity_id=f"f{i}",
                description=f"Feedback {i}",
            )

        stats = audit.get_statistics()

        assert stats["total_entries"] == 5
        assert "feedback_collected" in str(stats["action_distribution"])
