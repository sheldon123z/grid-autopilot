"""
FCDS Execution Service

Monitors and controls the execution of fault handling decisions.
"""

import logging
import os
import sys
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any

from fastapi import Depends, FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

# ==============================================================================
# Path Configuration (Backward Compatibility Shim)
# ==============================================================================
# In production (Docker), PYTHONPATH is set via environment variable.
# This shim provides backward compatibility for local development without Docker.
if not os.environ.get("PYTHONPATH"):
    _service_dir = Path(__file__).parent.resolve()
    _shared_dir = _service_dir.parents[2] / "shared"
    if str(_shared_dir) not in sys.path:
        sys.path.append(str(_shared_dir))
    if str(_service_dir) not in sys.path:
        sys.path.insert(0, str(_service_dir))
# ==============================================================================

from errors import (
    ServiceUnavailableError,
    setup_fastapi_error_handlers,
)
from health import HealthChecker
from telemetry import (
    setup_tracing,
    setup_fastapi_tracing,
    add_span_attribute,
)
from auth import (
    get_current_user_with_org,
    TokenData,
)
from auth.integration_template import setup_service_auth

from config import ServiceConfig, check_security_config, config
from executor import ExecutionEngine
from models import (
    ExecutionLogsResponse,
    ExecutionResponse,
    ExecutionStatus,
    ExecutionStatusResponse,
    RollbackRequest,
    RollbackResponse,
    StartExecutionRequest,
    StepConfirmRequest,
)
from monitor import ExecutionMonitor
from rollback import RollbackManager

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)


# Global state
class AppState:
    """Application state."""

    executor: ExecutionEngine | None = None
    monitor: ExecutionMonitor | None = None
    rollback_manager: RollbackManager | None = None
    health_checker: HealthChecker | None = None
    config: ServiceConfig = config


