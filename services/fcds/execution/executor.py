"""
Execution Engine

Manages the execution of fault handling decisions, including step-by-step execution,
pause/resume, cancellation, and step confirmation.
"""

import asyncio
import logging
from datetime import datetime, timezone
from typing import Any

from config import ServiceConfig
from models import (
    ExecutionRecord,
    ExecutionStatus,
    ExecutionStep,
    StepStatus,
    StartExecutionRequest,
)

logger = logging.getLogger(__name__)


class ExecutionEngine:
    """Manages decision execution."""

    def __init__(self, config: ServiceConfig):
        """Initialize execution engine.

        Args:
            config: Service configuration
        """
        self.config = config
        self.executions: dict[str, ExecutionRecord] = {}
        self.execution_counter = 0
        self._execution_tasks: dict[str, asyncio.Task] = {}

    def start_execution(
        self, request: StartExecutionRequest, steps: list[dict[str, Any]]
    ) -> ExecutionRecord:
        """Start a new execution.

        Args:
            request: Start execution request
            steps: List of decision steps to execute

        Returns:
            Created execution record
        """
        # Generate execution ID
        self.execution_counter += 1
        execution_id = f"EXEC_{request.decision_id}_{self.execution_counter:06d}"

        # Create execution steps
        execution_steps = []
        for i, step_data in enumerate(steps):
            exec_step = ExecutionStep(
                step_id=f"{execution_id}_STEP_{i + 1:03d}",
                step_number=i + 1,
                name=step_data.get("name", f"Step {i + 1}"),
                status=StepStatus.PENDING,
                max_retries=self.config.execution.max_retry_attempts,
            )
            execution_steps.append(exec_step)

        # Create execution record
        execution = ExecutionRecord(
            execution_id=execution_id,
            decision_id=request.decision_id,
            fault_id=request.fault_id,
            status=ExecutionStatus.PENDING,
            steps=execution_steps,
            operator_id=request.operator_id,
        )

        # Store execution
        self.executions[execution_id] = execution

        logger.info(
            f"Created execution {execution_id} for decision {request.decision_id} "
            f"with {len(execution_steps)} steps"
        )

        # Start execution if auto-confirm is enabled
        if request.auto_confirm_steps:
            execution.mark_started()

        return execution

    async def execute_step(self, execution_id: str, step_id: str) -> dict[str, Any]:
        """Execute a specific step.

        Args:
            execution_id: Execution identifier
            step_id: Step identifier

        Returns:
            Step execution result

        Raises:
            ValueError: If execution or step not found
        """
        execution = self.executions.get(execution_id)
        if not execution:
            raise ValueError(f"Execution {execution_id} not found")

        # Find step
        step = None
        for s in execution.steps:
            if s.step_id == step_id:
                step = s
                break

        if not step:
            raise ValueError(f"Step {step_id} not found in execution {execution_id}")

        # Check if step can be executed
        if step.status != StepStatus.PENDING:
            raise ValueError(f"Step {step_id} is not in PENDING state (current: {step.status})")

        logger.info(f"Executing step {step_id} in execution {execution_id}")

        # Mark step as running
        step.mark_started()

        try:
            # Simulate step execution (in production, this would call actual control systems)
            await asyncio.sleep(0.5)  # Simulate work

            # Mock successful execution
            result = {
                "status": "success",
                "executed_at": datetime.now(timezone.utc).isoformat(),
                "actions_completed": 1,
            }

            # Mark step as completed
            step.mark_completed(result)

            logger.info(f"Step {step_id} completed successfully")

            return result

        except Exception as e:
            logger.error(f"Step {step_id} failed: {e}")
            step.mark_failed(str(e))
            raise

    async def execute_all_steps(self, execution_id: str) -> ExecutionRecord:
        """Execute all pending steps in sequence.

        Args:
            execution_id: Execution identifier

        Returns:
            Updated execution record
        """
        execution = self.executions.get(execution_id)
        if not execution:
            raise ValueError(f"Execution {execution_id} not found")

        logger.info(f"Starting execution {execution_id} with {len(execution.steps)} steps")

        execution.mark_started()

        try:
            for i, step in enumerate(execution.steps):
                # Check if execution was paused or cancelled
                if execution.status == ExecutionStatus.PAUSED:
                    logger.info(f"Execution {execution_id} paused at step {i + 1}")
                    return execution
                elif execution.status == ExecutionStatus.CANCELLED:
                    logger.info(f"Execution {execution_id} cancelled at step {i + 1}")
                    return execution

                # Execute step
                execution.current_step_index = i
                try:
                    await self.execute_step(execution_id, step.step_id)
                except Exception as e:
                    logger.error(f"Step {step.step_id} failed: {e}")

                    # Check if auto-rollback is enabled
                    if self.config.execution.enable_auto_rollback:
                        logger.info(f"Auto-rollback enabled, marking execution as ROLLBACK")
                        execution.status = ExecutionStatus.ROLLBACK
                        execution.mark_failed(f"Step {step.step_id} failed: {str(e)}")
                        return execution

                    # Otherwise mark as failed
                    execution.mark_failed(f"Step {step.step_id} failed: {str(e)}")
                    return execution

            # All steps completed successfully
            execution.mark_completed()
            logger.info(f"Execution {execution_id} completed successfully")

        except Exception as e:
            logger.error(f"Execution {execution_id} failed: {e}")
            execution.mark_failed(str(e))

        return execution

    def pause_execution(self, execution_id: str) -> ExecutionRecord:
        """Pause an ongoing execution.

        Args:
            execution_id: Execution identifier

        Returns:
            Updated execution record
        """
        execution = self.executions.get(execution_id)
        if not execution:
            raise ValueError(f"Execution {execution_id} not found")

        if execution.status != ExecutionStatus.RUNNING:
            raise ValueError(f"Can only pause RUNNING executions (current: {execution.status})")

        execution.status = ExecutionStatus.PAUSED
        logger.info(f"Execution {execution_id} paused")

        return execution

    def resume_execution(self, execution_id: str) -> ExecutionRecord:
        """Resume a paused execution.

        Args:
            execution_id: Execution identifier

        Returns:
            Updated execution record
        """
        execution = self.executions.get(execution_id)
        if not execution:
            raise ValueError(f"Execution {execution_id} not found")

        if execution.status != ExecutionStatus.PAUSED:
            raise ValueError(f"Cannot resume execution in {execution.status} state")

        execution.status = ExecutionStatus.RUNNING
        logger.info(f"Execution {execution_id} resumed")

        # Continue execution asynchronously with proper task tracking
        def _on_task_done(t: asyncio.Task) -> None:
            """Clean up task reference when done."""
            self._execution_tasks.pop(execution_id, None)
            if not t.cancelled() and t.exception():
                logger.error(f"Execution task {execution_id} error: {t.exception()}")

        try:
            task = asyncio.create_task(self.execute_all_steps(execution_id))
            task.add_done_callback(_on_task_done)
            self._execution_tasks[execution_id] = task
        except RuntimeError:
            # No event loop running (e.g., in tests), skip async execution
            logger.debug("No event loop available, skipping async execution continuation")

        return execution

    def cancel_execution(self, execution_id: str) -> ExecutionRecord:
        """Cancel an execution.

        Args:
            execution_id: Execution identifier

        Returns:
            Updated execution record
        """
        execution = self.executions.get(execution_id)
        if not execution:
            raise ValueError(f"Execution {execution_id} not found")

        if execution.status in (ExecutionStatus.COMPLETED, ExecutionStatus.FAILED):
            raise ValueError(f"Cannot cancel {execution.status} execution")

        # Mark current step as cancelled if running
        current_step = execution.get_current_step()
        if current_step and current_step.status == StepStatus.RUNNING:
            current_step.status = StepStatus.SKIPPED

        execution.status = ExecutionStatus.CANCELLED
        execution.completed_at = datetime.now(timezone.utc)

        logger.info(f"Execution {execution_id} cancelled")

        return execution

    def confirm_step(
        self, execution_id: str, step_id: str, result: dict[str, Any] | None = None
    ) -> ExecutionStep:
        """Confirm step completion with optional result.

        Args:
            execution_id: Execution identifier
            step_id: Step identifier
            result: Step execution result

        Returns:
            Updated step
        """
        execution = self.executions.get(execution_id)
        if not execution:
            raise ValueError(f"Execution {execution_id} not found")

        # Find step
        step = None
        for s in execution.steps:
            if s.step_id == step_id:
                step = s
                break

        if not step:
            raise ValueError(f"Step {step_id} not found")

        if step.status != StepStatus.RUNNING:
            raise ValueError(f"Can only confirm RUNNING steps (current: {step.status})")

        # Mark step as completed
        step.mark_completed(result or {})

        logger.info(f"Step {step_id} confirmed")

        return step

    def get_execution(self, execution_id: str) -> ExecutionRecord | None:
        """Get execution record by ID.

        Args:
            execution_id: Execution identifier

        Returns:
            Execution record or None if not found
        """
        return self.executions.get(execution_id)

    def list_executions(
        self, status: ExecutionStatus | None = None, limit: int = 100
    ) -> list[ExecutionRecord]:
        """List execution records.

        Args:
            status: Filter by status
            limit: Maximum number of records

        Returns:
            List of execution records
        """
        executions = list(self.executions.values())

        if status:
            executions = [e for e in executions if e.status == status]

        # Sort by created_at descending
        executions.sort(key=lambda e: e.created_at, reverse=True)

        return executions[:limit]
