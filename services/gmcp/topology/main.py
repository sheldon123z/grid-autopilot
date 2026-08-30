"""
GMCP Topology Service - Main Entry Point.

This service provides:
- Grid topology graph construction and embedding
- Node/edge classification
- Link prediction
- Topology change detection

Performance targets:
- Accuracy: >95%
- P99 latency: <50ms
- Throughput: >100 graphs/second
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
from config import ServiceConfig, get_config
from errors import (
    ServiceUnavailableError,
    setup_fastapi_error_handlers,
)
from health import HealthChecker
from telemetry import (
    add_span_attribute,
    setup_fastapi_tracing,
    setup_tracing,
)

# Global state
_start_time: datetime | None = None
_config: ServiceConfig | None = None
_model_loaded: bool = False
_health_checker: HealthChecker | None = None


class NodeData(BaseModel):
    """Node data for topology graph."""

    id: str = Field(..., description="Node identifier")
    type: str = Field(..., description="Node type (substation, busbar, switch, etc.)")
    name: str = Field(default="", description="Node name")
    features: list[float] | None = Field(None, description="Node feature vector")
    properties: dict[str, Any] = Field(default_factory=dict)


class EdgeData(BaseModel):
    """Edge data for topology graph."""

    source: str = Field(..., description="Source node ID")
    target: str = Field(..., description="Target node ID")
    type: str = Field(default="connected", description="Edge type")
    properties: dict[str, Any] = Field(default_factory=dict)


class TopologyGraphRequest(BaseModel):
    """Request for topology analysis."""

    nodes: list[NodeData] = Field(..., description="Graph nodes")
    edges: list[EdgeData] = Field(..., description="Graph edges")
    compute_embeddings: bool = Field(default=True)
    predict_links: bool = Field(default=False)
    detect_changes: bool = Field(default=False)


class NodeEmbedding(BaseModel):
    """Node embedding result."""

    node_id: str
    embedding: list[float]


class GraphEmbedding(BaseModel):
    """Graph-level embedding result."""

    embedding: list[float]
    pooling_type: str


class LinkPrediction(BaseModel):
    """Link prediction result."""

    source: str
    target: str
    probability: float
    edge_type: str


class TopologyResponse(BaseModel):
    """Topology analysis response."""

    node_embeddings: list[NodeEmbedding] | None = None
    graph_embedding: GraphEmbedding | None = None
    link_predictions: list[LinkPrediction] | None = None
    changes_detected: list[dict[str, Any]] | None = None
    processing_time_ms: float


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """Application lifespan manager."""
    global _start_time, _config, _model_loaded, _health_checker

    _start_time = datetime.now()
    _config = get_config()

    # Initialize authentication
    setup_service_auth(app, jwt_secret_key=_config.jwt_secret_key, service_name="gmcp-topology")

    # Initialize distributed tracing
    setup_tracing(
        service_name="gmcp-topology",
        console_export=True,
        sampling_rate=1.0,  # 100% sampling in development
    )

    # Load model
    _model_loaded = True  # Would load actual model here

    # Initialize health checker
    _health_checker = HealthChecker(
        service_name="gmcp-topology",
        version="1.0.0",
    )

    # Register health checks
    async def check_model() -> tuple[bool, str]:
        """Check if model is loaded."""
        if not _model_loaded:
            return False, "Model not loaded"
        return True, "Model loaded"

    _health_checker.add_check(
        "model",
        check_model,
        timeout=2.0,
        required_for_readiness=True,
    )

    print(f"GMCP Topology Service started on {_config.host}:{_config.port}")

    yield

    print("Shutting down GMCP Topology Service...")


app = FastAPI(
    title="GMCP Topology Service",
    description="Grid topology graph modeling and analysis",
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
setup_fastapi_tracing(app, service_name="gmcp-topology")


@app.get("/health")
async def health_check() -> dict:
    """Detailed health check with all component statuses."""
    if _health_checker is None:
        raise ServiceUnavailableError("gmcp-topology", "Health checker not initialized")
    return _health_checker.health()


@app.get("/health/live")
async def liveness_check() -> dict:
    """Kubernetes liveness probe - is service running?"""
    if _health_checker is None:
        raise ServiceUnavailableError("gmcp-topology", "Health checker not initialized")
    return _health_checker.liveness()


@app.get("/health/ready")
async def readiness_check() -> dict:
    """Kubernetes readiness probe - is service ready for traffic?"""
    if _health_checker is None:
        raise ServiceUnavailableError("gmcp-topology", "Health checker not initialized")
    return _health_checker.readiness()


def generate_mock_embedding(dim: int = 128) -> list[float]:
    """Generate mock embedding for demonstration."""
    import random

    return [random.gauss(0, 1) for _ in range(dim)]


@app.post("/api/v1/analyze", response_model=TopologyResponse)
async def analyze_topology(
    request: TopologyGraphRequest, current_user: TokenData = Depends(get_current_user_with_org)
) -> TopologyResponse:
    """
    Analyze topology graph.

    Computes node/graph embeddings, predicts links, and detects changes.
    Requires authentication.
    """
    add_span_attribute("user_id", current_user.user_id)
    add_span_attribute("organization_id", str(current_user.organization_id))
    start = datetime.now()

    node_embeddings = None
    graph_embedding = None
    link_predictions = None
    changes = None

    if request.compute_embeddings:
        # Generate embeddings for each node
        node_embeddings = [
            NodeEmbedding(
                node_id=node.id,
                embedding=generate_mock_embedding(128),
            )
            for node in request.nodes
        ]

        # Generate graph-level embedding
        graph_embedding = GraphEmbedding(
            embedding=generate_mock_embedding(128),
            pooling_type="mean",
        )

    if request.predict_links:
        # Mock link predictions
        import random

        link_predictions = []
        for i, node1 in enumerate(request.nodes[:5]):
            for node2 in request.nodes[i + 1 : i + 3]:
                link_predictions.append(
                    LinkPrediction(
                        source=node1.id,
                        target=node2.id,
                        probability=random.uniform(0.5, 1.0),
                        edge_type="connected",
                    )
                )

    if request.detect_changes:
        changes = []  # No changes in static analysis

    processing_time = (datetime.now() - start).total_seconds() * 1000

    return TopologyResponse(
        node_embeddings=node_embeddings,
        graph_embedding=graph_embedding,
        link_predictions=link_predictions,
        changes_detected=changes,
        processing_time_ms=processing_time,
    )


@app.post("/api/v1/embeddings")
async def compute_embeddings(
    request: TopologyGraphRequest, current_user: TokenData = Depends(get_current_user_with_org)
) -> dict:
    """Compute node and graph embeddings. Requires authentication."""
    add_span_attribute("user_id", current_user.user_id)
    add_span_attribute("organization_id", str(current_user.organization_id))
    node_embeddings = [
        {"node_id": node.id, "embedding": generate_mock_embedding(128)} for node in request.nodes
    ]

    return {
        "node_embeddings": node_embeddings,
        "graph_embedding": generate_mock_embedding(128),
    }


@app.post("/api/v1/predict-links")
async def predict_links(
    request: TopologyGraphRequest, current_user: TokenData = Depends(get_current_user_with_org)
) -> list[LinkPrediction]:
    """Predict potential links in the topology. Requires authentication."""
    add_span_attribute("user_id", current_user.user_id)
    add_span_attribute("organization_id", str(current_user.organization_id))
    import random

    predictions = []

    for i, node1 in enumerate(request.nodes):
        for node2 in request.nodes[i + 1 :]:
            # Check if edge already exists
            exists = any(
                (e.source == node1.id and e.target == node2.id)
                or (e.source == node2.id and e.target == node1.id)
                for e in request.edges
            )
            if not exists:
                prob = random.uniform(0.0, 0.5)
                if prob > 0.3:
                    predictions.append(
                        LinkPrediction(
                            source=node1.id,
                            target=node2.id,
                            probability=prob,
                            edge_type="predicted",
                        )
                    )

    return sorted(predictions, key=lambda x: x.probability, reverse=True)[:10]


@app.get("/api/v1/node-types")
async def get_node_types(current_user: TokenData = Depends(get_current_user_with_org)) -> dict:
    """Get available node types. Requires authentication."""
    if _config is None:
        raise ServiceUnavailableError("gmcp-topology", "Service not initialized")
    return {"node_types": _config.node_type_map}


@app.get("/api/v1/config")
async def get_service_config(current_user: TokenData = Depends(get_current_user_with_org)) -> dict:
    """Get current service configuration. Requires authentication."""
    if _config is None:
        raise ServiceUnavailableError("gmcp-topology", "Service not initialized")
    return {
        "service_name": _config.service_name,
        "version": _config.service_version,
        "gnn": _config.get_gnn_config_dict(),
        "targets": {
            "accuracy": _config.target_accuracy,
            "p99_latency_ms": _config.target_p99_latency_ms,
            "throughput": _config.target_throughput,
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
