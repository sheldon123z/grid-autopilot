# -*- coding: utf-8 -*-
"""
Test Factories for Grid AutoPilot.

Provides factory functions and classes for creating test instances of domain models.
Each factory produces valid, minimal instances with sensible defaults that can be
customized via keyword arguments.

Usage:
    from tests.factories import (
        SubstationFactory, TransformerFactory, AlarmEventFactory,
        ChatStateFactory, ExecutionSummaryFactory, TaskDefinitionFactory,
    )

    # Create with defaults
    substation = SubstationFactory.create()

    # Override specific fields
    alarm = AlarmEventFactory.create(severity="critical", device_id="DEV-001")

    # Create a batch
    alarms = AlarmEventFactory.create_batch(5, severity="major")
"""

from __future__ import annotations

import itertools
from datetime import datetime, timedelta, timezone
from typing import Any, Optional
from unittest.mock import AsyncMock, MagicMock
from uuid import uuid4


# ---------------------------------------------------------------------------
# Helper: auto-incrementing counters for unique IDs
# ---------------------------------------------------------------------------
_counters: dict[str, itertools.count] = {}


def _next_id(prefix: str = "id") -> str:
    if prefix not in _counters:
        _counters[prefix] = itertools.count(1)
    return f"{prefix}-{next(_counters[prefix])}"


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _uuid() -> str:
    return str(uuid4())


# ---------------------------------------------------------------------------
# Base Factory
# ---------------------------------------------------------------------------
class _BaseFactory:
    """Base factory with batch creation support."""

    @classmethod
    def _defaults(cls) -> dict[str, Any]:
        raise NotImplementedError

    @classmethod
    def create(cls, **overrides: Any) -> Any:
        """Create a single instance with optional overrides."""
        data = cls._defaults()
        data.update(overrides)
        return cls._build(data)

    @classmethod
    def create_batch(cls, count: int, **overrides: Any) -> list[Any]:
        """Create multiple instances."""
        return [cls.create(**overrides) for _ in range(count)]

    @classmethod
    def _build(cls, data: dict[str, Any]) -> Any:
        raise NotImplementedError

    @classmethod
    def as_dict(cls, **overrides: Any) -> dict[str, Any]:
        """Return raw dict instead of model instance."""
        data = cls._defaults()
        data.update(overrides)
        return data


# ===========================================================================
# Equipment Factories (shared/models/equipment.py)
# ===========================================================================

class SubstationFactory(_BaseFactory):
    """Factory for Substation model instances."""

    @classmethod
    def _defaults(cls) -> dict[str, Any]:
        seq = _next_id("sub")
        return {
            "name": f"变电站-{seq}",
            "voltage_levels": ["220kV", "110kV"],
            "region": "华东",
            "status": "normal",
        }

    @classmethod
    def _build(cls, data: dict[str, Any]) -> Any:
        from shared.models.equipment import Substation
        return Substation(**data)


class TransformerFactory(_BaseFactory):
    """Factory for Transformer model instances."""

    @classmethod
    def _defaults(cls) -> dict[str, Any]:
        seq = _next_id("xfm")
        return {
            "name": f"主变-{seq}",
            "substation_id": _uuid(),
            "rated_capacity_mva": 180.0,
            "voltage_ratio": "220/110kV",
            "winding_type": "two_winding",
            "cooling_type": "ONAN",
            "status": "normal",
        }

    @classmethod
    def _build(cls, data: dict[str, Any]) -> Any:
        from shared.models.equipment import Transformer
        return Transformer(**data)


class SwitchFactory(_BaseFactory):
    """Factory for Switch model instances."""

    @classmethod
    def _defaults(cls) -> dict[str, Any]:
        seq = _next_id("sw")
        return {
            "name": f"断路器-{seq}",
            "substation_id": _uuid(),
            "switch_type": "circuit_breaker",
            "position": "closed",
            "controllable": True,
            "rated_current_a": 3150.0,
            "rated_voltage_kv": 110.0,
        }

    @classmethod
    def _build(cls, data: dict[str, Any]) -> Any:
        from shared.models.equipment import Switch
        return Switch(**data)


