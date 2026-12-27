"""
GMCP NLP Service - Main Entry Point.

This service provides:
- Named Entity Recognition (NER) for power grid domain
- Relation extraction
- Intent classification
- Text understanding

Performance targets:
- NER F1: >90%
- P99 latency: <100ms
- Throughput: >100 requests/second
"""

import logging
import os
import sys
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from datetime import datetime
from pathlib import Path
from typing import Any

import uvicorn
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

from auth import (
    TokenData,
    get_current_user_with_org,
)
from auth.integration_template import setup_service_auth
from config import ServiceConfig, get_config
from errors import (
    ServiceUnavailableError,
    setup_fastapi_error_handlers,
)
from health import HealthChecker
from intent_classifier import IntentClassifier
from ner_model import NERModel
from telemetry import (
    add_span_attribute,
    setup_fastapi_tracing,
    setup_tracing,
)

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Global state
_start_time: datetime | None = None
_config: ServiceConfig | None = None
_ner_model: NERModel | None = None
_intent_classifier: IntentClassifier | None = None
_health_checker: HealthChecker | None = None


class TextRequest(BaseModel):
    """Request for text analysis."""

    text: str = Field(..., min_length=1, max_length=10000)
    extract_entities: bool = Field(default=True)
    extract_relations: bool = Field(default=True)
    classify_intent: bool = Field(default=True)


class Entity(BaseModel):
    """Extracted entity."""

    text: str
    entity_type: str
    start: int
    end: int
    confidence: float


class Relation(BaseModel):
    """Extracted relation."""

    subject: Entity
    predicate: str
    object: Entity
    confidence: float


class IntentResult(BaseModel):
    """Intent classification result."""

    intent: str
    confidence: float
    slots: dict[str, Any] = Field(default_factory=dict)


class NLPResponse(BaseModel):
    """NLP analysis response."""

    entities: list[Entity] | None = None
    relations: list[Relation] | None = None
    intent: IntentResult | None = None
    processing_time_ms: float
    is_mock: bool = False


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """Application lifespan manager."""
    global _start_time, _config, _ner_model, _intent_classifier, _health_checker

    _start_time = datetime.now()
    _config = get_config()

    # Initialize authentication
    setup_service_auth(app, jwt_secret_key=_config.jwt_secret_key, service_name="gmcp-nlp")

    # Initialize distributed tracing
    setup_tracing(
        service_name="gmcp-nlp",
        console_export=True,
        sampling_rate=1.0,
    )

    # Initialize NER model
    logger.info("Initializing NER model...")
    _ner_model = NERModel(_config.ner)
    if not _ner_model.load_model():
        logger.warning("NER model load failed, using mock mode")

    # Initialize Intent classifier
    logger.info("Initializing intent classifier...")
    _intent_classifier = IntentClassifier(_config.intent)
    if not _intent_classifier.load_model():
        logger.warning("Intent classifier load failed, using mock mode")

    # Initialize health checker
    _health_checker = HealthChecker(
        service_name="gmcp-nlp",
        version="1.0.0",
    )

    async def check_ner() -> tuple[bool, str]:
        if _ner_model is None:
            return False, "NER model not initialized"
        return True, f"NER ready ({'mock' if _ner_model.is_mock else 'real'} mode)"

    async def check_intent() -> tuple[bool, str]:
        if _intent_classifier is None:
            return False, "Intent classifier not initialized"
        return True, f"Intent ready ({'mock' if _intent_classifier.is_mock else 'real'} mode)"

    _health_checker.add_check("ner_model", check_ner, timeout=2.0, required_for_readiness=True)
    _health_checker.add_check(
        "intent_classifier", check_intent, timeout=2.0, required_for_readiness=True
    )

    ner_mode = "mock" if _ner_model.is_mock else "real"
    intent_mode = "mock" if _intent_classifier.is_mock else "real"

    logger.info(
        f"GMCP NLP Service started on {_config.host}:{_config.port} "
        f"(NER: {ner_mode}, Intent: {intent_mode})"
    )

    yield

    logger.info("Shutting down GMCP NLP Service...")


