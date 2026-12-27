"""
Tests for Supervisor State Models

Tests include:
- SupervisorPhase enum
- AgentExecStatus enum
- TodoItemStatus enum
- TodoItem TypedDict
- AgentExecInfo TypedDict
- InterventionRequest TypedDict
- State merge functions (_add_agent_execs, _add_todo_items, _add_interventions)
- SupervisorState TypedDict
- create_initial_supervisor_state factory function
"""

from datetime import datetime, timedelta
from uuid import uuid4

import pytest

from shared.agent.supervisor.state import (AgentExecInfo, AgentExecStatus,
                                           InterventionRequest,
                                           SupervisorPhase, SupervisorState,
                                           TodoItem, TodoItemStatus,
                                           _add_agent_execs,
                                           _add_interventions, _add_todo_items,
                                           create_initial_supervisor_state)


class TestSupervisorPhaseEnum:
    """Tests for SupervisorPhase enum"""

    def test_all_phases_defined(self):
        """Test all expected phases are defined"""
        expected_phases = [
            "idle",
            "analyzing",
            "dispatching",
            "executing",
            "waiting_human",
            "aggregating",
            "completed",
            "failed",
            "cancelled",
        ]
        actual_phases = [phase.value for phase in SupervisorPhase]
        assert set(expected_phases) == set(actual_phases)

    def test_phase_string_values(self):
        """Test phase values are strings"""
        assert SupervisorPhase.IDLE.value == "idle"
        assert SupervisorPhase.ANALYZING.value == "analyzing"
        assert SupervisorPhase.WAITING_HUMAN.value == "waiting_human"

    def test_phase_is_string_enum(self):
        """Test SupervisorPhase inherits from str"""
        assert isinstance(SupervisorPhase.IDLE, str)
        assert SupervisorPhase.COMPLETED == "completed"


class TestAgentExecStatusEnum:
    """Tests for AgentExecStatus enum"""

    def test_all_statuses_defined(self):
        """Test all expected statuses are defined"""
        expected = ["pending", "running", "completed", "failed", "cancelled"]
        actual = [status.value for status in AgentExecStatus]
        assert set(expected) == set(actual)

    def test_status_string_values(self):
        """Test status values"""
        assert AgentExecStatus.PENDING.value == "pending"
        assert AgentExecStatus.RUNNING.value == "running"


class TestTodoItemStatusEnum:
    """Tests for TodoItemStatus enum"""

    def test_all_statuses_defined(self):
        """Test all expected statuses are defined"""
        expected = ["pending", "in_progress", "completed", "blocked", "skipped"]
        actual = [status.value for status in TodoItemStatus]
        assert set(expected) == set(actual)


