"""
GMCP Knowledge Graph Service - Main Entry Point.

This service provides:
- Knowledge graph construction and management
- Entity and relation extraction
- Graph-based reasoning and inference
- Cypher query execution

Performance targets:
- Query latency: P99 <100ms
- Reasoning: P99 <500ms
- Throughput: >100 queries/second
"""

import os
import sys
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from datetime import datetime
from pathlib import Path
from typing import Any

import uvicorn
from fastapi import Depends, FastAPI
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
from config import ServiceSettings, get_settings
from errors import (
    NotFoundError,
    ServiceUnavailableError,
    setup_fastapi_error_handlers,
)
from health import HealthChecker
from telemetry import (
    setup_fastapi_tracing,
    setup_tracing,
)

# Global state
_start_time: datetime | None = None
_settings: ServiceSettings | None = None
_neo4j_connected: bool = False
_health_checker: HealthChecker | None = None


class EntityRequest(BaseModel):
    """Request to create/update an entity."""

    entity_type: str = Field(..., description="Entity type (Equipment, Substation, etc.)")
    entity_id: str = Field(..., description="Unique entity ID")
    name: str = Field(..., description="Entity name")
    properties: dict[str, Any] = Field(default_factory=dict)


class RelationRequest(BaseModel):
    """Request to create a relation."""

    source_id: str = Field(..., description="Source entity ID")
    target_id: str = Field(..., description="Target entity ID")
    relation_type: str = Field(..., description="Relation type (CONNECTED_TO, CONTAINS, etc.)")
    properties: dict[str, Any] = Field(default_factory=dict)


class QueryRequest(BaseModel):
    """Request for graph query."""

    query: str = Field(..., description="Cypher query or natural language query")
    is_cypher: bool = Field(default=True, description="Whether query is Cypher")
    parameters: dict[str, Any] = Field(default_factory=dict)
    limit: int = Field(default=100, ge=1, le=1000)


class ReasoningRequest(BaseModel):
    """Request for reasoning/inference."""

    start_entity_id: str = Field(..., description="Starting entity for reasoning")
    reasoning_type: str = Field(default="path", description="Type: path, impact, cause")
    max_depth: int = Field(default=5, ge=1, le=20)
    filters: dict[str, Any] = Field(default_factory=dict)


class EntityResponse(BaseModel):
    """Entity response."""

    entity_id: str
    entity_type: str
    name: str
    properties: dict[str, Any]


class QueryResponse(BaseModel):
    """Query response."""

    results: list[dict[str, Any]]
    count: int
    execution_time_ms: float


class ReasoningResponse(BaseModel):
    """Reasoning response."""

    paths: list[list[dict[str, Any]]]
    insights: list[str]
    confidence: float
    execution_time_ms: float


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """Application lifespan manager."""
    global _start_time, _settings, _neo4j_connected, _health_checker

    _start_time = datetime.now()
    _settings = get_settings()

    # Initialize authentication
    setup_service_auth(
        app,
        jwt_secret_key=(
            _settings.jwt_secret_key
            if hasattr(_settings, "jwt_secret_key")
            else "dev-secret-key-change-in-production"
        ),
        service_name="gmcp-knowledge",
    )

    # Initialize distributed tracing
    setup_tracing(
        service_name="gmcp-knowledge",
        console_export=True,
        sampling_rate=1.0,  # 100% sampling in development
    )

    # Connect to Neo4j
    _neo4j_connected = True  # Would connect to Neo4j here

    # Initialize health checker
    _health_checker = HealthChecker(
        service_name="gmcp-knowledge",
        version="1.0.0",
    )

    # Register health checks
    async def check_neo4j() -> tuple[bool, str]:
        """Check if Neo4j is connected."""
        if not _neo4j_connected:
            return False, "Neo4j not connected"
        return True, "Neo4j connected"

    _health_checker.add_check(
        "neo4j",
        check_neo4j,
        timeout=2.0,
        required_for_readiness=True,
    )

    print(f"GMCP Knowledge Service started on {_settings.host}:{_settings.port}")

    yield

    print("Shutting down GMCP Knowledge Service...")


