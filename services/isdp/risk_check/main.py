"""
ISDP Risk-Check Service - Main Entry Point.

This service provides power flow calculation, N-1 contingency analysis,
and comprehensive risk assessment for power system security verification.

Key capabilities:
- Power flow calculation with mock PandaPower solver
- N-1 contingency analysis with violation detection
- Multi-factor risk assessment with mitigation recommendations
- Safety rule verification with detailed violation reporting
"""

import asyncio
import logging
import os
import signal
import sys
import time
from contextlib import asynccontextmanager
from datetime import datetime
from pathlib import Path
from typing import Any, AsyncGenerator, Dict, List, Optional

import uvicorn
from fastapi import Depends, FastAPI, Request, status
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

try:
    from config import ServiceSettings, get_settings
except ImportError:  # pragma: no cover - fallback for direct module imports
    from config import ServiceSettings, get_settings  # type: ignore
from contingency_analysis import ContingencyAnalyzer, ContingencyAnalysisResult
from power_flow import (
    MockPowerFlowSolver,
    PowerFlowError,
    PowerFlowInput,
    PowerFlowResult,
)
from risk_evaluator import RiskAssessmentResult, RiskEvaluator
from safety_checker import SafetyCheckReport, SafetyChecker

# Shared infrastructure modules
from errors import (
    GridAutopilotError,
    ServiceUnavailableError,
    ValidationError,
    setup_fastapi_error_handlers,
)
from health import (
    HealthChecker,
)
from telemetry import (
    setup_tracing,
    setup_fastapi_tracing,
    trace_async_function,
    add_span_attribute,
    add_span_event,
)
from auth import (
    get_current_user_with_org,
    TokenData,
)
from auth.integration_template import setup_service_auth

logger = logging.getLogger(__name__)


# =============================================================================
# Request/Response Models
# =============================================================================


class HealthResponse(BaseModel):
    """Health check response."""

    status: str = Field(..., description="Service health status")
    timestamp: str = Field(..., description="Current timestamp")
    version: str = Field(default="1.0.0", description="Service version")
    uptime_seconds: float = Field(default=0.0, description="Service uptime")


class ErrorResponse(BaseModel):
    """Error response model."""

    error: str = Field(..., description="Error type")
    message: str = Field(..., description="Error message")
    detail: Optional[str] = Field(default=None, description="Detailed error information")
    timestamp: str = Field(default_factory=lambda: datetime.now().isoformat())


class PowerFlowRequest(BaseModel):
    """Request model for power flow calculation."""

    network_id: str = Field(..., description="Network/case identifier")
    buses: List[Dict[str, Any]] = Field(
        default_factory=list,
        description="Bus data list",
    )
    lines: List[Dict[str, Any]] = Field(
        default_factory=list,
        description="Line data list",
    )
    transformers: List[Dict[str, Any]] = Field(
        default_factory=list,
        description="Transformer data list",
    )
    generators: List[Dict[str, Any]] = Field(
        default_factory=list,
        description="Generator data list",
    )
    loads: List[Dict[str, Any]] = Field(
        default_factory=list,
        description="Load data list",
    )
    use_default_data: bool = Field(
        default=False,
        description="Use default test network if no data provided",
    )


class ContingencyRequest(BaseModel):
    """Request model for contingency analysis."""

    network_id: str = Field(..., description="Network/case identifier")
    buses: List[Dict[str, Any]] = Field(
        default_factory=list,
        description="Bus data list",
    )
    lines: List[Dict[str, Any]] = Field(
        default_factory=list,
        description="Line data list",
    )
    transformers: List[Dict[str, Any]] = Field(
        default_factory=list,
        description="Transformer data list",
    )
    generators: List[Dict[str, Any]] = Field(
        default_factory=list,
        description="Generator data list",
    )
    loads: List[Dict[str, Any]] = Field(
        default_factory=list,
        description="Load data list",
    )
    use_default_data: bool = Field(
        default=False,
        description="Use default test network if no data provided",
    )
    max_contingencies: Optional[int] = Field(
        default=None,
        ge=1,
        le=1000,
        description="Maximum number of contingencies to analyze",
    )
    exclude_elements: List[str] = Field(
        default_factory=list,
        description="List of element IDs to exclude from contingency analysis",
    )