class LineFactory(_BaseFactory):
    """Factory for Line model instances."""

    @classmethod
    def _defaults(cls) -> dict[str, Any]:
        seq = _next_id("line")
        return {
            "name": f"线路-{seq}",
            "from_substation_id": _uuid(),
            "to_substation_id": _uuid(),
            "voltage_level": "110kV",
            "length_km": 25.5,
            "conductor_type": "LGJ-240/30",
            "line_type": "overhead",
            "status": "normal",
            "impedance_r": 0.132,
            "impedance_x": 0.386,
            "impedance_b": 2.74e-6,
        }

    @classmethod
    def _build(cls, data: dict[str, Any]) -> Any:
        from shared.models.equipment import Line
        return Line(**data)


class BusbarFactory(_BaseFactory):
    """Factory for Busbar model instances."""

    @classmethod
    def _defaults(cls) -> dict[str, Any]:
        seq = _next_id("bus")
        return {
            "name": f"母线-{seq}",
            "substation_id": _uuid(),
            "voltage_level": "110kV",
            "busbar_type": "double",
            "status": "normal",
        }

    @classmethod
    def _build(cls, data: dict[str, Any]) -> Any:
        from shared.models.equipment import Busbar
        return Busbar(**data)


# ===========================================================================
# Event Factories (shared/models/event.py)
# ===========================================================================

class AlarmEventFactory(_BaseFactory):
    """Factory for AlarmEvent model instances."""

    @classmethod
    def _defaults(cls) -> dict[str, Any]:
        return {
            "device_id": _next_id("dev"),
            "alarm_type": "overload",
            "severity": "major",
            "description": "设备过负荷告警",
            "source": "SCADA",
        }

    @classmethod
    def _build(cls, data: dict[str, Any]) -> Any:
        from shared.models.event import AlarmEvent
        return AlarmEvent(**data)

    @classmethod
    def create_critical(cls, **overrides: Any) -> Any:
        """Convenience: create a critical alarm."""
        defaults = {"severity": "critical", "alarm_type": "protection_trip",
                     "description": "保护跳闸告警"}
        defaults.update(overrides)
        return cls.create(**defaults)


class OperationEventFactory(_BaseFactory):
    """Factory for OperationEvent model instances."""

    @classmethod
    def _defaults(cls) -> dict[str, Any]:
        return {
            "device_id": _next_id("dev"),
            "operation_type": "switch_open",
            "description": "断路器分闸操作",
            "initiated_by": "operator-1",
            "is_manual": True,
            "success": True,
        }

    @classmethod
    def _build(cls, data: dict[str, Any]) -> Any:
        from shared.models.event import OperationEvent
        return OperationEvent(**data)


# ===========================================================================
# Measurement Factories (shared/models/measurement.py)
# ===========================================================================

class MeasurementFactory(_BaseFactory):
    """Factory for Measurement model instances."""

    @classmethod
    def _defaults(cls) -> dict[str, Any]:
        return {
            "device_id": _next_id("dev"),
            "measurement_type": "voltage",
            "value": 110.5,
            "quality": 0,  # GOOD
            "unit": "kV",
            "source": "SCADA",
        }

    @classmethod
    def _build(cls, data: dict[str, Any]) -> Any:
        from shared.models.measurement import Measurement
        return Measurement(**data)


# ===========================================================================
# Chat Agent State Factories (services/isdp/chat/agent/state.py)
# ===========================================================================

class TaskDefinitionFactory(_BaseFactory):
    """Factory for TaskDefinition (chat routing result)."""

    @classmethod
    def _defaults(cls) -> dict[str, Any]:
        return {
            "module": "gmcp",
            "task_type": "query",
            "sub_module": "data-ingestion",
            "intent": "查询实时数据",
            "entities": [],
            "requires_planning": False,
            "suggested_tools": ["fetch_realtime_data"],
            "risk_level": "low",
        }

    @classmethod
    def _build(cls, data: dict[str, Any]) -> Any:
        from chat.agent.state import TaskDefinition
        return TaskDefinition(**data)

    @classmethod
    def create_high_risk(cls, **overrides: Any) -> Any:
        """Convenience: high-risk FCDS task."""
        defaults = {
            "module": "fcds",
            "task_type": "action",
            "sub_module": "decision",
            "intent": "执行故障处置方案",
            "requires_planning": True,
            "risk_level": "high",
        }
        defaults.update(overrides)
        return cls.create(**defaults)


class ToolCallFactory(_BaseFactory):
    """Factory for ToolCall instances."""

    @classmethod
    def _defaults(cls) -> dict[str, Any]:
        return {
            "name": "fetch_realtime_data",
            "params": {"device_id": "DEV-001"},
            "requires_confirmation": False,
        }

    @classmethod
    def _build(cls, data: dict[str, Any]) -> Any:
        from chat.agent.state import ToolCall
        return ToolCall(**data)


