"""
FCDS Situation Awareness Service - FastAPI Application

Provides real-time grid situation assessment and risk prediction.
"""

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from typing import Dict, Optional, List
from datetime import datetime
import logging

from .config import config
from .stgnn import MockSTGNN
from .situation_encoder import (
    SituationEncoder,
    GridSituation,
    TopologyState,
    MeasurementState,
    AlarmState
)
from .situation_evaluator import (
    SituationEvaluator,
    SituationScore,
    SituationLevel
)
from .risk_predictor import (
    RiskPredictor,
    RiskPrediction,
    TimeHorizon
)

# Configure logging
logging.basicConfig(
    level=config.log_level,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Initialize FastAPI app
app = FastAPI(
    title="FCDS Situation Awareness Service",
    description="Real-time grid situation assessment using spatio-temporal analysis",
    version="0.1.0"
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize models
stgnn_model = MockSTGNN(config.stgnn)
situation_encoder = SituationEncoder(feature_dim=config.stgnn.hidden_dim)
situation_evaluator = SituationEvaluator(stgnn_model, config.situation)
risk_predictor = RiskPredictor(stgnn_model, config.situation)

logger.info("Situation Awareness Service initialized successfully")


# Request/Response Models
class HealthResponse(BaseModel):
    """Health check response"""
    status: str
    timestamp: datetime
    version: str
    model_info: Dict[str, int]


class EvaluateRequest(BaseModel):
    """Request for situation evaluation"""
    situation: GridSituation = Field(..., description="Current grid situation snapshot")
    include_predictions: bool = Field(
        default=False,
        description="Include future risk predictions"
    )


class EvaluateResponse(BaseModel):
    """Response for situation evaluation"""
    score: SituationScore = Field(..., description="Situation assessment score")
    predictions: Optional[Dict[str, RiskPrediction]] = Field(
        default=None,
        description="Future risk predictions (if requested)"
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
        default=TimeHorizon.SHORT_TERM,
        description="Prediction time horizon"
    )
    all_horizons: bool = Field(
        default=False,
        description="Predict for all time horizons"
    )


class PredictResponse(BaseModel):
    """Response for risk prediction"""
    predictions: Dict[str, RiskPrediction] = Field(
        ...,
        description="Risk predictions by time horizon"
    )


# API Endpoints
@app.get("/health", response_model=HealthResponse)
async def health_check():
    """
    Health check endpoint

    Returns service status and configuration information.
    """
    return HealthResponse(
        status="healthy",
        timestamp=datetime.now(),
        version="0.1.0",
        model_info={
            "hidden_dim": config.stgnn.hidden_dim,
            "num_layers": config.stgnn.num_layers,
            "temporal_window": config.stgnn.temporal_window
        }
    )


@app.post("/v1/evaluate", response_model=EvaluateResponse)
async def evaluate_situation(request: EvaluateRequest):
    """
    Evaluate current grid situation

    Analyzes the current grid state and provides a comprehensive risk assessment
    including situation level, factor scores, and actionable recommendations.

    Args:
        request: Evaluation request with grid situation data

    Returns:
        Situation score and optional risk predictions
    """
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
                request.situation,
                graph_data,
                current_risk=score.overall_score
            )
            predictions = {
                horizon.value: pred
                for horizon, pred in pred_results.items()
            }

        return EvaluateResponse(
            score=score,
            predictions=predictions
        )

    except Exception as e:
        logger.error(f"Error evaluating situation: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=f"Situation evaluation failed: {str(e)}"
        )


@app.get("/v1/status", response_model=StatusResponse)
async def get_status():
    """
    Get current grid situation status

    Returns a simplified status view suitable for dashboards and monitoring.

    Note: This endpoint requires actual grid data integration in production.
    Currently returns a mock status.
    """
    # In production, this would fetch current grid data from data sources
    # For now, return a mock status
    logger.info("Retrieving grid status")

    return StatusResponse(
        timestamp=datetime.now(),
        situation_level=SituationLevel.NORMAL,
        overall_score=0.2,
        confidence=0.85,
        high_risk_nodes=[],
        recommendations=["Grid operating normally", "Continue routine monitoring"]
    )


@app.post("/v1/predict", response_model=PredictResponse)
async def predict_risk(request: PredictRequest):
    """
    Predict future grid risk

    Uses spatio-temporal analysis to forecast grid risk at specified time horizons.

    Args:
        request: Prediction request with situation data and time horizon

    Returns:
        Risk predictions with confidence metrics
    """
    try:
        logger.info(f"Predicting risk for horizon: {request.time_horizon}")

        # Encode situation
        graph_data = situation_encoder.encode(request.situation)

        # Generate predictions
        if request.all_horizons:
            logger.info("Generating predictions for all time horizons")
            pred_results = risk_predictor.predict_multiple_horizons(
                request.situation,
                graph_data
            )
            predictions = {
                horizon.value: pred
                for horizon, pred in pred_results.items()
            }
        else:
            prediction = risk_predictor.predict(
                request.situation,
                graph_data,
                request.time_horizon
            )
            predictions = {request.time_horizon.value: prediction}

        logger.info(f"Generated {len(predictions)} predictions")

        return PredictResponse(predictions=predictions)

    except Exception as e:
        logger.error(f"Error predicting risk: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=f"Risk prediction failed: {str(e)}"
        )


# Startup/Shutdown Events
@app.on_event("startup")
async def startup_event():
    """Service startup initialization"""
    logger.info("=" * 60)
    logger.info("Starting FCDS Situation Awareness Service")
    logger.info("=" * 60)
    logger.info(f"Configuration:")
    logger.info(f"  Host: {config.host}:{config.port}")
    logger.info(f"  ST-GNN hidden_dim: {config.stgnn.hidden_dim}")
    logger.info(f"  ST-GNN layers: {config.stgnn.num_layers}")
    logger.info(f"  Temporal window: {config.stgnn.temporal_window}")
    logger.info(f"  Update interval: {config.situation.update_interval}s")
    logger.info("=" * 60)


@app.on_event("shutdown")
async def shutdown_event():
    """Service shutdown cleanup"""
    logger.info("Shutting down FCDS Situation Awareness Service")


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        app,
        host=config.host,
        port=config.port,
        log_level=config.log_level.lower()
    )
