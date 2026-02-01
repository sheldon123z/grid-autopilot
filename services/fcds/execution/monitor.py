"""
Execution Monitor

Monitors execution progress, detects anomalies, and maintains execution logs.
"""

import logging
from datetime import UTC, datetime, timezone
from typing import Any

from .models import (ExecutionLogEntry, ExecutionRecord, ExecutionStatus,
                     ExecutionStatusResponse, StepStatus)

logger = logging.getLogger(__name__)


class ExecutionMonitor:
    """Monitors execution progress and logs."""

    def __init__(self):
        """Initialize execution monitor."""
        self.logs: dict[str, list[ExecutionLogEntry]] = {}
        self.anomaly_detections = 0

    def get_execution_status(self, execution: ExecutionRecord) -> ExecutionStatusResponse:
        """Get detailed execution status.

        Args:
            execution: Execution record

        Returns:
            Detailed status response
        """
        completed_steps = execution.get_completed_steps()
        failed_steps = execution.get_failed_steps()
        current_step = execution.get_current_step()

        return ExecutionStatusResponse(
            execution_id=execution.execution_id,
            decision_id=execution.decision_id,
            fault_id=execution.fault_id,
            status=execution.status,
            progress=execution.calculate_progress(),
            total_steps=len(execution.steps),
            completed_steps=len(completed_steps),
            failed_steps=len(failed_steps),
            current_step_number=current_step.step_number if current_step else None,
            created_at=execution.created_at,
            started_at=execution.started_at,
            completed_at=execution.completed_at,
            duration_seconds=execution.duration_seconds,
            current_step=current_step,
            result=execution.result,
            error=execution.error,
        )

    def get_step_progress(self, execution: ExecutionRecord) -> dict[str, Any]:
        """Get detailed step-by-step progress.

        Args:
            execution: Execution record

        Returns:
            Step progress details
        """
        steps_progress = []

        for step in execution.steps:
            step_info = {
                "step_id": step.step_id,
                "step_number": step.step_number,
                "name": step.name,
                "status": step.status,
                "duration_seconds": step.duration_seconds,
                "retry_count": step.retry_count,
            }

            if step.status == StepStatus.FAILED:
                step_info["error"] = step.error

            steps_progress.append(step_info)

        return {
            "execution_id": execution.execution_id,
            "total_steps": len(execution.steps),
            "current_step": execution.current_step_index + 1,
            "progress_percentage": execution.calculate_progress() * 100,
            "steps": steps_progress,
        }

    def detect_anomalies(self, execution: ExecutionRecord) -> list[dict[str, Any]]:
        """Detect anomalies in execution.

        Args:
            execution: Execution record

        Returns:
            List of detected anomalies
        """
        anomalies = []

        # Check for steps taking too long
        for step in execution.steps:
            # Check duration (either from start_time or directly set)
            if (
                step.status == StepStatus.RUNNING
                and step.duration_seconds
                and step.duration_seconds > 300
            ):
                anomalies.append(
                    {
                        "type": "step_timeout_warning",
                        "severity": "warning",
                        "step_id": step.step_id,
                        "description": f"Long-running step detected: {step.duration_seconds:.0f} seconds",
                        "message": f"Step {step.step_number} has been running for {step.duration_seconds:.0f} seconds",
                        "detected_at": datetime.now(UTC).isoformat(),
                    }
                )

            # Check for high retry count
            if step.retry_count >= 2:
                anomalies.append(
                    {
                        "type": "high_retry_count",
                        "severity": "warning",
                        "step_id": step.step_id,
                        "description": f"Step has high retry count: {step.retry_count}",
                        "message": f"Step {step.step_number} has been retried {step.retry_count} times",
                        "detected_at": datetime.now(UTC).isoformat(),
                    }
                )

        # Check for multiple failed steps
        failed_steps = execution.get_failed_steps()
        if len(failed_steps) >= 2:
            anomalies.append(
                {
                    "type": "multiple_failures",
                    "severity": "critical",
                    "description": f"Multiple step failures detected: {len(failed_steps)} failures",
                    "message": f"{len(failed_steps)} steps have failed",
                    "failed_steps": [s.step_id for s in failed_steps],
                    "detected_at": datetime.now(UTC).isoformat(),
                }
            )

        # Check for execution taking too long
        if (
            execution.status == ExecutionStatus.RUNNING
            and execution.started_at
            and execution.duration_seconds
            and execution.duration_seconds > 1800
        ):  # 30 minutes
            anomalies.append(
                {
                    "type": "execution_timeout_warning",
                    "severity": "warning",
                    "description": f"Long-running execution detected: {execution.duration_seconds:.0f} seconds",
                    "message": f"Execution has been running for {execution.duration_seconds:.0f} seconds",
                    "detected_at": datetime.now(UTC).isoformat(),
                }
            )

        # Check for stuck execution (no progress)
        if execution.status == ExecutionStatus.RUNNING:
            current_step = execution.get_current_step()
            if (
                current_step
                and current_step.status == StepStatus.RUNNING
                and current_step.start_time
            ):
                elapsed = (datetime.now(UTC) - current_step.start_time).total_seconds()
                if elapsed > 600:  # 10 minutes with no completion
                    anomalies.append(
                        {
                            "type": "stuck_step",
                            "severity": "critical",
                            "step_id": current_step.step_id,
                            "description": f"Stuck step detected: no progress for {elapsed:.0f} seconds",
                            "message": f"Step {current_step.step_number} appears to be stuck (no progress for {elapsed:.0f} seconds)",
                            "detected_at": datetime.now(UTC).isoformat(),
                        }
                    )

        if anomalies:
            self.anomaly_detections += len(anomalies)
            logger.warning(
                f"Detected {len(anomalies)} anomalies in execution {execution.execution_id}"
            )

        return anomalies

    def log_event(
        self,
        execution_id: str,
        level: str,
        message: str,
        step_id: str | None = None,
        metadata: dict[str, Any] | None = None,
    ) -> None:
        """Log an execution event.

        Args:
            execution_id: Execution identifier
            level: Log level (INFO, WARNING, ERROR)
            message: Log message
            step_id: Associated step identifier
            metadata: Additional metadata
        """
        if execution_id not in self.logs:
            self.logs[execution_id] = []

        log_entry = ExecutionLogEntry(
            timestamp=datetime.now(UTC),
            level=level,
            message=message,
            step_id=step_id,
            metadata=metadata or {},
        )

        self.logs[execution_id].append(log_entry)
        logger.log(
            getattr(logging, level, logging.INFO),
            f"[{execution_id}] {message}",
        )

    def get_execution_logs(
        self,
        execution_id: str,
        level: str | None = None,
        step_id: str | None = None,
        limit: int = 1000,
    ) -> list[ExecutionLogEntry]:
        """Get execution logs.

        Args:
            execution_id: Execution identifier
            level: Filter by log level
            step_id: Filter by step identifier
            limit: Maximum number of logs to return

        Returns:
            List of log entries
        """
        logs = self.logs.get(execution_id, [])

        # Apply filters
        if level:
            logs = [log for log in logs if log.level == level]

        if step_id:
            logs = [log for log in logs if log.step_id == step_id]

        # Sort by timestamp descending
        logs = sorted(logs, key=lambda log: log.timestamp, reverse=True)

        return logs[:limit]

    def get_statistics(self) -> dict[str, Any]:
        """Get monitor statistics.

        Returns:
            Monitor statistics
        """
        total_executions = len(self.logs)
        total_log_entries = sum(len(logs) for logs in self.logs.values())

        return {
            "total_monitored_executions": total_executions,
            "total_log_entries": total_log_entries,
            "anomaly_detections": self.anomaly_detections,
        }
