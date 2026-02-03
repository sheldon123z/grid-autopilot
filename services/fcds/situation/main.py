"""
FCDS Situation Awareness Service - FastAPI Application

Provides real-time grid situation assessment and risk prediction.
"""

import logging
import os
import sys
from contextlib import asynccontextmanager
from datetime import datetime
from pathlib import Path
from typing import Dict, Optional, List

from fastapi import Depends, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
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

from config import config
from stgnn import MockSTGNN
from situation_encoder import SituationEncoder, GridSituation
from situation_evaluator import SituationEvaluator, SituationScore, SituationLevel
from risk_predictor import RiskPredictor, RiskPrediction, TimeHorizon

# Configure logging
logging.basicConfig(
    level=config.log_level, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)

# Global state
stgnn_model: Optional[MockSTGNN] = None
situation_encoder: Optional[SituationEncoder] = None
situation_evaluator: Optional[SituationEvaluator] = None
risk_predictor: Optional[RiskPredictor] = None
_health_checker: Optional[HealthChecker] = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager"""
    global stgnn_model, situation_encoder, situation_evaluator, risk_predictor, _health_checker

    logger.info("=" * 60)
    logger.info("Starting FCDS Situation Awareness Service")
    logger.info("=" * 60)
    logger.info("Configuration:")
    logger.info(f"  Host: {config.host}:{config.port}")
    logger.info(f"  ST-GNN hidden_dim: {config.stgnn.hidden_dim}")
    logger.info(f"  ST-GNN layers: {config.stgnn.num_layers}")
    logger.info(f"  Temporal window: {config.stgnn.temporal_window}")
    logger.info(f"  Update interval: {config.situation.update_interval}s")
    logger.info("=" * 60)

    # Initialize authentication
    setup_service_auth(
        app,
        jwt_secret_key=(
            config.jwt_secret_key
            if hasattr(config, "jwt_secret_key")
            else "dev-secret-key-change-in-production"
        ),
        service_name="fcds-situation",
    )

    # Initialize distributed tracing
    setup_tracing(
        service_name="fcds-situation",
        console_export=True,
        sampling_rate=1.0,  # 100% sampling in development
    )

    # Initialize models
    stgnn_model = MockSTGNN(config.stgnn)
    situation_encoder = SituationEncoder(feature_dim=config.stgnn.hidden_dim)
    situation_evaluator = SituationEvaluator(stgnn_model, config.situation)
    risk_predictor = RiskPredictor(stgnn_model, config.situation)

    # Initialize health checker
    _health_checker = HealthChecker(
        service_name="fcds-situation",
        version="0.1.0",
    )

    # Register health checks
    async def check_stgnn() -> tuple[bool, str]:
        if stgnn_model is None:
            return False, "ST-GNN model not initialized"
        return True, "ST-GNN model ready"

    async def check_encoder() -> tuple[bool, str]:
        if situation_encoder is None:
            return False, "Situation encoder not initialized"
        return True, "Situation encoder ready"

    async def check_evaluator() -> tuple[bool, str]:
        if situation_evaluator is None:
            return False, "Situation evaluator not initialized"
        return True, "Situation evaluator ready"

    async def check_predictor() -> tuple[bool, str]:
        if risk_predictor is None:
            return False, "Risk predictor not initialized"
        return True, "Risk predictor ready"

    _health_checker.add_check("stgnn_model", check_stgnn, timeout=2.0, required_for_readiness=True)
    _health_checker.add_check(
        "situation_encoder", check_encoder, timeout=2.0, required_for_readiness=True
    )
    _health_checker.add_check(
        "situation_evaluator", check_evaluator, timeout=2.0, required_for_readiness=True
    )
    _health_checker.add_check(
        "risk_predictor", check_predictor, timeout=2.0, required_for_readiness=True
    )

    logger.info("Situation Awareness Service initialized successfully")

    yield

    logger.info("Shutting down FCDS Situation Awareness Service")


# Initialize FastAPI app
app = FastAPI(
    title="FCDS Situation Awareness Service",
    description="Real-time grid situation assessment using spatio-temporal analysis",
    version="0.1.0",
    lifespan=lifespan,
)

# Add CORS middleware with secure configuration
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
setup_fastapi_tracing(app, service_name="fcds-situation")


# Request/Response Models
class EvaluateRequest(BaseModel):
    """Request for situation evaluation"""

    situation: GridSituation = Field(..., description="Current grid situation snapshot")
    include_predictions: bool = Field(default=False, description="Include future risk predictions")


class EvaluateResponse(BaseModel):
    """Response for situation evaluation"""

    score: SituationScore = Field(..., description="Situation assessment score")
    predictions: Optional[Dict[str, RiskPrediction]] = Field(
        default=None, description="Future risk predictions (if requested)"
    )


class StatusResponse(BaseModel):
    """Grid situation status response"""

    timestamp: datetime
    situation_level: SituationLevel
    overall_score: float
    confidence: float
    high_risk_nodes: List[str]
    recommendations: List[str]


class PredictRequest(BaseModel):
    """Request for risk prediction"""

    situation: GridSituation = Field(..., description="Current grid situation")
    time_horizon: TimeHorizon = Field(
        default=TimeHorizon.SHORT_TERM, description="Prediction time horizon"
    )
    all_horizons: bool = Field(default=False, description="Predict for all time horizons")


class PredictResponse(BaseModel):
    """Response for risk prediction"""

    predictions: Dict[str, RiskPrediction] = Field(
        ..., description="Risk predictions by time horizon"
    )


# API Endpoints
@app.get("/health")
async def health_check() -> dict:
    """Detailed health check with all component statuses."""
    if _health_checker is None:
        raise ServiceUnavailableError("fcds-situation", "Health checker not initialized")
    return _health_checker.health()


@app.get("/health/live")
async def liveness_check() -> dict:
    """Kubernetes liveness probe - is service running?"""
    if _health_checker is None:
        raise ServiceUnavailableError("fcds-situation", "Health checker not initialized")
    return _health_checker.liveness()


@app.get("/health/ready")
async def readiness_check() -> dict:
    """Kubernetes readiness probe - is service ready for traffic?"""
    if _health_checker is None:
        raise ServiceUnavailableError("fcds-situation", "Health checker not initialized")
    return _health_checker.readiness()


@app.post("/v1/evaluate", response_model=EvaluateResponse)
async def evaluate_situation(
    request: EvaluateRequest,
    current_user: TokenData = Depends(get_current_user_with_org),
):
    """
    Evaluate current grid situation

    Analyzes the current grid state and provides a comprehensive risk assessment
    including situation level, factor scores, and actionable recommendations.

    Args:
        request: Evaluation request with grid situation data

    Returns:
        Situation score and optional risk predictions
    """
    add_span_attribute("user_id", current_user.user_id)
    add_span_attribute("organization_id", str(current_user.organization_id))

    if situation_encoder is None:
        raise ServiceUnavailableError("fcds-situation", "Situation encoder not initialized")
    if situation_evaluator is None:
        raise ServiceUnavailableError("fcds-situation", "Situation evaluator not initialized")
    if risk_predictor is None and request.include_predictions:
        raise ServiceUnavailableError("fcds-situation", "Risk predictor not initialized")

    try:
        logger.info("Evaluating grid situation")

        # Encode situation into graph representation
        graph_data = situation_encoder.encode(request.situation)

        # Evaluate situation
        score = situation_evaluator.evaluate(request.situation, graph_data)

        logger.info(
            f"Situation evaluated: level={score.situation_level}, "
            f"score={score.overall_score:.3f}, "
            f"confidence={score.confidence:.3f}"
        )

        # Generate predictions if requested
        predictions = None
        if request.include_predictions:
            logger.info("Generating risk predictions")
            pred_results = risk_predictor.predict_multiple_horizons(
                request.situation, graph_data, current_risk=score.overall_score
            )
            predictions = {horizon.value: pred for horizon, pred in pred_results.items()}

        return EvaluateResponse(score=score, predictions=predictions)

    except Exception as e:
        logger.error(f"Error evaluating situation: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Situation evaluation failed: {str(e)}")


@app.get("/v1/status", response_model=StatusResponse)
async def get_status(
    current_user: TokenData = Depends(get_current_user_with_org),
):
    """
    Get current grid situation status

    Returns a simplified status view suitable for dashboards and monitoring.

    Note: This endpoint requires actual grid data integration in production.
    Currently returns a mock status.
    """
    add_span_attribute("user_id", current_user.user_id)
    add_span_attribute("organization_id", str(current_user.organization_id))

    # In production, this would fetch current grid data from data sources
    # For now, return a mock status
    logger.info("Retrieving grid status")

    return StatusResponse(
        timestamp=datetime.now(),
        situation_level=SituationLevel.NORMAL,
        overall_score=0.2,
        confidence=0.85,
        high_risk_nodes=[],
        recommendations=["Grid operating normally", "Continue routine monitoring"],
    )


@app.post("/v1/predict", response_model=PredictResponse)
async def predict_risk(
    request: PredictRequest,
    current_user: TokenData = Depends(get_current_user_with_org),
):
    """
    Predict future grid risk

    Uses spatio-temporal analysis to forecast grid risk at specified time horizons.

    Args:
        request: Prediction request with situation data and time horizon

    Returns:
        Risk predictions with confidence metrics
    """
    add_span_attribute("user_id", current_user.user_id)
    add_span_attribute("organization_id", str(current_user.organization_id))

    if situation_encoder is None:
        raise ServiceUnavailableError("fcds-situation", "Situation encoder not initialized")
    if risk_predictor is None:
        raise ServiceUnavailableError("fcds-situation", "Risk predictor not initialized")

    try:
        logger.info(f"Predicting risk for horizon: {request.time_horizon}")

        # Encode situation
        graph_data = situation_encoder.encode(request.situation)

        # Generate predictions
        if request.all_horizons:
            logger.info("Generating predictions for all time horizons")
            pred_results = risk_predictor.predict_multiple_horizons(request.situation, graph_data)
            predictions = {horizon.value: pred for horizon, pred in pred_results.items()}
        else:
            prediction = risk_predictor.predict(request.situation, graph_data, request.time_horizon)
            predictions = {request.time_horizon.value: prediction}

        logger.info(f"Generated {len(predictions)} predictions")

        return PredictResponse(predictions=predictions)

    except Exception as e:
        logger.error(f"Error predicting risk: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Risk prediction failed: {str(e)}")


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host=config.host, port=config.port, log_level=config.log_level.lower())