app = FastAPI(
    title="GMCP NLP Service",
    description="Natural language processing for power grid domain",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Setup global error handlers
setup_fastapi_error_handlers(app)

# Setup FastAPI tracing
setup_fastapi_tracing(app, service_name="gmcp-nlp")


@app.get("/health")
async def health_check() -> dict:
    """Detailed health check with all component statuses."""
    if _health_checker is None:
        raise ServiceUnavailableError("gmcp-nlp", "Health checker not initialized")
    return _health_checker.health()


@app.get("/health/live")
async def liveness_check() -> dict:
    """Kubernetes liveness probe - is service running?"""
    if _health_checker is None:
        raise ServiceUnavailableError("gmcp-nlp", "Health checker not initialized")
    return _health_checker.liveness()


@app.get("/health/ready")
async def readiness_check() -> dict:
    """Kubernetes readiness probe - is service ready for traffic?"""
    if _health_checker is None:
        raise ServiceUnavailableError("gmcp-nlp", "Health checker not initialized")
    return _health_checker.readiness()


def _extract_relations(entities: list[Entity]) -> list[Relation]:
    """
    Extract relations between entities.

    This is a simple heuristic-based relation extraction.
    In production, this would use a trained model.
    """
    relations = []

    if len(entities) < 2:
        return relations

    # Group entities by type
    equipment = [e for e in entities if e.entity_type == "EQUIPMENT"]
    locations = [e for e in entities if e.entity_type == "LOCATION"]
    voltage_levels = [e for e in entities if e.entity_type == "VOLTAGE_LEVEL"]
    events = [e for e in entities if e.entity_type == "EVENT"]

    # Equipment to Location relations
    for eq in equipment:
        for loc in locations:
            relations.append(
                Relation(
                    subject=eq,
                    predicate="LOCATED_AT",
                    object=loc,
                    confidence=0.75,
                )
            )

    # Equipment to Voltage relations
    for eq in equipment:
        for volt in voltage_levels:
            # Check if voltage is near equipment in text
            if abs(eq.start - volt.end) < 20 or abs(volt.start - eq.end) < 20:
                relations.append(
                    Relation(
                        subject=eq,
                        predicate="OPERATES_AT",
                        object=volt,
                        confidence=0.82,
                    )
                )

    # Event to Equipment relations
    for event in events:
        for eq in equipment:
            if abs(event.start - eq.end) < 50 or abs(eq.start - event.end) < 50:
                relations.append(
                    Relation(
                        subject=event,
                        predicate="AFFECTS",
                        object=eq,
                        confidence=0.70,
                    )
                )

    # Equipment to Equipment relations (connectivity)
    for i, eq1 in enumerate(equipment):
        for eq2 in equipment[i + 1 :]:
            # If equipment mentioned close together, might be connected
            if abs(eq1.end - eq2.start) < 30:
                relations.append(
                    Relation(
                        subject=eq1,
                        predicate="CONNECTED_TO",
                        object=eq2,
                        confidence=0.65,
                    )
                )

    return relations


@app.post("/api/v1/analyze", response_model=NLPResponse)
async def analyze_text(
    request: TextRequest, current_user: TokenData = Depends(get_current_user_with_org)
) -> NLPResponse:
    """
    Perform full NLP analysis on text.

    Includes entity extraction, relation extraction, and intent classification.
    Requires authentication.
    """
    add_span_attribute("user_id", current_user.user_id)
    add_span_attribute("organization_id", str(current_user.organization_id))
    start = datetime.now()

    if _ner_model is None or _intent_classifier is None:
        raise HTTPException(status_code=503, detail="Models not initialized")

    entities = None
    relations = None
    intent = None

    try:
        if request.extract_entities:
            ner_entities = _ner_model.extract(request.text)
            entities = [
                Entity(
                    text=e.text,
                    entity_type=e.entity_type,
                    start=e.start,
                    end=e.end,
                    confidence=e.confidence,
                )
                for e in ner_entities
            ]

        if request.extract_relations and entities:
            relations = _extract_relations(entities)

        if request.classify_intent:
            intent_result = _intent_classifier.classify(request.text)
            intent = IntentResult(
                intent=intent_result.intent,
                confidence=intent_result.confidence,
                slots=intent_result.slots,
            )

        processing_time = (datetime.now() - start).total_seconds() * 1000

        is_mock = _ner_model.is_mock or _intent_classifier.is_mock

        return NLPResponse(
            entities=entities,
            relations=relations,
            intent=intent,
            processing_time_ms=processing_time,
            is_mock=is_mock,
        )

    except Exception as e:
        logger.error(f"NLP analysis failed: {e}", exc_info=True)
        # Return generic error message to avoid leaking internal details
        raise HTTPException(status_code=500, detail="Analysis failed. Please check server logs.")


@app.post("/api/v1/entities")
async def extract_entities(
    request: TextRequest, current_user: TokenData = Depends(get_current_user_with_org)
) -> dict:
    """Extract named entities from text. Requires authentication."""
    add_span_attribute("user_id", current_user.user_id)
    add_span_attribute("organization_id", str(current_user.organization_id))
    if _ner_model is None:
        raise HTTPException(status_code=503, detail="NER model not initialized")

    try:
        entities = _ner_model.extract(request.text)
        return {
            "entities": [
                {
                    "text": e.text,
                    "entity_type": e.entity_type,
                    "start": e.start,
                    "end": e.end,
                    "confidence": e.confidence,
                }
                for e in entities
            ],
            "count": len(entities),
            "is_mock": _ner_model.is_mock,
        }
    except Exception as e:
        logger.error(f"Entity extraction failed: {e}", exc_info=True)
        # Return generic error message to avoid leaking internal details
        raise HTTPException(
            status_code=500, detail="Entity extraction failed. Please check server logs."
        )


@app.post("/api/v1/intent")
async def classify_intent(
    request: TextRequest, current_user: TokenData = Depends(get_current_user_with_org)
) -> dict:
    """Classify the intent of the text. Requires authentication."""
    add_span_attribute("user_id", current_user.user_id)
    add_span_attribute("organization_id", str(current_user.organization_id))
    if _intent_classifier is None:
        raise HTTPException(status_code=503, detail="Intent classifier not initialized")

    try:
        result = _intent_classifier.classify(request.text)
        return {
            "intent": result.intent,
            "confidence": result.confidence,
            "slots": result.slots,
            "all_intents": result.all_intents,
            "is_mock": _intent_classifier.is_mock,
        }
    except Exception as e:
        logger.error(f"Intent classification failed: {e}", exc_info=True)
        # Return generic error message to avoid leaking internal details
        raise HTTPException(
            status_code=500, detail="Intent classification failed. Please check server logs."
        )


@app.get("/api/v1/entity-types")
async def get_entity_types(current_user: TokenData = Depends(get_current_user_with_org)) -> dict:
    """Get supported entity types. Requires authentication."""
    if _config is None:
        raise HTTPException(status_code=503, detail="Service not initialized")
    return {
        "entity_types": _config.ner.entity_types,
        "total": len(_config.ner.entity_types),
    }


@app.get("/api/v1/intents")
async def get_intents(current_user: TokenData = Depends(get_current_user_with_org)) -> dict:
    """Get supported intents. Requires authentication."""
    if _config is None:
        raise HTTPException(status_code=503, detail="Service not initialized")
    return {
        "intents": _config.intent.intents,
        "total": len(_config.intent.intents),
    }


@app.get("/api/v1/config")
async def get_service_config(current_user: TokenData = Depends(get_current_user_with_org)) -> dict:
    """Get current service configuration. Requires authentication."""
    if _config is None:
        raise HTTPException(status_code=503, detail="Service not initialized")
    return {
        "service_name": _config.service_name,
        "version": _config.service_version,
        "ner": {
            "model_name": _config.ner.model_name,
            "max_length": _config.ner.max_length,
            "entity_types": _config.ner.entity_types,
            "mode": "mock" if (_ner_model and _ner_model.is_mock) else "real",
        },
        "intent": {
            "intents": _config.intent.intents,
            "mode": "mock" if (_intent_classifier and _intent_classifier.is_mock) else "real",
        },
    }


def main() -> None:
    """Main entry point."""
    config = get_config()

    uvicorn.run(
        "main:app",
        host=config.host,
        port=config.port,
        reload=config.debug,
        log_level=config.log_level.lower(),
        workers=1 if config.debug else config.workers,
    )


if __name__ == "__main__":
    main()