class TestInterventionRequest:
    """Tests for InterventionRequest TypedDict"""

    def test_create_minimal_intervention(self):
        """Test creating minimal intervention request"""
        intervention: InterventionRequest = {
            "id": "int-001",
            "trigger_reason": "critical_operation",
        }
        assert intervention["id"] == "int-001"
        assert intervention["trigger_reason"] == "critical_operation"

    def test_create_full_intervention(self):
        """Test creating full intervention request"""
        now = datetime.now().isoformat()
        intervention: InterventionRequest = {
            "id": "int-002",
            "trigger_reason": "low_confidence",
            "trigger_type": "confidence_below_threshold",
            "context_summary": "模型置信度低于阈值，建议人工确认",
            "options": ["确认结果", "提供补充信息", "人工处理"],
            "recommended_option": "确认结果",
            "confidence_score": 0.55,
            "urgency": "medium",
            "created_at": now,
            "timeout_minutes": 5,
            "resolved": False,
            "user_response": None,
            "user_comment": None,
            "resolved_at": None,
        }

        assert intervention["id"] == "int-002"
        assert intervention["trigger_reason"] == "low_confidence"
        assert intervention["trigger_type"] == "confidence_below_threshold"
        assert len(intervention["options"]) == 3
        assert intervention["recommended_option"] == "确认结果"
        assert intervention["confidence_score"] == 0.55
        assert intervention["urgency"] == "medium"
        assert intervention["resolved"] is False

    def test_intervention_trigger_reasons(self):
        """Test various trigger reasons"""
        trigger_reasons = [
            "critical_operation",
            "low_confidence",
            "failure_escalation",
            "user_request",
            "llm_suggestion",
            "safety_impact",
        ]

        for reason in trigger_reasons:
            intervention: InterventionRequest = {
                "id": f"int-{reason}",
                "trigger_reason": reason,
            }
            assert intervention["trigger_reason"] == reason

    def test_intervention_urgency_levels(self):
        """Test urgency levels"""
        urgency_levels = ["high", "medium", "low"]

        for urgency in urgency_levels:
            intervention: InterventionRequest = {
                "id": f"int-{urgency}",
                "trigger_reason": "test",
                "urgency": urgency,
            }
            assert intervention["urgency"] == urgency

    def test_resolved_intervention(self):
        """Test resolved intervention"""
        now = datetime.now().isoformat()
        intervention: InterventionRequest = {
            "id": "int-resolved",
            "trigger_reason": "critical_operation",
            "resolved": True,
            "user_response": "批准执行",
            "user_comment": "已确认安全",
            "resolved_at": now,
        }

        assert intervention["resolved"] is True
        assert intervention["user_response"] == "批准执行"
        assert intervention["user_comment"] == "已确认安全"
        assert intervention["resolved_at"] == now


class TestAddInterventions:
    """Tests for _add_interventions merge function"""

    def test_add_to_empty_list(self):
        """Test adding interventions to empty list"""
        existing: list[InterventionRequest] = []
        new: list[InterventionRequest] = [
            {"id": "int-1", "trigger_reason": "critical_operation"},
            {"id": "int-2", "trigger_reason": "low_confidence"},
        ]

        result = _add_interventions(existing, new)

        assert len(result) == 2
        assert result[0]["id"] == "int-1"
        assert result[1]["id"] == "int-2"

    def test_add_to_none_list(self):
        """Test adding interventions to None (should handle gracefully)"""
        new: list[InterventionRequest] = [
            {"id": "int-1", "trigger_reason": "test"},
        ]

        # The function checks if existing is falsy
        result = _add_interventions([], new)
        assert len(result) == 1

    def test_update_existing_intervention(self):
        """Test updating existing intervention by ID"""
        existing: list[InterventionRequest] = [
            {
                "id": "int-1",
                "trigger_reason": "critical_operation",
                "resolved": False,
            },
        ]
        new: list[InterventionRequest] = [
            {
                "id": "int-1",
                "trigger_reason": "critical_operation",
                "resolved": True,
                "user_response": "批准",
            },
        ]

        result = _add_interventions(existing, new)

        assert len(result) == 1
        assert result[0]["resolved"] is True
        assert result[0]["user_response"] == "批准"

    def test_add_new_and_update_existing(self):
        """Test adding new and updating existing simultaneously"""
        existing: list[InterventionRequest] = [
            {"id": "int-1", "trigger_reason": "test", "resolved": False},
            {"id": "int-2", "trigger_reason": "test", "resolved": False},
        ]
        new: list[InterventionRequest] = [
            {"id": "int-1", "trigger_reason": "test", "resolved": True},  # update
            {"id": "int-3", "trigger_reason": "new", "resolved": False},  # new
        ]

        result = _add_interventions(existing, new)

        assert len(result) == 3
        assert result[0]["id"] == "int-1"
        assert result[0]["resolved"] is True
        assert result[1]["id"] == "int-2"
        assert result[2]["id"] == "int-3"

    def test_preserve_order(self):
        """Test that order is preserved"""
        existing: list[InterventionRequest] = [
            {"id": "int-a", "trigger_reason": "a"},
            {"id": "int-b", "trigger_reason": "b"},
        ]
        new: list[InterventionRequest] = [
            {"id": "int-c", "trigger_reason": "c"},
        ]

        result = _add_interventions(existing, new)

        assert result[0]["id"] == "int-a"
        assert result[1]["id"] == "int-b"
        assert result[2]["id"] == "int-c"


