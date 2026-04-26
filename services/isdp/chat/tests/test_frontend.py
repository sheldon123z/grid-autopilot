"""
Tests for Frontend Interaction Components

Tests cover quick actions, card actions, and event models.
"""

import pytest
from chat.agent.frontend.card_actions import (CardActionResult, CardActionType,
                                              get_card_action_registry)
from chat.agent.frontend.events import (CardEvent, DoneEvent, ErrorEvent,
                                        EventType, MessageEvent, ProgressEvent,
                                        StatusEvent, ToolCallEvent,
                                        ToolResultEvent, create_event)
from chat.agent.frontend.quick_actions import (QuickAction,
                                               QuickActionCategory,
                                               get_quick_action_registry)


class TestQuickAction:
    """Tests for QuickAction"""

    def test_generate_message_no_params(self):
        """Test generating message without parameters"""
        action = QuickAction(
            id="test_action",
            label="Test Action",
            description="A test action",
            category=QuickActionCategory.QUERY,
            message_template="Show all active alarms",
        )

        message = action.generate_message()
        assert message == "Show all active alarms"

    def test_generate_message_with_params(self):
        """Test generating message with parameters"""
        action = QuickAction(
            id="query_device",
            label="Query Device",
            description="Query device data",
            category=QuickActionCategory.QUERY,
            message_template="Query {device_id} status",
            requires_params=True,
        )

        message = action.generate_message({"device_id": "XF001"})
        assert message == "Query XF001 status"

    def test_generate_message_fallback_to_label(self):
        """Test that missing template falls back to label"""
        action = QuickAction(
            id="test_action",
            label="Test Label",
            description="A test action",
            category=QuickActionCategory.QUERY,
        )

        message = action.generate_message()
        assert message == "Test Label"


class TestQuickActionRegistry:
    """Tests for QuickActionRegistry"""

    def setup_method(self):
        """Get registry instance"""
        self.registry = get_quick_action_registry()

    def test_singleton_pattern(self):
        """Test that registry is a singleton"""
        registry1 = get_quick_action_registry()
        registry2 = get_quick_action_registry()
        assert registry1 is registry2

    def test_default_actions_registered(self):
        """Test that default actions are registered"""
        actions = self.registry.list_all()
        assert len(actions) > 0

        # Check for some expected actions
        action_ids = [a.id for a in actions]
        assert "view_active_alarms" in action_ids
        assert "query_realtime_data" in action_ids

    def test_get_by_category(self):
        """Test getting actions by category"""
        query_actions = self.registry.get_by_category(QuickActionCategory.QUERY)
        assert len(query_actions) > 0
        assert all(a.category == QuickActionCategory.QUERY for a in query_actions)

        diagnosis_actions = self.registry.get_by_category(QuickActionCategory.DIAGNOSIS)
        assert len(diagnosis_actions) > 0
        assert all(a.category == QuickActionCategory.DIAGNOSIS for a in diagnosis_actions)

    def test_get_by_tags(self):
        """Test getting actions by tags"""
        alarm_actions = self.registry.get_by_tags(["alarm"])
        assert len(alarm_actions) > 0
        assert all(any("alarm" in t for t in a.tags) for a in alarm_actions)

    def test_to_frontend_format(self):
        """Test converting to frontend format"""
        frontend_actions = self.registry.to_frontend_format()

        assert len(frontend_actions) > 0
        for action in frontend_actions:
            assert "id" in action
            assert "label" in action
            assert "description" in action
            assert "category" in action
            assert "requiresParams" in action

    def test_register_custom_action(self):
        """Test registering a custom action"""
        custom_action = QuickAction(
            id="custom_action",
            label="Custom Action",
            description="A custom action",
            category=QuickActionCategory.OPERATION,
            message_template="Execute custom action",
        )

        self.registry.register(custom_action)
        retrieved = self.registry.get("custom_action")

        assert retrieved is custom_action
        assert retrieved.label == "Custom Action"


class TestCardActionRegistry:
    """Tests for CardActionRegistry"""

    def setup_method(self):
        """Get registry instance"""
        self.registry = get_card_action_registry()

    def test_singleton_pattern(self):
        """Test that registry is a singleton"""
        registry1 = get_card_action_registry()
        registry2 = get_card_action_registry()
        assert registry1 is registry2

    def test_default_handlers_registered(self):
        """Test that default handlers are registered"""
        # Check for diagnosis card handlers
        diagnosis_handlers = self.registry.get_actions_for_card("DiagnosisCard")
        assert len(diagnosis_handlers) > 0

        # Check for ticket card handlers
        ticket_handlers = self.registry.get_actions_for_card("TicketDraftCard")
        assert len(ticket_handlers) > 0

    def test_get_handler(self):
        """Test getting a specific handler"""
        handler = self.registry.get("DiagnosisCard", "diagnosis_confirm")
        assert handler is not None
        assert handler.action_type == CardActionType.CONFIRM

    def test_to_frontend_format(self):
        """Test converting to frontend format"""
        actions = self.registry.to_frontend_format("DiagnosisCard")

        assert len(actions) > 0
        for action in actions:
            assert "actionId" in action
            assert "type" in action
            assert "label" in action

    @pytest.mark.asyncio
    async def test_execute_action(self):
        """Test executing a card action"""
        result = await self.registry.execute_action(
            card_type="DiagnosisCard",
            action_id="diagnosis_confirm",
            card_data={"diagnosis_id": "diag_001"},
        )

        assert isinstance(result, CardActionResult)
        assert result.success is True
        assert "diag_001" in result.message

    @pytest.mark.asyncio
    async def test_execute_unknown_action(self):
        """Test executing an unknown action"""
        result = await self.registry.execute_action(
            card_type="UnknownCard",
            action_id="unknown_action",
            card_data={},
        )

        assert result.success is False
        assert "Unknown" in result.message


