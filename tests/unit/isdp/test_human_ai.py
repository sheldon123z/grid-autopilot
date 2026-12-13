"""
Unit tests for ISDP Human-AI Service

Tests for feedback collection and human-AI collaboration functionality.
"""

import sys
from datetime import datetime, timedelta
from pathlib import Path
from uuid import UUID, uuid4

import pytest
from fastapi import status
from fastapi.testclient import TestClient

# Add service path
service_path = Path(__file__).parents[3] / "services" / "isdp" / "human-ai"
sys.path.insert(0, str(service_path))

from collaboration_manager import CollaborationManager
from feedback_collector import FeedbackCollector
from main import app
from models import (ApprovalRequest, ApprovalStatus, EscalationReason,
                    FeedbackType)

# ============================================================================
# Fixtures
# ============================================================================


@pytest.fixture
def client():
    """Create FastAPI test client with lifespan context."""
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture
def feedback_collector():
    """Create FeedbackCollector instance."""
    return FeedbackCollector()


@pytest.fixture
def collaboration_manager():
    """Create CollaborationManager instance."""
    return CollaborationManager()


@pytest.fixture
def sample_decision_id():
    """Sample decision ID for testing."""
    return f"decision_{uuid4()}"


@pytest.fixture
def sample_task_id():
    """Sample task ID for testing."""
    return f"task_{uuid4()}"


# ============================================================================
# FeedbackCollector Tests
# ============================================================================


class TestFeedbackCollector:
    """Test FeedbackCollector class."""

    def test_submit_feedback_success(self, feedback_collector, sample_decision_id):
        """Test successful feedback submission."""
        result = feedback_collector.submit_feedback(
            decision_id=sample_decision_id,
            feedback_type=FeedbackType.APPROVAL,
            score=5,
            comments="Excellent decision",
            user_id="user_001",
        )

        assert result.success is True
        assert result.feedback_id is not None
        assert isinstance(result.feedback_id, UUID)
        assert result.correction_applied is False
        assert result.message == "Feedback recorded successfully"

    def test_submit_feedback_with_correction(self, feedback_collector, sample_decision_id):
        """Test feedback submission with correction data."""
        correction_data = {
            "adjusted_risk_level": "medium",
            "corrected_actions": ["action1", "action2"],
        }

        result = feedback_collector.submit_feedback(
            decision_id=sample_decision_id,
            feedback_type=FeedbackType.CORRECTION,
            score=3,
            comments="Needs adjustment",
            correction_data=correction_data,
            user_id="user_002",
        )

        assert result.success is True
        assert result.correction_applied is True

        # Verify feedback was recorded
        record = feedback_collector.get_feedback(result.feedback_id)
        assert record is not None
        assert record.correction_data == correction_data
        assert record.processed is True

    def test_submit_feedback_with_string_type(self, feedback_collector, sample_decision_id):
        """Test feedback submission with string feedback type."""
        result = feedback_collector.submit_feedback(
            decision_id=sample_decision_id,
            feedback_type="rejection",
            score=2,
            comments="Not appropriate",
        )

        assert result.success is True
        record = feedback_collector.get_feedback(result.feedback_id)
        assert record.feedback_type == FeedbackType.REJECTION

    def test_get_feedback(self, feedback_collector, sample_decision_id):
        """Test retrieving feedback record."""
        result = feedback_collector.submit_feedback(
            decision_id=sample_decision_id,
            feedback_type=FeedbackType.RATING,
            score=4,
        )

        record = feedback_collector.get_feedback(result.feedback_id)
        assert record is not None
        assert record.id == result.feedback_id
        assert record.decision_id == sample_decision_id
        assert record.score == 4

    def test_get_feedback_not_found(self, feedback_collector):
        """Test retrieving non-existent feedback."""
        fake_id = uuid4()
        record = feedback_collector.get_feedback(fake_id)
        assert record is None

    def test_get_decision_feedback(self, feedback_collector, sample_decision_id):
        """Test retrieving all feedback for a decision."""
        # Submit multiple feedbacks
        feedback_collector.submit_feedback(
            decision_id=sample_decision_id,
            feedback_type=FeedbackType.APPROVAL,
            score=5,
        )
        feedback_collector.submit_feedback(
            decision_id=sample_decision_id,
            feedback_type=FeedbackType.RATING,
            score=4,
        )

        feedbacks = feedback_collector.get_decision_feedback(sample_decision_id)
        assert len(feedbacks) == 2
        assert all(f.decision_id == sample_decision_id for f in feedbacks)

    def test_get_decision_feedback_empty(self, feedback_collector):
        """Test retrieving feedback for decision with no feedback."""
        feedbacks = feedback_collector.get_decision_feedback("nonexistent_decision")
        assert feedbacks == []

    def test_get_stats(self, feedback_collector, sample_decision_id):
        """Test feedback statistics calculation."""
        # Submit various feedbacks
        feedback_collector.submit_feedback(
            decision_id=sample_decision_id,
            feedback_type=FeedbackType.APPROVAL,
            score=5,
        )
        feedback_collector.submit_feedback(
            decision_id=sample_decision_id,
            feedback_type=FeedbackType.APPROVAL,
            score=4,
        )
        feedback_collector.submit_feedback(
            decision_id=sample_decision_id,
            feedback_type=FeedbackType.CORRECTION,
            score=3,
            correction_data={"test": "data"},
        )

        stats = feedback_collector.get_stats(period_days=7)

        assert stats.total_count == 3
        assert stats.approval_rate == pytest.approx(2 / 3)
        assert stats.average_score == pytest.approx(4.0)
        assert stats.correction_count == 1
        assert stats.period_start is not None
        assert stats.period_end is not None

    def test_get_stats_empty(self, feedback_collector):
        """Test statistics with no feedback."""
        stats = feedback_collector.get_stats(period_days=7)

        assert stats.total_count == 0
        assert stats.approval_rate == 0.0
        assert stats.average_score == 0.0
        assert stats.correction_count == 0

    def test_mark_as_applied_to_model(self, feedback_collector, sample_decision_id):
        """Test marking feedback as applied to model."""
        result = feedback_collector.submit_feedback(
            decision_id=sample_decision_id,
            feedback_type=FeedbackType.CORRECTION,
            score=3,
        )

        success = feedback_collector.mark_as_applied_to_model(result.feedback_id)
        assert success is True

        record = feedback_collector.get_feedback(result.feedback_id)
        assert record.applied_to_model is True

    def test_mark_as_applied_not_found(self, feedback_collector):
        """Test marking non-existent feedback as applied."""
        fake_id = uuid4()
        success = feedback_collector.mark_as_applied_to_model(fake_id)
        assert success is False