class RiskAssessmentRequest(BaseModel):
    """Request model for full risk assessment."""

    network_id: str = Field(..., description="Network/case identifier")
    buses: List[Dict[str, Any]] = Field(
        default_factory=list,
        description="Bus data list",
    )
    lines: List[Dict[str, Any]] = Field(
        default_factory=list,
        description="Line data list",
    )
    transformers: List[Dict[str, Any]] = Field(
        default_factory=list,
        description="Transformer data list",
    )
    generators: List[Dict[str, Any]] = Field(
        default_factory=list,
        description="Generator data list",
    )
    loads: List[Dict[str, Any]] = Field(
        default_factory=list,
        description="Load data list",
    )
    use_default_data: bool = Field(
        default=False,
        description="Use default test network if no data provided",
    )
    include_contingency_analysis: bool = Field(
        default=True,
        description="Include N-1 contingency analysis in risk assessment",
    )
    include_safety_check: bool = Field(
        default=True,
        description="Include safety rule verification",
    )


class FullRiskAssessmentResponse(BaseModel):
    """Response model for full risk assessment."""

    assessment_id: str = Field(..., description="Unique assessment identifier")
    timestamp: datetime = Field(default_factory=datetime.now)
    power_flow_result: PowerFlowResult = Field(..., description="Power flow calculation result")
    risk_assessment: RiskAssessmentResult = Field(..., description="Risk assessment result")
    safety_report: Optional[SafetyCheckReport] = Field(
        default=None,
        description="Safety check report",
    )
    contingency_result: Optional[ContingencyAnalysisResult] = Field(
        default=None,
        description="Contingency analysis result",
    )
    total_computation_time_ms: float = Field(default=0.0, ge=0.0)


# =============================================================================
# Global Service State
# =============================================================================


_start_time: Optional[datetime] = None
_settings: Optional[ServiceSettings] = None
_power_flow_solver: Optional[MockPowerFlowSolver] = None
_contingency_analyzer: Optional[ContingencyAnalyzer] = None
_risk_evaluator: Optional[RiskEvaluator] = None
_safety_checker: Optional[SafetyChecker] = None
_health_checker: Optional[HealthChecker] = None
_shutdown_event: Optional[asyncio.Event] = None


# =============================================================================
# Application Lifecycle
# =============================================================================


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """Application lifespan manager."""
    global _start_time, _settings, _power_flow_solver, _contingency_analyzer
    global _risk_evaluator, _safety_checker, _health_checker, _shutdown_event

    _start_time = datetime.now()
    _settings = get_settings()
    _shutdown_event = asyncio.Event()

    # Initialize authentication
    setup_service_auth(
        app,
        jwt_secret_key=(
            _settings.jwt_secret_key
            if hasattr(_settings, "jwt_secret_key")
            else "dev-secret-key-change-in-production"
        ),
        service_name="isdp-risk-check",
    )

    # Initialize distributed tracing
    jaeger_endpoint = None  # Set from environment if needed
    if _settings.environment == "production" and jaeger_endpoint:
        setup_tracing(
            service_name="isdp-risk-check",
            jaeger_endpoint=jaeger_endpoint,
            sampling_rate=0.1,  # 10% sampling in production
        )
        logger.info(f"Distributed tracing enabled with Jaeger endpoint: {jaeger_endpoint}")
    else:
        # Console export in development
        setup_tracing(
            service_name="isdp-risk-check",
            console_export=_settings.debug,
            sampling_rate=1.0,  # 100% sampling in development
        )
        if _settings.debug:
            logger.info("Distributed tracing enabled with console export (debug mode)")

    # Initialize components
    _power_flow_solver = MockPowerFlowSolver(_settings.power_flow)
    _contingency_analyzer = ContingencyAnalyzer(
        config=_settings.contingency,
        power_flow_config=_settings.power_flow,
    )
    _risk_evaluator = RiskEvaluator(_settings.risk)
    _safety_checker = SafetyChecker(_settings.risk)

    # Initialize health checker
    _health_checker = HealthChecker(
        service_name="isdp-risk-check",
        version="1.0.0",
    )

    # Register health checks
    async def check_power_flow_solver() -> tuple[bool, str]:
        """Check power flow solver availability."""
        if _power_flow_solver is None:
            return False, "Power flow solver not initialized"
        return True, "Power flow solver ready"

    async def check_contingency_analyzer() -> tuple[bool, str]:
        """Check contingency analyzer availability."""
        if _contingency_analyzer is None:
            return False, "Contingency analyzer not initialized"
        return True, "Contingency analyzer ready"

    async def check_risk_evaluator() -> tuple[bool, str]:
        """Check risk evaluator availability."""
        if _risk_evaluator is None:
            return False, "Risk evaluator not initialized"
        return True, "Risk evaluator ready"

    async def check_safety_checker() -> tuple[bool, str]:
        """Check safety checker availability."""
        if _safety_checker is None:
            return False, "Safety checker not initialized"
        return True, "Safety checker ready"

    _health_checker.add_check(
        "power_flow_solver",
        check_power_flow_solver,
        timeout=2.0,
        required_for_readiness=True,
    )
    _health_checker.add_check(
        "contingency_analyzer",
        check_contingency_analyzer,
        timeout=2.0,
        required_for_readiness=True,
    )
    _health_checker.add_check(
        "risk_evaluator",
        check_risk_evaluator,
        timeout=2.0,
        required_for_readiness=True,
    )
    _health_checker.add_check(
        "safety_checker",
        check_safety_checker,
        timeout=2.0,
        required_for_readiness=True,
    )

    logger.info(f"ISDP Risk-Check Service started on {_settings.host}:{_settings.port}")

    yield

    # Cleanup
    logger.info("Shutting down ISDP Risk-Check Service...")
    _shutdown_event.set()


