"""
Tests for autopilot core models.
"""

import pytest
from datetime import datetime

import sys
sys.path.insert(0, '/Users/zhengxiaodong/exps/grid-autopilot/services/isdp/autopilot')

from core.models import (
    TaskType,
    TaskScope,
    TaskDefinition,
    TaskPriority,
    RiskLevel,
    FocusArea,
    ExpectedOutput,
    PlanStepPhase,
    PlanStepStatus,
    PlanStep,
    ExecutionPlan,
    ExecutionStatus,
    ExecutionTrace,
    CardType,
    CardData,
    CruiseMetrics,
    SessionMetrics,
)


class TestTaskType:
    """Tests for TaskType enum."""

    def test_task_type_values(self):
        """Test task type enum values."""
        assert TaskType.FULL_CRUISE.value == "full_cruise"
        assert TaskType.FAULT_DIAGNOSIS.value == "fault_diagnosis"
        assert TaskType.ALARM_ANALYSIS.value == "alarm_analysis"


class TestTaskScope:
    """Tests for TaskScope model."""

    def test_create_basic_scope(self):
        """Test creating a basic scope."""
        scope = TaskScope()

        assert scope.regions == []
        assert scope.device_types == []
        assert scope.equipment_ids == []

    def test_create_scope_with_values(self):
        """Test creating scope with values."""
        scope = TaskScope(
            regions=["region-A", "region-B"],
            device_types=["transformer", "breaker"],
            equipment_ids=["TX-001", "CB-001"],
        )

        assert "region-A" in scope.regions
        assert "transformer" in scope.device_types
        assert "TX-001" in scope.equipment_ids


class TestTaskDefinition:
    """Tests for TaskDefinition model."""

    def test_create_basic_task(self):
        """Test creating a basic task definition."""
        task = TaskDefinition(
            id="task-001",
            task_type=TaskType.FULL_CRUISE,
            title="Morning cruise inspection",
            description="Perform morning equipment inspection",
        )

        assert task.id == "task-001"
        assert task.task_type == TaskType.FULL_CRUISE
        assert task.title == "Morning cruise inspection"
        assert task.scope is not None
        assert task.priority == TaskPriority.MEDIUM

    def test_create_task_with_scope(self):
        """Test creating a task with scope."""
        scope = TaskScope(
            regions=["region-A", "region-B"],
            device_types=["transformer", "breaker"],
        )

        task = TaskDefinition(
            id="task-002",
            task_type=TaskType.FAULT_DIAGNOSIS,
            title="Fault diagnosis",
            scope=scope,
        )

        assert task.scope is not None
        assert "region-A" in task.scope.regions

    def test_task_types(self):
        """Test all task types are valid."""
        for task_type in TaskType:
            task = TaskDefinition(
                id=f"task-{task_type.value}",
                task_type=task_type,
                title=f"Test {task_type.value}",
            )
            assert task.task_type == task_type

    def test_task_with_focus_areas(self):
        """Test task with focus areas."""
        task = TaskDefinition(
            id="task-003",
            task_type=TaskType.FULL_CRUISE,
            title="Full cruise",
            focus_areas=[FocusArea.ALARMS, FocusArea.EQUIPMENT_HEALTH],
        )

        assert FocusArea.ALARMS in task.focus_areas
        assert FocusArea.EQUIPMENT_HEALTH in task.focus_areas


class TestPlanStep:
    """Tests for PlanStep model."""

    def test_create_plan_step(self):
        """Test creating a plan step."""
        step = PlanStep(
            step_id=1,
            phase=PlanStepPhase.DATA_FETCH,
            title="Fetch alarm data",
            description="Fetch alarm data from platform",
            tools=["alarm_platform", "time_series_db"],
        )

        assert step.step_id == 1
        assert step.phase == PlanStepPhase.DATA_FETCH
        assert step.status == PlanStepStatus.PENDING
        assert len(step.tools) == 2

    def test_step_status_transitions(self):
        """Test step status values."""
        for status in PlanStepStatus:
            step = PlanStep(
                step_id=1,
                phase=PlanStepPhase.DIAGNOSIS,
                title="Test step",
                status=status,
            )
            assert step.status == status

    def test_step_with_dependencies(self):
        """Test step with dependencies."""
        step = PlanStep(
            step_id=3,
            phase=PlanStepPhase.VALIDATION,
            title="Validate hypothesis",
            dependencies=[1, 2],
        )

        assert len(step.dependencies) == 2
        assert 1 in step.dependencies

    def test_step_phases(self):
        """Test all plan step phases."""
        phases = [
            PlanStepPhase.DATA_FETCH,
            PlanStepPhase.DIAGNOSIS,
            PlanStepPhase.HYPOTHESIS,
            PlanStepPhase.VALIDATION,
            PlanStepPhase.DISPOSAL,
            PlanStepPhase.REVIEW,
        ]
        assert len(phases) == 6