class ToolResultFactory(_BaseFactory):
    """Factory for ToolResult instances."""

    @classmethod
    def _defaults(cls) -> dict[str, Any]:
        return {
            "tool_call_id": _uuid(),
            "tool": "fetch_realtime_data",
            "success": True,
            "data": {"voltage": 110.5, "unit": "kV"},
            "duration_ms": 120,
        }

    @classmethod
    def _build(cls, data: dict[str, Any]) -> Any:
        from chat.agent.state import ToolResult
        return ToolResult(**data)

    @classmethod
    def create_failure(cls, **overrides: Any) -> Any:
        """Convenience: failed tool result."""
        defaults = {
            "success": False,
            "data": None,
            "error": "Service unavailable",
            "duration_ms": 5000,
        }
        defaults.update(overrides)
        return cls.create(**defaults)


class PlanStepFactory(_BaseFactory):
    """Factory for PlanStep instances."""

    @classmethod
    def _defaults(cls) -> dict[str, Any]:
        seq = _next_id("step")
        return {
            "step_id": seq,
            "phase": "EXECUTION",
            "title": f"执行步骤 {seq}",
            "description": "执行数据采集操作",
            "tools": [],
            "status": "pending",
            "requires_confirmation": False,
            "estimated_duration_seconds": 30,
        }

    @classmethod
    def _build(cls, data: dict[str, Any]) -> Any:
        from chat.agent.state import PlanStep
        return PlanStep(**data)


class ExecutionPlanFactory(_BaseFactory):
    """Factory for ExecutionPlan instances."""

    @classmethod
    def _defaults(cls) -> dict[str, Any]:
        return {
            "steps": [],
            "total_estimated_duration_seconds": 60,
        }

    @classmethod
    def _build(cls, data: dict[str, Any]) -> Any:
        from chat.agent.state import ExecutionPlan
        return ExecutionPlan(**data)

    @classmethod
    def create_with_steps(cls, num_steps: int = 3, **overrides: Any) -> Any:
        """Create a plan with N pre-built steps."""
        steps = [PlanStepFactory.create() for _ in range(num_steps)]
        return cls.create(
            steps=steps,
            total_estimated_duration_seconds=30 * num_steps,
            **overrides,
        )


class ChatStateFactory:
    """Factory for ChatAgentState dicts."""

    @classmethod
    def create(cls, **overrides: Any) -> dict[str, Any]:
        """Create an initial ChatAgentState dict."""
        from chat.agent.state import create_initial_chat_state
        state = create_initial_chat_state(
            session_id=overrides.pop("session_id", _uuid()),
            user_id=overrides.pop("user_id", "test-user"),
            max_retries=overrides.pop("max_retries", 3),
        )
        state.update(overrides)
        return state

    @classmethod
    def create_with_message(cls, content: str, **overrides: Any) -> dict[str, Any]:
        """Create state with a human message pre-loaded."""
        state = cls.create(**overrides)
        msg = MagicMock(type="human", content=content)
        state["messages"] = [msg]
        return state

    @classmethod
    def create_executing(cls, **overrides: Any) -> dict[str, Any]:
        """Create state in executing status with a task and plan."""
        from chat.agent.state import ExecutionStatus
        task = TaskDefinitionFactory.create()
        plan = ExecutionPlanFactory.create_with_steps(3)
        defaults = {
            "task": task,
            "plan": plan,
            "status": ExecutionStatus.EXECUTING,
            "next_action": "execute",
        }
        defaults.update(overrides)
        return cls.create(**defaults)


# ===========================================================================
# Execution Tracking Factories (services/isdp/chat/executions/)
# ===========================================================================

class ExecutionSummaryFactory(_BaseFactory):
    """Factory for ExecutionSummary model instances."""

    @classmethod
    def _defaults(cls) -> dict[str, Any]:
        now = _now_iso()
        return {
            "execution_id": _uuid(),
            "session_id": _uuid(),
            "user_id": "test-user",
            "source": "chat-agent",
            "source_ref": "session-ref",
            "title": "测试执行",
            "status": "running",
            "created_at": now,
            "updated_at": now,
        }

    @classmethod
    def _build(cls, data: dict[str, Any]) -> Any:
        from chat.executions.models import ExecutionSummary
        return ExecutionSummary(**data)

    @classmethod
    def create_completed(cls, **overrides: Any) -> Any:
        """Convenience: completed execution."""
        now = _now_iso()
        defaults = {"status": "completed", "completed_at": now}
        defaults.update(overrides)
        return cls.create(**defaults)


