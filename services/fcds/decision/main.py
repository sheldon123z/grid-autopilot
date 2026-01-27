"""
FCDS Decision Service

Generates fault handling decisions using MAPPO agents.
"""

import logging
import os
import sys
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any

from fastapi import Depends, FastAPI, HTTPException, status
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

from action_validator import ActionValidator
from config import ServiceConfig, config
from decision_generator import Decision, DecisionGenerator, DecisionRequest
from environment import GridState, MockGridEnvironment
from mappo_agent import MAPPOCoordinator

# Configure logging
logging.basicConfig(
    level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


# Global state
class AppState:
    """Application state."""

    decision_generator: DecisionGenerator | None = None
    environment: MockGridEnvironment | None = None
    coordinator: MAPPOCoordinator | None = None
    validator: ActionValidator | None = None
    health_checker: HealthChecker | None = None
    config: ServiceConfig = config


app_state = AppState()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager."""
    # Startup
    logger.info("Starting FCDS Decision Service...")

    # Initialize authentication
    setup_service_auth(
        app,
        jwt_secret_key=(
            app_state.config.jwt_secret_key
            if hasattr(app_state.config, "jwt_secret_key")
            else "dev-secret-key-change-in-production"
        ),
        service_name="fcds-decision",
    )

    # Initialize distributed tracing
    setup_tracing(
        service_name="fcds-decision",
        console_export=True,
        sampling_rate=1.0,  # 100% sampling in development
    )

    # Initialize components
    logger.info("Initializing environment...")
    app_state.environment = MockGridEnvironment(config=app_state.config.environment)

    logger.info("Initializing MAPPO coordinator...")
    app_state.coordinator = MAPPOCoordinator(
        num_agents=app_state.config.mappo.num_agents,
        observation_dim=app_state.config.environment.observation_dim,
        action_dim=app_state.config.environment.action_dim,
        config=app_state.config.mappo,
    )

    logger.info("Initializing action validator...")
    app_state.validator = ActionValidator(strict_mode=app_state.config.strict_mode)

    logger.info("Initializing decision generator...")
    app_state.decision_generator = DecisionGenerator(
        config=app_state.config,
        environment=app_state.environment,
        coordinator=app_state.coordinator,
        validator=app_state.validator,
    )

    # Initialize health checker
    app_state.health_checker = HealthChecker(
        service_name="fcds-decision",
        version="1.0.0",
    )

    # Register health checks
    async def check_decision_generator() -> tuple[bool, str]:
        """Check if decision generator is initialized."""
        if app_state.decision_generator is None:
            return False, "Decision generator not initialized"
        return True, "Decision generator ready"

    async def check_environment() -> tuple[bool, str]:
        """Check if environment is initialized."""
        if app_state.environment is None:
            return False, "Environment not initialized"
        return True, "Environment ready"

    async def check_coordinator() -> tuple[bool, str]:
        """Check if MAPPO coordinator is initialized."""
        if app_state.coordinator is None:
            return False, "MAPPO coordinator not initialized"
        return True, "MAPPO coordinator ready"

    async def check_validator() -> tuple[bool, str]:
        """Check if action validator is initialized."""
        if app_state.validator is None:
            return False, "Action validator not initialized"
        return True, "Action validator ready"

    app_state.health_checker.add_check(
        "decision_generator", check_decision_generator, timeout=2.0, required_for_readiness=True
    )
    app_state.health_checker.add_check(
        "environment", check_environment, timeout=2.0, required_for_readiness=True
    )
    app_state.health_checker.add_check(
        "coordinator", check_coordinator, timeout=2.0, required_for_readiness=True
    )
    app_state.health_checker.add_check(
        "validator", check_validator, timeout=2.0, required_for_readiness=True
    )

    # Load pre-trained model if available
    if app_state.config.model_path:
        logger.info(f"Loading model from {app_state.config.model_path}")
        app_state.coordinator.load_all(app_state.config.model_path)

    logger.info("FCDS Decision Service started successfully")

    yield

    # Shutdown
    logger.info("Shutting down FCDS Decision Service...")


# Create FastAPI app
app = FastAPI(
    title="FCDS Decision Service",
    description="Fault handling decision generation using MAPPO agents",
    version="1.0.0",
    lifespan=lifespan,
)

# Setup global error handlers
setup_fastapi_error_handlers(app)

# Setup FastAPI tracing
setup_fastapi_tracing(app, service_name="fcds-decision")


# Request/Response models
class DecideRequest(BaseModel):
    """Decision generation request."""

    fault_id: str = Field(description="Fault identifier")
    fault_scenario: dict[str, Any] = Field(
        description="Fault scenario information",
        examples=[{"location": "Line_5", "type": "three_phase_short_circuit", "severity": "high"}],
    )
    max_steps: int = Field(default=10, ge=1, le=50, description="Maximum steps")
    constraints: dict[str, Any] = Field(default_factory=dict)


class DecideResponse(BaseModel):
    """Decision generation response."""

    decision: Decision
    explanation: dict[str, Any] = Field(default_factory=dict)


class ValidateRequest(BaseModel):
    """Decision validation request."""

    decision_id: str = Field(description="Decision identifier")
    decision: Decision = Field(description="Decision to validate")
    current_state: GridState | None = Field(default=None)


class ValidateResponse(BaseModel):
    """Decision validation response."""

    decision_id: str
    is_valid: bool
    validation_summary: dict[str, Any]
    recommendations: list[str] = Field(default_factory=list)


class ExplainRequest(BaseModel):
    """Decision explanation request."""

    decision_id: str = Field(description="Decision identifier")
    decision: Decision = Field(description="Decision to explain")
    detail_level: str = Field(default="normal", pattern="^(brief|normal|detailed)$")


class ExplainResponse(BaseModel):
    """Decision explanation response."""

    decision_id: str
    explanation: dict[str, Any]


# Endpoints
@app.get("/health")
async def health_check() -> dict:
    """Detailed health check with all component statuses."""
    if app_state.health_checker is None:
        raise ServiceUnavailableError("fcds-decision", "Health checker not initialized")
    return app_state.health_checker.health()


@app.get("/health/live")
async def liveness_check() -> dict:
    """Kubernetes liveness probe - is service running?"""
    if app_state.health_checker is None:
        raise ServiceUnavailableError("fcds-decision", "Health checker not initialized")
    return app_state.health_checker.liveness()


@app.get("/health/ready")
async def readiness_check() -> dict:
    """Kubernetes readiness probe - is service ready for traffic?"""
    if app_state.health_checker is None:
        raise ServiceUnavailableError("fcds-decision", "Health checker not initialized")
    return app_state.health_checker.readiness()


@app.post("/v1/decide", response_model=DecideResponse, status_code=status.HTTP_200_OK)
async def generate_decision(
    request: DecideRequest,
    current_user: TokenData = Depends(get_current_user_with_org),
) -> DecideResponse:
    """Generate fault handling decision.

    Generates a multi-step decision plan using MAPPO agents.
    """
    add_span_attribute("user_id", current_user.user_id)
    add_span_attribute("organization_id", str(current_user.organization_id))

    if not app_state.decision_generator:
        raise ServiceUnavailableError("fcds-decision", "Decision generator not initialized")

    try:
        logger.info(f"Generating decision for fault {request.fault_id}")

        # Create decision request
        decision_request = DecisionRequest(
            fault_id=request.fault_id,
            fault_scenario=request.fault_scenario,
            max_steps=request.max_steps,
            constraints=request.constraints,
        )

        # Generate decision
        decision = app_state.decision_generator.generate(decision_request)

        # Generate explanation
        explanation = app_state.decision_generator.explain_decision(decision)

        logger.info(
            f"Decision generated: {decision.decision_id} with {len(decision.steps)} steps, "
            f"confidence={decision.confidence_score:.2f}, risk={decision.risk_score:.2f}"
        )

        return DecideResponse(decision=decision, explanation=explanation)

    except Exception as e:
        logger.error(f"Error generating decision: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to generate decision: {str(e)}",
        )


@app.post("/v1/validate", response_model=ValidateResponse, status_code=status.HTTP_200_OK)
async def validate_decision(
    request: ValidateRequest,
    current_user: TokenData = Depends(get_current_user_with_org),
) -> ValidateResponse:
    """Validate a decision plan.

    Validates all steps in the decision against safety and operational constraints.
    """
    add_span_attribute("user_id", current_user.user_id)
    add_span_attribute("organization_id", str(current_user.organization_id))

    if not app_state.validator:
        raise ServiceUnavailableError("fcds-decision", "Validator not initialized")

    if not app_state.environment:
        raise ServiceUnavailableError("fcds-decision", "Environment not initialized")

    try:
        logger.info(f"Validating decision {request.decision_id}")

        # Use current state or create from environment
        if request.current_state:
            state = request.current_state
        elif app_state.environment.state:
            state = app_state.environment.state
        else:
            # Reset environment to get initial state
            _, _ = app_state.environment.reset()
            state = app_state.environment.state

        # Validate each step
        all_valid = True
        total_violations = 0
        recommendations = []

        for step in request.decision.steps:
            validation_result = app_state.validator.validate(actions=step.actions, state=state)

            if not validation_result.valid:
                all_valid = False
                total_violations += len(validation_result.violations)

                # Generate recommendations
                for violation in validation_result.violations:
                    recommendations.append(f"Step {step.step_number}: {violation.message}")

        validation_summary = {
            "total_steps": len(request.decision.steps),
            "valid_steps": sum(
                1
                for step in request.decision.steps
                if step.validation_result and step.validation_result.valid
            ),
            "total_violations": total_violations,
            "is_valid": all_valid,
        }

        logger.info(f"Validation complete: valid={all_valid}, violations={total_violations}")

        return ValidateResponse(
            decision_id=request.decision_id,
            is_valid=all_valid,
            validation_summary=validation_summary,
            recommendations=recommendations,
        )

    except Exception as e:
        logger.error(f"Error validating decision: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to validate decision: {str(e)}",
        )


@app.post("/v1/explain", response_model=ExplainResponse, status_code=status.HTTP_200_OK)
async def explain_decision(
    request: ExplainRequest,
    current_user: TokenData = Depends(get_current_user_with_org),
) -> ExplainResponse:
    """Explain a decision plan.

    Provides human-readable explanation of the decision rationale and steps.
    """
    add_span_attribute("user_id", current_user.user_id)
    add_span_attribute("organization_id", str(current_user.organization_id))

    if not app_state.decision_generator:
        raise ServiceUnavailableError("fcds-decision", "Decision generator not initialized")

    try:
        logger.info(f"Explaining decision {request.decision_id}")

        # Generate explanation
        explanation = app_state.decision_generator.explain_decision(request.decision)

        # Adjust detail level
        if request.detail_level == "brief":
            # Remove detailed step information
            explanation["steps"] = [
                {"step": s["step"], "type": s["type"], "outcome": s["outcome"]}
                for s in explanation["steps"]
            ]
        elif request.detail_level == "detailed":
            # Add additional context
            explanation["detailed_rationale"] = _generate_detailed_rationale(request.decision)

        logger.info(f"Explanation generated for {request.decision_id}")

        return ExplainResponse(decision_id=request.decision_id, explanation=explanation)

    except Exception as e:
        logger.error(f"Error explaining decision: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to explain decision: {str(e)}",
        )


# Helper functions
def _generate_detailed_rationale(decision: Decision) -> dict[str, Any]:
    """Generate detailed rationale for decision."""
    return {
        "decision_type_rationale": _get_decision_type_rationale(decision.decision_type),
        "step_sequence_rationale": _get_sequence_rationale(decision.steps),
        "risk_analysis": _get_risk_analysis(decision),
        "expected_outcomes": _get_expected_outcomes(decision),
    }


def _get_decision_type_rationale(decision_type: str) -> str:
    """Get rationale for decision type."""
    rationales = {
        "isolation": "Isolation prioritizes safety by removing faulted equipment from service before restoration.",
        "restoration": "Restoration focuses on minimizing load shedding and returning to normal operations.",
        "load_transfer": "Load transfer redistributes power to prevent overloads and maintain system stability.",
        "topology_reconfiguration": "Topology changes optimize network configuration for current conditions.",
        "emergency_control": "Emergency control implements rapid protective actions to prevent system collapse.",
    }
    return rationales.get(
        decision_type, "Standard operational procedure for the given fault scenario."
    )


def _get_sequence_rationale(steps: list) -> str:
    """Get rationale for step sequence."""
    if not steps:
        return "No steps in decision."

    return (
        f"The {len(steps)}-step sequence ensures safe and orderly execution. "
        f"Priority-based ordering minimizes risk while maximizing restoration speed."
    )


def _get_risk_analysis(decision: Decision) -> dict[str, Any]:
    """Get detailed risk analysis."""
    return {
        "overall_risk": decision.risk_score,
        "risk_level": (
            "high"
            if decision.risk_score > 0.7
            else "medium" if decision.risk_score > 0.4 else "low"
        ),
        "key_risk_factors": _identify_risk_factors(decision),
        "mitigation_steps": _suggest_mitigation(decision),
    }


def _identify_risk_factors(decision: Decision) -> list[str]:
    """Identify key risk factors."""
    factors = []

    if len(decision.steps) > 7:
        factors.append(f"Complex plan with {len(decision.steps)} steps increases execution risk")

    if decision.validation_summary.get("total_violations", 0) > 0:
        factors.append(
            f"{decision.validation_summary['total_violations']} validation violations detected"
        )

    if decision.confidence_score < 0.6:
        factors.append(f"Low confidence score ({decision.confidence_score:.2f})")

    return factors if factors else ["No significant risk factors identified"]


def _suggest_mitigation(decision: Decision) -> list[str]:
    """Suggest risk mitigation steps."""
    suggestions = []

    if decision.risk_score > 0.7:
        suggestions.append("Consider manual review before execution")
        suggestions.append("Implement step-by-step execution with checkpoints")

    if decision.validation_summary.get("total_violations", 0) > 0:
        suggestions.append("Review and resolve validation violations")

    if len(decision.steps) > 7:
        suggestions.append("Consider breaking into smaller decision phases")

    return suggestions if suggestions else ["No additional mitigation required"]


def _get_expected_outcomes(decision: Decision) -> dict[str, Any]:
    """Get expected outcomes."""
    return {
        "load_restored": f"{decision.expected_load_restored:.1f} MW",
        "estimated_duration": f"{decision.estimated_total_duration:.0f} seconds",
        "operational_cost": f"{decision.expected_cost:.0f} yuan",
        "success_probability": f"{decision.confidence_score * 100:.1f}%",
    }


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

    uvicorn.run(app, host=config.host, port=config.port, log_level=config.log_level.lower())