class TestExecutionPlan:
    """Tests for ExecutionPlan model."""

    def test_create_execution_plan(self):
        """Test creating an execution plan."""
        steps = [
            PlanStep(
                step_id=1,
                phase=PlanStepPhase.DATA_FETCH,
                title="Fetch data",
            ),
            PlanStep(
                step_id=2,
                phase=PlanStepPhase.DIAGNOSIS,
                title="Diagnose",
                dependencies=[1],
            ),
        ]

        plan = ExecutionPlan(
            plan_id="plan-001",
            task_id="task-001",
            steps=steps,
        )

        assert plan.plan_id == "plan-001"
        assert len(plan.steps) == 2
        assert plan.current_step == 0
        assert plan.status == "pending"

    def test_plan_metadata(self):
        """Test plan metadata."""
        plan = ExecutionPlan(
            plan_id="plan-002",
            task_id="task-002",
            steps=[],
            metadata={"source": "llm", "confidence": 0.95},
        )

        assert plan.metadata["source"] == "llm"
        assert plan.metadata["confidence"] == 0.95


class TestExecutionTrace:
    """Tests for ExecutionTrace model."""

    def test_create_execution_trace(self):
        """Test creating an execution trace."""
        trace = ExecutionTrace(
            trace_id="trace-001",
            step_id=1,
            tool_name="alarm_platform",
            status=ExecutionStatus.SUCCESS,
            duration_ms=150.5,
        )

        assert trace.trace_id == "trace-001"
        assert trace.status == ExecutionStatus.SUCCESS
        assert trace.duration_ms == 150.5
        assert trace.error_message is None

    def test_trace_with_error(self):
        """Test trace with error."""
        trace = ExecutionTrace(
            trace_id="trace-002",
            step_id=1,
            tool_name="alarm_platform",
            status=ExecutionStatus.FAILURE,
            error_message="Connection timeout",
        )

        assert trace.status == ExecutionStatus.FAILURE
        assert trace.error_message == "Connection timeout"

    def test_trace_with_input_output(self):
        """Test trace with input/output data."""
        trace = ExecutionTrace(
            trace_id="trace-003",
            step_id=1,
            tool_name="analyze_alarms",
            status=ExecutionStatus.SUCCESS,
            input_data={"alarm_ids": ["A001", "A002"]},
            output_data={"cluster_count": 1, "root_cause": "Transformer fault"},
        )

        assert trace.input_data["alarm_ids"] == ["A001", "A002"]
        assert trace.output_data["cluster_count"] == 1


class TestCardData:
    """Tests for CardData model."""

    def test_create_card_data(self):
        """Test creating card data."""
        card = CardData(
            card_id="card-001",
            card_type=CardType.TASK,
            title="Task Card",
            content={"task_id": "task-001", "status": "pending"},
        )

        assert card.card_id == "card-001"
        assert card.card_type == CardType.TASK

    def test_all_card_types(self):
        """Test all card types."""
        for card_type in CardType:
            card = CardData(
                card_id=f"card-{card_type.value}",
                card_type=card_type,
                title=f"Test {card_type.value}",
                content={"type": card_type.value},
            )
            assert card.card_type == card_type


class TestCruiseMetrics:
    """Tests for CruiseMetrics model."""

    def test_create_cruise_metrics(self):
        """Test creating cruise metrics."""
        metrics = CruiseMetrics(
            cruise_id="cruise-001",
            coverage_rate=0.95,
            alarm_noise_reduction_rate=0.60,
            avg_locate_time_seconds=45.0,
        )

        assert metrics.cruise_id == "cruise-001"
        assert metrics.coverage_rate == 0.95
        assert metrics.alarm_noise_reduction_rate == 0.60
        assert metrics.avg_locate_time_seconds == 45.0

    def test_metrics_defaults(self):
        """Test metrics default values."""
        metrics = CruiseMetrics(cruise_id="cruise-002")

        assert metrics.coverage_rate == 0.0
        assert metrics.alarm_noise_reduction_rate == 0.0


class TestSessionMetrics:
    """Tests for SessionMetrics model."""

    def test_create_session_metrics(self):
        """Test creating session metrics."""
        metrics = SessionMetrics(
            session_id="session-001",
            total_steps=10,
            successful_steps=8,
            failed_steps=2,
        )

        assert metrics.session_id == "session-001"
        assert metrics.total_steps == 10
        assert metrics.successful_steps == 8
        assert metrics.failed_steps == 2


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
