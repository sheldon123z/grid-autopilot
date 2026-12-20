"""
GMCP Digital Twin Service - Main Entry Point.

This service provides:
- 3D asset management (GLTF/GLB models)
- Equipment-to-model mappings
- Real-time state synchronization via WebSocket
- Simulation engine with power flow integration
- What-if scenario analysis

Performance targets:
- State sync latency: P99 <50ms
- API response: P99 <100ms
- Simulation frame rate: 60 FPS
"""

import asyncio
import os
import signal
import sys
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from datetime import datetime
from pathlib import Path
from typing import Any

import uvicorn
from fastapi import Depends, FastAPI, HTTPException, WebSocket, WebSocketDisconnect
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
    NotFoundError,
    ServiceUnavailableError,
    setup_fastapi_error_handlers,
)
from health import HealthChecker
from telemetry import (
    add_span_attribute,
    setup_fastapi_tracing,
    setup_tracing,
)

# =============================================================================
# Global Service State
# =============================================================================

_start_time: datetime | None = None
_config: ServiceConfig | None = None
_shutdown_event: asyncio.Event | None = None
_health_checker: HealthChecker | None = None

# Dependency connection states
_postgres_connected: bool = False
_redis_connected: bool = False
_kafka_connected: bool = False


# =============================================================================
# Response Models
# =============================================================================


class MetricsResponse(BaseModel):
    """Service metrics response."""

    uptime_seconds: float = 0.0
    active_websocket_connections: int = 0
    active_simulations: int = 0
    total_assets: int = 0
    total_scenes: int = 0
    cache_hit_rate: float = 0.0
    requests_per_second: float = 0.0


# =============================================================================
# Placeholder Domain Models (to be expanded)
# =============================================================================


class Asset(BaseModel):
    """3D asset model."""

    id: str
    name: str
    asset_type: str
    format: str
    file_path: str | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)
    created_at: datetime = Field(default_factory=datetime.now)


class Scene(BaseModel):
    """Scene configuration model."""

    id: str
    name: str
    description: str = ""
    region: str | None = None
    voltage_levels: list[str] = Field(default_factory=list)
    created_at: datetime = Field(default_factory=datetime.now)


class EquipmentState(BaseModel):
    """Equipment state model."""

    equipment_id: str
    equipment_type: str
    status: str = "normal"
    measurements: dict[str, float] = Field(default_factory=dict)
    switch_position: str | None = None
    updated_at: datetime = Field(default_factory=datetime.now)


# =============================================================================
# In-Memory Mock Storage (to be replaced with PostgreSQL)
# =============================================================================

_mock_assets: dict[str, Asset] = {}
_mock_scenes: dict[str, Scene] = {}
_mock_states: dict[str, EquipmentState] = {}