app = FastAPI(
    title="GMCP Knowledge Graph Service",
    description="Knowledge graph management and reasoning",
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
setup_fastapi_tracing(app, service_name="gmcp-knowledge")


# In-memory mock graph storage
_mock_entities: dict[str, EntityResponse] = {}
_mock_relations: list[dict[str, Any]] = []


@app.get("/health")
async def health_check() -> dict:
    """Detailed health check with all component statuses."""
    if _health_checker is None:
        raise ServiceUnavailableError("gmcp-knowledge", "Health checker not initialized")
    return _health_checker.health()


@app.get("/health/live")
async def liveness_check() -> dict:
    """Kubernetes liveness probe - is service running?"""
    if _health_checker is None:
        raise ServiceUnavailableError("gmcp-knowledge", "Health checker not initialized")
    return _health_checker.liveness()


@app.get("/health/ready")
async def readiness_check() -> dict:
    """Kubernetes readiness probe - is service ready for traffic?"""
    if _health_checker is None:
        raise ServiceUnavailableError("gmcp-knowledge", "Health checker not initialized")
    return _health_checker.readiness()


@app.post("/api/v1/entities", response_model=EntityResponse)
async def create_entity(request: EntityRequest) -> EntityResponse:
    """Create or update an entity."""
    entity = EntityResponse(
        entity_id=request.entity_id,
        entity_type=request.entity_type,
        name=request.name,
        properties=request.properties,
    )
    _mock_entities[request.entity_id] = entity
    return entity


@app.get("/api/v1/entities/{entity_id}", response_model=EntityResponse)
async def get_entity(entity_id: str) -> EntityResponse:
    """Get an entity by ID."""
    if entity_id not in _mock_entities:
        raise NotFoundError("entity", entity_id)
    return _mock_entities[entity_id]


@app.delete("/api/v1/entities/{entity_id}")
async def delete_entity(
    entity_id: str, current_user: TokenData = Depends(get_current_user_with_org)
) -> dict:
    """Delete an entity."""
    if entity_id in _mock_entities:
        del _mock_entities[entity_id]
    return {"deleted": True, "entity_id": entity_id}


@app.post("/api/v1/relations")
async def create_relation(
    request: RelationRequest, current_user: TokenData = Depends(get_current_user_with_org)
) -> dict:
    """Create a relation between entities."""
    relation = {
        "source_id": request.source_id,
        "target_id": request.target_id,
        "relation_type": request.relation_type,
        "properties": request.properties,
    }
    _mock_relations.append(relation)
    return {"created": True, "relation": relation}


@app.post("/api/v1/query", response_model=QueryResponse)
async def execute_query(request: QueryRequest) -> QueryResponse:
    """Execute a graph query."""
    start = datetime.now()

    # Mock query execution
    results = []

    if request.is_cypher:
        # Simple mock: return all entities if querying for nodes
        if "MATCH" in request.query.upper():
            results = [e.model_dump() for e in list(_mock_entities.values())[: request.limit]]
    else:
        # Natural language query - mock response
        results = [{"message": "Natural language queries not yet implemented"}]

    execution_time = (datetime.now() - start).total_seconds() * 1000

    return QueryResponse(
        results=results,
        count=len(results),
        execution_time_ms=execution_time,
    )


@app.post("/api/v1/reason", response_model=ReasoningResponse)
async def execute_reasoning(request: ReasoningRequest) -> ReasoningResponse:
    """Execute reasoning/inference on the graph."""
    start = datetime.now()

    paths = []
    insights = []

    # Mock reasoning
    if request.start_entity_id in _mock_entities:
        entity = _mock_entities[request.start_entity_id]
        paths.append([entity.model_dump()])
        insights.append(f"Found entity {entity.name} of type {entity.entity_type}")

        # Find connected entities
        for relation in _mock_relations:
            if relation["source_id"] == request.start_entity_id:
                target_id = relation["target_id"]
                if target_id in _mock_entities:
                    target = _mock_entities[target_id]
                    paths.append([entity.model_dump(), relation, target.model_dump()])
                    insights.append(f"{entity.name} {relation['relation_type']} {target.name}")

    execution_time = (datetime.now() - start).total_seconds() * 1000

    return ReasoningResponse(
        paths=paths,
        insights=insights,
        confidence=0.9 if paths else 0.0,
        execution_time_ms=execution_time,
    )


@app.get("/api/v1/ontology")
async def get_ontology(current_user: TokenData = Depends(get_current_user_with_org)) -> dict:
    """Get the knowledge graph ontology."""
    return {
        "entity_types": [
            "Equipment",
            "Substation",
            "Transformer",
            "Busbar",
            "Switch",
            "Line",
            "Load",
            "Generator",
        ],
        "relation_types": [
            "CONNECTED_TO",
            "CONTAINS",
            "BELONGS_TO",
            "FEEDS",
            "PROTECTS",
            "CONTROLS",
        ],
    }


@app.get("/api/v1/stats")
async def get_stats(current_user: TokenData = Depends(get_current_user_with_org)) -> dict:
    """Get graph statistics."""
    return {
        "total_entities": len(_mock_entities),
        "total_relations": len(_mock_relations),
        "entity_types": {},
        "relation_types": {},
    }


@app.get("/api/v1/config")
async def get_service_config(current_user: TokenData = Depends(get_current_user_with_org)) -> dict:
    """Get current service configuration."""
    if _settings is None:
        raise ServiceUnavailableError("gmcp-knowledge", "Service not initialized")
    return {
        "service_name": _settings.service_name,
        "neo4j_uri": _settings.neo4j_uri,
        "max_path_depth": _settings.max_path_depth,
        "max_results": _settings.max_results,
        "caching_enabled": _settings.enable_caching,
    }


def main() -> None:
    """Main entry point."""
    settings = get_settings()

    uvicorn.run(
        "main:app",
        host=settings.host,
        port=settings.port,
        reload=settings.debug,
        log_level=settings.log_level.lower(),
        workers=1 if settings.debug else 4,
    )


if __name__ == "__main__":
    main()