# =============================================================================
# Create FastAPI Application
# =============================================================================


app = FastAPI(
    title="ISDP Risk-Check Service",
    description="Power flow calculation, contingency analysis, and risk assessment for power system security",
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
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
setup_fastapi_tracing(app, service_name="isdp-risk-check")


# =============================================================================
# Exception Handlers (Domain-specific)
# =============================================================================


@app.exception_handler(PowerFlowError)
async def power_flow_error_handler(request: Request, exc: PowerFlowError) -> JSONResponse:
    """Handle power flow calculation errors."""
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content=ErrorResponse(
            error="power_flow_error",
            message=exc.message,
            detail=f"Convergence status: {exc.status.value}",
        ).model_dump(),
    )


@app.exception_handler(Exception)
async def general_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    """Handle general exceptions."""
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content=ErrorResponse(
            error="internal_error",
            message="An internal error occurred",
            detail=str(exc) if _settings and _settings.debug else None,
        ).model_dump(),
    )


# =============================================================================
# Health and Status Endpoints
# =============================================================================


@app.get("/health", tags=["Health"])
async def health_check() -> dict:
    """Detailed health check with all component statuses."""
    if _health_checker is None:
        raise ServiceUnavailableError("isdp-risk-check", "Health checker not initialized")
    return _health_checker.health()


@app.get("/health/live", tags=["Health"])
async def liveness_check() -> dict:
    """Kubernetes liveness probe - is service running?"""
    if _health_checker is None:
        raise ServiceUnavailableError("isdp-risk-check", "Health checker not initialized")
    return _health_checker.liveness()


@app.get("/health/ready", tags=["Health"])
async def readiness_check() -> dict:
    """Kubernetes readiness probe - is service ready for traffic?"""
    if _health_checker is None:
        raise ServiceUnavailableError("isdp-risk-check", "Health checker not initialized")
    return _health_checker.readiness()


@app.get("/metrics", tags=["Health"])
async def get_metrics() -> dict:
    """Get service metrics."""
    if _power_flow_solver is None:
        raise ServiceUnavailableError("isdp-risk-check", "Service not initialized")

    uptime = 0.0
    if _start_time:
        uptime = (datetime.now() - _start_time).total_seconds()

    return {
        "uptime_seconds": uptime,
        "power_flow_calculations": _power_flow_solver.calculation_count,
        "service_name": _settings.service_name if _settings else "unknown",
        "environment": _settings.environment if _settings else "unknown",
    }


# =============================================================================
# Power Flow Endpoints
# =============================================================================