# ============================================================================
# CollaborationManager Tests
# ============================================================================


class TestCollaborationManager:
    """Test CollaborationManager class."""

    def test_request_approval(self, collaboration_manager, sample_task_id):
        """Test creating approval request."""
        response = collaboration_manager.request_approval(
            task_id=sample_task_id,
            task_type="fault_handling",
            details={"severity": "high"},
            priority="high",
            requester_id="agent_001",
        )

        assert response.task_id == sample_task_id
        assert response.status == ApprovalStatus.PENDING
        assert response.approval_id is not None
        assert response.assigned_to is not None
        assert response.expires_at is not None
        assert response.expires_at > datetime.now()

    def test_approve_task(self, collaboration_manager, sample_task_id):
        """Test approving a task."""
        # Create approval request
        response = collaboration_manager.request_approval(
            task_id=sample_task_id,
            task_type="test",
        )

        # Approve task
        success = collaboration_manager.approve(
            approval_id=response.approval_id,
            approver_id="operator_001",
            comments="Looks good",
        )

        assert success is True

        # Verify status changed
        status_value = collaboration_manager.get_approval_status(sample_task_id)
        assert status_value == ApprovalStatus.APPROVED

    def test_approve_nonexistent_task(self, collaboration_manager):
        """Test approving non-existent task."""
        fake_id = uuid4()
        success = collaboration_manager.approve(
            approval_id=fake_id,
            approver_id="operator_001",
        )
        assert success is False

    def test_reject_task(self, collaboration_manager, sample_task_id):
        """Test rejecting a task."""
        # Create approval request
        response = collaboration_manager.request_approval(
            task_id=sample_task_id,
            task_type="test",
        )

        # Reject task
        success = collaboration_manager.reject(
            approval_id=response.approval_id,
            rejector_id="operator_002",
            reason="Risk too high",
        )

        assert success is True

        # Verify status changed
        status_value = collaboration_manager.get_approval_status(sample_task_id)
        assert status_value == ApprovalStatus.REJECTED

    def test_reject_nonexistent_task(self, collaboration_manager):
        """Test rejecting non-existent task."""
        fake_id = uuid4()
        success = collaboration_manager.reject(
            approval_id=fake_id,
            rejector_id="operator_002",
        )
        assert success is False

    def test_escalate_to_human(self, collaboration_manager):
        """Test escalating to human operator."""
        result = collaboration_manager.escalate(
            agent_id="agent_001",
            reason=EscalationReason.HIGH_RISK,
            context={"risk_score": 0.95},
            original_task_id="task_123",
        )

        assert result.escalated is True
        assert result.escalation_id is not None
        assert result.assigned_to is not None
        assert result.priority in ["normal", "high", "critical"]

    def test_escalate_with_string_reason(self, collaboration_manager):
        """Test escalation with string reason."""
        result = collaboration_manager.escalate(
            agent_id="agent_002",
            reason="low_confidence",
            context={"confidence": 0.2},
        )

        assert result.escalated is True
        # Low confidence should trigger high priority
        assert result.priority == "high"

    def test_escalate_high_risk_priority(self, collaboration_manager):
        """Test high risk escalation gets critical priority."""
        result = collaboration_manager.escalate(
            agent_id="agent_003",
            reason=EscalationReason.HIGH_RISK,
        )

        assert result.priority == "critical"

    def test_escalate_system_error_priority(self, collaboration_manager):
        """Test system error escalation priority."""
        result = collaboration_manager.escalate(
            agent_id="agent_004",
            reason=EscalationReason.SYSTEM_ERROR,
        )

        assert result.priority == "high"

    def test_get_approval_status(self, collaboration_manager, sample_task_id):
        """Test getting approval status."""
        # Create request
        collaboration_manager.request_approval(
            task_id=sample_task_id,
            task_type="test",
        )

        status_value = collaboration_manager.get_approval_status(sample_task_id)
        assert status_value == ApprovalStatus.PENDING

    def test_get_approval_status_not_found(self, collaboration_manager):
        """Test getting status for non-existent task."""
        status_value = collaboration_manager.get_approval_status("nonexistent_task")
        assert status_value is None

    def test_get_stats(self, collaboration_manager):
        """Test collaboration statistics."""
        # Create some requests
        task_id_1 = f"task_{uuid4()}"
        task_id_2 = f"task_{uuid4()}"
        task_id_3 = f"task_{uuid4()}"

        resp1 = collaboration_manager.request_approval(task_id_1, "type1")
        resp2 = collaboration_manager.request_approval(task_id_2, "type2")
        resp3 = collaboration_manager.request_approval(task_id_3, "type3")

        # Approve one, reject one
        collaboration_manager.approve(resp1.approval_id, "op1")
        collaboration_manager.reject(resp2.approval_id, "op2")

        # Escalate
        collaboration_manager.escalate("agent_001", EscalationReason.LOW_CONFIDENCE)

        stats = collaboration_manager.get_stats()

        assert stats.pending_approvals == 1  # resp3 is still pending
        assert stats.approved_today == 1
        assert stats.rejected_today == 1
        assert stats.escalated_today == 1