# =============================================================================
# Application Lifecycle
# =============================================================================


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """Application lifespan manager."""
    global _start_time, _config, _shutdown_event, _health_checker
    global _postgres_connected, _redis_connected, _kafka_connected

    _start_time = datetime.now()
    _config = get_config()
    _shutdown_event = asyncio.Event()

    # Initialize authentication
    setup_service_auth(
        app,
        jwt_secret_key=(
            _config.jwt_secret_key
            if hasattr(_config, "jwt_secret_key")
            else "dev-secret-key-change-in-production"
        ),
        service_name="gmcp-digital-twin",
    )

    # Initialize distributed tracing
    setup_tracing(
        service_name="gmcp-digital-twin",
        console_export=True,
        sampling_rate=1.0,  # 100% sampling in development
    )

    # Initialize connections (mock for now)
    # In production, these would connect to actual services
    _postgres_connected = True  # await init_postgres()
    _redis_connected = True  # await init_redis()
    _kafka_connected = True  # await init_kafka()

    # Initialize health checker
    _health_checker = HealthChecker(
        service_name="gmcp-digital-twin",
        version="1.0.0",
    )

    # Register health checks
    async def check_postgres() -> tuple[bool, str]:
        """Check PostgreSQL connection."""
        if not _postgres_connected:
            return False, "PostgreSQL not connected"
        return True, "PostgreSQL connected"

    async def check_redis() -> tuple[bool, str]:
        """Check Redis connection."""
        if not _redis_connected:
            return False, "Redis not connected"
        return True, "Redis connected"

    async def check_kafka() -> tuple[bool, str]:
        """Check Kafka connection."""
        if not _kafka_connected:
            return False, "Kafka not connected"
        return True, "Kafka connected"

    _health_checker.add_check("postgres", check_postgres, timeout=2.0, required_for_readiness=True)
    _health_checker.add_check("redis", check_redis, timeout=2.0, required_for_readiness=True)
    _health_checker.add_check("kafka", check_kafka, timeout=2.0, required_for_readiness=False)

    print(f"GMCP Digital Twin Service started on {_config.host}:{_config.port}")
    print(f"  - PostgreSQL: {'connected' if _postgres_connected else 'disconnected'}")
    print(f"  - Redis: {'connected' if _redis_connected else 'disconnected'}")
    print(f"  - Kafka: {'connected' if _kafka_connected else 'disconnected'}")

    yield

    # Cleanup
    print("Shutting down GMCP Digital Twin Service...")
    _shutdown_event.set()
    # await cleanup_connections()


# =============================================================================
# Create FastAPI Application
# =============================================================================

