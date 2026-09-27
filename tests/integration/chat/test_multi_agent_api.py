"""
Integration Tests for Multi-Agent API Endpoints

Tests include:
- POST /agent/run endpoint
- WebSocket /agent/stream endpoint
- GET /agent/state endpoint
- POST /agent/intervention/resolve endpoint
- GET /agent/history endpoint
- GET /agent/todo endpoint
- GET /agent/health endpoint
- GET/PUT /agent/config endpoint
- POST /agent/cancel endpoint

Note: These tests use standalone Pydantic models and FastAPI routes
to avoid complex import dependencies from the actual service.
"""

import sys
import time
from datetime import UTC, datetime, timezone
from pathlib import Path
from typing import Any, Optional
from unittest.mock import AsyncMock, MagicMock
from uuid import uuid4

import pytest
from fastapi import (APIRouter, Depends, FastAPI, HTTPException, WebSocket,
                     WebSocketDisconnect)
from fastapi.testclient import TestClient
from pydantic import BaseModel, Field

# ========== Request/Response Models (Copied for isolation) ==========


class AgentRunRequest(BaseModel):
    """Request to run agent (non-streaming)"""

    message: str = Field(..., max_length=10000, description="User message")
    session_id: str | None = Field(None, description="Session ID")
    context: dict[str, Any] | None = Field(None, description="Additional context")


class AgentRunResponse(BaseModel):
    """Agent run response"""

    session_id: str
    result: str | None = None
    messages: list[dict[str, Any]] = Field(default_factory=list)
    tool_calls: list[dict[str, Any]] = Field(default_factory=list)
    duration_ms: int = 0
    token_usage: dict[str, int] = Field(default_factory=dict)


class AgentStateResponse(BaseModel):
    """Agent state response"""

    session_id: str
    phase: str
    iteration: int
    current_agent: str | None = None
    agent_executions: list[dict[str, Any]] = Field(default_factory=list)
    todo_items: list[dict[str, Any]] = Field(default_factory=list)
    pending_intervention: dict[str, Any] | None = None
    total_tokens: dict[str, int] = Field(default_factory=dict)


class InterventionResolveRequest(BaseModel):
    """Request to resolve a human intervention"""

    intervention_id: str = Field(..., description="Intervention ID")
    selected_option: str = Field(..., description="Selected option")
    comment: str | None = Field(None, description="Optional comment")


class InterventionResolveResponse(BaseModel):
    """Intervention resolve response"""

    success: bool
    intervention_id: str
    message: str


class CancelResponse(BaseModel):
    """Cancel execution response"""

    success: bool
    session_id: str
    partial_results: str | None = None


class AgentHistoryResponse(BaseModel):
    """Agent execution history"""

    session_id: str
    audit_logs: list[dict[str, Any]] = Field(default_factory=list)
    interventions: list[dict[str, Any]] = Field(default_factory=list)
    total_logs: int = 0


class TodoListResponse(BaseModel):
    """TodoList response"""

    lists: list[dict[str, Any]] = Field(default_factory=list)


class AgentHealthResponse(BaseModel):
    """Agent system health"""

    status: str
    components: dict[str, str] = Field(default_factory=dict)
    active_sessions: int = 0
    agents_running: int = 0
    interventions_pending: int = 0


# ========== Mock Repository and Router Creation ==========


