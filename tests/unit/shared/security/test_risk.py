"""
Tests for risk controller module.
"""

import pytest
from datetime import datetime

import sys
sys.path.insert(0, '/Users/zhengxiaodong/exps/grid-autopilot/shared')

from security.risk import (
    RiskLevel,
    RiskCategory,
    RiskOperation,
    RiskAssessment,
    ConfirmationRequest,
    RiskController,
)


class TestRiskLevel:
    """Tests for RiskLevel enum."""

    def test_risk_level_values(self):
        """Test risk level values."""
        assert RiskLevel.LOW.value == "low"
        assert RiskLevel.MEDIUM.value == "medium"
        assert RiskLevel.HIGH.value == "high"
        assert RiskLevel.CRITICAL.value == "critical"

    def test_risk_level_count(self):
        """Test expected number of levels."""
        assert len(RiskLevel) == 4


class TestRiskCategory:
    """Tests for RiskCategory enum."""

    def test_risk_category_values(self):
        """Test risk category values."""
        assert RiskCategory.DATA_MODIFICATION.value == "data_modification"
        assert RiskCategory.DATA_DELETION.value == "data_deletion"
        assert RiskCategory.DISPOSAL_EXECUTION.value == "disposal_execution"

    def test_risk_category_count(self):
        """Test expected number of categories."""
        assert len(RiskCategory) == 6


class TestRiskOperation:
    """Tests for RiskOperation model."""

    def test_create_risk_operation(self):
        """Test creating a risk operation."""
        op = RiskOperation(
            operation_id="test_op",
            name="Test Operation",
            description="A test operation",
            category=RiskCategory.DATA_MODIFICATION,
            risk_level=RiskLevel.MEDIUM,
        )

        assert op.operation_id == "test_op"
        assert op.category == RiskCategory.DATA_MODIFICATION
        assert op.risk_level == RiskLevel.MEDIUM
        assert op.requires_confirmation is True

    def test_risk_operation_with_approval(self):
        """Test risk operation requiring approval."""
        op = RiskOperation(
            operation_id="critical_op",
            name="Critical Operation",
            description="Requires approval",
            category=RiskCategory.DISPOSAL_EXECUTION,
            risk_level=RiskLevel.CRITICAL,
            requires_confirmation=True,
            requires_approval=True,
            approver_roles=["admin", "senior_engineer"],
        )

        assert op.requires_approval is True
        assert "admin" in op.approver_roles


class TestRiskAssessment:
    """Tests for RiskAssessment model."""

    def test_create_assessment(self):
        """Test creating a risk assessment."""
        assessment = RiskAssessment(
            operation="test_operation",
            risk_level=RiskLevel.LOW,
        )

        assert assessment.operation == "test_operation"
        assert assessment.risk_level == RiskLevel.LOW
        assert assessment.requires_confirmation is False

    def test_assessment_with_warnings(self):
        """Test assessment with warnings."""
        assessment = RiskAssessment(
            operation="risky_operation",
            risk_level=RiskLevel.HIGH,
            warnings=["This is irreversible", "Will affect service"],
            recommendations=["Backup first"],
        )

        assert len(assessment.warnings) == 2
        assert len(assessment.recommendations) == 1


class TestConfirmationRequest:
    """Tests for ConfirmationRequest model."""

    def test_create_confirmation_request(self):
        """Test creating a confirmation request."""
        request = ConfirmationRequest(
            operation="delete_data",
            risk_level=RiskLevel.HIGH,
            message="Are you sure?",
        )

        assert request.request_id is not None
        assert request.operation == "delete_data"
        assert request.confirmed is None

    def test_confirmation_with_details(self):
        """Test confirmation request with details."""
        request = ConfirmationRequest(
            operation="batch_delete",
            risk_level=RiskLevel.CRITICAL,
            message="This will delete 100 records",
            details={"record_count": 100},
            warnings=["Cannot be undone"],
        )

        assert request.details["record_count"] == 100
        assert len(request.warnings) == 1


class TestRiskController:
    """Tests for RiskController service."""

    @pytest.fixture
    def controller(self):
        """Create a risk controller."""
        return RiskController()

    def test_create_controller(self, controller):
        """Test creating a risk controller."""
        assert controller is not None
        # Should have default operations registered
        assert len(controller._risk_operations) > 0

    def test_default_operations_registered(self, controller):
        """Test that default operations are registered."""
        assert "delete_data" in controller._risk_operations
        assert "execute_disposal" in controller._risk_operations
        assert "submit_ticket" in controller._risk_operations

    def test_register_operation(self, controller):
        """Test registering a custom operation."""
        op = RiskOperation(
            operation_id="custom_op",
            name="Custom Operation",
            description="A custom operation",
            category=RiskCategory.DATA_MODIFICATION,
            risk_level=RiskLevel.LOW,
        )

        controller.register_operation(op)

        assert "custom_op" in controller._risk_operations


