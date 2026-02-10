"""ISDP Task Graph Service - FastAPI Application.

This module provides the main FastAPI application for the
task graph service, including REST API endpoints for task
decomposition, scheduling, and execution management.
"""

import logging
import os
import sys
import time
from contextlib import asynccontextmanager
from datetime import datetime
from pathlib import Path as FilePath
from typing import Any, Optional

from fastapi import Depends, FastAPI, HTTPException, Query, Path
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

# ==============================================================================
# Path Configuration (Backward Compatibility Shim)
# ==============================================================================
# In production (Docker), PYTHONPATH is set via environment variable.
# This shim provides backward compatibility for local development without Docker.
if not os.environ.get("PYTHONPATH"):
    _service_dir = FilePath(__file__).parent.resolve()
    _shared_dir = _service_dir.parents[2] / "shared"
    if str(_shared_dir) not in sys.path:
        sys.path.append(str(_shared_dir))
    if str(_service_dir) not in sys.path:
        sys.path.insert(0, str(_service_dir))
# ==============================================================================

from errors import (
    GridAutopilotError,
    ServiceUnavailableError,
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

from config import get_config
from models import (
    TaskGraph,
    TaskNode,
    TaskStatus,
    TaskPriority,
    Dependency,
    DependencyType,
)
from scheduler import DAGScheduler, CycleDetectedError
from decomposer import TaskDecomposer


# Configure logging
logging.basicConfig(
    level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


# In-memory storage (use database in production)
_graphs_store: dict[str, TaskGraph] = {}

# Global service components
_health_checker: Optional[HealthChecker] = None
_scheduler: Optional[DAGScheduler] = None
_decomposer: Optional[TaskDecomposer] = None


# Request/Response Models
class CreateGraphRequest(BaseModel):
    """Request to create a task graph.

    Attributes:
        name: Graph name.
        description: Graph description.
        task_type: Type of task for decomposition.
        equipment_ids: Equipment IDs involved.
        priority: Task priority (1-5).
        start_time: Planned start time.
        auto_decompose: Whether to auto-decompose based on task_type.
        custom_subtasks: Custom subtask definitions.
    """

    name: Optional[str] = Field(default=None, description="Graph name")
    description: str = Field(default="", description="Graph description")
    task_type: str = Field(
        default="inspection",
        description="Task type for decomposition",
        examples=["maintenance", "inspection", "switching", "repair", "emergency"],
    )
    equipment_ids: list[str] = Field(default_factory=list, description="Equipment IDs")
    priority: int = Field(default=3, ge=1, le=5, description="Priority (1-5)")
    start_time: Optional[datetime] = Field(default=None, description="Start time")
    auto_decompose: bool = Field(default=True, description="Auto decompose")
    custom_subtasks: Optional[list[dict[str, Any]]] = Field(
        default=None, description="Custom subtask definitions"
    )


class AddTaskRequest(BaseModel):
    """Request to add a task to a graph.

    Attributes:
        name: Task name.
        description: Task description.
        task_type: Task type.
        priority: Task priority.
        parent_id: Parent task ID.
        equipment_ids: Equipment IDs.
        resources: Required resource IDs.
        predecessors: Predecessor task IDs.
        estimated_duration_seconds: Estimated duration.
    """

    name: str = Field(description="Task name")
    description: str = Field(default="", description="Task description")
    task_type: str = Field(default="generic", description="Task type")
    priority: int = Field(default=3, ge=1, le=5, description="Priority")
    parent_id: Optional[str] = Field(default=None, description="Parent task ID")
    equipment_ids: list[str] = Field(default_factory=list)
    resources: list[str] = Field(default_factory=list)
    predecessors: list[str] = Field(default_factory=list)
    estimated_duration_seconds: int = Field(default=3600, ge=0)


class AddDependencyRequest(BaseModel):
    """Request to add a dependency.

    Attributes:
        from_task_id: Source task ID.
        to_task_id: Target task ID.
        dependency_type: Type of dependency.
        lag_seconds: Time lag.
    """

    from_task_id: str = Field(description="Source task ID")
    to_task_id: str = Field(description="Target task ID")
    dependency_type: str = Field(default="finish_to_start", description="Dependency type")
    lag_seconds: int = Field(default=0, description="Time lag in seconds")


class TaskUpdateRequest(BaseModel):
    """Request to update a task.

    Attributes:
        status: New status.
        progress: New progress.
        output: Task output.
        error: Error message.
    """

    status: Optional[str] = Field(default=None, description="New status")
    progress: Optional[int] = Field(default=None, ge=0, le=100)
    output: Optional[dict[str, Any]] = Field(default=None)
    error: Optional[str] = Field(default=None)


class DecomposeTextRequest(BaseModel):
    """Request to decompose from text.

    Attributes:
        text: Natural language task description.
        equipment_ids: Optional equipment IDs.
    """

    text: str = Field(description="Task description text")
    equipment_ids: Optional[list[str]] = Field(default=None)


class HealthResponse(BaseModel):
    """Health check response."""

    status: str
    service: str
    version: str
    timestamp: datetime
    checks: dict[str, str]


class GraphListResponse(BaseModel):
    """Response for graph listing."""

    graphs: list[dict[str, Any]]
    total: int
    page: int
    page_size: int


# Application lifecycle
@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager."""
    global _health_checker, _scheduler, _decomposer

    config = get_config()

    # Initialize authentication
    setup_service_auth(
        app,
        jwt_secret_key=(
            config.jwt_secret_key
            if hasattr(config, "jwt_secret_key")
            else "dev-secret-key-change-in-production"
        ),
        service_name="isdp-task-graph",
    )

    # Initialize distributed tracing
    setup_tracing(
        service_name="isdp-task-graph",
        console_export=True,
        sampling_rate=1.0,  # 100% sampling in development
    )

    # Initialize service components
    _scheduler = DAGScheduler()
    _decomposer = TaskDecomposer()

    # Initialize health checker
    _health_checker = HealthChecker(
        service_name="isdp-task-graph",
        version="1.0.0",
    )

    # Register health checks
    async def check_scheduler() -> tuple[bool, str]:
        """Check if scheduler is initialized."""
        if _scheduler is None:
            return False, "Scheduler not initialized"
        return True, "Scheduler ready"

    async def check_decomposer() -> tuple[bool, str]:
        """Check if decomposer is initialized."""
        if _decomposer is None:
            return False, "Decomposer not initialized"
        return True, "Decomposer ready"

    _health_checker.add_check(
        "scheduler",
        check_scheduler,
        timeout=2.0,
        required_for_readiness=True,
    )

    _health_checker.add_check(
        "decomposer",
        check_decomposer,
        timeout=2.0,
        required_for_readiness=True,
    )

    logger.info("Starting ISDP Task Graph Service on %s:%d", config.host, config.port)
    yield
    logger.info("Shutting down ISDP Task Graph Service")


# Create FastAPI application
app = FastAPI(
    title="ISDP Task Graph Service",
    description=(
        "Task graph modeling, dependency management, and DAG-based "
        "execution scheduling for grid operations."
    ),
    version="0.1.0",
    lifespan=lifespan,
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

# Setup FastAPI tracing
setup_fastapi_tracing(app, service_name="isdp-task-graph")

# Initialize components
scheduler = DAGScheduler()
decomposer = TaskDecomposer()


# Health check endpoints
@app.get("/health", tags=["Health"])
async def health_check() -> dict:
    """Detailed health check with all component statuses."""
    if _health_checker is None:
        raise ServiceUnavailableError("isdp-task-graph", "Health checker not initialized")
    return _health_checker.health()


@app.get("/health/live", tags=["Health"])
async def liveness_check() -> dict:
    """Kubernetes liveness probe - is service running?"""
    if _health_checker is None:
        raise ServiceUnavailableError("isdp-task-graph", "Health checker not initialized")
    return _health_checker.liveness()


@app.get("/health/ready", tags=["Health"])
async def readiness_check() -> dict:
    """Kubernetes readiness probe - is service ready for traffic?"""
    if _health_checker is None:
        raise ServiceUnavailableError("isdp-task-graph", "Health checker not initialized")
    return _health_checker.readiness()


# Graph CRUD endpoints
@app.post("/v1/graphs", tags=["Graphs"])
@trace_async_function(span_name="create_graph")
async def create_graph(
    request: CreateGraphRequest,
    current_user: TokenData = Depends(get_current_user_with_org),
) -> dict[str, Any]:
    """Create a new task graph.

    Creates either an empty graph or an auto-decomposed graph
    based on the task type and parameters.
    """
    add_span_attribute("user_id", current_user.user_id)
    add_span_attribute("organization_id", str(current_user.organization_id))

    if _decomposer is None:
        raise ServiceUnavailableError("isdp-task-graph", "Decomposer not initialized")

    add_span_attribute("request.auto_decompose", request.auto_decompose)
    add_span_attribute("request.task_type", request.task_type if request.task_type else "none")

    try:
        start_time = time.time()

        if request.auto_decompose and request.equipment_ids:
            # Auto decompose based on task type
            add_span_event("decomposition_start")
            graph = _decomposer.decompose(
                task_type=request.task_type,
                equipment_ids=request.equipment_ids,
                priority=request.priority,
                start_time=request.start_time,
                custom_subtasks=request.custom_subtasks,
            )
            if request.name:
                graph.name = request.name
            if request.description:
                graph.description = request.description
        else:
            # Create empty graph
            graph = TaskGraph(
                name=request.name or f"Graph-{datetime.now().strftime('%Y%m%d-%H%M%S')}",
                description=request.description,
            )

        _graphs_store[graph.id] = graph
        latency_ms = (time.time() - start_time) * 1000

        add_span_attribute("graph.id", graph.id)
        add_span_attribute("graph.task_count", len(graph.tasks))
        add_span_attribute("graph.latency_ms", latency_ms)
        add_span_event(
            "graph_created",
            {"graph_id": graph.id, "task_count": len(graph.tasks), "latency_ms": latency_ms},
        )
        logger.info("Created graph: %s", graph.id)

        return {
            "graph_id": graph.id,
            "name": graph.name,
            "task_count": len(graph.tasks),
            "status": graph.status,
            "message": "Graph created successfully",
        }

    except Exception as e:
        add_span_event("graph_creation_failed", {"error": str(e)})
        logger.exception("Failed to create graph: %s", str(e))
        raise GridAutopilotError(message=str(e), status_code=500)


@app.get("/v1/graphs/{graph_id}", tags=["Graphs"])
async def get_graph(
    graph_id: str = Path(description="Graph ID"),
    current_user: TokenData = Depends(get_current_user_with_org),
) -> dict[str, Any]:
    """Get graph details by ID."""
    add_span_attribute("user_id", current_user.user_id)
    add_span_attribute("organization_id", str(current_user.organization_id))

    graph = _graphs_store.get(graph_id)
    if not graph:
        raise HTTPException(status_code=404, detail="Graph not found")
    return graph.to_dict()


@app.get("/v1/graphs", response_model=GraphListResponse, tags=["Graphs"])
async def list_graphs(
    current_user: TokenData = Depends(get_current_user_with_org),
    status: Optional[str] = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
) -> GraphListResponse:
    """List all task graphs."""
    add_span_attribute("user_id", current_user.user_id)
    add_span_attribute("organization_id", str(current_user.organization_id))

    graphs = list(_graphs_store.values())

    if status:
        graphs = [g for g in graphs if g.status == status]

    graphs.sort(key=lambda g: g.updated_at, reverse=True)

    total = len(graphs)
    start = (page - 1) * page_size
    end = start + page_size
    page_graphs = graphs[start:end]

    return GraphListResponse(
        graphs=[
            {
                "id": g.id,
                "name": g.name,
                "status": g.status,
                "task_count": len(g.tasks),
                "completion_percentage": g.completion_percentage,
                "created_at": g.created_at.isoformat(),
                "updated_at": g.updated_at.isoformat(),
            }
            for g in page_graphs
        ],
        total=total,
        page=page,
        page_size=page_size,
    )


@app.delete("/v1/graphs/{graph_id}", tags=["Graphs"])
async def delete_graph(
    graph_id: str = Path(description="Graph ID"),
    current_user: TokenData = Depends(get_current_user_with_org),
) -> dict[str, str]:
    """Delete a task graph."""
    add_span_attribute("user_id", current_user.user_id)
    add_span_attribute("organization_id", str(current_user.organization_id))

    if graph_id not in _graphs_store:
        raise HTTPException(status_code=404, detail="Graph not found")
    del _graphs_store[graph_id]
    logger.info("Deleted graph: %s", graph_id)
    return {"message": f"Graph {graph_id} deleted"}


# Task endpoints
@app.post("/v1/graphs/{graph_id}/tasks", tags=["Tasks"])
async def add_task(
    graph_id: str = Path(description="Graph ID"),
    request: AddTaskRequest = None,
    current_user: TokenData = Depends(get_current_user_with_org),
) -> dict[str, Any]:
    """Add a task to a graph."""
    add_span_attribute("user_id", current_user.user_id)
    add_span_attribute("organization_id", str(current_user.organization_id))

    graph = _graphs_store.get(graph_id)
    if not graph:
        raise HTTPException(status_code=404, detail="Graph not found")

    task = TaskNode(
        name=request.name,
        description=request.description,
        task_type=request.task_type,
        priority=TaskPriority(request.priority),
        parent_id=request.parent_id,
        equipment_ids=request.equipment_ids,
        resources=request.resources,
        predecessors=request.predecessors,
        estimated_duration_seconds=request.estimated_duration_seconds,
    )

    graph.add_task(task)

    # Add dependencies for predecessors
    for pred_id in request.predecessors:
        dep = Dependency(
            from_task_id=pred_id,
            to_task_id=task.id,
            dependency_type=DependencyType.FINISH_TO_START,
        )
        graph.add_dependency(dep)

    logger.info("Added task %s to graph %s", task.id, graph_id)

    return {
        "task_id": task.id,
        "name": task.name,
        "status": task.status.value,
        "message": "Task added successfully",
    }


@app.get("/v1/graphs/{graph_id}/tasks/{task_id}", tags=["Tasks"])
async def get_task(
    graph_id: str = Path(description="Graph ID"),
    task_id: str = Path(description="Task ID"),
    current_user: TokenData = Depends(get_current_user_with_org),
) -> dict[str, Any]:
    """Get task details."""
    add_span_attribute("user_id", current_user.user_id)
    add_span_attribute("organization_id", str(current_user.organization_id))

    graph = _graphs_store.get(graph_id)
    if not graph:
        raise HTTPException(status_code=404, detail="Graph not found")

    task = graph.get_task(task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")

    return task.to_dict()


@app.patch("/v1/graphs/{graph_id}/tasks/{task_id}", tags=["Tasks"])
async def update_task(
    graph_id: str = Path(description="Graph ID"),
    task_id: str = Path(description="Task ID"),
    request: TaskUpdateRequest = None,
    current_user: TokenData = Depends(get_current_user_with_org),
) -> dict[str, Any]:
    """Update task status or properties."""
    add_span_attribute("user_id", current_user.user_id)
    add_span_attribute("organization_id", str(current_user.organization_id))

    graph = _graphs_store.get(graph_id)
    if not graph:
        raise HTTPException(status_code=404, detail="Graph not found")

    task = graph.get_task(task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")

    if request.status:
        new_status = TaskStatus(request.status)
        if new_status == TaskStatus.RUNNING:
            scheduler.start_task(graph, task_id)
        elif new_status == TaskStatus.COMPLETED:
            scheduler.complete_task(graph, task_id, request.output)
        elif new_status == TaskStatus.FAILED:
            scheduler.fail_task(graph, task_id, request.error or "Unknown error")
        else:
            task.status = new_status
            task.updated_at = datetime.now()

    if request.progress is not None:
        task.progress = request.progress
        task.updated_at = datetime.now()

    return {
        "task_id": task.id,
        "status": task.status.value,
        "progress": task.progress,
        "message": "Task updated",
    }


@app.delete("/v1/graphs/{graph_id}/tasks/{task_id}", tags=["Tasks"])
async def remove_task(
    graph_id: str = Path(description="Graph ID"),
    task_id: str = Path(description="Task ID"),
    current_user: TokenData = Depends(get_current_user_with_org),
) -> dict[str, str]:
    """Remove a task from a graph."""
    add_span_attribute("user_id", current_user.user_id)
    add_span_attribute("organization_id", str(current_user.organization_id))

    graph = _graphs_store.get(graph_id)
    if not graph:
        raise HTTPException(status_code=404, detail="Graph not found")

    if not graph.remove_task(task_id):
        raise HTTPException(status_code=404, detail="Task not found")

    return {"message": f"Task {task_id} removed"}


# Dependency endpoints
@app.post("/v1/graphs/{graph_id}/dependencies", tags=["Dependencies"])
async def add_dependency(
    graph_id: str = Path(description="Graph ID"),
    request: AddDependencyRequest = None,
    current_user: TokenData = Depends(get_current_user_with_org),
) -> dict[str, Any]:
    """Add a dependency between tasks."""
    add_span_attribute("user_id", current_user.user_id)
    add_span_attribute("organization_id", str(current_user.organization_id))

    graph = _graphs_store.get(graph_id)
    if not graph:
        raise HTTPException(status_code=404, detail="Graph not found")

    dep = Dependency(
        from_task_id=request.from_task_id,
        to_task_id=request.to_task_id,
        dependency_type=DependencyType(request.dependency_type),
        lag_seconds=request.lag_seconds,
    )

    if not graph.add_dependency(dep):
        raise HTTPException(status_code=400, detail="Invalid task IDs")

    return {
        "from_task_id": dep.from_task_id,
        "to_task_id": dep.to_task_id,
        "dependency_type": dep.dependency_type.value,
        "message": "Dependency added",
    }


# Scheduling endpoints
@app.post("/v1/graphs/{graph_id}/schedule", tags=["Scheduling"])
async def schedule_graph(
    graph_id: str = Path(description="Graph ID"),
    start_time: Optional[datetime] = Query(default=None),
    current_user: TokenData = Depends(get_current_user_with_org),
) -> dict[str, Any]:
    """Schedule tasks in the graph."""
    add_span_attribute("user_id", current_user.user_id)
    add_span_attribute("organization_id", str(current_user.organization_id))

    graph = _graphs_store.get(graph_id)
    if not graph:
        raise HTTPException(status_code=404, detail="Graph not found")

    try:
        scheduler.schedule(graph, start_time)
        graph.status = "scheduled"

        return {
            "graph_id": graph.id,
            "status": "scheduled",
            "task_count": len(graph.tasks),
            "message": "Graph scheduled successfully",
        }
    except CycleDetectedError as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.get("/v1/graphs/{graph_id}/critical-path", tags=["Scheduling"])
async def get_critical_path(
    graph_id: str = Path(description="Graph ID"),
    current_user: TokenData = Depends(get_current_user_with_org),
) -> dict[str, Any]:
    """Get the critical path through the graph."""
    add_span_attribute("user_id", current_user.user_id)
    add_span_attribute("organization_id", str(current_user.organization_id))

    graph = _graphs_store.get(graph_id)
    if not graph:
        raise HTTPException(status_code=404, detail="Graph not found")

    try:
        path, duration = scheduler.calculate_critical_path(graph)
        return {
            "graph_id": graph.id,
            "critical_path": path,
            "total_duration_seconds": duration,
            "task_details": [
                {
                    "id": tid,
                    "name": graph.tasks[tid].name,
                    "duration": graph.tasks[tid].estimated_duration_seconds,
                }
                for tid in path
            ],
        }
    except CycleDetectedError as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.get("/v1/graphs/{graph_id}/conflicts", tags=["Scheduling"])
async def detect_conflicts(
    graph_id: str = Path(description="Graph ID"),
    current_user: TokenData = Depends(get_current_user_with_org),
) -> dict[str, Any]:
    """Detect conflicts in the graph."""
    add_span_attribute("user_id", current_user.user_id)
    add_span_attribute("organization_id", str(current_user.organization_id))

    graph = _graphs_store.get(graph_id)
    if not graph:
        raise HTTPException(status_code=404, detail="Graph not found")

    conflicts = scheduler.detect_conflicts(graph)
    cycles = scheduler.detect_cycles(graph)

    return {
        "graph_id": graph.id,
        "has_conflicts": len(conflicts) > 0 or len(cycles) > 0,
        "conflicts": conflicts,
        "cycles": cycles,
    }


@app.get("/v1/graphs/{graph_id}/progress", tags=["Execution"])
async def get_progress(
    graph_id: str = Path(description="Graph ID"),
    current_user: TokenData = Depends(get_current_user_with_org),
) -> dict[str, Any]:
    """Get execution progress."""
    add_span_attribute("user_id", current_user.user_id)
    add_span_attribute("organization_id", str(current_user.organization_id))

    graph = _graphs_store.get(graph_id)
    if not graph:
        raise HTTPException(status_code=404, detail="Graph not found")

    return scheduler.get_progress(graph)


@app.get("/v1/graphs/{graph_id}/ready-tasks", tags=["Execution"])
async def get_ready_tasks(
    graph_id: str = Path(description="Graph ID"),
    current_user: TokenData = Depends(get_current_user_with_org),
) -> dict[str, Any]:
    """Get tasks ready for execution."""
    add_span_attribute("user_id", current_user.user_id)
    add_span_attribute("organization_id", str(current_user.organization_id))

    graph = _graphs_store.get(graph_id)
    if not graph:
        raise HTTPException(status_code=404, detail="Graph not found")

    ready = scheduler.get_next_tasks(graph)
    return {"graph_id": graph.id, "ready_tasks": [t.to_dict() for t in ready], "count": len(ready)}


# Decomposition endpoints
@app.post("/v1/decompose/text", tags=["Decomposition"])
async def decompose_from_text(
    request: DecomposeTextRequest,
    current_user: TokenData = Depends(get_current_user_with_org),
) -> dict[str, Any]:
    """Decompose a task from natural language text."""
    add_span_attribute("user_id", current_user.user_id)
    add_span_attribute("organization_id", str(current_user.organization_id))

    try:
        graph = decomposer.decompose_from_text(
            text=request.text,
            equipment_ids=request.equipment_ids,
        )
        _graphs_store[graph.id] = graph
        logger.info("Created graph from text: %s", graph.id)

        return {
            "graph_id": graph.id,
            "name": graph.name,
            "task_count": len(graph.tasks),
            "status": graph.status,
            "tasks": [t.to_dict() for t in graph.tasks.values()],
            "message": "Graph created from text",
        }
    except Exception as e:
        logger.exception("Decomposition failed: %s", str(e))
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/v1/templates", tags=["Templates"])
async def list_templates(
    current_user: TokenData = Depends(get_current_user_with_org),
) -> dict[str, Any]:
    """List available task decomposition templates."""
    add_span_attribute("user_id", current_user.user_id)
    add_span_attribute("organization_id", str(current_user.organization_id))

    return {
        "templates": [
            {
                "type": task_type,
                "subtask_count": len(template["subtasks"]),
                "resources": template.get("resources", []),
                "subtasks": [
                    {"name": s["name"], "type": s["type"], "duration": s["duration"]}
                    for s in template["subtasks"]
                ],
            }
            for task_type, template in decomposer.templates.items()
        ]
    }


# Run application
if __name__ == "__main__":
    import uvicorn

    config = get_config()
    uvicorn.run("main:app", host=config.host, port=config.port, reload=config.debug)
