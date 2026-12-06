"""
GMCP Consistency Service - Main Entry Point.

This service provides:
- Graph-diagram consistency validation
- Entity matching between data sources
- Discrepancy detection and reporting
- Automated correction suggestions

Performance targets:
- Validation accuracy: >95%
- P99 latency: <500ms
- Throughput: >50 validations/second
"""

import os
import sys
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from datetime import datetime
from enum import Enum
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
    setup_fastapi_tracing,
    setup_tracing,
)

# Global state
_start_time: datetime | None = None
_config: ServiceConfig | None = None
_health_checker: HealthChecker | None = None


class DiscrepancyType(str, Enum):
    """Types of discrepancies."""

    MISSING_NODE = "missing_node"
    EXTRA_NODE = "extra_node"
    MISSING_EDGE = "missing_edge"
    EXTRA_EDGE = "extra_edge"
    LABEL_MISMATCH = "label_mismatch"
    TYPE_MISMATCH = "type_mismatch"
    PROPERTY_MISMATCH = "property_mismatch"


class DiscrepancySeverity(str, Enum):
    """Severity levels."""

    CRITICAL = "critical"
    MAJOR = "major"
    MINOR = "minor"
    INFO = "info"


class GraphNode(BaseModel):
    """Node in a graph for validation."""

    id: str
    type: str
    label: str | None = None
    properties: dict[str, Any] = Field(default_factory=dict)


class GraphEdge(BaseModel):
    """Edge in a graph for validation."""

    source: str
    target: str
    type: str = "connected"
    properties: dict[str, Any] = Field(default_factory=dict)


class ValidationRequest(BaseModel):
    """Request for consistency validation."""

    graph_nodes: list[GraphNode]
    graph_edges: list[GraphEdge]
    diagram_nodes: list[GraphNode]
    diagram_edges: list[GraphEdge]
    strict_mode: bool = Field(default=False)


class Discrepancy(BaseModel):
    """A detected discrepancy."""

    discrepancy_id: str
    discrepancy_type: DiscrepancyType
    severity: DiscrepancySeverity
    source: str
    description: str
    affected_entities: list[str]
    suggested_fix: str | None = None


class ValidationResult(BaseModel):
    """Result of consistency validation."""

    is_consistent: bool
    consistency_score: float
    discrepancies: list[Discrepancy]
    matched_nodes: int
    matched_edges: int
    processing_time_ms: float


class CorrectionRequest(BaseModel):
    """Request to apply corrections."""

    discrepancy_ids: list[str]
    auto_fix: bool = Field(default=False)


class CorrectionResult(BaseModel):
    """Result of applying corrections."""

    applied: int
    skipped: int
    errors: list[str]


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """Application lifespan manager."""
    global _start_time, _config, _health_checker

    _start_time = datetime.now()
    _config = get_config()

    # Initialize authentication
    setup_service_auth(
        app,
        jwt_secret_key=(
            _config.jwt_secret_key
            if hasattr(_config, "jwt_secret_key")
            else "dev-secret-key-change-in-production"
        ),
        service_name="gmcp-consistency",
    )

    # Initialize distributed tracing
    setup_tracing(
        service_name="gmcp-consistency",
        console_export=True,
        sampling_rate=1.0,  # 100% sampling in development
    )

    # Initialize health checker
    _health_checker = HealthChecker(
        service_name="gmcp-consistency",
        version="1.0.0",
    )

    # Register health checks
    async def check_service() -> tuple[bool, str]:
        """Check if service is initialized."""
        if _config is None:
            return False, "Service not initialized"
        return True, "Service ready"

    _health_checker.add_check(
        "service",
        check_service,
        timeout=2.0,
        required_for_readiness=True,
    )

    print(f"GMCP Consistency Service started on {_config.host}:{_config.port}")

    yield

    print("Shutting down GMCP Consistency Service...")