@app.post("/v1/power-flow", response_model=PowerFlowResult, tags=["Power Flow"])
@trace_async_function(span_name="calculate_power_flow")
async def calculate_power_flow(
    request: PowerFlowRequest,
    current_user: TokenData = Depends(get_current_user_with_org),
) -> PowerFlowResult:
    """
    Calculate power flow for the given network.

    Performs AC power flow calculation using Newton-Raphson method (mocked).
    Returns bus voltages, line flows, generator outputs, and system statistics.
    """
    add_span_attribute("user_id", current_user.user_id)
    add_span_attribute("organization_id", str(current_user.organization_id))

    if _power_flow_solver is None:
        raise ServiceUnavailableError("isdp-risk-check", "Power flow solver not initialized")

    # Add trace attributes
    add_span_attribute("request.network_id", request.network_id)
    add_span_attribute("request.bus_count", len(request.buses))
    add_span_attribute("request.line_count", len(request.lines))
    add_span_attribute("request.transformer_count", len(request.transformers))
    add_span_attribute("request.generator_count", len(request.generators))
    add_span_attribute("request.load_count", len(request.loads))
    add_span_attribute("request.use_default_data", request.use_default_data)

    # Create input from request
    pf_input = PowerFlowInput(
        network_id=request.network_id,
        buses=request.buses,
        lines=request.lines,
        transformers=request.transformers,
        generators=request.generators,
        loads=request.loads,
        options=_settings.power_flow if _settings else None,
    )

    # Use default data if requested and no data provided
    if request.use_default_data and not request.buses:
        # Solver will use default data
        pass

    try:
        start_time = time.time()
        result = _power_flow_solver.calculate(pf_input)
        latency_ms = (time.time() - start_time) * 1000

        # Add result metrics to trace
        add_span_attribute("result.converged", result.converged)
        add_span_attribute("result.iterations", result.iterations)
        add_span_attribute("result.latency_ms", latency_ms)
        add_span_event(
            "power_flow_completed",
            {
                "converged": result.converged,
                "iterations": result.iterations,
                "latency_ms": latency_ms,
            },
        )

        return result
    except Exception as e:
        add_span_event("power_flow_failed", {"error": str(e)})
        raise ValidationError(
            message=f"Power flow calculation failed: {str(e)}",
            field="network_data",
        )


# =============================================================================
# Contingency Analysis Endpoints
# =============================================================================


@app.post("/v1/contingency", response_model=ContingencyAnalysisResult, tags=["Contingency"])
@trace_async_function(span_name="analyze_contingencies")
async def analyze_contingencies(
    request: ContingencyRequest,
    current_user: TokenData = Depends(get_current_user_with_org),
) -> ContingencyAnalysisResult:
    """
    Perform N-1 contingency analysis.

    Simulates single element outages and checks for security violations
    in the post-contingency state. Returns overall N-1 security status
    and detailed results for each contingency.
    """
    add_span_attribute("user_id", current_user.user_id)
    add_span_attribute("organization_id", str(current_user.organization_id))

    if _contingency_analyzer is None or _power_flow_solver is None:
        raise ServiceUnavailableError("isdp-risk-check", "Contingency analyzer not initialized")

    # Add trace attributes
    add_span_attribute("request.network_id", request.network_id)
    add_span_attribute("request.max_contingencies", request.max_contingencies or 0)
    add_span_attribute(
        "request.exclude_elements_count",
        len(request.exclude_elements) if request.exclude_elements else 0,
    )

    # Create input from request
    pf_input = PowerFlowInput(
        network_id=request.network_id,
        buses=request.buses,
        lines=request.lines,
        transformers=request.transformers,
        generators=request.generators,
        loads=request.loads,
        options=_settings.power_flow if _settings else None,
    )

    # Update analyzer configuration if limits provided
    if request.max_contingencies:
        _contingency_analyzer.config.max_contingencies = request.max_contingencies
    if request.exclude_elements:
        _contingency_analyzer.config.exclude_elements = request.exclude_elements

    try:
        start_time = time.time()

        # Run base case first
        base_result = _power_flow_solver.calculate(pf_input)

        if not base_result.converged:
            add_span_event("base_case_failed", {"reason": "Power flow did not converge"})
            raise ValidationError(
                message="Base case power flow did not converge",
                field="network_data",
            )

        # Run contingency analysis
        result = _contingency_analyzer.analyze_n1(pf_input, base_result)
        latency_ms = (time.time() - start_time) * 1000

        # Add result metrics to trace
        add_span_attribute("result.n1_secure", result.n1_secure)
        add_span_attribute("result.contingencies_analyzed", result.contingencies_analyzed)
        add_span_attribute("result.critical_count", result.critical_count)
        add_span_attribute("result.latency_ms", latency_ms)
        add_span_event(
            "contingency_analysis_completed",
            {
                "n1_secure": result.n1_secure,
                "contingencies_analyzed": result.contingencies_analyzed,
                "critical_count": result.critical_count,
                "latency_ms": latency_ms,
            },
        )

        return result
    except (ValidationError, ServiceUnavailableError):
        raise
    except Exception as e:
        add_span_event("contingency_analysis_failed", {"error": str(e)})
        raise GridAutopilotError(
            message=f"Contingency analysis failed: {str(e)}",
            status_code=500,
        )