# ============================================================================
# API Endpoint Tests
# ============================================================================


class TestAPIEndpoints:
    """Test HTTP API endpoints."""

    def test_health_check(self, client):
        """Test health check endpoint."""
        response = client.get("/health")
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data["status"] == "healthy"
        assert "service" in data
        assert "version" in data

    def test_liveness(self, client):
        """Test liveness probe."""
        response = client.get("/health/live")
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data["status"] == "alive"

    def test_readiness(self, client):
        """Test readiness probe."""
        response = client.get("/health/ready")
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data["status"] == "ready"

    def test_submit_feedback_api(self, client, sample_decision_id):
        """Test feedback submission via API."""
        payload = {
            "decision_id": sample_decision_id,
            "feedback_type": "approval",
            "score": 5,
            "comments": "Great decision",
            "user_id": "user_123",
        }

        response = client.post("/v1/feedback", json=payload)
        assert response.status_code == status.HTTP_200_OK

        data = response.json()
        assert data["success"] is True
        assert "feedback_id" in data

    def test_submit_feedback_with_correction_api(self, client, sample_decision_id):
        """Test feedback with correction via API."""
        payload = {
            "decision_id": sample_decision_id,
            "feedback_type": "correction",
            "score": 3,
            "correction_data": {"adjusted_value": 100},
        }

        response = client.post("/v1/feedback", json=payload)
        assert response.status_code == status.HTTP_200_OK

        data = response.json()
        assert data["correction_applied"] is True

    def test_get_feedback_stats_api(self, client):
        """Test getting feedback statistics via API."""
        response = client.get("/v1/feedback/stats?period_days=30")
        assert response.status_code == status.HTTP_200_OK

        data = response.json()
        assert "total_count" in data
        assert "approval_rate" in data
        assert "average_score" in data

    def test_get_decision_feedback_api(self, client, sample_decision_id):
        """Test getting decision feedback via API."""
        # Submit feedback first
        client.post(
            "/v1/feedback",
            json={
                "decision_id": sample_decision_id,
                "feedback_type": "rating",
                "score": 4,
            },
        )

        response = client.get(f"/v1/feedback/decision/{sample_decision_id}")
        assert response.status_code == status.HTTP_200_OK

        data = response.json()
        assert isinstance(data, list)

    def test_request_approval_api(self, client, sample_task_id):
        """Test approval request via API."""
        payload = {
            "task_id": sample_task_id,
            "task_type": "fault_handling",
            "details": {"severity": "medium"},
            "priority": "normal",
        }

        response = client.post("/v1/approval/request", json=payload)
        assert response.status_code == status.HTTP_200_OK

        data = response.json()
        assert data["task_id"] == sample_task_id
        assert data["status"] == "pending"
        assert "approval_id" in data

    def test_approve_task_api(self, client, sample_task_id):
        """Test approving task via API."""
        # Create approval request
        create_resp = client.post(
            "/v1/approval/request",
            json={
                "task_id": sample_task_id,
                "task_type": "test",
            },
        )
        approval_id = create_resp.json()["approval_id"]

        # Approve
        response = client.post(f"/v1/approval/{approval_id}/approve?approver_id=operator_001")
        assert response.status_code == status.HTTP_200_OK

        data = response.json()
        assert data["status"] == "approved"

    def test_reject_task_api(self, client, sample_task_id):
        """Test rejecting task via API."""
        # Create approval request
        create_resp = client.post(
            "/v1/approval/request",
            json={
                "task_id": sample_task_id,
                "task_type": "test",
            },
        )
        approval_id = create_resp.json()["approval_id"]

        # Reject
        response = client.post(
            f"/v1/approval/{approval_id}/reject",
            params={"rejector_id": "operator_002", "reason": "Too risky"},
        )
        assert response.status_code == status.HTTP_200_OK

        data = response.json()
        assert data["status"] == "rejected"

    def test_get_task_approval_status_api(self, client, sample_task_id):
        """Test getting task approval status via API."""
        # Create approval request
        client.post(
            "/v1/approval/request",
            json={
                "task_id": sample_task_id,
                "task_type": "test",
            },
        )

        response = client.get(f"/v1/approval/task/{sample_task_id}/status")
        assert response.status_code == status.HTTP_200_OK

        data = response.json()
        assert data["task_id"] == sample_task_id
        assert data["status"] == "pending"

    def test_escalate_api(self, client):
        """Test escalation via API."""
        payload = {
            "agent_id": "agent_001",
            "reason": "high_risk",
            "context": {"risk_level": "critical"},
            "original_task_id": "task_123",
        }

        response = client.post("/v1/escalate", json=payload)
        assert response.status_code == status.HTTP_200_OK

        data = response.json()
        assert data["escalated"] is True
        assert "escalation_id" in data
        assert data["priority"] == "critical"

    def test_get_collaboration_stats_api(self, client):
        """Test getting collaboration statistics via API."""
        response = client.get("/v1/collaboration/stats")
        assert response.status_code == status.HTTP_200_OK

        data = response.json()
        assert "pending_approvals" in data
        assert "approved_today" in data
        assert "rejected_today" in data
        assert "escalated_today" in data

    def test_get_nonexistent_feedback_api(self, client):
        """Test getting non-existent feedback returns 404."""
        fake_id = str(uuid4())
        response = client.get(f"/v1/feedback/{fake_id}")
        assert response.status_code == status.HTTP_404_NOT_FOUND

    def test_approve_nonexistent_approval_api(self, client):
        """Test approving non-existent approval returns 404."""
        fake_id = str(uuid4())
        response = client.post(f"/v1/approval/{fake_id}/approve?approver_id=op1")
        assert response.status_code == status.HTTP_404_NOT_FOUND

    def test_get_nonexistent_task_status_api(self, client):
        """Test getting status of non-existent task returns 404."""
        response = client.get("/v1/approval/task/nonexistent/status")
        assert response.status_code == status.HTTP_404_NOT_FOUND