app_state = AppState()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager."""
    # Startup
    logger.info("Starting FCDS Execution Service...")

    # Security: Validate configuration at startup
    # OWASP A05:2021 - Security Misconfiguration
    if not check_security_config():
        logger.warning(
            "Security configuration issues detected. "
            "Review warnings above before deploying to production."
        )

    # Initialize authentication
    setup_service_auth(
        app,
        jwt_secret_key=(
            app_state.config.jwt_secret_key
            if hasattr(app_state.config, "jwt_secret_key")
            else "dev-secret-key-change-in-production"
        ),
        service_name="fcds-execution",
    )

    # Initialize distributed tracing
    setup_tracing(
        service_name="fcds-execution",
        console_export=True,
        sampling_rate=1.0,  # 100% sampling in development
    )

    # Initialize components
    logger.info("Initializing execution engine...")
    app_state.executor = ExecutionEngine(config=app_state.config)

    logger.info("Initializing execution monitor...")
    app_state.monitor = ExecutionMonitor()

    logger.info("Initializing rollback manager...")
    app_state.rollback_manager = RollbackManager()

    # Initialize health checker
    app_state.health_checker = HealthChecker(
        service_name="fcds-execution",
        version=app_state.config.service_version,
    )

    # Register health checks
    async def check_executor() -> tuple[bool, str]:
        """Check if executor is initialized."""
        if app_state.executor is None:
            return False, "Executor not initialized"
        return True, "Executor ready"

    async def check_monitor() -> tuple[bool, str]:
        """Check if monitor is initialized."""
        if app_state.monitor is None:
            return False, "Monitor not initialized"
        return True, "Monitor ready"

    async def check_rollback_manager() -> tuple[bool, str]:
        """Check if rollback manager is initialized."""
        if app_state.rollback_manager is None:
            return False, "Rollback manager not initialized"
        return True, "Rollback manager ready"

    app_state.health_checker.add_check(
        "executor", check_executor, timeout=2.0, required_for_readiness=True
    )
    app_state.health_checker.add_check(
        "monitor", check_monitor, timeout=2.0, required_for_readiness=True
    )
    app_state.health_checker.add_check(
        "rollback_manager", check_rollback_manager, timeout=2.0, required_for_readiness=True
    )

    logger.info("FCDS Execution Service started successfully")

    yield

    # Shutdown
    logger.info("Shutting down FCDS Execution Service...")


# Create FastAPI app
app = FastAPI(
    title="FCDS Execution Service",
    description="Monitors and controls fault handling decision execution",
    version="1.0.0",
    lifespan=lifespan,
)

# CORS配置 - 安全性修复
# OWASP A05:2021 - Security Misconfiguration
# Note: allow_origins=["*"] with allow_credentials=True is insecure and
# rejected by browsers. Use explicit origins in production.
if config.enable_cors:
    app.add_middleware(
        CORSMiddleware,
        allow_origins=config.cors_allowed_origins,
        allow_credentials=config.cors_allow_credentials,
        allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
        allow_headers=["Authorization", "Content-Type", "X-Request-ID"],
    )

# Setup global error handlers
setup_fastapi_error_handlers(app)

# Setup FastAPI tracing
setup_fastapi_tracing(app, service_name="fcds-execution")


# API Models
class DecisionStepData(BaseModel):
    """Decision step data for execution."""

    name: str = Field(description="Step name")
    actions: list[dict[str, Any]] = Field(description="Actions to execute")
    expected_outcome: str = Field(description="Expected outcome")


# Endpoints
@app.get("/health")
async def health_check() -> dict:
    """Detailed health check with all component statuses."""
    if app_state.health_checker is None:
        raise ServiceUnavailableError("fcds-execution", "Health checker not initialized")
    return app_state.health_checker.health()


@app.get("/health/live")
async def liveness_check() -> dict:
    """Kubernetes liveness probe - is service running?"""
    if app_state.health_checker is None:
        raise ServiceUnavailableError("fcds-execution", "Health checker not initialized")
    return app_state.health_checker.liveness()


@app.get("/health/ready")
async def readiness_check() -> dict:
    """Kubernetes readiness probe - is service ready for traffic?"""
    if app_state.health_checker is None:
        raise ServiceUnavailableError("fcds-execution", "Health checker not initialized")
    return app_state.health_checker.readiness()


@app.post("/v1/execution/start", response_model=ExecutionResponse, status_code=status.HTTP_201_CREATED)
async def start_execution(
    request: StartExecutionRequest,
    steps: list[DecisionStepData],
    current_user: TokenData = Depends(get_current_user_with_org),
) -> ExecutionResponse:
    """Start execution of a decision.

    Creates an execution record and optionally starts automatic execution.
    """
    add_span_attribute("user_id", current_user.user_id)
    add_span_attribute("organization_id", str(current_user.organization_id))

    if not app_state.executor:
        raise ServiceUnavailableError("fcds-execution", "Executor not initialized")

    if not app_state.monitor:
        raise ServiceUnavailableError("fcds-execution", "Monitor not initialized")

    try:
        logger.info(f"Starting execution for decision {request.decision_id}")

        # Convert DecisionStepData to dict
        step_dicts = [step.model_dump() for step in steps]

        # Create execution
        execution = app_state.executor.start_execution(request, step_dicts)

        # Log event
        app_state.monitor.log_event(
            execution.execution_id,
            "INFO",
            f"Execution created for decision {request.decision_id}",
        )

        # If auto-confirm, start execution
        if request.auto_confirm_steps:
            # Start execution asynchronously
            import asyncio
            asyncio.create_task(app_state.executor.execute_all_steps(execution.execution_id))

        return ExecutionResponse(
            execution_id=execution.execution_id,
            decision_id=execution.decision_id,
            status=execution.status,
            progress=execution.calculate_progress(),
            current_step=execution.get_current_step(),
            message=f"Execution created with {len(execution.steps)} steps",
        )

    except Exception as e:
        logger.error(f"Error starting execution: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to start execution: {str(e)}",
        )


@app.post("/v1/execution/{execution_id}/pause", response_model=ExecutionResponse)
async def pause_execution(
    execution_id: str,
    current_user: TokenData = Depends(get_current_user_with_org),
) -> ExecutionResponse:
    """Pause an ongoing execution."""
    add_span_attribute("user_id", current_user.user_id)
    add_span_attribute("organization_id", str(current_user.organization_id))

    if not app_state.executor:
        raise ServiceUnavailableError("fcds-execution", "Executor not initialized")

    if not app_state.monitor:
        raise ServiceUnavailableError("fcds-execution", "Monitor not initialized")

    try:
        execution = app_state.executor.pause_execution(execution_id)

        app_state.monitor.log_event(
            execution_id,
            "INFO",
            "Execution paused by operator",
            metadata={"operator_id": current_user.user_id},
        )

        return ExecutionResponse(
            execution_id=execution.execution_id,
            decision_id=execution.decision_id,
            status=execution.status,
            progress=execution.calculate_progress(),
            current_step=execution.get_current_step(),
            message="Execution paused",
        )

    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except Exception as e:
        logger.error(f"Error pausing execution: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to pause execution: {str(e)}",
        )


@app.post("/v1/execution/{execution_id}/resume", response_model=ExecutionResponse)
async def resume_execution(
    execution_id: str,
    current_user: TokenData = Depends(get_current_user_with_org),
) -> ExecutionResponse:
    """Resume a paused execution."""
    add_span_attribute("user_id", current_user.user_id)
    add_span_attribute("organization_id", str(current_user.organization_id))

    if not app_state.executor:
        raise ServiceUnavailableError("fcds-execution", "Executor not initialized")

    if not app_state.monitor:
        raise ServiceUnavailableError("fcds-execution", "Monitor not initialized")

    try:
        execution = app_state.executor.resume_execution(execution_id)

        app_state.monitor.log_event(
            execution_id,
            "INFO",
            "Execution resumed by operator",
            metadata={"operator_id": current_user.user_id},
        )

        return ExecutionResponse(
            execution_id=execution.execution_id,
            decision_id=execution.decision_id,
            status=execution.status,
            progress=execution.calculate_progress(),
            current_step=execution.get_current_step(),
            message="Execution resumed",
        )

    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except Exception as e:
        logger.error(f"Error resuming execution: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to resume execution: {str(e)}",
        )


@app.post("/v1/execution/{execution_id}/cancel", response_model=ExecutionResponse)
async def cancel_execution(
    execution_id: str,
    current_user: TokenData = Depends(get_current_user_with_org),
) -> ExecutionResponse:
    """Cancel an execution."""
    add_span_attribute("user_id", current_user.user_id)
    add_span_attribute("organization_id", str(current_user.organization_id))

    if not app_state.executor:
        raise ServiceUnavailableError("fcds-execution", "Executor not initialized")

    if not app_state.monitor:
        raise ServiceUnavailableError("fcds-execution", "Monitor not initialized")

    try:
        execution = app_state.executor.cancel_execution(execution_id)

        app_state.monitor.log_event(
            execution_id,
            "WARNING",
            "Execution cancelled by operator",
            metadata={"operator_id": current_user.user_id},
        )

        return ExecutionResponse(
            execution_id=execution.execution_id,
            decision_id=execution.decision_id,
            status=execution.status,
            progress=execution.calculate_progress(),
            current_step=execution.get_current_step(),
            message="Execution cancelled",
        )

    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except Exception as e:
        logger.error(f"Error cancelling execution: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to cancel execution: {str(e)}",
        )


@app.post("/v1/execution/{execution_id}/steps/{step_id}/confirm", response_model=ExecutionResponse)
async def confirm_step(
    execution_id: str,
    step_id: str,
    request: StepConfirmRequest,
    current_user: TokenData = Depends(get_current_user_with_org),
) -> ExecutionResponse:
    """Confirm step completion."""
    add_span_attribute("user_id", current_user.user_id)
    add_span_attribute("organization_id", str(current_user.organization_id))

    if not app_state.executor:
        raise ServiceUnavailableError("fcds-execution", "Executor not initialized")

    if not app_state.monitor:
        raise ServiceUnavailableError("fcds-execution", "Monitor not initialized")

    try:
        step = app_state.executor.confirm_step(execution_id, step_id, request.result)
        execution = app_state.executor.get_execution(execution_id)

        if not execution:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Execution not found")

        app_state.monitor.log_event(
            execution_id,
            "INFO",
            f"Step {step.step_number} confirmed",
            step_id=step_id,
            metadata={"operator_id": current_user.user_id, "notes": request.notes},
        )

        return ExecutionResponse(
            execution_id=execution.execution_id,
            decision_id=execution.decision_id,
            status=execution.status,
            progress=execution.calculate_progress(),
            current_step=execution.get_current_step(),
            message=f"Step {step.step_number} confirmed",
        )

    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except Exception as e:
        logger.error(f"Error confirming step: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to confirm step: {str(e)}",
        )


@app.get("/v1/execution/{execution_id}/status", response_model=ExecutionStatusResponse)
async def get_execution_status(
    execution_id: str,
    current_user: TokenData = Depends(get_current_user_with_org),
) -> ExecutionStatusResponse:
    """Get detailed execution status."""
    add_span_attribute("user_id", current_user.user_id)
    add_span_attribute("organization_id", str(current_user.organization_id))

    if not app_state.executor:
        raise ServiceUnavailableError("fcds-execution", "Executor not initialized")

    if not app_state.monitor:
        raise ServiceUnavailableError("fcds-execution", "Monitor not initialized")

    try:
        execution = app_state.executor.get_execution(execution_id)
        if not execution:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Execution not found")

        return app_state.monitor.get_execution_status(execution)

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting execution status: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get execution status: {str(e)}",
        )


@app.get("/v1/execution/{execution_id}/logs", response_model=ExecutionLogsResponse)
async def get_execution_logs(
    execution_id: str,
    level: str | None = None,
    step_id: str | None = None,
    limit: int = 1000,
    current_user: TokenData = Depends(get_current_user_with_org),
) -> ExecutionLogsResponse:
    """Get execution logs."""
    add_span_attribute("user_id", current_user.user_id)
    add_span_attribute("organization_id", str(current_user.organization_id))

    if not app_state.monitor:
        raise ServiceUnavailableError("fcds-execution", "Monitor not initialized")

    try:
        logs = app_state.monitor.get_execution_logs(
            execution_id, level=level, step_id=step_id, limit=limit
        )

        return ExecutionLogsResponse(
            execution_id=execution_id,
            logs=logs,
            total_count=len(logs),
        )

    except Exception as e:
        logger.error(f"Error getting execution logs: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get execution logs: {str(e)}",
        )


@app.post("/v1/execution/{execution_id}/rollback", response_model=RollbackResponse)
async def rollback_execution(
    execution_id: str,
    request: RollbackRequest,
    current_user: TokenData = Depends(get_current_user_with_org),
) -> RollbackResponse:
    """Rollback execution."""
    add_span_attribute("user_id", current_user.user_id)
    add_span_attribute("organization_id", str(current_user.organization_id))

    if not app_state.executor:
        raise ServiceUnavailableError("fcds-execution", "Executor not initialized")

    if not app_state.rollback_manager:
        raise ServiceUnavailableError("fcds-execution", "Rollback manager not initialized")

    if not app_state.monitor:
        raise ServiceUnavailableError("fcds-execution", "Monitor not initialized")

    try:
        execution = app_state.executor.get_execution(execution_id)
        if not execution:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Execution not found")

        # Execute rollback
        result = await app_state.rollback_manager.execute_rollback(
            execution, rollback_to_step=request.rollback_to_step
        )

        app_state.monitor.log_event(
            execution_id,
            "WARNING",
            f"Rollback initiated: {request.reason}",
            metadata={
                "operator_id": current_user.user_id,
                "rollback_to_step": request.rollback_to_step,
                "reason": request.reason,
            },
        )

        return RollbackResponse(
            execution_id=execution_id,
            rollback_status=result["status"],
            steps_rolled_back=result["steps_rolled_back"],
            message=result["message"],
            errors=result["errors"],
        )

    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except Exception as e:
        logger.error(f"Error rolling back execution: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to rollback execution: {str(e)}",
        )


@app.get("/v1/execution/{execution_id}/anomalies")
async def get_anomalies(
    execution_id: str,
    current_user: TokenData = Depends(get_current_user_with_org),
) -> dict[str, Any]:
    """Detect and return execution anomalies."""
    add_span_attribute("user_id", current_user.user_id)
    add_span_attribute("organization_id", str(current_user.organization_id))

    if not app_state.executor:
        raise ServiceUnavailableError("fcds-execution", "Executor not initialized")

    if not app_state.monitor:
        raise ServiceUnavailableError("fcds-execution", "Monitor not initialized")

    try:
        execution = app_state.executor.get_execution(execution_id)
        if not execution:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Execution not found")

        anomalies = app_state.monitor.detect_anomalies(execution)

        return {
            "execution_id": execution_id,
            "anomaly_count": len(anomalies),
            "anomalies": anomalies,
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error detecting anomalies: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to detect anomalies: {str(e)}",
        )


# Exception handler
@app.exception_handler(Exception)
async def global_exception_handler(request, exc):
    """Global exception handler."""
    logger.error(f"Unhandled exception: {exc}", exc_info=True)
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={"detail": "Internal server error"},
    )


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        app,
        host=config.host,
        port=config.port,
        log_level=config.log_level.lower(),
    )
