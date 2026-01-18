"""ISDP Scheduling Service - FastAPI Application.

This module provides the main FastAPI application for the
scheduling service, including REST API endpoints for plan
generation, validation, and management.
"""

import logging
import sys
import uuid
from contextlib import asynccontextmanager
from datetime import datetime
from pathlib import Path
from typing import Any, Optional

from fastapi import Depends, FastAPI, HTTPException, Query, Path, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

# Add shared module paths
sys.path.insert(0, str((Path(__file__).parents[3] / "shared").resolve()))

from .config import get_config, ServiceConfig
from .agent import SchedulingAgent, PlanState, PlanningPhase
from .plan_generator import (
    PlanGenerator,
    PlanGenerationRequest,
    SchedulingPlan,
    SchedulingTask,
)
from .constraint_checker import ConstraintChecker
from .optimizer import MockOptimizer, OptimizationConfig

# Shared infrastructure modules
from errors import (
    GridAutopilotError,
    ServiceUnavailableError,
    NotFoundError,
    ValidationError,
    setup_fastapi_error_handlers,
)
from health import (
    HealthChecker,
)
from telemetry import (
from auth import (
    get_current_user_with_org,
    require_permission,
    TokenData,
)
from auth.integration_template import setup_service_auth

    setup_tracing,
    setup_fastapi_tracing,
    trace_async_function,
    add_span_attribute,
    add_span_event,
)


# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


# In-memory storage for plans (use database in production)
_plans_store: dict[str, SchedulingPlan] = {}
_agent_sessions: dict[str, PlanState] = {}
_health_checker: Optional[HealthChecker] = None


# Request/Response Models
class ScheduleRequest(BaseModel):
    """Request to create a scheduling plan.

    Attributes:
        operation_type: Type of operation (maintenance, inspection, etc.).
        equipment_ids: List of equipment IDs to work on.
        start_time: Requested start time.
        end_time: Requested end/deadline time.
        priority: Operation priority (1-10).
        resources: Available resources.
        personnel: Available personnel.
        use_agent: Whether to use the AI agent for planning.
        constraints: Additional constraints.
    """

    operation_type: str = Field(
        description="Type of operation",
        examples=["maintenance", "inspection", "switching", "repair"]
    )
    equipment_ids: list[str] = Field(
        description="Equipment IDs to work on",
        examples=[["T1-220kV", "CB1-220kV"]]
    )
    start_time: Optional[datetime] = Field(
        default=None,
        description="Requested start time"
    )
    end_time: Optional[datetime] = Field(
        default=None,
        description="Requested end/deadline time"
    )
    priority: int = Field(
        default=5,
        ge=1,
        le=10,
        description="Operation priority"
    )
    resources: list[str] = Field(
        default_factory=list,
        description="Available resources"
    )
    personnel: list[str] = Field(
        default_factory=list,
        description="Available personnel"
    )
    use_agent: bool = Field(
        default=False,
        description="Use AI agent for planning"
    )
    constraints: dict[str, Any] = Field(
        default_factory=dict,
        description="Additional constraints"
    )


class ScheduleResponse(BaseModel):
    """Response for schedule creation.

    Attributes:
        plan_id: Generated plan ID.
        status: Plan status.
        message: Status message.
        plan: Full scheduling plan (if available).
        agent_session_id: Agent session ID (if using agent).
    """

    plan_id: str = Field(description="Generated plan ID")
    status: str = Field(description="Plan status")
    message: str = Field(description="Status message")
    plan: Optional[SchedulingPlan] = Field(
        default=None,
        description="Full plan"
    )
    agent_session_id: Optional[str] = Field(
        default=None,
        description="Agent session ID"
    )


class ValidateRequest(BaseModel):
    """Request to validate a plan.

    Attributes:
        plan_id: ID of plan to validate.
        plan: Inline plan to validate (alternative to plan_id).
        check_types: Types of checks to perform.
    """

    plan_id: Optional[str] = Field(
        default=None,
        description="Plan ID to validate"
    )
    plan: Optional[SchedulingPlan] = Field(
        default=None,
        description="Inline plan to validate"
    )
    check_types: list[str] = Field(
        default_factory=lambda: ["time", "resource", "safety", "sequence"],
        description="Types of checks to perform"
    )


