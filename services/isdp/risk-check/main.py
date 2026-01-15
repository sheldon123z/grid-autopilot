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
import signal
import sys
from contextlib import asynccontextmanager
from datetime import datetime
from typing import Any, AsyncGenerator, Dict, List, Optional

import uvicorn
from fastapi import FastAPI, HTTPException, Query, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

try:
    from .config import ServiceSettings, get_settings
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
_shutdown_event: Optional[asyncio.Event] = None


# =============================================================================
# Application Lifecycle
# =============================================================================


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """Application lifespan manager."""
    global _start_time, _settings, _power_flow_solver, _contingency_analyzer
    global _risk_evaluator, _safety_checker, _shutdown_event

    _start_time = datetime.now()
    _settings = get_settings()
    _shutdown_event = asyncio.Event()

    # Initialize components
    _power_flow_solver = MockPowerFlowSolver(_settings.power_flow)
    _contingency_analyzer = ContingencyAnalyzer(
        config=_settings.contingency,
        power_flow_config=_settings.power_flow,
    )
    _risk_evaluator = RiskEvaluator(_settings.risk)
    _safety_checker = SafetyChecker(_settings.risk)

    print(f"ISDP Risk-Check Service started on {_settings.host}:{_settings.port}")

    yield

    # Cleanup
    print("Shutting down ISDP Risk-Check Service...")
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


# =============================================================================
# Exception Handlers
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


@app.get("/health", response_model=HealthResponse, tags=["Health"])
async def health_check() -> HealthResponse:
    """Health check endpoint."""
    uptime = 0.0
    if _start_time:
        uptime = (datetime.now() - _start_time).total_seconds()

    return HealthResponse(
        status="healthy",
        timestamp=datetime.now().isoformat(),
        version="1.0.0",
        uptime_seconds=uptime,
    )


@app.get("/ready", tags=["Health"])
async def readiness_check() -> dict:
    """Readiness check endpoint."""
    ready = all([
        _power_flow_solver is not None,
        _contingency_analyzer is not None,
        _risk_evaluator is not None,
        _safety_checker is not None,
    ])
    if not ready:
        raise HTTPException(status_code=503, detail="Service not ready")
    return {"ready": True}


@app.get("/metrics", tags=["Health"])
async def get_metrics() -> dict:
    """Get service metrics."""
    if _power_flow_solver is None:
        raise HTTPException(status_code=503, detail="Service not initialized")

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
async def calculate_power_flow(request: PowerFlowRequest) -> PowerFlowResult:
    """
    Calculate power flow for the given network.

    Performs AC power flow calculation using Newton-Raphson method (mocked).
    Returns bus voltages, line flows, generator outputs, and system statistics.
    """
    if _power_flow_solver is None:
        raise HTTPException(status_code=503, detail="Power flow solver not initialized")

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
        result = _power_flow_solver.calculate(pf_input)
        return result
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Power flow calculation failed: {str(e)}",
        )


# =============================================================================
# Contingency Analysis Endpoints
# =============================================================================


@app.post("/v1/contingency", response_model=ContingencyAnalysisResult, tags=["Contingency"])
async def analyze_contingencies(request: ContingencyRequest) -> ContingencyAnalysisResult:
    """
    Perform N-1 contingency analysis.

    Simulates single element outages and checks for security violations
    in the post-contingency state. Returns overall N-1 security status
    and detailed results for each contingency.
    """
    if _contingency_analyzer is None or _power_flow_solver is None:
        raise HTTPException(status_code=503, detail="Contingency analyzer not initialized")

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
        # Run base case first
        base_result = _power_flow_solver.calculate(pf_input)

        if not base_result.converged:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="Base case power flow did not converge",
            )

        # Run contingency analysis
        result = _contingency_analyzer.analyze_n1(pf_input, base_result)
        return result
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Contingency analysis failed: {str(e)}",
        )


# =============================================================================
# Risk Assessment Endpoints
# =============================================================================


@app.post("/v1/risk-assessment", response_model=FullRiskAssessmentResponse, tags=["Risk"])
async def perform_risk_assessment(request: RiskAssessmentRequest) -> FullRiskAssessmentResponse:
    """
    Perform comprehensive risk assessment.

    Includes:
    - Power flow calculation
    - Optional N-1 contingency analysis
    - Multi-factor risk evaluation
    - Optional safety rule verification
    - Mitigation recommendations
    """
    if any(c is None for c in [_power_flow_solver, _risk_evaluator, _safety_checker, _contingency_analyzer]):
        raise HTTPException(status_code=503, detail="Service components not initialized")

    import time
    from uuid import uuid4

    start_time = time.time()
    assessment_id = f"full_risk_{uuid4().hex[:12]}"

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
        pf_result = _power_flow_solver.calculate(pf_input)

        # Step 2: Contingency analysis (optional)
        ctg_result = None
        if request.include_contingency_analysis and pf_result.converged:
            ctg_result = _contingency_analyzer.analyze_n1(pf_input, pf_result)

        # Step 3: Risk evaluation
        risk_result = _risk_evaluator.evaluate(pf_result, ctg_result)

        # Step 4: Safety check (optional)
        safety_report = None
        if request.include_safety_check:
            safety_report = _safety_checker.check_all(pf_result)

        total_time_ms = (time.time() - start_time) * 1000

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
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Risk assessment failed: {str(e)}",
        )


@app.post("/v1/safety-check", response_model=SafetyCheckReport, tags=["Risk"])
async def perform_safety_check(request: PowerFlowRequest) -> SafetyCheckReport:
    """
    Perform safety rule verification on power flow results.

    Checks voltage limits, loading limits, stability constraints,
    and generation reserves. Returns detailed violation report.
    """
    if _power_flow_solver is None or _safety_checker is None:
        raise HTTPException(status_code=503, detail="Service components not initialized")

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
        # Run power flow
        pf_result = _power_flow_solver.calculate(pf_input)

        # Run safety check
        safety_report = _safety_checker.check_all(pf_result)
        return safety_report
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Safety check failed: {str(e)}",
        )


# =============================================================================
# Configuration Endpoints
# =============================================================================


@app.get("/v1/config", tags=["Config"])
async def get_configuration() -> dict:
    """Get current service configuration (non-sensitive)."""
    if _settings is None:
        raise HTTPException(status_code=503, detail="Service not initialized")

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
async def list_safety_rules() -> dict:
    """List available safety rules and their status."""
    if _safety_checker is None:
        raise HTTPException(status_code=503, detail="Service not initialized")

    rules = []
    for rule in _safety_checker.rules:
        rules.append({
            "rule_id": rule.rule_id,
            "rule_name": rule.rule_name,
            "rule_type": rule.rule_type.value,
            "enabled": rule.enabled,
        })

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