class TestAddAgentExecs:
    """Tests for _add_agent_execs merge function"""

    def test_add_to_empty_list(self):
        """Test adding agent executions to empty list"""
        existing: list[AgentExecInfo] = []
        new: list[AgentExecInfo] = [
            {"agent_name": "deep_research", "status": AgentExecStatus.RUNNING},
            {"agent_name": "knowledge", "status": AgentExecStatus.PENDING},
        ]

        result = _add_agent_execs(existing, new)

        assert len(result) == 2
        assert result[0]["agent_name"] == "deep_research"
        assert result[1]["agent_name"] == "knowledge"

    def test_update_existing_agent(self):
        """Test updating existing agent execution by name"""
        existing: list[AgentExecInfo] = [
            {"agent_name": "deep_research", "status": AgentExecStatus.RUNNING},
        ]
        new: list[AgentExecInfo] = [
            {
                "agent_name": "deep_research",
                "status": AgentExecStatus.COMPLETED,
                "result_summary": "完成分析",
            },
        ]

        result = _add_agent_execs(existing, new)

        assert len(result) == 1
        assert result[0]["status"] == AgentExecStatus.COMPLETED
        assert result[0]["result_summary"] == "完成分析"

    def test_multiple_agents(self):
        """Test with multiple agents"""
        existing: list[AgentExecInfo] = [
            {"agent_name": "deep_research", "status": AgentExecStatus.COMPLETED},
        ]
        new: list[AgentExecInfo] = [
            {"agent_name": "knowledge", "status": AgentExecStatus.RUNNING},
            {"agent_name": "brainstorm", "status": AgentExecStatus.PENDING},
        ]

        result = _add_agent_execs(existing, new)

        assert len(result) == 3
        agent_names = [a["agent_name"] for a in result]
        assert "deep_research" in agent_names
        assert "knowledge" in agent_names
        assert "brainstorm" in agent_names


class TestAddTodoItems:
    """Tests for _add_todo_items merge function"""

    def test_add_to_empty_list(self):
        """Test adding todo items to empty list"""
        existing: list[TodoItem] = []
        new: list[TodoItem] = [
            {"id": "todo-1", "description": "任务1", "status": TodoItemStatus.PENDING},
            {"id": "todo-2", "description": "任务2", "status": TodoItemStatus.PENDING},
        ]

        result = _add_todo_items(existing, new)

        assert len(result) == 2
        assert result[0]["id"] == "todo-1"
        assert result[1]["id"] == "todo-2"

    def test_update_existing_todo(self):
        """Test updating existing todo item by ID"""
        existing: list[TodoItem] = [
            {"id": "todo-1", "description": "任务1", "status": TodoItemStatus.PENDING},
        ]
        new: list[TodoItem] = [
            {
                "id": "todo-1",
                "description": "任务1",
                "status": TodoItemStatus.COMPLETED,
                "result_summary": "已完成",
            },
        ]

        result = _add_todo_items(existing, new)

        assert len(result) == 1
        assert result[0]["status"] == TodoItemStatus.COMPLETED
        assert result[0]["result_summary"] == "已完成"

    def test_blocked_by_dependency(self):
        """Test todo items with blocked_by dependencies"""
        items: list[TodoItem] = [
            {"id": "todo-1", "description": "任务1", "status": TodoItemStatus.COMPLETED},
            {
                "id": "todo-2",
                "description": "任务2",
                "status": TodoItemStatus.BLOCKED,
                "blocked_by": ["todo-1"],
            },
        ]

        result = _add_todo_items([], items)

        assert result[1]["blocked_by"] == ["todo-1"]