class ExecutionEventRecordFactory(_BaseFactory):
    """Factory for ExecutionEventRecord instances."""

    @classmethod
    def _defaults(cls) -> dict[str, Any]:
        return {
            "cursor": 1,
            "event_type": "status_change",
            "timestamp": _now_iso(),
            "data": {"old_status": "pending", "new_status": "running"},
        }

    @classmethod
    def _build(cls, data: dict[str, Any]) -> Any:
        from chat.executions.models import ExecutionEventRecord
        return ExecutionEventRecord(**data)


class ExecutionConfigFactory(_BaseFactory):
    """Factory for ExecutionConfig instances."""

    @classmethod
    def _defaults(cls) -> dict[str, Any]:
        return {
            "retention_hours": 24,
            "event_buffer_size": 500,
            "max_concurrent_per_user": 3,
            "max_concurrent_per_session": 1,
            "cleanup_interval_seconds": 300,
        }

    @classmethod
    def _build(cls, data: dict[str, Any]) -> Any:
        from chat.executions.config import ExecutionConfig
        return ExecutionConfig(**data)

    @classmethod
    def create_strict(cls, **overrides: Any) -> Any:
        """Convenience: strict limits for testing limit enforcement."""
        defaults = {
            "max_concurrent_per_user": 1,
            "max_concurrent_per_session": 1,
            "retention_hours": 1,
        }
        defaults.update(overrides)
        return cls.create(**defaults)


# ===========================================================================
# Mock Factories (for external dependencies)
# ===========================================================================

class MockWebSocketFactory:
    """Factory for mock WebSocket instances."""

    @classmethod
    def create(cls, **overrides: Any) -> AsyncMock:
        ws = AsyncMock()
        ws.send_json = AsyncMock()
        ws.send_text = AsyncMock()
        ws.receive_json = AsyncMock(return_value={"type": "pong"})
        ws.close = AsyncMock()
        ws.accept = AsyncMock()
        for key, val in overrides.items():
            setattr(ws, key, val)
        return ws

    @classmethod
    def create_batch(cls, count: int, **overrides: Any) -> list[AsyncMock]:
        return [cls.create(**overrides) for _ in range(count)]

    @classmethod
    def create_failing(cls, error: Exception | None = None) -> AsyncMock:
        """WebSocket that raises on send."""
        ws = cls.create()
        ws.send_json = AsyncMock(
            side_effect=error or Exception("Connection closed")
        )
        return ws


class MockAsyncpgPoolFactory:
    """Factory for mock asyncpg connection pools."""

    @classmethod
    def create(cls, **overrides: Any) -> AsyncMock:
        pool = AsyncMock()
        conn = AsyncMock()
        conn.add_listener = AsyncMock()
        conn.execute = AsyncMock()
        conn.fetch = AsyncMock(return_value=[])
        conn.fetchrow = AsyncMock(return_value=None)
        pool.acquire = AsyncMock(return_value=conn)
        pool.release = AsyncMock()
        pool.close = AsyncMock()
        # Make pool usable as async context manager
        pool.__aenter__ = AsyncMock(return_value=pool)
        pool.__aexit__ = AsyncMock(return_value=False)
        for key, val in overrides.items():
            setattr(pool, key, val)
        return pool


class MockLLMClientFactory:
    """Factory for mock LLM client instances."""

    @classmethod
    def create(cls, response: str = "这是一个测试回答", **overrides: Any) -> AsyncMock:
        client = AsyncMock()
        # Default chat completion response
        mock_choice = MagicMock()
        mock_choice.message.content = response
        mock_response = MagicMock()
        mock_response.choices = [mock_choice]
        mock_response.usage.total_tokens = 100
        client.chat.completions.create = AsyncMock(return_value=mock_response)
        for key, val in overrides.items():
            setattr(client, key, val)
        return client

    @classmethod
    def create_failing(cls, error: Exception | None = None) -> AsyncMock:
        """LLM client that raises on API call."""
        client = AsyncMock()
        client.chat.completions.create = AsyncMock(
            side_effect=error or Exception("LLM service unavailable")
        )
        return client

    @classmethod
    def create_streaming(cls, chunks: list[str] | None = None) -> AsyncMock:
        """LLM client with streaming response."""
        if chunks is None:
            chunks = ["这是", "一个", "流式", "回答"]
        client = AsyncMock()

        async def mock_stream(*args: Any, **kwargs: Any) -> Any:
            for chunk_text in chunks:
                chunk = MagicMock()
                chunk.choices = [MagicMock()]
                chunk.choices[0].delta.content = chunk_text
                yield chunk

        client.chat.completions.create = mock_stream
        return client