def create_test_router(mock_repo):
    """Create a test router with mock repository."""
    router = APIRouter(prefix="/agent", tags=["Multi-Agent System"])

    def get_repo():
        return mock_repo

    def get_user():
        return MagicMock(user_id="user-001", org_id="org-001")

    @router.post("/run", response_model=AgentRunResponse)
    async def run_agent(
        request: AgentRunRequest,
        repo=Depends(get_repo),
        current_user=Depends(get_user),
    ):
        start_time = time.time()
        session_id = request.session_id or str(uuid4())

        try:
            await repo.create_agent_session(
                session_id=session_id,
                user_id=str(current_user.user_id),
                agent_mode=True,
            )

            trace_id = str(uuid4())
            await repo.insert_audit_log(
                trace_id=trace_id,
                session_id=session_id,
                user_id=str(current_user.user_id),
                caller_agent="user",
                callee_agent="supervisor",
                input_summary=request.message[:500],
                status="started",
            )

            duration_ms = int((time.time() - start_time) * 1000)

            return AgentRunResponse(
                session_id=session_id,
                result="Agent system initialized.",
                messages=[],
                tool_calls=[],
                duration_ms=duration_ms,
                token_usage={"input": 0, "output": 0},
            )
        except Exception as e:
            raise HTTPException(status_code=500, detail=str(e))

    @router.get("/state/{session_id}", response_model=AgentStateResponse)
    async def get_agent_state(
        session_id: str,
        repo=Depends(get_repo),
    ):
        session = await repo.get_agent_session(session_id)
        if not session:
            return AgentStateResponse(
                session_id=session_id,
                phase="idle",
                iteration=0,
                total_tokens={"input": 0, "output": 0},
            )

        pending = await repo.get_pending_interventions(session_id)
        pending_intervention = pending[0] if pending else None

        todo_lists = await repo.get_session_todo_lists(session_id)
        todo_items = []
        for tl in todo_lists:
            tl_with_items = await repo.get_todo_list_with_items(str(tl["id"]))
            if tl_with_items and tl_with_items.get("items"):
                todo_items.extend(tl_with_items["items"])

        supervisor_state = session.get("supervisor_state", {})

        return AgentStateResponse(
            session_id=session_id,
            phase=supervisor_state.get("phase", "idle"),
            iteration=supervisor_state.get("iteration", 0),
            current_agent=supervisor_state.get("current_agent"),
            agent_executions=supervisor_state.get("agent_executions", []),
            todo_items=todo_items,
            pending_intervention=pending_intervention,
            total_tokens={
                "input": session.get("total_tokens_input", 0),
                "output": session.get("total_tokens_output", 0),
            },
        )

    @router.post("/intervention/{session_id}/resolve", response_model=InterventionResolveResponse)
    async def resolve_intervention(
        session_id: str,
        request: InterventionResolveRequest,
        repo=Depends(get_repo),
        current_user=Depends(get_user),
    ):
        try:
            result = await repo.resolve_intervention(
                intervention_id=request.intervention_id,
                selected_option=request.selected_option,
                user_comment=request.comment,
                responder_user_id=str(current_user.user_id),
            )
            if not result:
                raise HTTPException(status_code=404, detail="Intervention not found")

            return InterventionResolveResponse(
                success=True,
                intervention_id=request.intervention_id,
                message="Intervention resolved.",
            )
        except HTTPException:
            raise
        except Exception as e:
            raise HTTPException(status_code=500, detail=str(e))

    @router.post("/cancel/{session_id}", response_model=CancelResponse)
    async def cancel_agent(
        session_id: str,
        repo=Depends(get_repo),
    ):
        session = await repo.get_agent_session(session_id)
        if not session:
            raise HTTPException(status_code=404, detail="Session not found")

        return CancelResponse(
            success=True,
            session_id=session_id,
            partial_results=None,
        )

    @router.get("/history/{session_id}", response_model=AgentHistoryResponse)
    async def get_agent_history(
        session_id: str,
        repo=Depends(get_repo),
    ):
        audit_logs = await repo.get_audit_logs_by_session(session_id, limit=100)
        interventions = await repo.get_pending_interventions(session_id)

        return AgentHistoryResponse(
            session_id=session_id,
            audit_logs=audit_logs,
            interventions=interventions,
            total_logs=len(audit_logs),
        )

    @router.get("/todo/{session_id}", response_model=TodoListResponse)
    async def get_todo_lists(
        session_id: str,
        repo=Depends(get_repo),
    ):
        todo_lists = await repo.get_session_todo_lists(session_id)

        enriched_lists = []
        for tl in todo_lists:
            tl_with_items = await repo.get_todo_list_with_items(str(tl["id"]))
            if tl_with_items:
                enriched_lists.append(tl_with_items)

        return TodoListResponse(lists=enriched_lists)

    @router.get("/health", response_model=AgentHealthResponse)
    async def agent_health(repo=Depends(get_repo)):
        components = {
            "supervisor": "healthy",
            "deep_research": "healthy",
            "knowledge_retrieval": "healthy",
            "brainstorm": "healthy",
            "checkpointer": "healthy",
        }
        status = "healthy"

        try:
            await repo.get_agent_session("health-check-probe")
            components["database"] = "healthy"
        except Exception:
            components["database"] = "degraded"
            status = "degraded"

        return AgentHealthResponse(
            status=status,
            components=components,
            active_sessions=0,
            agents_running=0,
            interventions_pending=0,
        )

    @router.get("/config/{config_key}")
    async def get_agent_config(
        config_key: str,
        repo=Depends(get_repo),
    ):
        config = await repo.get_active_config(config_key)
        if not config:
            return {
                "config_key": config_key,
                "config_data": {},
                "version": 0,
            }
        return {
            "config_key": config_key,
            "config_data": config.get("config_data", {}),
            "version": config.get("version", 1),
        }

    @router.put("/config/{config_key}")
    async def update_agent_config(
        config_key: str,
        config_data: dict[str, Any],
        repo=Depends(get_repo),
        current_user=Depends(get_user),
    ):
        result = await repo.save_config(
            config_key=config_key,
            config_data=config_data,
            created_by=str(current_user.user_id),
        )
        return {
            "config_key": config_key,
            "version": result.get("version", 1) if result else 1,
            "message": "Configuration updated",
        }

    @router.websocket("/stream")
    async def agent_stream(websocket: WebSocket):
        await websocket.accept()
        session_id = str(uuid4())
        sequence = 0

        async def send_event(event_type: str, payload: dict):
            nonlocal sequence
            sequence += 1
            await websocket.send_json(
                {
                    "type": event_type,
                    "payload": payload,
                    "sequence": sequence,
                    "timestamp": datetime.now(UTC).isoformat(),
                }
            )

        try:
            await send_event("connected", {"session_id": session_id})

            while True:
                data = await websocket.receive_json()
                msg_type = data.get("type", "")

                if msg_type == "user_message":
                    message = data.get("payload", {}).get("message", "")
                    if not message:
                        await send_event("error", {"message": "Empty message"})
                        continue

                    await send_event(
                        "progress",
                        {
                            "phase": "analyzing",
                            "message": "正在分析...",
                        },
                    )
                    await send_event(
                        "text",
                        {
                            "content": f"收到: {message}",
                            "agent": "supervisor",
                        },
                    )
                    await send_event("done", {"session_id": session_id})

                elif msg_type == "cancel_request":
                    await send_event(
                        "done",
                        {
                            "session_id": session_id,
                            "cancelled": True,
                        },
                    )
                    break

                elif msg_type == "ping":
                    await send_event("heartbeat", {})

        except WebSocketDisconnect:
            pass

    return router