class TestRiskControllerAssessment:
    """Tests for risk assessment functionality."""

    @pytest.fixture
    def controller(self):
        """Create a risk controller."""
        return RiskController()

    def test_assess_registered_operation(self, controller):
        """Test assessing a registered operation."""
        assessment = controller.assess_operation("delete_data")

        assert assessment.risk_level == RiskLevel.HIGH
        assert assessment.category == RiskCategory.DATA_DELETION
        assert assessment.requires_confirmation is True

    def test_assess_unregistered_operation_delete(self, controller):
        """Test dynamic assessment for delete operation."""
        assessment = controller.assess_operation("delete_records")

        # Should be detected as high risk due to "delete" keyword
        assert assessment.risk_level == RiskLevel.HIGH
        assert assessment.requires_confirmation is True

    def test_assess_unregistered_operation_update(self, controller):
        """Test dynamic assessment for update operation."""
        assessment = controller.assess_operation("update_config")

        # Should be detected as medium risk
        assert assessment.risk_level == RiskLevel.MEDIUM
        assert assessment.requires_confirmation is True

    def test_assess_unregistered_operation_execute(self, controller):
        """Test dynamic assessment for execute operation."""
        assessment = controller.assess_operation("execute_command")

        # Should be detected as critical risk
        assert assessment.risk_level == RiskLevel.CRITICAL
        assert assessment.requires_approval is True

    def test_assess_safe_operation(self, controller):
        """Test assessment of safe operation."""
        assessment = controller.assess_operation("get_status")

        assert assessment.risk_level == RiskLevel.LOW
        assert assessment.requires_confirmation is False


class TestRiskControllerContentAssessment:
    """Tests for content assessment functionality."""

    @pytest.fixture
    def controller(self):
        """Create a risk controller."""
        return RiskController()

    def test_assess_content_with_email(self, controller):
        """Test detecting email in content."""
        assessment = controller.assess_content(
            "Contact user@example.com for support"
        )

        assert assessment.sensitive_data_detected is True
        assert "[EMAIL]" in assessment.masked_content

    def test_assess_content_with_phone(self, controller):
        """Test detecting phone number in content."""
        assessment = controller.assess_content(
            "Call 13812345678 for assistance"
        )

        assert assessment.sensitive_data_detected is True
        assert "[PHONE]" in assessment.masked_content

    def test_assess_content_with_credential(self, controller):
        """Test detecting credential in content."""
        assessment = controller.assess_content(
            "Use api_key: sk-1234567890abcdef"
        )

        assert assessment.sensitive_data_detected is True
        assert "[CREDENTIAL]" in assessment.masked_content

    def test_assess_clean_content(self, controller):
        """Test assessing content without sensitive data."""
        assessment = controller.assess_content(
            "The transformer TX-001 is operating normally"
        )

        assert assessment.sensitive_data_detected is False
        assert assessment.risk_level == RiskLevel.LOW

    def test_mask_sensitive_data(self, controller):
        """Test direct masking function."""
        text = "Email: user@example.com, Phone: 13812345678"
        masked, types = controller.mask_sensitive_data(text)

        assert "[EMAIL]" in masked
        assert "[PHONE]" in masked
        assert "user@example.com" not in masked


class TestRiskControllerConfirmation:
    """Tests for confirmation workflow."""

    @pytest.fixture
    def controller(self):
        """Create a risk controller."""
        return RiskController()

    def test_request_confirmation(self, controller):
        """Test requesting confirmation."""
        request = controller.request_confirmation(
            operation_id="delete_data",
            user_id="user-001",
            details={"record_ids": [1, 2, 3]},
        )

        assert request.request_id is not None
        assert request.operation == "delete_data"
        assert request.risk_level == RiskLevel.HIGH
        assert request.confirmed is None

    def test_confirm_operation(self, controller):
        """Test confirming an operation."""
        request = controller.request_confirmation(
            operation_id="delete_data",
            user_id="user-001",
        )

        updated = controller.confirm_operation(
            request_id=request.request_id,
            user_id="user-001",
            confirmed=True,
        )

        assert updated.confirmed is True
        assert updated.confirmed_by == "user-001"
        assert updated.confirmed_at is not None

    def test_reject_operation(self, controller):
        """Test rejecting an operation."""
        request = controller.request_confirmation(
            operation_id="delete_data",
            user_id="user-001",
        )

        updated = controller.confirm_operation(
            request_id=request.request_id,
            user_id="user-001",
            confirmed=False,
        )

        assert updated.confirmed is False

    def test_confirm_nonexistent_request(self, controller):
        """Test confirming a nonexistent request."""
        result = controller.confirm_operation(
            request_id="nonexistent",
            user_id="user-001",
            confirmed=True,
        )

        assert result is None

    def test_get_pending_confirmations(self, controller):
        """Test getting pending confirmations."""
        controller.request_confirmation(
            operation_id="delete_data",
            user_id="user-001",
        )
        controller.request_confirmation(
            operation_id="modify_config",
            user_id="user-002",
        )

        pending = controller.get_pending_confirmations()

        assert len(pending) == 2

    def test_is_confirmed(self, controller):
        """Test checking confirmation status."""
        request = controller.request_confirmation(
            operation_id="delete_data",
            user_id="user-001",
        )

        # Initially not confirmed
        assert controller.is_confirmed(request.request_id) is None

        # After confirmation
        controller.confirm_operation(
            request_id=request.request_id,
            user_id="user-001",
            confirmed=True,
        )

        assert controller.is_confirmed(request.request_id) is True


class TestRiskControllerApprovalCallback:
    """Tests for approval callbacks."""

    @pytest.fixture
    def controller(self):
        """Create a risk controller."""
        return RiskController()

    def test_register_approval_callback(self, controller):
        """Test registering approval callback."""
        callback_called = False
        received_request = None

        def approval_callback(request):
            nonlocal callback_called, received_request
            callback_called = True
            received_request = request

        controller.register_approval_callback(approval_callback)

        # Request operation that requires approval
        controller.request_confirmation(
            operation_id="execute_disposal",
            user_id="user-001",
        )

        assert callback_called is True
        assert received_request is not None


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