class ValidateResponse(BaseModel):
    """Response for plan validation.

    Attributes:
        is_valid: Whether the plan is valid.
        has_warnings: Whether there are warnings.
        total_checks: Total number of checks performed.
        passed_checks: Number of checks passed.
        results: Detailed check results.
    """

    is_valid: bool = Field(description="Plan is valid")
    has_warnings: bool = Field(
        default=False,
        description="Has warnings"
    )
    total_checks: int = Field(description="Total checks")
    passed_checks: int = Field(description="Passed checks")
    results: list[dict[str, Any]] = Field(
        default_factory=list,
        description="Check results"
    )


class HealthResponse(BaseModel):
    """Health check response.

    Attributes:
        status: Service status.
        service: Service name.
        version: Service version.
        timestamp: Current timestamp.
        checks: Individual health checks.
    """

    status: str = Field(description="Service status")
    service: str = Field(description="Service name")
    version: str = Field(description="Service version")
    timestamp: datetime = Field(description="Current timestamp")
    checks: dict[str, str] = Field(
        default_factory=dict,
        description="Health checks"
    )


class PlanListResponse(BaseModel):
    """Response for plan listing.

    Attributes:
        plans: List of plan summaries.
        total: Total number of plans.
        page: Current page.
        page_size: Page size.
    """

    plans: list[dict[str, Any]] = Field(description="Plan summaries")
    total: int = Field(description="Total plans")
    page: int = Field(description="Current page")
    page_size: int = Field(description="Page size")