# ========== Fixtures ==========


@pytest.fixture
def mock_agent_repo():
    """Mock AgentRepository with all required methods."""
    repo = AsyncMock()

    repo.create_agent_session = AsyncMock(return_value={"id": "sess-001"})
    repo.get_agent_session = AsyncMock(
        return_value={
            "id": "sess-001",
            "user_id": "user-001",
            "agent_mode": True,
            "supervisor_state": {
                "phase": "executing",
                "iteration": 2,
                "current_agent": "deep_research",
                "agent_executions": [{"agent_name": "deep_research", "status": "running"}],
            },
            "total_tokens_input": 1500,
            "total_tokens_output": 800,
        }
    )

    repo.insert_audit_log = AsyncMock()
    repo.get_audit_logs_by_session = AsyncMock(
        return_value=[
            {
                "trace_id": "trace-001",
                "caller_agent": "supervisor",
                "callee_agent": "deep_research",
                "status": "completed",
            }
        ]
    )

    repo.get_pending_interventions = AsyncMock(
        return_value=[
            {
                "id": "int-001",
                "session_id": "sess-001",
                "trigger_reason": "critical_operation",
                "options": ["confirm", "cancel"],
            }
        ]
    )
    repo.resolve_intervention = AsyncMock(return_value={"id": "int-001"})

    repo.get_session_todo_lists = AsyncMock(
        return_value=[{"id": "list-001", "name": "Research Tasks"}]
    )
    repo.get_todo_list_with_items = AsyncMock(
        return_value={
            "id": "list-001",
            "name": "Research Tasks",
            "items": [
                {"id": "item-001", "description": "Task 1", "status": "completed"},
                {"id": "item-002", "description": "Task 2", "status": "in_progress"},
            ],
        }
    )

    repo.get_active_config = AsyncMock(
        return_value={
            "config_key": "supervisor",
            "config_data": {"max_iterations": 10},
            "version": 3,
        }
    )
    repo.save_config = AsyncMock(return_value={"version": 4})

    return repo