# =============================================================================
# Risk Assessment Endpoints
# =============================================================================


@app.post("/v1/risk-assessment", response_model=FullRiskAssessmentResponse, tags=["Risk"])
@trace_async_function(span_name="perform_risk_assessment")
async def perform_risk_assessment(
    request: RiskAssessmentRequest,
    current_user: TokenData = Depends(get_current_user_with_org),
) -> FullRiskAssessmentResponse:
    """
    Perform comprehensive risk assessment.

    Includes:
    - Power flow calculation
    - Optional N-1 contingency analysis
    - Multi-factor risk evaluation
    - Optional safety rule verification
    - Mitigation recommendations
    """
    add_span_attribute("user_id", current_user.user_id)
    add_span_attribute("organization_id", str(current_user.organization_id))

    if any(
        c is None
        for c in [_power_flow_solver, _risk_evaluator, _safety_checker, _contingency_analyzer]
    ):
        raise ServiceUnavailableError("isdp-risk-check", "Service components not initialized")

    from uuid import uuid4

    # Add trace attributes
    add_span_attribute("request.network_id", request.network_id)
    add_span_attribute("request.include_contingency_analysis", request.include_contingency_analysis)
    add_span_attribute("request.include_safety_check", request.include_safety_check)

    start_time = time.time()
    assessment_id = f"full_risk_{uuid4().hex[:12]}"
    add_span_attribute("assessment.id", assessment_id)

    # Create input from request
    pf_input = PowerFlowInput(
        network_id=request.network_id,
        buses=request.buses,
        lines=request.lines,
        transformers=request.transformers,
        generators=request.generators,
        loads=request.loads,
        options=_settings.power_flow if _settings else None,
    )

    try:
        # Step 1: Power flow calculation
        add_span_event("power_flow_start")
        pf_result = _power_flow_solver.calculate(pf_input)
        add_span_attribute("power_flow.converged", pf_result.converged)

        # Step 2: Contingency analysis (optional)
        ctg_result = None
        if request.include_contingency_analysis and pf_result.converged:
            add_span_event("contingency_analysis_start")
            ctg_result = _contingency_analyzer.analyze_n1(pf_input, pf_result)
            add_span_attribute("contingency.n1_secure", ctg_result.n1_secure)
            add_span_attribute("contingency.analyzed", ctg_result.contingencies_analyzed)

        # Step 3: Risk evaluation
        add_span_event("risk_evaluation_start")
        risk_result = _risk_evaluator.evaluate(pf_result, ctg_result)
        add_span_attribute("risk.level", risk_result.overall_risk_level)
        add_span_attribute("risk.score", risk_result.risk_score)

        # Step 4: Safety check (optional)
        safety_report = None
        if request.include_safety_check:
            add_span_event("safety_check_start")
            safety_report = _safety_checker.check_all(pf_result)
            add_span_attribute("safety.violations", len(safety_report.violations))

        total_time_ms = (time.time() - start_time) * 1000
        add_span_attribute("assessment.latency_ms", total_time_ms)
        add_span_event(
            "risk_assessment_completed",
            {
                "assessment_id": assessment_id,
                "risk_level": risk_result.overall_risk_level,
                "risk_score": risk_result.risk_score,
                "latency_ms": total_time_ms,
            },
        )

        return FullRiskAssessmentResponse(
            assessment_id=assessment_id,
            timestamp=datetime.now(),
            power_flow_result=pf_result,
            risk_assessment=risk_result,
            safety_report=safety_report,
            contingency_result=ctg_result,
            total_computation_time_ms=total_time_ms,
        )
    except Exception as e:
        add_span_event("risk_assessment_failed", {"error": str(e)})
        raise GridAutopilotError(
            message=f"Risk assessment failed: {str(e)}",
            status_code=500,
        )


