"""
Integration clients for fault assistant.

Connects to alarm fusion, diagnosis, decision, and chat services.
"""

from __future__ import annotations

import json
from datetime import datetime
from typing import Any, AsyncGenerator, Optional

import httpx

from ..models.alarm import AlarmSeverity, AlarmType, RawAlarm

try:
    import websockets
except ImportError:  # pragma: no cover - optional dependency
    websockets = None


def _parse_datetime(value: Any) -> datetime:
    if isinstance(value, datetime):
        return value
    if isinstance(value, str):
        try:
            return datetime.fromisoformat(value)
        except ValueError:
            return datetime.utcnow()
    return datetime.utcnow()


def _map_alarm_type(value: Any) -> AlarmType:
    try:
        return AlarmType(str(value))
    except ValueError:
        return AlarmType.OTHER


def _map_alarm_severity(value: Any) -> AlarmSeverity:
    try:
        return AlarmSeverity(str(value))
    except ValueError:
        return AlarmSeverity.WARNING


def alarm_event_to_raw(event: dict[str, Any]) -> RawAlarm:
    """Convert alarm-fusion event payload to RawAlarm."""
    return RawAlarm(
        id=str(event.get("alarm_id") or event.get("id") or event.get("alarmId")),
        type=_map_alarm_type(event.get("alarm_type") or event.get("type")),
        severity=_map_alarm_severity(event.get("severity")),
        device_id=str(event.get("device_id") or event.get("deviceId") or "unknown"),
        device_type=str(event.get("device_type") or event.get("deviceType") or ""),
        substation=str(event.get("substation_id") or event.get("substation") or ""),
        message=str(event.get("description") or event.get("message") or ""),
        timestamp=_parse_datetime(event.get("timestamp")),
        parameters={
            "source": event.get("source"),
            "measured_value": event.get("measured_value"),
            "threshold_value": event.get("threshold_value"),
            "correlation_id": event.get("correlation_id"),
            "voltage_level": event.get("voltage_level"),
        },
        acknowledged=bool(event.get("acknowledged", False)),
    )


class AlarmStreamClient:
    """WebSocket client for alarm fusion service."""

    def __init__(self, ws_url: str = "ws://localhost:8030/ws/alarms"):
        self.ws_url = ws_url

    async def stream(
        self, topics: Optional[list[str]] = None
    ) -> AsyncGenerator[dict[str, Any], None]:
        if websockets is None:
            raise RuntimeError("websockets package is required for alarm streaming")

        topics = topics or ["alarms"]
        async with websockets.connect(self.ws_url) as websocket:
            await websocket.send(json.dumps({"type": "subscribe", "topics": topics}))

            async for message in websocket:
                payload = json.loads(message)
                if payload.get("type") == "alarm":
                    yield payload.get("data", {})


class DiagnosisClient:
    """HTTP client for diagnosis service."""

    def __init__(self, base_url: str = "http://localhost:8040", timeout_seconds: float = 5.0):
        self._client = httpx.AsyncClient(base_url=base_url, timeout=timeout_seconds)

    async def diagnose(
        self,
        event_id: str,
        alarms: list[dict[str, Any]],
        electrical_features: Optional[dict[str, Any]] = None,
        measurements: Optional[list[dict[str, Any]]] = None,
        topology: Optional[dict[str, Any]] = None,
        historical_context: Optional[dict[str, Any]] = None,
    ) -> dict[str, Any]:
        payload = {
            "event_id": event_id,
            "electrical_features": electrical_features or {},
            "alarms": alarms,
            "measurements": measurements or [],
            "topology": topology or {},
            "historical_context": historical_context,
        }
        response = await self._client.post("/v1/diagnose", json=payload)
        response.raise_for_status()
        return response.json()

    async def close(self) -> None:
        await self._client.aclose()


class DecisionClient:
    """HTTP client for decision service."""

    def __init__(self, base_url: str = "http://localhost:8050", timeout_seconds: float = 5.0):
        self._client = httpx.AsyncClient(base_url=base_url, timeout=timeout_seconds)

    async def decide(
        self,
        fault_id: str,
        fault_scenario: dict[str, Any],
        constraints: Optional[dict[str, Any]] = None,
        max_steps: int = 10,
    ) -> dict[str, Any]:
        payload = {
            "fault_id": fault_id,
            "fault_scenario": fault_scenario,
            "constraints": constraints or {},
            "max_steps": max_steps,
        }
        response = await self._client.post("/v1/decide", json=payload)
        response.raise_for_status()
        return response.json()

    async def close(self) -> None:
        await self._client.aclose()


class ChatServiceClient:
    """HTTP client for chat service notifications."""

    def __init__(self, base_url: str = "http://localhost:8005", timeout_seconds: float = 5.0):
        self._client = httpx.AsyncClient(base_url=base_url, timeout=timeout_seconds)

    async def send_message(
        self,
        session_id: str,
        content: str,
        context: Optional[dict[str, Any]] = None,
    ) -> dict[str, Any]:
        payload = {
            "content": content,
            "stream": False,
            "context": context or {},
        }
        response = await self._client.post(
            f"/api/v1/chat/sessions/{session_id}/messages",
            json=payload,
        )
        response.raise_for_status()
        return response.json()

    async def close(self) -> None:
        await self._client.aclose()