@pytest.fixture
def app(mock_agent_repo):
    """Create test FastAPI app."""
    app = FastAPI()
    test_router = create_test_router(mock_agent_repo)
    app.include_router(test_router, prefix="/api/v1")
    return app


@pytest.fixture
def client(app):
    """Synchronous test client."""
    return TestClient(app)


# ========== Tests for POST /agent/run ==========


class TestRunEndpoint:
    """Tests for POST /agent/run endpoint."""

    def test_run_agent_success(self, client, mock_agent_repo):
        """Test successful agent run."""
        response = client.post(
            "/api/v1/agent/run",
            json={"message": "分析故障", "session_id": "sess-001"},
        )

        assert response.status_code == 200
        data = response.json()
        assert data["session_id"] == "sess-001"
        assert "result" in data
        assert isinstance(data["duration_ms"], int)

    def test_run_agent_auto_session_id(self, client):
        """Test agent run with auto-generated session ID."""
        response = client.post(
            "/api/v1/agent/run",
            json={"message": "查询状态"},
        )

        assert response.status_code == 200
        data = response.json()
        assert len(data["session_id"]) == 36

    def test_run_agent_creates_audit_log(self, client, mock_agent_repo):
        """Test that agent run creates audit log."""
        client.post("/api/v1/agent/run", json={"message": "test"})

        mock_agent_repo.insert_audit_log.assert_called_once()
        call_args = mock_agent_repo.insert_audit_log.call_args
        assert call_args.kwargs["caller_agent"] == "user"


# ========== Tests for GET /agent/state ==========


class TestStateEndpoint:
    """Tests for GET /agent/state endpoint."""

    def test_get_state_success(self, client):
        """Test getting agent state."""
        response = client.get("/api/v1/agent/state/sess-001")

        assert response.status_code == 200
        data = response.json()
        assert data["session_id"] == "sess-001"
        assert data["phase"] == "executing"
        assert data["iteration"] == 2

    def test_get_state_includes_interventions(self, client):
        """Test that state includes pending intervention."""
        response = client.get("/api/v1/agent/state/sess-001")

        data = response.json()
        assert data["pending_intervention"] is not None
        assert data["pending_intervention"]["id"] == "int-001"

    def test_get_state_includes_todo_items(self, client):
        """Test that state includes todo items."""
        response = client.get("/api/v1/agent/state/sess-001")

        data = response.json()
        assert len(data["todo_items"]) == 2

    def test_get_state_not_found(self, client, mock_agent_repo):
        """Test getting state for non-existent session."""
        mock_agent_repo.get_agent_session.return_value = None

        response = client.get("/api/v1/agent/state/non-existent")

        assert response.status_code == 200
        data = response.json()
        assert data["phase"] == "idle"