class TestAgentEvents:
    """Tests for Agent Event models"""

    def test_status_event(self):
        """Test StatusEvent creation and serialization"""
        event = StatusEvent(
            status="executing",
            message="Starting execution",
            execution_id="exec_001",
        )

        assert event.event_type == EventType.STATUS
        data = event.to_dict()
        assert data["status"] == "executing"
        assert data["message"] == "Starting execution"

    def test_progress_event(self):
        """Test ProgressEvent creation and serialization"""
        event = ProgressEvent(
            current_step=2,
            total_steps=5,
            step_title="Analyzing data",
            percentage=40.0,
            execution_id="exec_001",
        )

        assert event.event_type == EventType.PROGRESS
        data = event.to_dict()
        assert data["current_step"] == 2
        assert data["total_steps"] == 5
        assert data["percentage"] == 40.0

    def test_tool_call_event(self):
        """Test ToolCallEvent creation and serialization"""
        event = ToolCallEvent(
            tool_name="fetch_realtime_data",
            tool_params={"device_id": "XF001"},
            tool_call_id="call_001",
        )

        assert event.event_type == EventType.TOOL_CALL
        data = event.to_dict()
        assert data["tool_name"] == "fetch_realtime_data"
        assert data["tool_params"]["device_id"] == "XF001"

    def test_tool_result_event(self):
        """Test ToolResultEvent creation and serialization"""
        event = ToolResultEvent(
            tool_call_id="call_001",
            tool_name="fetch_realtime_data",
            success=True,
            result_summary="Data fetched successfully",
            duration_ms=150,
            data={"voltage": 220.5},
        )

        assert event.event_type == EventType.TOOL_RESULT
        data = event.to_dict()
        assert data["success"] is True
        assert data["duration_ms"] == 150

    def test_card_event(self):
        """Test CardEvent creation and serialization"""
        event = CardEvent(
            card_id="card_001",
            card_type="DiagnosisCard",
            title="Fault Diagnosis",
            content={"fault_type": "short_circuit"},
            actions=[{"label": "Confirm", "action": "confirm"}],
        )

        assert event.event_type == EventType.CARD
        data = event.to_dict()
        assert data["card_type"] == "DiagnosisCard"
        assert len(data["actions"]) == 1

    def test_message_event(self):
        """Test MessageEvent creation and serialization"""
        event = MessageEvent(
            content="Processing your request...",
            role="assistant",
            is_partial=True,
        )

        assert event.event_type == EventType.MESSAGE
        data = event.to_dict()
        assert data["is_partial"] is True

    def test_error_event(self):
        """Test ErrorEvent creation and serialization"""
        event = ErrorEvent(
            error_code="TOOL_EXECUTION_FAILED",
            error_message="Failed to connect to service",
            recoverable=True,
            retry_action="retry_tool_call",
        )

        assert event.event_type == EventType.ERROR
        data = event.to_dict()
        assert data["error_code"] == "TOOL_EXECUTION_FAILED"
        assert data["recoverable"] is True

    def test_done_event(self):
        """Test DoneEvent creation and serialization"""
        event = DoneEvent(
            success=True,
            summary="Task completed successfully",
            cards_count=3,
            execution_time_ms=5000,
        )

        assert event.event_type == EventType.DONE
        data = event.to_dict()
        assert data["success"] is True
        assert data["cards_count"] == 3

    def test_event_to_sse(self):
        """Test converting event to SSE format"""
        event = StatusEvent(
            status="routing",
            message="Routing request",
        )

        sse = event.to_sse()
        assert sse.startswith("event: status\n")
        assert "data:" in sse
        assert sse.endswith("\n\n")

    def test_create_event_factory(self):
        """Test create_event factory function"""
        event = create_event(
            EventType.STATUS,
            status="planning",
            message="Creating plan",
        )

        assert isinstance(event, StatusEvent)
        assert event.status == "planning"

        event = create_event(
            EventType.ERROR,
            error_code="TEST_ERROR",
            error_message="Test error",
        )

        assert isinstance(event, ErrorEvent)
        assert event.error_code == "TEST_ERROR"