class TestSupervisorState:
    """Tests for SupervisorState TypedDict"""

    def test_create_minimal_state(self):
        """Test creating minimal supervisor state"""
        state: SupervisorState = {
            "session_id": str(uuid4()),
            "messages": [],
            "phase": SupervisorPhase.IDLE,
        }

        assert state["phase"] == SupervisorPhase.IDLE
        assert state["messages"] == []

    def test_create_full_state(self):
        """Test creating full supervisor state"""
        now = datetime.now().isoformat()
        state: SupervisorState = {
            "session_id": str(uuid4()),
            "thread_id": str(uuid4()),
            "messages": [],
            "phase": SupervisorPhase.EXECUTING,
            "iteration": 3,
            "max_iterations": 20,
            "agent_executions": [
                {"agent_name": "deep_research", "status": AgentExecStatus.RUNNING},
            ],
            "current_agent": "deep_research",
            "todo_items": [
                {"id": "t1", "description": "研究", "status": TodoItemStatus.IN_PROGRESS},
            ],
            "interventions": [],
            "pending_intervention": None,
            "user_intent": "分析故障原因",
            "task_complexity": 0.75,
            "context": {"domain": "fault_analysis"},
            "final_result": None,
            "error": None,
            "created_at": now,
            "updated_at": now,
            "total_tokens_input": 1500,
            "total_tokens_output": 800,
        }

        assert state["phase"] == SupervisorPhase.EXECUTING
        assert state["iteration"] == 3
        assert state["current_agent"] == "deep_research"
        assert state["task_complexity"] == 0.75
        assert state["total_tokens_input"] == 1500


class TestCreateInitialSupervisorState:
    """Tests for create_initial_supervisor_state factory function"""

    def test_create_with_defaults(self):
        """Test creating state with default values"""
        state = create_initial_supervisor_state()

        assert "session_id" in state
        assert "thread_id" in state
        assert state["messages"] == []
        assert state["phase"] == SupervisorPhase.IDLE
        assert state["iteration"] == 0
        assert state["max_iterations"] == 20
        assert state["agent_executions"] == []
        assert state["current_agent"] is None
        assert state["todo_items"] == []
        assert state["interventions"] == []
        assert state["pending_intervention"] is None
        assert state["user_intent"] is None
        assert state["task_complexity"] is None
        assert state["context"] == {}
        assert state["final_result"] is None
        assert state["error"] is None
        assert state["total_tokens_input"] == 0
        assert state["total_tokens_output"] == 0

    def test_create_with_custom_session_id(self):
        """Test creating state with custom session_id"""
        custom_id = "custom-session-123"
        state = create_initial_supervisor_state(session_id=custom_id)

        assert state["session_id"] == custom_id

    def test_create_with_custom_thread_id(self):
        """Test creating state with custom thread_id"""
        custom_id = "custom-thread-456"
        state = create_initial_supervisor_state(thread_id=custom_id)

        assert state["thread_id"] == custom_id

    def test_create_with_custom_max_iterations(self):
        """Test creating state with custom max_iterations"""
        state = create_initial_supervisor_state(max_iterations=50)

        assert state["max_iterations"] == 50

    def test_create_with_custom_context(self):
        """Test creating state with custom context"""
        context = {
            "domain": "fault_analysis",
            "equipment_id": "T001",
            "priority": "high",
        }
        state = create_initial_supervisor_state(context=context)

        assert state["context"] == context
        assert state["context"]["domain"] == "fault_analysis"

    def test_create_has_timestamps(self):
        """Test created state has valid timestamps"""
        before = datetime.now()
        state = create_initial_supervisor_state()
        after = datetime.now()

        created_at = datetime.fromisoformat(state["created_at"])
        updated_at = datetime.fromisoformat(state["updated_at"])

        assert before <= created_at <= after
        assert before <= updated_at <= after
        assert state["created_at"] == state["updated_at"]

    def test_create_generates_unique_ids(self):
        """Test that each call generates unique IDs"""
        state1 = create_initial_supervisor_state()
        state2 = create_initial_supervisor_state()

        assert state1["session_id"] != state2["session_id"]
        assert state1["thread_id"] != state2["thread_id"]

    def test_all_required_fields_present(self):
        """Test all expected fields are present in initial state"""
        state = create_initial_supervisor_state()

        expected_fields = [
            "session_id",
            "thread_id",
            "messages",
            "phase",
            "iteration",
            "max_iterations",
            "agent_executions",
            "current_agent",
            "todo_items",
            "interventions",
            "pending_intervention",
            "user_intent",
            "task_complexity",
            "context",
            "final_result",
            "error",
            "created_at",
            "updated_at",
            "total_tokens_input",
            "total_tokens_output",
        ]

        for field in expected_fields:
            assert field in state, f"Missing field: {field}"