# ========== Tests for POST /agent/intervention/resolve ==========


class TestInterventionEndpoint:
    """Tests for intervention resolution endpoint."""

    def test_resolve_success(self, client):
        """Test successful intervention resolution."""
        response = client.post(
            "/api/v1/agent/intervention/sess-001/resolve",
            json={"intervention_id": "int-001", "selected_option": "confirm"},
        )

        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True

    def test_resolve_not_found(self, client, mock_agent_repo):
        """Test resolving non-existent intervention."""
        mock_agent_repo.resolve_intervention.return_value = None

        response = client.post(
            "/api/v1/agent/intervention/sess-001/resolve",
            json={"intervention_id": "non-existent", "selected_option": "confirm"},
        )

        assert response.status_code == 404

    def test_resolve_calls_repo(self, client, mock_agent_repo):
        """Test that resolve calls repository."""
        client.post(
            "/api/v1/agent/intervention/sess-001/resolve",
            json={"intervention_id": "int-001", "selected_option": "confirm", "comment": "OK"},
        )

        mock_agent_repo.resolve_intervention.assert_called_once_with(
            intervention_id="int-001",
            selected_option="confirm",
            user_comment="OK",
            responder_user_id="user-001",
        )


# ========== Tests for POST /agent/cancel ==========


class TestCancelEndpoint:
    """Tests for cancel endpoint."""

    def test_cancel_success(self, client):
        """Test successful cancellation."""
        response = client.post("/api/v1/agent/cancel/sess-001")

        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True

    def test_cancel_not_found(self, client, mock_agent_repo):
        """Test cancelling non-existent session."""
        mock_agent_repo.get_agent_session.return_value = None

        response = client.post("/api/v1/agent/cancel/non-existent")

        assert response.status_code == 404


# ========== Tests for GET /agent/history ==========


class TestHistoryEndpoint:
    """Tests for history endpoint."""

    def test_get_history_success(self, client):
        """Test getting execution history."""
        response = client.get("/api/v1/agent/history/sess-001")

        assert response.status_code == 200
        data = response.json()
        assert data["session_id"] == "sess-001"
        assert len(data["audit_logs"]) == 1

    def test_get_history_total_logs(self, client):
        """Test that history includes total log count."""
        response = client.get("/api/v1/agent/history/sess-001")

        data = response.json()
        assert data["total_logs"] == 1


# ========== Tests for GET /agent/todo ==========


class TestTodoEndpoint:
    """Tests for todo endpoint."""

    def test_get_todo_lists_success(self, client):
        """Test getting todo lists."""
        response = client.get("/api/v1/agent/todo/sess-001")

        assert response.status_code == 200
        data = response.json()
        assert len(data["lists"]) == 1
        assert data["lists"][0]["name"] == "Research Tasks"

    def test_get_todo_lists_empty(self, client, mock_agent_repo):
        """Test getting todo lists for empty session."""
        mock_agent_repo.get_session_todo_lists.return_value = []

        response = client.get("/api/v1/agent/todo/sess-002")

        assert response.status_code == 200
        data = response.json()
        assert data["lists"] == []


# ========== Tests for GET /agent/health ==========


class TestHealthEndpoint:
    """Tests for health endpoint."""

    def test_health_success(self, client):
        """Test health check returns healthy."""
        response = client.get("/api/v1/agent/health")

        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"

    def test_health_components(self, client):
        """Test health check includes all components."""
        response = client.get("/api/v1/agent/health")

        data = response.json()
        expected = [
            "supervisor",
            "deep_research",
            "knowledge_retrieval",
            "brainstorm",
            "checkpointer",
        ]
        for comp in expected:
            assert comp in data["components"]

    def test_health_degraded(self, client, mock_agent_repo):
        """Test health returns degraded when DB fails."""
        mock_agent_repo.get_agent_session.side_effect = Exception("DB error")

        response = client.get("/api/v1/agent/health")

        data = response.json()
        assert data["status"] == "degraded"