app = FastAPI(
    title="GMCP Digital Twin Service",
    description="3D visualization and simulation platform for electrical grid",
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

# Setup FastAPI tracing
setup_fastapi_tracing(app, service_name="gmcp-digital-twin")


# =============================================================================
# Health and Status Endpoints
# =============================================================================


@app.get("/health", tags=["Health"])
async def health_check() -> dict:
    """Detailed health check with all component statuses."""
    if _health_checker is None:
        raise ServiceUnavailableError("gmcp-digital-twin", "Health checker not initialized")
    return _health_checker.health()


@app.get("/health/live", tags=["Health"])
async def liveness_check() -> dict:
    """Kubernetes liveness probe - is service running?"""
    if _health_checker is None:
        raise ServiceUnavailableError("gmcp-digital-twin", "Health checker not initialized")
    return _health_checker.liveness()


@app.get("/health/ready", tags=["Health"])
async def readiness_check() -> dict:
    """Kubernetes readiness probe - is service ready for traffic?"""
    if _health_checker is None:
        raise ServiceUnavailableError("gmcp-digital-twin", "Health checker not initialized")
    return _health_checker.readiness()


@app.get("/metrics", response_model=MetricsResponse, tags=["Health"])
async def get_metrics() -> MetricsResponse:
    """Get service metrics."""
    uptime = 0.0
    if _start_time:
        uptime = (datetime.now() - _start_time).total_seconds()

    return MetricsResponse(
        uptime_seconds=uptime,
        active_websocket_connections=0,  # TODO: Track actual connections
        active_simulations=0,
        total_assets=len(_mock_assets),
        total_scenes=len(_mock_scenes),
        cache_hit_rate=0.0,
        requests_per_second=0.0,
    )


# =============================================================================
# Asset Management Endpoints
# =============================================================================


@app.get("/api/v1/assets", tags=["Assets"])
async def list_assets(
    current_user: TokenData = Depends(get_current_user_with_org),
    asset_type: str | None = None,
    limit: int = 100,
    offset: int = 0,
) -> dict:
    """List all 3D assets."""
    add_span_attribute("user_id", current_user.user_id)
    add_span_attribute("organization_id", str(current_user.organization_id))

    assets = list(_mock_assets.values())

    if asset_type:
        assets = [a for a in assets if a.asset_type == asset_type]

    total = len(assets)
    assets = assets[offset : offset + limit]

    return {
        "items": [a.model_dump() for a in assets],
        "total": total,
        "limit": limit,
        "offset": offset,
    }


@app.post("/api/v1/assets", tags=["Assets"])
async def create_asset(
    name: str,
    asset_type: str,
    format: str = "glb",
    current_user: TokenData = Depends(get_current_user_with_org),
) -> Asset:
    """Create a new 3D asset (placeholder - actual upload would be multipart)."""
    add_span_attribute("user_id", current_user.user_id)
    add_span_attribute("organization_id", str(current_user.organization_id))

    import uuid

    asset_id = str(uuid.uuid4())
    asset = Asset(
        id=asset_id,
        name=name,
        asset_type=asset_type,
        format=format,
    )
    _mock_assets[asset_id] = asset
    return asset


@app.get("/api/v1/assets/{asset_id}", tags=["Assets"])
async def get_asset(
    asset_id: str,
    current_user: TokenData = Depends(get_current_user_with_org),
) -> Asset:
    """Get asset by ID."""
    add_span_attribute("user_id", current_user.user_id)
    add_span_attribute("organization_id", str(current_user.organization_id))

    if asset_id not in _mock_assets:
        raise NotFoundError("asset", asset_id)
    return _mock_assets[asset_id]


@app.delete("/api/v1/assets/{asset_id}", tags=["Assets"])
async def delete_asset(
    asset_id: str,
    current_user: TokenData = Depends(get_current_user_with_org),
) -> dict:
    """Delete an asset."""
    add_span_attribute("user_id", current_user.user_id)
    add_span_attribute("organization_id", str(current_user.organization_id))

    if asset_id in _mock_assets:
        del _mock_assets[asset_id]
    return {"deleted": True, "asset_id": asset_id}


# =============================================================================
# Scene Management Endpoints
# =============================================================================


@app.get("/api/v1/scenes", tags=["Scenes"])
async def list_scenes(
    current_user: TokenData = Depends(get_current_user_with_org),
) -> dict:
    """List all scene configurations."""
    add_span_attribute("user_id", current_user.user_id)
    add_span_attribute("organization_id", str(current_user.organization_id))

    return {
        "items": [s.model_dump() for s in _mock_scenes.values()],
        "total": len(_mock_scenes),
    }


@app.post("/api/v1/scenes", tags=["Scenes"])
async def create_scene(
    name: str,
    description: str = "",
    region: str | None = None,
    current_user: TokenData = Depends(get_current_user_with_org),
) -> Scene:
    """Create a new scene configuration."""
    add_span_attribute("user_id", current_user.user_id)
    add_span_attribute("organization_id", str(current_user.organization_id))

    import uuid

    scene_id = str(uuid.uuid4())
    scene = Scene(
        id=scene_id,
        name=name,
        description=description,
        region=region,
    )
    _mock_scenes[scene_id] = scene
    return scene


@app.get("/api/v1/scenes/{scene_id}", tags=["Scenes"])
async def get_scene(
    scene_id: str,
    current_user: TokenData = Depends(get_current_user_with_org),
) -> Scene:
    """Get scene configuration by ID."""
    add_span_attribute("user_id", current_user.user_id)
    add_span_attribute("organization_id", str(current_user.organization_id))

    if scene_id not in _mock_scenes:
        raise HTTPException(status_code=404, detail=f"Scene not found: {scene_id}")
    return _mock_scenes[scene_id]


# =============================================================================
# Equipment State Endpoints
# =============================================================================


@app.get("/api/v1/state/equipment/{equipment_id}", tags=["State"])
async def get_equipment_state(
    equipment_id: str,
    current_user: TokenData = Depends(get_current_user_with_org),
) -> EquipmentState:
    """Get current state of an equipment."""
    add_span_attribute("user_id", current_user.user_id)
    add_span_attribute("organization_id", str(current_user.organization_id))

    if equipment_id not in _mock_states:
        # Return default state for unknown equipment
        return EquipmentState(
            equipment_id=equipment_id,
            equipment_type="unknown",
            status="unknown",
        )
    return _mock_states[equipment_id]


@app.post("/api/v1/state/bulk", tags=["State"])
async def get_bulk_equipment_state(
    equipment_ids: list[str],
    current_user: TokenData = Depends(get_current_user_with_org),
) -> dict[str, EquipmentState]:
    """Get state for multiple equipment."""
    add_span_attribute("user_id", current_user.user_id)
    add_span_attribute("organization_id", str(current_user.organization_id))

    result = {}
    for eq_id in equipment_ids:
        if eq_id in _mock_states:
            result[eq_id] = _mock_states[eq_id]
        else:
            result[eq_id] = EquipmentState(
                equipment_id=eq_id,
                equipment_type="unknown",
                status="unknown",
            )
    return result


# =============================================================================
# Simulation Endpoints (Placeholders)
# =============================================================================


@app.get("/api/v1/simulations/scenarios", tags=["Simulation"])
async def list_scenarios(
    current_user: TokenData = Depends(get_current_user_with_org),
) -> dict:
    """List available simulation scenarios."""
    add_span_attribute("user_id", current_user.user_id)
    add_span_attribute("organization_id", str(current_user.organization_id))

    return {
        "items": [
            {
                "id": "fault-line",
                "name": "Line Fault Scenario",
                "description": "Simulate a fault on a transmission line",
                "scenario_type": "fault",
            },
            {
                "id": "load-increase",
                "name": "Load Increase Scenario",
                "description": "Simulate gradual load increase",
                "scenario_type": "load_change",
            },
            {
                "id": "switch-operation",
                "name": "Switch Operation Scenario",
                "description": "Simulate switch opening/closing",
                "scenario_type": "operation",
            },
        ],
        "total": 3,
    }


@app.post("/api/v1/simulations", tags=["Simulation"])
async def start_simulation(
    scenario_id: str,
    scene_id: str | None = None,
    duration_seconds: int = 300,
    playback_speed: float = 1.0,
    current_user: TokenData = Depends(get_current_user_with_org),
) -> dict:
    """Start a new simulation."""
    add_span_attribute("user_id", current_user.user_id)
    add_span_attribute("organization_id", str(current_user.organization_id))

    import uuid

    simulation_id = str(uuid.uuid4())

    return {
        "simulation_id": simulation_id,
        "scenario_id": scenario_id,
        "scene_id": scene_id,
        "status": "running",
        "current_time_ms": 0,
        "total_duration_ms": duration_seconds * 1000,
        "playback_speed": playback_speed,
        "started_at": datetime.now().isoformat(),
    }


@app.get("/api/v1/simulations/{simulation_id}", tags=["Simulation"])
async def get_simulation(
    simulation_id: str,
    current_user: TokenData = Depends(get_current_user_with_org),
) -> dict:
    """Get simulation status and results."""
    add_span_attribute("user_id", current_user.user_id)
    add_span_attribute("organization_id", str(current_user.organization_id))

    # Mock response
    return {
        "simulation_id": simulation_id,
        "status": "completed",
        "current_time_ms": 300000,
        "total_duration_ms": 300000,
        "playback_speed": 1.0,
        "frame_count": 18000,
    }


@app.post("/api/v1/simulations/{simulation_id}/control", tags=["Simulation"])
async def control_simulation(
    simulation_id: str,
    action: str,  # play, pause, stop, seek
    seek_time_ms: int | None = None,
    playback_speed: float | None = None,
    current_user: TokenData = Depends(get_current_user_with_org),
) -> dict:
    """Control simulation playback."""
    add_span_attribute("user_id", current_user.user_id)
    add_span_attribute("organization_id", str(current_user.organization_id))

    return {
        "simulation_id": simulation_id,
        "action": action,
        "status": "paused" if action == "pause" else "running",
    }


# =============================================================================
# WebSocket Endpoints
# =============================================================================


@app.websocket("/ws/state/{scene_id}")
async def websocket_state_endpoint(websocket: WebSocket, scene_id: str):
    """WebSocket endpoint for real-time state updates."""
    await websocket.accept()

    # Send connection acknowledgment
    await websocket.send_json(
        {
            "type": "connected",
            "payload": {
                "scene_id": scene_id,
                "server_time": datetime.now().isoformat(),
            },
        }
    )

    try:
        while True:
            # Receive messages from client
            data = await websocket.receive_json()
            message_type = data.get("type")

            if message_type == "ping":
                await websocket.send_json(
                    {
                        "type": "pong",
                        "payload": {
                            "client_timestamp": data.get("payload", {}).get("timestamp"),
                            "server_timestamp": int(datetime.now().timestamp() * 1000),
                        },
                    }
                )

            elif message_type == "subscribe":
                equipment_ids = data.get("payload", {}).get("equipment_ids", [])
                await websocket.send_json(
                    {
                        "type": "subscription_confirmed",
                        "payload": {
                            "subscribed_equipment": equipment_ids,
                        },
                    }
                )

            elif message_type == "snapshot_request":
                # Send current state snapshot
                await websocket.send_json(
                    {
                        "type": "state_snapshot",
                        "payload": {
                            "scene_id": scene_id,
                            "timestamp": datetime.now().isoformat(),
                            "equipment_states": {
                                k: v.model_dump() for k, v in _mock_states.items()
                            },
                            "summary": {
                                "total_equipment": len(_mock_states),
                                "normal_count": len(_mock_states),
                                "warning_count": 0,
                                "alarm_count": 0,
                                "fault_count": 0,
                            },
                        },
                    }
                )

    except WebSocketDisconnect:
        pass  # Client disconnected


@app.websocket("/ws/simulation/{simulation_id}")
async def websocket_simulation_endpoint(websocket: WebSocket, simulation_id: str):
    """WebSocket endpoint for simulation frame streaming."""
    await websocket.accept()

    # Send connection acknowledgment
    await websocket.send_json(
        {
            "type": "connected",
            "payload": {
                "simulation_id": simulation_id,
                "server_time": datetime.now().isoformat(),
            },
        }
    )

    try:
        while True:
            data = await websocket.receive_json()
            message_type = data.get("type")

            if message_type == "simulation_control":
                action = data.get("payload", {}).get("action")
                await websocket.send_json(
                    {
                        "type": "simulation_status",
                        "payload": {
                            "simulation_id": simulation_id,
                            "status": "paused" if action == "pause" else "running",
                            "current_time_ms": 0,
                            "playback_speed": 1.0,
                        },
                    }
                )

            elif message_type == "ping":
                await websocket.send_json(
                    {
                        "type": "pong",
                        "payload": {
                            "server_timestamp": int(datetime.now().timestamp() * 1000),
                        },
                    }
                )

    except WebSocketDisconnect:
        pass


# =============================================================================
# Configuration Endpoint
# =============================================================================


@app.get("/api/v1/config", tags=["Config"])
async def get_service_config(
    current_user: TokenData = Depends(get_current_user_with_org),
) -> dict:
    """Get current service configuration (non-sensitive)."""
    add_span_attribute("user_id", current_user.user_id)
    add_span_attribute("organization_id", str(current_user.organization_id))

    if _config is None:
        raise HTTPException(status_code=503, detail="Service not initialized")

    return {
        "service_name": _config.service_name,
        "version": _config.service_version,
        "simulation": {
            "max_concurrent": _config.simulation.max_concurrent_simulations,
            "default_frame_rate": _config.simulation.default_frame_rate,
            "power_flow_enabled": _config.simulation.enable_power_flow_integration,
        },
        "websocket": {
            "max_connections_per_scene": _config.websocket.max_connections_per_scene,
            "ping_interval_seconds": _config.websocket.ping_interval_seconds,
        },
        "storage": {
            "allowed_formats": _config.storage.allowed_formats,
            "max_asset_size_mb": _config.storage.max_asset_size_mb,
        },
    }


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