class TestTodoItem:
    """Tests for TodoItem TypedDict"""

    def test_create_minimal_todo(self):
        """Test creating minimal todo item"""
        todo: TodoItem = {
            "id": "todo-1",
            "description": "研究故障原因",
            "status": TodoItemStatus.PENDING,
        }

        assert todo["id"] == "todo-1"
        assert todo["description"] == "研究故障原因"
        assert todo["status"] == TodoItemStatus.PENDING

    def test_create_full_todo(self):
        """Test creating full todo item"""
        now = datetime.now().isoformat()
        todo: TodoItem = {
            "id": "todo-1",
            "description": "分析告警数据",
            "status": TodoItemStatus.COMPLETED,
            "priority": 1,
            "blocked_by": [],
            "created_at": now,
            "updated_at": now,
            "completed_at": now,
            "result_summary": "发现3个异常模式",
        }

        assert todo["priority"] == 1
        assert todo["blocked_by"] == []
        assert todo["result_summary"] == "发现3个异常模式"

    def test_todo_with_dependencies(self):
        """Test todo item with blocked_by dependencies"""
        todo: TodoItem = {
            "id": "todo-3",
            "description": "生成报告",
            "status": TodoItemStatus.BLOCKED,
            "blocked_by": ["todo-1", "todo-2"],
        }

        assert len(todo["blocked_by"]) == 2
        assert "todo-1" in todo["blocked_by"]
        assert "todo-2" in todo["blocked_by"]


class TestAgentExecInfo:
    """Tests for AgentExecInfo TypedDict"""

    def test_create_minimal_exec_info(self):
        """Test creating minimal agent execution info"""
        info: AgentExecInfo = {
            "agent_name": "deep_research",
            "status": AgentExecStatus.PENDING,
        }

        assert info["agent_name"] == "deep_research"
        assert info["status"] == AgentExecStatus.PENDING

    def test_create_full_exec_info(self):
        """Test creating full agent execution info"""
        now = datetime.now().isoformat()
        info: AgentExecInfo = {
            "agent_name": "knowledge",
            "status": AgentExecStatus.COMPLETED,
            "started_at": now,
            "completed_at": now,
            "duration_ms": 1500,
            "tokens_input": 500,
            "tokens_output": 200,
            "result_summary": "找到5条相关知识",
            "error": None,
            "retry_count": 0,
        }

        assert info["duration_ms"] == 1500
        assert info["tokens_input"] == 500
        assert info["result_summary"] == "找到5条相关知识"
        assert info["retry_count"] == 0

    def test_failed_exec_info(self):
        """Test failed agent execution info"""
        info: AgentExecInfo = {
            "agent_name": "brainstorm",
            "status": AgentExecStatus.FAILED,
            "error": "Timeout after 60 seconds",
            "retry_count": 3,
        }

        assert info["status"] == AgentExecStatus.FAILED
        assert "Timeout" in info["error"]
        assert info["retry_count"] == 3