# ========== Tests for GET/PUT /agent/config ==========


class TestConfigEndpoint:
    """Tests for config endpoints."""

    def test_get_config_success(self, client):
        """Test getting configuration."""
        response = client.get("/api/v1/agent/config/supervisor")

        assert response.status_code == 200
        data = response.json()
        assert data["config_key"] == "supervisor"
        assert data["config_data"]["max_iterations"] == 10

    def test_get_config_not_found(self, client, mock_agent_repo):
        """Test getting non-existent config."""
        mock_agent_repo.get_active_config.return_value = None

        response = client.get("/api/v1/agent/config/unknown")

        assert response.status_code == 200
        data = response.json()
        assert data["config_data"] == {}
        assert data["version"] == 0

    def test_update_config_success(self, client):
        """Test updating configuration."""
        response = client.put(
            "/api/v1/agent/config/supervisor",
            json={"max_iterations": 15},
        )

        assert response.status_code == 200
        data = response.json()
        assert data["version"] == 4


# ========== Tests for WebSocket /agent/stream ==========


class TestStreamEndpoint:
    """Tests for WebSocket stream endpoint."""

    def test_websocket_connection(self, client):
        """Test WebSocket connection."""
        with client.websocket_connect("/api/v1/agent/stream") as ws:
            data = ws.receive_json()
            assert data["type"] == "connected"
            assert "session_id" in data["payload"]

    def test_websocket_send_message(self, client):
        """Test sending user message."""
        with client.websocket_connect("/api/v1/agent/stream") as ws:
            ws.receive_json()  # connected

            ws.send_json({"type": "user_message", "payload": {"message": "test"}})

            progress = ws.receive_json()
            assert progress["type"] == "progress"

            text = ws.receive_json()
            assert text["type"] == "text"

            done = ws.receive_json()
            assert done["type"] == "done"

    def test_websocket_empty_message(self, client):
        """Test sending empty message."""
        with client.websocket_connect("/api/v1/agent/stream") as ws:
            ws.receive_json()  # connected

            ws.send_json({"type": "user_message", "payload": {"message": ""}})

            error = ws.receive_json()
            assert error["type"] == "error"

    def test_websocket_ping(self, client):
        """Test ping/heartbeat."""
        with client.websocket_connect("/api/v1/agent/stream") as ws:
            ws.receive_json()  # connected

            ws.send_json({"type": "ping"})

            heartbeat = ws.receive_json()
            assert heartbeat["type"] == "heartbeat"

    def test_websocket_cancel(self, client):
        """Test cancel request."""
        with client.websocket_connect("/api/v1/agent/stream") as ws:
            ws.receive_json()  # connected

            ws.send_json({"type": "cancel_request"})

            done = ws.receive_json()
            assert done["type"] == "done"
            assert done["payload"]["cancelled"] is True

    def test_websocket_event_format(self, client):
        """Test event format."""
        with client.websocket_connect("/api/v1/agent/stream") as ws:
            data = ws.receive_json()

            assert "type" in data
            assert "payload" in data
            assert "sequence" in data
            assert "timestamp" in data

    def test_websocket_sequence_increments(self, client):
        """Test sequence numbers increment."""
        with client.websocket_connect("/api/v1/agent/stream") as ws:
            data1 = ws.receive_json()
            seq1 = data1["sequence"]

            ws.send_json({"type": "user_message", "payload": {"message": "test"}})

            data2 = ws.receive_json()
            seq2 = data2["sequence"]

            assert seq2 > seq1
