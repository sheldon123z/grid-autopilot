"""
Rollback Manager

Handles rollback operations for failed or cancelled executions.
"""

import logging
from datetime import UTC, datetime
from typing import Any

from models import (
    ExecutionRecord,
    ExecutionStatus,
    RollbackAction,
    StepStatus,
)

logger = logging.getLogger(__name__)


class RollbackManager:
    """Manages execution rollback operations."""

    def __init__(self):
        """Initialize rollback manager."""
        self.rollback_actions: dict[str, list[RollbackAction]] = {}
        self.rollback_counter = 0

    def can_rollback(self, execution: ExecutionRecord) -> tuple[bool, str]:
        """Check if execution can be rolled back.

        Args:
            execution: Execution record

        Returns:
            Tuple of (can_rollback, reason)
        """
        # Check execution status
        if execution.status == ExecutionStatus.COMPLETED:
            return False, "Cannot rollback completed execution"

        if execution.status == ExecutionStatus.ROLLBACK:
            return False, "Execution is already in rollback state"

        # Check if there are completed steps to rollback
        completed_steps = execution.get_completed_steps()
        if not completed_steps:
            return False, "No completed steps to rollback"

        return True, "Execution can be rolled back"

    async def execute_rollback(
        self,
        execution: ExecutionRecord,
        rollback_to_step: int | None = None,
    ) -> dict[str, Any]:
        """Execute rollback operation.

        Args:
            execution: Execution record
            rollback_to_step: Step number to rollback to (None = rollback all)

        Returns:
            Rollback result

        Raises:
            ValueError: If rollback is not possible
        """
        can_rollback, reason = self.can_rollback(execution)
        if not can_rollback:
            raise ValueError(f"Cannot rollback: {reason}")

        logger.info(
            f"Starting rollback for execution {execution.execution_id} "
            f"(rollback_to_step={rollback_to_step})"
        )

        # Determine which steps to rollback
        steps_to_rollback = []
        for step in reversed(execution.steps):
            if step.status == StepStatus.COMPLETED:
                if rollback_to_step is None or step.step_number > rollback_to_step:
                    steps_to_rollback.append(step)
                else:
                    break

        if not steps_to_rollback:
            return {
                "status": "success",
                "message": "No steps to rollback",
                "steps_rolled_back": 0,
                "errors": [],
            }

        logger.info(f"Rolling back {len(steps_to_rollback)} steps")

        # Save original status for recovery if rollback completely fails
        original_status = execution.status

        # Update execution status
        execution.status = ExecutionStatus.ROLLBACK

        # Execute rollback for each step, tracking original states for recovery
        errors = []
        successfully_rolled_back = 0
        rolled_back_steps = []  # Track for recovery

        for step in steps_to_rollback:
            original_step_status = step.status
            try:
                await self._rollback_step(execution.execution_id, step.step_id)
                step.status = StepStatus.ROLLED_BACK
                successfully_rolled_back += 1
                rolled_back_steps.append(step)
                logger.info(f"Successfully rolled back step {step.step_id}")

            except Exception as e:
                error_msg = f"Failed to rollback step {step.step_id}: {str(e)}"
                errors.append(error_msg)
                logger.error(error_msg)
                # Stop rollback on first failure to prevent inconsistent state
                break

        # Determine overall rollback status
        if successfully_rolled_back == len(steps_to_rollback):
            rollback_status = "success"
        elif successfully_rolled_back > 0:
            rollback_status = "partial"
        else:
            rollback_status = "failed"
            # Restore original execution status if no steps were rolled back
            execution.status = original_status

        result = {
            "status": rollback_status,
            "message": f"Rolled back {successfully_rolled_back}/{len(steps_to_rollback)} steps",
            "steps_rolled_back": successfully_rolled_back,
            "errors": errors,
        }

        logger.info(
            f"Rollback completed for execution {execution.execution_id}: "
            f"{rollback_status} ({successfully_rolled_back}/{len(steps_to_rollback)} steps)"
        )

        return result

    async def _rollback_step(self, execution_id: str, step_id: str) -> dict[str, Any]:
        """Rollback a single step.

        Args:
            execution_id: Execution identifier
            step_id: Step identifier

        Returns:
            Rollback result
        """
        # Generate rollback action ID
        self.rollback_counter += 1
        action_id = f"ROLLBACK_{execution_id}_{self.rollback_counter:06d}"

        # Create rollback action
        rollback_action = RollbackAction(
            action_id=action_id,
            step_id=step_id,
            rollback_command=self._generate_rollback_command(step_id),
            parameters={"execution_id": execution_id},
        )

        # Store rollback action
        if execution_id not in self.rollback_actions:
            self.rollback_actions[execution_id] = []
        self.rollback_actions[execution_id].append(rollback_action)

        # Execute rollback (mock implementation)
        try:
            # In production, this would call actual control systems to reverse actions
            # For now, we simulate successful rollback
            result = {
                "status": "success",
                "rolled_back_at": datetime.now(UTC).isoformat(),
                "action_id": action_id,
            }

            rollback_action.mark_executed(result=result)

            return result

        except Exception as e:
            logger.error(f"Rollback failed for step {step_id}: {e}")
            rollback_action.mark_executed(error=str(e))
            raise

    def _generate_rollback_command(self, step_id: str) -> str:
        """Generate rollback command for a step.

        Args:
            step_id: Step identifier

        Returns:
            Rollback command string
        """
        # In production, this would generate the actual command to reverse the step's actions
        # For example: if step opened a breaker, rollback would close it
        return f"ROLLBACK_STEP:{step_id}"

    def get_rollback_actions(self, execution_id: str) -> list[RollbackAction]:
        """Get rollback actions for an execution.

        Args:
            execution_id: Execution identifier

        Returns:
            List of rollback actions
        """
        return self.rollback_actions.get(execution_id, [])

    def get_rollback_history(self, execution_id: str) -> dict[str, Any]:
        """Get rollback history for an execution.

        Args:
            execution_id: Execution identifier

        Returns:
            Rollback history
        """
        actions = self.get_rollback_actions(execution_id)

        executed_actions = [a for a in actions if a.executed]
        failed_actions = [a for a in actions if a.executed and a.error]

        return {
            "execution_id": execution_id,
            "total_rollback_actions": len(actions),
            "executed_actions": len(executed_actions),
            "failed_actions": len(failed_actions),
            "success_rate": (
                (len(executed_actions) - len(failed_actions)) / len(executed_actions)
                if executed_actions
                else 0.0
            ),
            "actions": [
                {
                    "action_id": a.action_id,
                    "step_id": a.step_id,
                    "executed": a.executed,
                    "execution_time": a.execution_time.isoformat() if a.execution_time else None,
                    "error": a.error,
                }
                for a in actions
            ],
        }