@app.post("/v1/safety-check", response_model=SafetyCheckReport, tags=["Risk"])
@trace_async_function(span_name="perform_safety_check")
async def perform_safety_check(
    request: PowerFlowRequest,
    current_user: TokenData = Depends(get_current_user_with_org),
) -> SafetyCheckReport:
    """
    Perform safety rule verification on power flow results.

    Checks voltage limits, loading limits, stability constraints,
    and generation reserves. Returns detailed violation report.
    """
    add_span_attribute("user_id", current_user.user_id)
    add_span_attribute("organization_id", str(current_user.organization_id))

    if _power_flow_solver is None or _safety_checker is None:
        raise ServiceUnavailableError("isdp-risk-check", "Service components not initialized")

    # Add trace attributes
    add_span_attribute("request.network_id", request.network_id)
    add_span_attribute("request.bus_count", len(request.buses))

    # Create input from request
    pf_input = PowerFlowInput(
        network_id=request.network_id,
        buses=request.buses,
        lines=request.lines,
        transformers=request.transformers,
        generators=request.generators,
        loads=request.loads,
        options=_settings.power_flow if _settings else None,
    )

    try:
        start_time = time.time()

        # Run power flow
        add_span_event("power_flow_start")
        pf_result = _power_flow_solver.calculate(pf_input)
        add_span_attribute("power_flow.converged", pf_result.converged)

        # Run safety check
        add_span_event("safety_check_start")
        safety_report = _safety_checker.check_all(pf_result)

        latency_ms = (time.time() - start_time) * 1000

        # Add result metrics to trace
        add_span_attribute("safety.is_safe", safety_report.is_safe)
        add_span_attribute("safety.violations", len(safety_report.violations))
        add_span_attribute("safety.latency_ms", latency_ms)
        add_span_event(
            "safety_check_completed",
            {
                "is_safe": safety_report.is_safe,
                "violations": len(safety_report.violations),
                "latency_ms": latency_ms,
            },
        )

        return safety_report
    except Exception as e:
        add_span_event("safety_check_failed", {"error": str(e)})
        raise GridAutopilotError(
            message=f"Safety check failed: {str(e)}",
            status_code=500,
        )


# =============================================================================
# Configuration Endpoints
# =============================================================================


@app.get("/v1/config", tags=["Config"])
async def get_configuration(
    current_user: TokenData = Depends(get_current_user_with_org),
) -> dict:
    """Get current service configuration (non-sensitive)."""
    add_span_attribute("user_id", current_user.user_id)
    add_span_attribute("organization_id", str(current_user.organization_id))

    if _settings is None:
        raise ServiceUnavailableError("isdp-risk-check", "Service not initialized")

    return {
        "service_name": _settings.service_name,
        "environment": _settings.environment,
        "power_flow": {
            "solver": _settings.power_flow.solver.value,
            "tolerance": _settings.power_flow.tolerance,
            "max_iterations": _settings.power_flow.max_iterations,
            "base_mva": _settings.power_flow.base_mva,
        },
        "risk": {
            "voltage_weight": _settings.risk.voltage_weight,
            "loading_weight": _settings.risk.loading_weight,
            "stability_weight": _settings.risk.stability_weight,
            "contingency_weight": _settings.risk.contingency_weight,
        },
        "contingency": {
            "enable_n1_analysis": _settings.contingency.enable_n1_analysis,
            "max_contingencies": _settings.contingency.max_contingencies,
            "parallel_workers": _settings.contingency.parallel_workers,
        },
    }


@app.get("/v1/safety-rules", tags=["Config"])
async def list_safety_rules(
    current_user: TokenData = Depends(get_current_user_with_org),
) -> dict:
    """List available safety rules and their status."""
    add_span_attribute("user_id", current_user.user_id)
    add_span_attribute("organization_id", str(current_user.organization_id))

    if _safety_checker is None:
        raise ServiceUnavailableError("isdp-risk-check", "Service not initialized")

    rules = []
    for rule in _safety_checker.rules:
        rules.append(
            {
                "rule_id": rule.rule_id,
                "rule_name": rule.rule_name,
                "rule_type": rule.rule_type.value,
                "enabled": rule.enabled,
            }
        )

    return {"rules": rules, "total": len(rules)}


# =============================================================================
# Main Entry Point
# =============================================================================


def handle_shutdown(signum: int, frame) -> None:
    """Handle shutdown signals."""
    print(f"Received signal {signum}, initiating shutdown...")
    if _shutdown_event:
        _shutdown_event.set()


def main() -> None:
    """Main entry point."""
    # Register signal handlers
    signal.signal(signal.SIGTERM, handle_shutdown)
    signal.signal(signal.SIGINT, handle_shutdown)

    settings = get_settings()

    uvicorn.run(
        "main:app",
        host=settings.host,
        port=settings.port,
        reload=settings.debug,
        log_level=settings.log_level.lower(),
        workers=1 if settings.debug else settings.worker_count,
    )


if __name__ == "__main__":
    main()
