"""
Basic tests for FCDS Execution Service

Run with: pytest test_basic.py -v
"""

from datetime import datetime, timezone

import pytest
from config import ServiceConfig
from executor import ExecutionEngine
from models import (ExecutionStatus, ExecutionStep, StartExecutionRequest,
                    StepStatus)
from monitor import ExecutionMonitor
from rollback import RollbackManager


def test_config():
    """Test service configuration."""
    config = ServiceConfig()
    assert config.service_name == "execution"
    assert config.port == 8114
    assert config.execution.max_concurrent_executions == 10
    assert config.execution.step_timeout_seconds == 300


def test_execution_step_lifecycle():
    """Test execution step lifecycle."""
    step = ExecutionStep(
        step_id="TEST_STEP_001",
        step_number=1,
        name="Test Step",
    )

    assert step.status == StepStatus.PENDING
    assert step.start_time is None

    # Mark as started
    step.mark_started()
    assert step.status == StepStatus.RUNNING
    assert step.start_time is not None

    # Mark as completed
    step.mark_completed({"result": "success"})
    assert step.status == StepStatus.COMPLETED
    assert step.end_time is not None
    assert step.duration_seconds is not None
    assert step.result["result"] == "success"


def test_execution_engine_create():
    """Test execution engine creation."""
    config = ServiceConfig()
    engine = ExecutionEngine(config)

    # Create execution
    request = StartExecutionRequest(
        decision_id="DEC_TEST_001",
        fault_id="FAULT_TEST_001",
    )

    steps = [
        {"name": "Step 1", "actions": []},
        {"name": "Step 2", "actions": []},
    ]

    execution = engine.start_execution(request, steps)

    assert execution.execution_id.startswith("EXEC_")
    assert execution.decision_id == "DEC_TEST_001"
    assert execution.fault_id == "FAULT_TEST_001"
    assert execution.status == ExecutionStatus.PENDING
    assert len(execution.steps) == 2


@pytest.mark.asyncio
async def test_execution_engine_execute_step():
    """Test step execution."""
    config = ServiceConfig()
    engine = ExecutionEngine(config)

    # Create execution
    request = StartExecutionRequest(
        decision_id="DEC_TEST_002",
        fault_id="FAULT_TEST_002",
    )

    steps = [{"name": "Test Step", "actions": []}]
    execution = engine.start_execution(request, steps)

    # Execute step
    step = execution.steps[0]
    result = await engine.execute_step(execution.execution_id, step.step_id)

    assert result["status"] == "success"
    assert step.status == StepStatus.COMPLETED


def test_execution_monitor():
    """Test execution monitor."""
    monitor = ExecutionMonitor()

    # Log event
    monitor.log_event(
        "EXEC_001",
        "INFO",
        "Test message",
        step_id="STEP_001",
    )

    # Get logs
    logs = monitor.get_execution_logs("EXEC_001")
    assert len(logs) == 1
    assert logs[0].message == "Test message"
    assert logs[0].level == "INFO"


def test_rollback_manager():
    """Test rollback manager."""
    manager = RollbackManager()
    config = ServiceConfig()
    engine = ExecutionEngine(config)

    # Create execution with completed steps
    request = StartExecutionRequest(
        decision_id="DEC_TEST_003",
        fault_id="FAULT_TEST_003",
    )

    steps = [{"name": "Step 1", "actions": []}]
    execution = engine.start_execution(request, steps)

    # Mark step as completed
    execution.steps[0].mark_completed()

    # Check if can rollback
    can_rollback, reason = manager.can_rollback(execution)
    assert can_rollback is True


def test_execution_progress():
    """Test execution progress calculation."""
    config = ServiceConfig()
    engine = ExecutionEngine(config)

    request = StartExecutionRequest(
        decision_id="DEC_TEST_004",
        fault_id="FAULT_TEST_004",
    )

    steps = [
        {"name": "Step 1", "actions": []},
        {"name": "Step 2", "actions": []},
        {"name": "Step 3", "actions": []},
    ]

    execution = engine.start_execution(request, steps)

    # No steps completed
    assert execution.calculate_progress() == 0.0

    # Mark first step as completed
    execution.steps[0].mark_completed()
    assert execution.calculate_progress() == pytest.approx(1.0 / 3.0)

    # Mark all steps as completed
    execution.steps[1].mark_completed()
    execution.steps[2].mark_completed()
    assert execution.calculate_progress() == 1.0


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