# Application lifecycle
@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager."""
    global _health_checker

    config = get_config()

    # Initialize authentication
    setup_service_auth(
        app,
        jwt_secret_key=config.jwt_secret_key if hasattr(config, 'jwt_secret_key') else "dev-secret-key-change-in-production",
        service_name="isdp-scheduling"
    )

    # Initialize distributed tracing
    jaeger_endpoint = None  # Set from environment if needed
    if config.environment == "production" and jaeger_endpoint:
        setup_tracing(
            service_name="isdp-scheduling",
            jaeger_endpoint=jaeger_endpoint,
            sampling_rate=0.1,  # 10% sampling in production
        )
        logger.info(f"Distributed tracing enabled with Jaeger endpoint: {jaeger_endpoint}")
    else:
        # Console export in development
        setup_tracing(
            service_name="isdp-scheduling",
            console_export=config.debug,
            sampling_rate=1.0,  # 100% sampling in development
        )
        if config.debug:
            logger.info("Distributed tracing enabled with console export (debug mode)")

    # Initialize health checker
    _health_checker = HealthChecker(
        service_name="isdp-scheduling",
        version="0.1.0",
    )

    # Register health checks
    async def check_plan_generator() -> tuple[bool, str]:
        """Check plan generator availability."""
        if plan_generator is None:
            return False, "Plan generator not initialized"
        return True, "Plan generator ready"

    async def check_constraint_checker() -> tuple[bool, str]:
        """Check constraint checker availability."""
        if constraint_checker is None:
            return False, "Constraint checker not initialized"
        return True, "Constraint checker ready"

    async def check_scheduling_agent() -> tuple[bool, str]:
        """Check scheduling agent availability."""
        if scheduling_agent is None:
            return False, "Scheduling agent not initialized"
        return True, "Scheduling agent ready"

    _health_checker.add_check(
        "plan_generator",
        check_plan_generator,
        timeout=2.0,
        required_for_readiness=True,
    )
    _health_checker.add_check(
        "constraint_checker",
        check_constraint_checker,
        timeout=2.0,
        required_for_readiness=True,
    )
    _health_checker.add_check(
        "scheduling_agent",
        check_scheduling_agent,
        timeout=2.0,
        required_for_readiness=True,
    )

    logger.info(
        "Starting ISDP Scheduling Service on %s:%d",
        config.host,
        config.port
    )
    yield
    logger.info("Shutting down ISDP Scheduling Service")


# Create FastAPI application
app = FastAPI(
    title="ISDP Scheduling Service",
    description=(
        "Intelligent scheduling and plan generation service for "
        "grid operations. Provides AI-powered planning with "
        "constraint validation and optimization."
    ),
    version="0.1.0",
    lifespan=lifespan
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Setup global error handlers
setup_fastapi_error_handlers(app)

# Setup FastAPI instrumentation for tracing
setup_fastapi_tracing(app, service_name="isdp-scheduling")


# Initialize components
plan_generator = PlanGenerator()
constraint_checker = ConstraintChecker()
scheduling_agent = SchedulingAgent()


# Health check endpoints
@app.get("/health", tags=["Health"])
async def health_check() -> dict:
    """
    Detailed health check endpoint (Kubernetes-compatible).

    Returns comprehensive health status with all registered checks.
    """
    if _health_checker is None:
        raise ServiceUnavailableError("isdp-scheduling", "Health checker not initialized")

    return _health_checker.health()


@app.get("/health/live", tags=["Health"])
async def liveness_check() -> dict:
    """
    Liveness probe endpoint (Kubernetes-compatible).

    Simple check to verify the service is running.
    """
    if _health_checker is None:
        raise ServiceUnavailableError("isdp-scheduling", "Health checker not initialized")

    return _health_checker.liveness()


@app.get("/health/ready", tags=["Health"])
async def readiness_check() -> dict:
    """
    Readiness probe endpoint (Kubernetes-compatible).

    Checks if the service is ready to accept traffic.
    """
    if _health_checker is None:
        raise ServiceUnavailableError("isdp-scheduling", "Health checker not initialized")

    return _health_checker.readiness()


# Schedule endpoints
@app.post(
    "/v1/schedule",
    response_model=ScheduleResponse,
    tags=["Scheduling"]
)
@trace_async_function(span_name="create_schedule")
async def create_schedule(
    request: ScheduleRequest,
    background_tasks: BackgroundTasks,
    current_user: TokenData = Depends(get_current_user_with_org),
) -> ScheduleResponse:
    """Create a new scheduling plan.

    This endpoint generates a scheduling plan based on the provided
    operation type, equipment, and constraints. If use_agent is True,
    it will use the AI agent for more intelligent planning.

    Args:
        request: Schedule creation request.
        background_tasks: Background task handler.

    Returns:
        Schedule response with plan ID and status.

    Raises:
        GridAutopilotError: If plan generation fails.
    """
    add_span_attribute("user_id", current_user.user_id)
    add_span_attribute("organization_id", str(current_user.organization_id))

    request_id = str(uuid.uuid4())

    # Add trace attributes
    add_span_attribute("request.request_id", request_id)
    add_span_attribute("request.operation_type", request.operation_type)
    add_span_attribute("request.equipment_count", len(request.equipment_ids))
    add_span_attribute("request.priority", request.priority)
    add_span_attribute("request.use_agent", request.use_agent)

    logger.info(
        "Creating schedule: request_id=%s, operation=%s, equipment=%s",
        request_id,
        request.operation_type,
        request.equipment_ids
    )

    try:
        if request.use_agent:
            # Use AI agent for planning
            agent_request = {
                "operation_type": request.operation_type,
                "equipment_ids": request.equipment_ids,
                "start_time": request.start_time,
                "end_time": request.end_time,
                "priority": request.priority,
                "resources": request.resources,
                "personnel": request.personnel,
                **request.constraints
            }

            state = await scheduling_agent.run(request_id, agent_request)
            _agent_sessions[state.session_id] = state

            if state.phase == PlanningPhase.COMPLETED:
                # Convert agent state to plan
                plan = _convert_agent_state_to_plan(state, request)
                _plans_store[plan.id] = plan

                return ScheduleResponse(
                    plan_id=plan.id,
                    status="completed",
                    message="Plan generated successfully using AI agent",
                    plan=plan,
                    agent_session_id=state.session_id
                )
            else:
                return ScheduleResponse(
                    plan_id=request_id,
                    status=state.phase.value,
                    message=f"Agent planning: {state.errors[-1] if state.errors else 'in progress'}",
                    agent_session_id=state.session_id
                )

        else:
            # Use standard plan generator
            gen_request = PlanGenerationRequest(
                operation_type=request.operation_type,
                equipment_ids=request.equipment_ids,
                requested_start=request.start_time,
                deadline=request.end_time,
                priority=request.priority,
                resources=request.resources,
                personnel=request.personnel,
                constraints=request.constraints
            )

            plan = await plan_generator.generate(gen_request)
            _plans_store[plan.id] = plan

            return ScheduleResponse(
                plan_id=plan.id,
                status=plan.status,
                message="Plan generated successfully",
                plan=plan
            )

    except Exception as e:
        logger.exception("Failed to create schedule: %s", str(e))
        add_span_event("schedule_creation_failed", {"error": str(e)})
        raise GridAutopilotError(f"Failed to create schedule: {str(e)}", status_code=500)


@app.post(
    "/v1/validate",
    response_model=ValidateResponse,
    tags=["Scheduling"]
)
@trace_async_function(span_name="validate_plan")
async def validate_plan(
    request: ValidateRequest,
    current_user: TokenData = Depends(get_current_user_with_org),
) -> ValidateResponse:
    """Validate a scheduling plan.

    Validates a plan against time, resource, safety, and sequence
    constraints. Can validate either a stored plan by ID or an
    inline plan provided in the request.

    Args:
        request: Validation request with plan ID or inline plan.

    Returns:
        Validation results with pass/fail status and details.

    Raises:
        GridAutopilotError: If plan not found or validation fails.
    """
    add_span_attribute("user_id", current_user.user_id)
    add_span_attribute("organization_id", str(current_user.organization_id))

    # Get plan to validate
    plan: Optional[SchedulingPlan] = None

    if request.plan_id:
        plan = _plans_store.get(request.plan_id)
        if not plan:
            raise NotFoundError("plan", request.plan_id)
        add_span_attribute("validation.plan_id", request.plan_id)
    elif request.plan:
        plan = request.plan
        add_span_attribute("validation.inline_plan", True)
    else:
        raise ValidationError("Either plan_id or plan must be provided")

    add_span_attribute("validation.check_types", ",".join(request.check_types))
    logger.info("Validating plan: %s", plan.id)

    try:
        result = plan_generator.validate_plan(plan)

        add_span_attribute("validation.is_valid", result["is_valid"])
        add_span_attribute("validation.total_checks", result.get("total_constraints", 0))
        add_span_attribute("validation.passed_checks", result.get("satisfied_count", 0))
        add_span_event("validation_completed", {
            "is_valid": result["is_valid"],
            "passed_checks": result.get("satisfied_count", 0),
        })

        return ValidateResponse(
            is_valid=result["is_valid"],
            has_warnings=result.get("has_warnings", False),
            total_checks=result.get("total_constraints", 0),
            passed_checks=result.get("satisfied_count", 0),
            results=result.get("results", [])
        )

    except Exception as e:
        logger.exception("Validation failed: %s", str(e))
        add_span_event("validation_failed", {"error": str(e)})
        raise GridAutopilotError(f"Validation failed: {str(e)}", status_code=500)


@app.get(
    "/v1/plans/{plan_id}",
    response_model=SchedulingPlan,
    tags=["Scheduling"]
)
@trace_async_function(span_name="get_plan")
async def get_plan(
    plan_id: str = Path(description="Plan ID to retrieve"),
    current_user: TokenData = Depends(get_current_user_with_org),
) -> SchedulingPlan:
    """Get plan details by ID.

    Retrieves the full details of a scheduling plan including
    all tasks, times, resources, and metadata.

    Args:
        plan_id: Unique identifier of the plan.

    Returns:
        Full scheduling plan details.

    Raises:
        NotFoundError: If plan not found.
    """
    add_span_attribute("user_id", current_user.user_id)
    add_span_attribute("organization_id", str(current_user.organization_id))
    add_span_attribute("request.plan_id", plan_id)

    plan = _plans_store.get(plan_id)

    if not plan:
        raise NotFoundError("plan", plan_id)

    add_span_attribute("response.task_count", len(plan.tasks))
    add_span_attribute("response.status", plan.status)

    return plan


@app.get(
    "/v1/plans",
    response_model=PlanListResponse,
    tags=["Scheduling"]
)
async def list_plans(
    current_user: TokenData = Depends(get_current_user_with_org),
    status: Optional[str] = Query(
        default=None,
        description="Filter by status"
    ),
    page: int = Query(default=1, ge=1, description="Page number"),
    page_size: int = Query(
        default=20,
        ge=1,
        le=100,
        description="Page size"
    )
) -> PlanListResponse:
    """List scheduling plans.

    Returns a paginated list of scheduling plans with optional
    status filtering.

    Args:
        status: Optional status filter.
        page: Page number (1-based).
        page_size: Number of items per page.

    Returns:
        Paginated list of plan summaries.
    """
    add_span_attribute("user_id", current_user.user_id)
    add_span_attribute("organization_id", str(current_user.organization_id))

    plans = list(_plans_store.values())

    # Filter by status
    if status:
        plans = [p for p in plans if p.status == status]

    # Sort by creation time (newest first)
    plans.sort(key=lambda p: p.created_at, reverse=True)

    # Paginate
    total = len(plans)
    start = (page - 1) * page_size
    end = start + page_size
    page_plans = plans[start:end]

    # Create summaries
    summaries = [
        {
            "id": p.id,
            "name": p.name,
            "status": p.status,
            "task_count": len(p.tasks),
            "start_time": p.start_time.isoformat() if p.start_time else None,
            "end_time": p.end_time.isoformat() if p.end_time else None,
            "created_at": p.created_at.isoformat()
        }
        for p in page_plans
    ]

    return PlanListResponse(
        plans=summaries,
        total=total,
        page=page,
        page_size=page_size
    )


@app.delete(
    "/v1/plans/{plan_id}",
    tags=["Scheduling"]
)
async def delete_plan(
    plan_id: str = Path(description="Plan ID to delete"),
    current_user: TokenData = Depends(get_current_user_with_org),
) -> dict[str, str]:
    """Delete a scheduling plan.

    Args:
        plan_id: ID of the plan to delete.

    Returns:
        Deletion confirmation.

    Raises:
        HTTPException: If plan not found.
    """
    add_span_attribute("user_id", current_user.user_id)
    add_span_attribute("organization_id", str(current_user.organization_id))

    if plan_id not in _plans_store:
        raise HTTPException(
            status_code=404,
            detail=f"Plan not found: {plan_id}"
        )

    del _plans_store[plan_id]
    logger.info("Deleted plan: %s", plan_id)

    return {"message": f"Plan {plan_id} deleted successfully"}


class ApproveRejectRequest(BaseModel):
    """Request for approve/reject operations.

    Attributes:
        reason: Optional reason for the action.
        approved_by: User who approved/rejected.
    """

    reason: Optional[str] = Field(
        default=None,
        description="Reason for the action"
    )
    approved_by: Optional[str] = Field(
        default=None,
        description="User who performed the action"
    )


@app.post(
    "/v1/plans/{plan_id}/approve",
    response_model=SchedulingPlan,
    tags=["Scheduling"]
)
async def approve_plan(
    plan_id: str = Path(description="Plan ID to approve"),
    request: Optional[ApproveRejectRequest] = None,
    current_user: TokenData = Depends(get_current_user_with_org),
) -> SchedulingPlan:
    """Approve a scheduling plan.

    Updates the plan status to 'approved' and sets approval metadata.

    Args:
        plan_id: ID of the plan to approve.
        request: Optional approval details.

    Returns:
        Updated plan with approved status.

    Raises:
        HTTPException: If plan not found or already approved.
    """
    add_span_attribute("user_id", current_user.user_id)
    add_span_attribute("organization_id", str(current_user.organization_id))

    plan = _plans_store.get(plan_id)

    if not plan:
        raise HTTPException(
            status_code=404,
            detail=f"Plan not found: {plan_id}"
        )

    if plan.status == "approved":
        raise HTTPException(
            status_code=400,
            detail="Plan is already approved"
        )

    if plan.status not in ("ready", "requires_review", "draft"):
        raise HTTPException(
            status_code=400,
            detail=f"Plan cannot be approved in current status: {plan.status}"
        )

    # Update plan status
    plan.status = "approved"
    plan.approval_status = "approved"
    plan.updated_at = datetime.now()

    # Add approval metadata
    if request:
        plan.metadata["approved_by"] = request.approved_by or "system"
        plan.metadata["approval_reason"] = request.reason
    else:
        plan.metadata["approved_by"] = "system"

    plan.metadata["approved_at"] = datetime.now().isoformat()

    logger.info("Approved plan: %s", plan_id)

    return plan


@app.post(
    "/v1/plans/{plan_id}/reject",
    response_model=SchedulingPlan,
    tags=["Scheduling"]
)
async def reject_plan(
    plan_id: str = Path(description="Plan ID to reject"),
    request: Optional[ApproveRejectRequest] = None,
    current_user: TokenData = Depends(get_current_user_with_org),
) -> SchedulingPlan:
    """Reject a scheduling plan.

    Updates the plan status to 'cancelled' with rejection reason.

    Args:
        plan_id: ID of the plan to reject.
        request: Optional rejection details.

    Returns:
        Updated plan with cancelled status.

    Raises:
        HTTPException: If plan not found or already cancelled.
    """
    add_span_attribute("user_id", current_user.user_id)
    add_span_attribute("organization_id", str(current_user.organization_id))

    plan = _plans_store.get(plan_id)

    if not plan:
        raise HTTPException(
            status_code=404,
            detail=f"Plan not found: {plan_id}"
        )

    if plan.status == "cancelled":
        raise HTTPException(
            status_code=400,
            detail="Plan is already cancelled"
        )

    if plan.status in ("completed", "executing"):
        raise HTTPException(
            status_code=400,
            detail=f"Plan cannot be rejected in current status: {plan.status}"
        )

    # Update plan status
    plan.status = "cancelled"
    plan.approval_status = "rejected"
    plan.updated_at = datetime.now()

    # Add rejection metadata
    if request:
        plan.metadata["rejected_by"] = request.approved_by or "system"
        plan.metadata["rejection_reason"] = request.reason
    else:
        plan.metadata["rejected_by"] = "system"

    plan.metadata["rejected_at"] = datetime.now().isoformat()

    logger.info("Rejected plan: %s", plan_id)

    return plan


@app.get(
    "/v1/operations",
    tags=["Scheduling"]
)
async def list_operations(
    current_user: TokenData = Depends(get_current_user_with_org),
) -> dict[str, list[str]]:
    """List supported operation types.

    Returns:
        List of supported operation types.
    """
    add_span_attribute("user_id", current_user.user_id)
    add_span_attribute("organization_id", str(current_user.organization_id))

    return {
        "operations": plan_generator.get_supported_operations()
    }


@app.get(
    "/v1/constraints",
    tags=["Scheduling"]
)
async def list_constraints(
    current_user: TokenData = Depends(get_current_user_with_org),
) -> dict[str, list[dict[str, Any]]]:
    """List available constraints.

    Returns:
        List of available constraint definitions.
    """
    add_span_attribute("user_id", current_user.user_id)
    add_span_attribute("organization_id", str(current_user.organization_id))

    return {
        "constraints": constraint_checker.list_constraints()
    }


# Agent session endpoints
@app.get(
    "/v1/agent/sessions/{session_id}",
    tags=["Agent"]
)
async def get_agent_session(
    session_id: str = Path(description="Agent session ID"),
    current_user: TokenData = Depends(get_current_user_with_org),
) -> dict[str, Any]:
    """Get agent session details.

    Returns the current state of an agent planning session.

    Args:
        session_id: Agent session ID.

    Returns:
        Session state and details.

    Raises:
        HTTPException: If session not found.
    """
    add_span_attribute("user_id", current_user.user_id)
    add_span_attribute("organization_id", str(current_user.organization_id))

    state = _agent_sessions.get(session_id)

    if not state:
        raise HTTPException(
            status_code=404,
            detail=f"Session not found: {session_id}"
        )

    return {
        "session_id": state.session_id,
        "request_id": state.request_id,
        "phase": state.phase.value,
        "iteration": state.iteration,
        "task_count": len(state.tasks),
        "has_errors": state.has_errors,
        "errors": state.errors,
        "is_complete": state.is_complete,
        "messages": state.messages[-5:],  # Last 5 messages
        "created_at": state.created_at.isoformat(),
        "updated_at": state.updated_at.isoformat()
    }


# Helper functions
def _convert_agent_state_to_plan(
    state: PlanState,
    request: ScheduleRequest
) -> SchedulingPlan:
    """Convert agent state to a scheduling plan.

    Args:
        state: Agent planning state.
        request: Original schedule request.

    Returns:
        Scheduling plan created from agent state.
    """
    from .plan_generator import TaskType, TaskStatus

    plan = SchedulingPlan(
        name=f"AI Plan - {request.operation_type.title()}",
        description=f"Generated by AI agent for: {', '.join(request.equipment_ids)}",
        equipment_ids=request.equipment_ids,
        created_by="scheduling_agent",
        metadata={
            "agent_session_id": state.session_id,
            "iterations": state.iteration,
            "risk_assessment": state.risk_assessment
        }
    )

    # Convert agent tasks to scheduling tasks
    for agent_task in state.tasks:
        task = SchedulingTask(
            id=agent_task.id,
            name=agent_task.name,
            task_type=TaskType.EXECUTION,  # Default type
            status=TaskStatus.SCHEDULED,
            equipment_ids=agent_task.equipment_ids,
            start_time=agent_task.start_time,
            end_time=agent_task.end_time,
            resources=agent_task.resources,
            predecessors=agent_task.predecessors
        )
        plan.add_task(task)

    # Set plan status based on agent state
    if state.has_errors:
        plan.status = "requires_review"
    else:
        plan.status = "ready"

    return plan


# Run application
if __name__ == "__main__":
    import uvicorn

    config = get_config()
    uvicorn.run(
        "main:app",
        host=config.host,
        port=config.port,
        reload=config.debug
    )