class MockKafkaProducerFactory:
    """Factory for mock Kafka producer instances."""

    @classmethod
    def create(cls, **overrides: Any) -> AsyncMock:
        producer = AsyncMock()
        producer.send = AsyncMock()
        producer.send_and_wait = AsyncMock()
        producer.flush = AsyncMock()
        producer.start = AsyncMock()
        producer.stop = AsyncMock()
        for key, val in overrides.items():
            setattr(producer, key, val)
        return producer


class MockRedisFactory:
    """Factory for mock Redis client instances."""

    @classmethod
    def create(cls, **overrides: Any) -> AsyncMock:
        redis = AsyncMock()
        redis.get = AsyncMock(return_value=None)
        redis.set = AsyncMock(return_value=True)
        redis.delete = AsyncMock(return_value=1)
        redis.exists = AsyncMock(return_value=0)
        redis.expire = AsyncMock(return_value=True)
        redis.ttl = AsyncMock(return_value=-1)
        redis.publish = AsyncMock(return_value=1)
        redis.close = AsyncMock()
        for key, val in overrides.items():
            setattr(redis, key, val)
        return redis


# ===========================================================================
# Notification / WebSocket Message Factories
# ===========================================================================

class NotificationPayloadFactory:
    """Factory for WebSocket notification message payloads."""

    @classmethod
    def execution_update(
        cls,
        execution_id: str | None = None,
        user_id: str = "test-user",
        status: str = "running",
        progress: float = 50.0,
        **overrides: Any,
    ) -> dict[str, Any]:
        payload = {
            "type": "execution_update",
            "payload": {
                "user_id": user_id,
                "execution_id": execution_id or _uuid(),
                "status": status,
                "progress": progress,
                "title": "测试任务",
                "step_title": "处理中",
                "timestamp": _now_iso(),
            },
        }
        payload["payload"].update(overrides)
        return payload

    @classmethod
    def execution_complete(
        cls,
        execution_id: str | None = None,
        user_id: str = "test-user",
        **overrides: Any,
    ) -> dict[str, Any]:
        now = _now_iso()
        payload = {
            "type": "execution_complete",
            "payload": {
                "user_id": user_id,
                "execution_id": execution_id or _uuid(),
                "status": "completed",
                "completed_at": now,
                "timestamp": now,
            },
        }
        payload["payload"].update(overrides)
        return payload

    @classmethod
    def pg_notify_data(
        cls,
        user_id: str = "test-user",
        execution_id: str | None = None,
        status: str = "running",
        **overrides: Any,
    ) -> dict[str, Any]:
        """Data as received from PostgreSQL NOTIFY."""
        data = {
            "user_id": user_id,
            "execution_id": execution_id or _uuid(),
            "status": status,
            "progress": 50.0,
            "title": "测试任务",
        }
        data.update(overrides)
        return data


# ===========================================================================
# Auth / User Factories (for API testing)
# ===========================================================================

class UserFactory:
    """Factory for user-related test data."""

    @classmethod
    def create_credentials(
        cls,
        username: str | None = None,
        password: str = "TestPass123!",
        **overrides: Any,
    ) -> dict[str, Any]:
        return {
            "username": username or f"testuser-{_next_id('usr')}",
            "password": password,
            **overrides,
        }

    @classmethod
    def create_token_payload(
        cls,
        user_id: str | None = None,
        username: str = "testuser",
        role: str = "operator",
        **overrides: Any,
    ) -> dict[str, Any]:
        """JWT token payload for testing."""
        now = datetime.now(timezone.utc)
        return {
            "sub": user_id or _uuid(),
            "username": username,
            "role": role,
            "iat": int(now.timestamp()),
            "exp": int((now + timedelta(hours=1)).timestamp()),
            **overrides,
        }

    @classmethod
    def create_jwt_header(
        cls,
        token: str = "test-jwt-token",
    ) -> dict[str, str]:
        """Authorization header dict."""
        return {"Authorization": f"Bearer {token}"}