app = FastAPI(
    title="GMCP Consistency Service",
    description="Graph-diagram consistency validation",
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
setup_fastapi_tracing(app, service_name="gmcp-consistency")


@app.get("/health")
async def health_check() -> dict:
    """Detailed health check with all component statuses."""
    if _health_checker is None:
        raise ServiceUnavailableError("gmcp-consistency", "Health checker not initialized")
    return _health_checker.health()


@app.get("/health/live")
async def liveness_check() -> dict:
    """Kubernetes liveness probe - is service running?"""
    if _health_checker is None:
        raise ServiceUnavailableError("gmcp-consistency", "Health checker not initialized")
    return _health_checker.liveness()


@app.get("/health/ready")
async def readiness_check() -> dict:
    """Kubernetes readiness probe - is service ready for traffic?"""
    if _health_checker is None:
        raise ServiceUnavailableError("gmcp-consistency", "Health checker not initialized")
    return _health_checker.readiness()


def compute_label_similarity(label1: str | None, label2: str | None) -> float:
    """Compute similarity between two labels."""
    if label1 is None or label2 is None:
        return 0.0 if (label1 is None) != (label2 is None) else 1.0

    # Simple character overlap similarity
    set1, set2 = set(label1), set(label2)
    if not set1 and not set2:
        return 1.0
    intersection = len(set1 & set2)
    union = len(set1 | set2)
    return intersection / union if union > 0 else 0.0


def validate_graphs(
    graph_nodes: list[GraphNode],
    graph_edges: list[GraphEdge],
    diagram_nodes: list[GraphNode],
    diagram_edges: list[GraphEdge],
    strict_mode: bool = False,
) -> tuple[list[Discrepancy], int, int]:
    """Validate consistency between graph and diagram."""
    discrepancies = []
    discrepancy_counter = 0

    # Create lookup dicts
    graph_node_map = {n.id: n for n in graph_nodes}
    diagram_node_map = {n.id: n for n in diagram_nodes}

    matched_nodes = 0
    matched_edges = 0

    # Check for missing/extra nodes
    graph_ids = set(graph_node_map.keys())
    diagram_ids = set(diagram_node_map.keys())

    # Nodes in graph but not in diagram
    for node_id in graph_ids - diagram_ids:
        discrepancy_counter += 1
        discrepancies.append(
            Discrepancy(
                discrepancy_id=f"disc_{discrepancy_counter:04d}",
                discrepancy_type=DiscrepancyType.MISSING_NODE,
                severity=DiscrepancySeverity.MAJOR,
                source="diagram",
                description=f"Node {node_id} exists in graph but not in diagram",
                affected_entities=[node_id],
                suggested_fix=f"Add node {node_id} to diagram",
            )
        )

    # Nodes in diagram but not in graph
    for node_id in diagram_ids - graph_ids:
        discrepancy_counter += 1
        discrepancies.append(
            Discrepancy(
                discrepancy_id=f"disc_{discrepancy_counter:04d}",
                discrepancy_type=DiscrepancyType.EXTRA_NODE,
                severity=DiscrepancySeverity.MINOR,
                source="diagram",
                description=f"Node {node_id} exists in diagram but not in graph",
                affected_entities=[node_id],
                suggested_fix=f"Remove node {node_id} from diagram or add to graph",
            )
        )

    # Check matching nodes for type/label mismatches
    for node_id in graph_ids & diagram_ids:
        graph_node = graph_node_map[node_id]
        diagram_node = diagram_node_map[node_id]
        matched_nodes += 1

        # Type mismatch
        if graph_node.type != diagram_node.type:
            discrepancy_counter += 1
            discrepancies.append(
                Discrepancy(
                    discrepancy_id=f"disc_{discrepancy_counter:04d}",
                    discrepancy_type=DiscrepancyType.TYPE_MISMATCH,
                    severity=DiscrepancySeverity.MAJOR,
                    source="both",
                    description=(
                        f"Node {node_id} type mismatch: "
                        f"graph={graph_node.type}, diagram={diagram_node.type}"
                    ),
                    affected_entities=[node_id],
                    suggested_fix="Update node type to match",
                )
            )

        # Label similarity check
        if strict_mode:
            similarity = compute_label_similarity(graph_node.label, diagram_node.label)
            if similarity < 0.9:
                discrepancy_counter += 1
                discrepancies.append(
                    Discrepancy(
                        discrepancy_id=f"disc_{discrepancy_counter:04d}",
                        discrepancy_type=DiscrepancyType.LABEL_MISMATCH,
                        severity=DiscrepancySeverity.MINOR,
                        source="both",
                        description=(
                            f"Node {node_id} label mismatch: "
                            f"graph={graph_node.label}, diagram={diagram_node.label}"
                        ),
                        affected_entities=[node_id],
                        suggested_fix="Align node labels",
                    )
                )

    # Check edges
    graph_edge_set = {(e.source, e.target) for e in graph_edges}
    diagram_edge_set = {(e.source, e.target) for e in diagram_edges}

    # Missing edges
    for edge in graph_edge_set - diagram_edge_set:
        discrepancy_counter += 1
        discrepancies.append(
            Discrepancy(
                discrepancy_id=f"disc_{discrepancy_counter:04d}",
                discrepancy_type=DiscrepancyType.MISSING_EDGE,
                severity=DiscrepancySeverity.MAJOR,
                source="diagram",
                description=f"Edge {edge[0]} -> {edge[1]} missing in diagram",
                affected_entities=[edge[0], edge[1]],
                suggested_fix=f"Add connection between {edge[0]} and {edge[1]}",
            )
        )

    # Extra edges
    for edge in diagram_edge_set - graph_edge_set:
        discrepancy_counter += 1
        discrepancies.append(
            Discrepancy(
                discrepancy_id=f"disc_{discrepancy_counter:04d}",
                discrepancy_type=DiscrepancyType.EXTRA_EDGE,
                severity=DiscrepancySeverity.MINOR,
                source="diagram",
                description=f"Edge {edge[0]} -> {edge[1]} exists only in diagram",
                affected_entities=[edge[0], edge[1]],
                suggested_fix="Remove or verify connection",
            )
        )

    matched_edges = len(graph_edge_set & diagram_edge_set)

    return discrepancies, matched_nodes, matched_edges


@app.post("/api/v1/validate", response_model=ValidationResult)
async def validate_consistency(request: ValidationRequest) -> ValidationResult:
    """
    Validate consistency between graph and diagram representations.

    Compares nodes and edges to find discrepancies.
    """
    start = datetime.now()

    discrepancies, matched_nodes, matched_edges = validate_graphs(
        request.graph_nodes,
        request.graph_edges,
        request.diagram_nodes,
        request.diagram_edges,
        request.strict_mode,
    )

    # Calculate consistency score
    total_elements = (
        len(request.graph_nodes)
        + len(request.graph_edges)
        + len(request.diagram_nodes)
        + len(request.diagram_edges)
    )
    if total_elements > 0:
        matched = matched_nodes * 2 + matched_edges * 2  # Count both sides
        consistency_score = matched / total_elements
    else:
        consistency_score = 1.0

    # Adjust score based on discrepancies
    critical_count = sum(1 for d in discrepancies if d.severity == DiscrepancySeverity.CRITICAL)
    major_count = sum(1 for d in discrepancies if d.severity == DiscrepancySeverity.MAJOR)
    consistency_score = max(0.0, consistency_score - critical_count * 0.2 - major_count * 0.05)

    processing_time = (datetime.now() - start).total_seconds() * 1000

    return ValidationResult(
        is_consistent=len(discrepancies) == 0,
        consistency_score=consistency_score,
        discrepancies=discrepancies,
        matched_nodes=matched_nodes,
        matched_edges=matched_edges,
        processing_time_ms=processing_time,
    )


@app.post("/api/v1/correct", response_model=CorrectionResult)
async def apply_corrections(request: CorrectionRequest) -> CorrectionResult:
    """Apply corrections for detected discrepancies."""
    # Mock correction - in production would modify actual data
    return CorrectionResult(
        applied=len(request.discrepancy_ids),
        skipped=0,
        errors=[],
    )


@app.get("/api/v1/discrepancy-types")
async def get_discrepancy_types(
    current_user: TokenData = Depends(get_current_user_with_org),
) -> dict:
    """Get all discrepancy types."""
    return {
        "types": [t.value for t in DiscrepancyType],
        "severities": [s.value for s in DiscrepancySeverity],
    }


@app.get("/api/v1/config")
async def get_service_config(current_user: TokenData = Depends(get_current_user_with_org)) -> dict:
    """Get current service configuration."""
    if _config is None:
        raise ServiceUnavailableError("gmcp-consistency", "Service not initialized")
    return {
        "service_name": _config.service_name,
        "version": _config.service_version,
        "validation": {
            "node_match_threshold": _config.validation.node_match_threshold,
            "edge_match_threshold": _config.validation.edge_match_threshold,
            "label_similarity_threshold": _config.validation.label_similarity_threshold,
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
