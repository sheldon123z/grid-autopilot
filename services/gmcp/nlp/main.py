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

from contextlib import asynccontextmanager
from datetime import datetime
from typing import Any, AsyncGenerator

import uvicorn
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from config import ServiceConfig, get_config

# Global state
_start_time: datetime | None = None
_config: ServiceConfig | None = None
_models_loaded: bool = False


class HealthResponse(BaseModel):
    """Health check response."""
    status: str
    timestamp: str
    version: str
    uptime_seconds: float
    models_loaded: bool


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


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """Application lifespan manager."""
    global _start_time, _config, _models_loaded

    _start_time = datetime.now()
    _config = get_config()
    _models_loaded = True  # Would load NER and other models here

    print(f"GMCP NLP Service started on {_config.host}:{_config.port}")

    yield

    print("Shutting down GMCP NLP Service...")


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


@app.get("/health", response_model=HealthResponse)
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
        models_loaded=_models_loaded,
    )


@app.get("/ready")
async def readiness_check() -> dict:
    """Readiness check endpoint."""
    if not _models_loaded:
        raise HTTPException(status_code=503, detail="Models not loaded")
    return {"ready": True}


def extract_mock_entities(text: str) -> list[Entity]:
    """Extract entities using simple pattern matching (mock)."""
    entities = []

    # Equipment patterns
    equipment_patterns = [
        ("主变", "EQUIPMENT"),
        ("变压器", "EQUIPMENT"),
        ("断路器", "EQUIPMENT"),
        ("开关", "EQUIPMENT"),
        ("母线", "EQUIPMENT"),
    ]

    # Voltage patterns
    voltage_patterns = ["500kV", "220kV", "110kV", "35kV", "10kV"]

    # Location patterns
    location_patterns = ["变电站", "站"]

    for pattern, entity_type in equipment_patterns:
        start = text.find(pattern)
        if start >= 0:
            entities.append(
                Entity(
                    text=pattern,
                    entity_type=entity_type,
                    start=start,
                    end=start + len(pattern),
                    confidence=0.95,
                )
            )

    for pattern in voltage_patterns:
        start = text.find(pattern)
        if start >= 0:
            entities.append(
                Entity(
                    text=pattern,
                    entity_type="VOLTAGE_LEVEL",
                    start=start,
                    end=start + len(pattern),
                    confidence=0.98,
                )
            )

    for pattern in location_patterns:
        start = text.find(pattern)
        if start >= 0:
            entities.append(
                Entity(
                    text=pattern,
                    entity_type="LOCATION",
                    start=start,
                    end=start + len(pattern),
                    confidence=0.90,
                )
            )

    return entities


def classify_mock_intent(text: str) -> IntentResult:
    """Classify intent using keyword matching (mock)."""
    text_lower = text.lower()

    if any(word in text_lower for word in ["故障", "报警", "异常", "跳闸"]):
        return IntentResult(
            intent="REPORT_FAULT",
            confidence=0.85,
            slots={"fault_type": "unknown"},
        )
    elif any(word in text_lower for word in ["操作", "合闸", "分闸", "调整"]):
        return IntentResult(
            intent="REQUEST_OPERATION",
            confidence=0.82,
            slots={},
        )
    elif any(word in text_lower for word in ["状态", "运行", "当前"]):
        return IntentResult(
            intent="QUERY_STATUS",
            confidence=0.88,
            slots={},
        )
    elif any(word in text_lower for word in ["历史", "记录", "曾经"]):
        return IntentResult(
            intent="QUERY_HISTORY",
            confidence=0.80,
            slots={},
        )
    else:
        return IntentResult(
            intent="GENERAL_INQUIRY",
            confidence=0.70,
            slots={},
        )


@app.post("/api/v1/analyze", response_model=NLPResponse)
async def analyze_text(request: TextRequest) -> NLPResponse:
    """
    Perform full NLP analysis on text.

    Includes entity extraction, relation extraction, and intent classification.
    """
    start = datetime.now()

    entities = None
    relations = None
    intent = None

    if request.extract_entities:
        entities = extract_mock_entities(request.text)

    if request.extract_relations and entities:
        # Mock relation extraction
        relations = []
        if len(entities) >= 2:
            relations.append(
                Relation(
                    subject=entities[0],
                    predicate="CONNECTED_TO",
                    object=entities[1],
                    confidence=0.75,
                )
            )

    if request.classify_intent:
        intent = classify_mock_intent(request.text)

    processing_time = (datetime.now() - start).total_seconds() * 1000

    return NLPResponse(
        entities=entities,
        relations=relations,
        intent=intent,
        processing_time_ms=processing_time,
    )


@app.post("/api/v1/entities")
async def extract_entities(request: TextRequest) -> dict:
    """Extract named entities from text."""
    entities = extract_mock_entities(request.text)
    return {
        "entities": [e.model_dump() for e in entities],
        "count": len(entities),
    }


@app.post("/api/v1/intent")
async def classify_intent(request: TextRequest) -> IntentResult:
    """Classify the intent of the text."""
    return classify_mock_intent(request.text)


@app.get("/api/v1/entity-types")
async def get_entity_types() -> dict:
    """Get supported entity types."""
    if _config is None:
        raise HTTPException(status_code=503, detail="Service not initialized")
    return {
        "entity_types": _config.ner.entity_types,
        "total": len(_config.ner.entity_types),
    }


@app.get("/api/v1/intents")
async def get_intents() -> dict:
    """Get supported intents."""
    if _config is None:
        raise HTTPException(status_code=503, detail="Service not initialized")
    return {
        "intents": _config.intent.intents,
        "total": len(_config.intent.intents),
    }


@app.get("/api/v1/config")
async def get_service_config() -> dict:
    """Get current service configuration."""
    if _config is None:
        raise HTTPException(status_code=503, detail="Service not initialized")
    return {
        "service_name": _config.service_name,
        "version": _config.service_version,
        "ner": {
            "model_name": _config.ner.model_name,
            "max_length": _config.ner.max_length,
            "entity_types": _config.ner.entity_types,
        },
        "intent": {
            "intents": _config.intent.intents,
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
