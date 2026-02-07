# -*- coding: utf-8 -*-
"""
Pytest configuration for Grid AutoPilot tests.

Sets up Python path for shared modules and provides common fixtures used
across unit, integration, and performance tests.
"""

import sys
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

# ---------------------------------------------------------------------------
# Path setup
# ---------------------------------------------------------------------------
_project_root = Path(__file__).parents[1]
_shared_path = _project_root / "shared"
_chat_service_path = _project_root / "services" / "isdp"

if str(_shared_path) not in sys.path:
    sys.path.insert(0, str(_shared_path))

if str(_project_root) not in sys.path:
    sys.path.insert(0, str(_project_root))

if str(_chat_service_path) not in sys.path:
    sys.path.insert(0, str(_chat_service_path))


# ===========================================================================
# Mock Infrastructure Fixtures
# ===========================================================================


@pytest.fixture
def mock_asyncpg_pool():
    """Mock asyncpg connection pool.

    Returns an AsyncMock configured with acquire/release/close and a
    default connection with add_listener, execute, fetch, fetchrow.
    """
    from tests.factories import MockAsyncpgPoolFactory
    return MockAsyncpgPoolFactory.create()


@pytest.fixture
def mock_websocket():
    """Single mock WebSocket instance with send_json, close, accept."""
    from tests.factories import MockWebSocketFactory
    return MockWebSocketFactory.create()


@pytest.fixture
def mock_websocket_factory():
    """Callable that creates fresh mock WebSocket instances.

    Usage in tests::

        def test_multi_connect(mock_websocket_factory):
            ws1 = mock_websocket_factory()
            ws2 = mock_websocket_factory()
    """
    from tests.factories import MockWebSocketFactory
    return MockWebSocketFactory.create


@pytest.fixture
def mock_llm_client():
    """Mock LLM client with default successful response."""
    from tests.factories import MockLLMClientFactory
    return MockLLMClientFactory.create()


@pytest.fixture
def mock_llm_client_failing():
    """Mock LLM client that raises on API calls."""
    from tests.factories import MockLLMClientFactory
    return MockLLMClientFactory.create_failing()


@pytest.fixture
def mock_kafka_producer():
    """Mock Kafka producer with send/flush/start/stop."""
    from tests.factories import MockKafkaProducerFactory
    return MockKafkaProducerFactory.create()


@pytest.fixture
def mock_redis():
    """Mock Redis client with get/set/delete/publish."""
    from tests.factories import MockRedisFactory
    return MockRedisFactory.create()


# ===========================================================================
# Domain Model Fixtures
# ===========================================================================


@pytest.fixture
def sample_substation():
    """A default Substation model instance."""
    from tests.factories import SubstationFactory
    return SubstationFactory.create()


@pytest.fixture
def sample_transformer():
    """A default Transformer model instance."""
    from tests.factories import TransformerFactory
    return TransformerFactory.create()


@pytest.fixture
def sample_alarm():
    """A default AlarmEvent model instance."""
    from tests.factories import AlarmEventFactory
    return AlarmEventFactory.create()


@pytest.fixture
def sample_critical_alarm():
    """A critical-severity AlarmEvent."""
    from tests.factories import AlarmEventFactory
    return AlarmEventFactory.create_critical()


@pytest.fixture
def sample_measurement():
    """A default Measurement model instance."""
    from tests.factories import MeasurementFactory
    return MeasurementFactory.create()


# ===========================================================================
# Chat Agent State Fixtures
# ===========================================================================


@pytest.fixture
def chat_state():
    """A fresh ChatAgentState dict with defaults."""
    from tests.factories import ChatStateFactory
    return ChatStateFactory.create()


@pytest.fixture
def chat_state_with_message():
    """ChatAgentState with a human message pre-loaded.

    Returns a factory function so callers can specify the message::

        def test_route(chat_state_with_message):
            state = chat_state_with_message("查询实时数据")
    """
    from tests.factories import ChatStateFactory

    def _factory(content: str, **overrides):
        return ChatStateFactory.create_with_message(content, **overrides)

    return _factory


@pytest.fixture
def chat_state_executing():
    """ChatAgentState in EXECUTING status with task and plan."""
    from tests.factories import ChatStateFactory
    return ChatStateFactory.create_executing()


@pytest.fixture
def sample_task_definition():
    """A default TaskDefinition (GMCP query)."""
    from tests.factories import TaskDefinitionFactory
    return TaskDefinitionFactory.create()


@pytest.fixture
def sample_high_risk_task():
    """A high-risk FCDS TaskDefinition."""
    from tests.factories import TaskDefinitionFactory
    return TaskDefinitionFactory.create_high_risk()


@pytest.fixture
def sample_execution_plan():
    """An ExecutionPlan with 3 steps."""
    from tests.factories import ExecutionPlanFactory
    return ExecutionPlanFactory.create_with_steps(3)


@pytest.fixture
def sample_tool_result():
    """A successful ToolResult."""
    from tests.factories import ToolResultFactory
    return ToolResultFactory.create()


@pytest.fixture
def sample_tool_result_failure():
    """A failed ToolResult."""
    from tests.factories import ToolResultFactory
    return ToolResultFactory.create_failure()


# ===========================================================================
# Execution Store Fixtures
# ===========================================================================


@pytest.fixture
def sample_execution_summary():
    """A running ExecutionSummary."""
    from tests.factories import ExecutionSummaryFactory
    return ExecutionSummaryFactory.create()


@pytest.fixture
def sample_execution_completed():
    """A completed ExecutionSummary."""
    from tests.factories import ExecutionSummaryFactory
    return ExecutionSummaryFactory.create_completed()


@pytest.fixture
def execution_config_strict():
    """ExecutionConfig with strict limits (1 per user, 1 per session)."""
    from tests.factories import ExecutionConfigFactory
    return ExecutionConfigFactory.create_strict()


# ===========================================================================
# Notification Fixtures
# ===========================================================================


@pytest.fixture
def notification_manager(mock_asyncpg_pool):
    """NotificationManager with a mocked pool, ready to use."""
    from chat.services.notification_manager import NotificationManager
    return NotificationManager(mock_asyncpg_pool, max_connections_per_user=5)


@pytest.fixture
def sample_notification_payload():
    """Factory for notification payloads.

    Usage::

        def test_ws(sample_notification_payload):
            msg = sample_notification_payload(status="completed")
    """
    from tests.factories import NotificationPayloadFactory

    def _factory(**overrides):
        return NotificationPayloadFactory.execution_update(**overrides)

    return _factory
