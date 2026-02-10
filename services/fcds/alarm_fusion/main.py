"""
FCDS Alarm Fusion Service - Main Entry Point.

This service provides alarm aggregation, correlation, and complex event
processing for the Fault Collaborative Decision System (FCDS).

Key capabilities:
- Real-time alarm processing and deduplication
- Temporal and spatial alarm correlation
- Alarm storm detection and aggregation
- Complex Event Processing (CEP) for pattern detection
- Real-time alarm streaming via WebSocket

Performance targets:
- Throughput: >1,000 alarms/second
- Latency: P99 <50ms from reception to processing
- Availability: 99.9%
"""

import asyncio
import json
import os
import signal
import sys
from collections import defaultdict
from contextlib import asynccontextmanager
from datetime import datetime
from pathlib import Path
from typing import Any, AsyncGenerator, Optional

import uvicorn
from fastapi import Depends, FastAPI, HTTPException, Query, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

# ==============================================================================
# Path Configuration (Backward Compatibility Shim)
# ==============================================================================
# In production (Docker), PYTHONPATH is set via environment variable.
# This shim provides backward compatibility for local development without Docker.
# Once all services are migrated, consider removing this shim.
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
from models import AlarmSeverity, AlarmType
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

from alarm_aggregator import AlarmAggregator
from alarm_correlator import (
    AlarmCorrelator,
    CorrelationResult,
    SpatialRule,
    TemporalRule,
)
from alarm_processor import AlarmEvent, AlarmProcessor, ProcessingResult
from cep_engine import MockCEPEngine, PatternBuilder
from config import ServiceSettings, get_settings


# Request/Response Models
class AlarmRequest(BaseModel):
    """Request model for submitting alarms."""

    device_id: str = Field(..., min_length=1, description="Device identifier")
    alarm_type: str = Field(..., description="Type of alarm")
    severity: str = Field(..., description="Severity level")
    description: str = Field(default="", description="Alarm description")
    source: str = Field(default="", description="Source system")
    measured_value: Optional[float] = Field(default=None, description="Measured value")
    threshold_value: Optional[float] = Field(default=None, description="Threshold value")
    timestamp: Optional[str] = Field(default=None, description="Alarm timestamp")
    properties: dict[str, Any] = Field(default_factory=dict, description="Additional properties")


class AlarmBatchRequest(BaseModel):
    """Request model for batch alarm submission."""

    alarms: list[AlarmRequest] = Field(..., min_length=1, max_length=1000)


class AlarmResponse(BaseModel):
    """Response model for alarm submission."""

    alarm_id: str
    device_id: str
    alarm_type: str
    severity: str
    processing_status: str
    is_duplicate: bool = False
    correlation_id: Optional[str] = None
    group_id: Optional[str] = None


class CorrelationRequest(BaseModel):
    """Request model for alarm correlation."""

    alarm_ids: list[str] = Field(
        default_factory=list, description="Specific alarm IDs to correlate"
    )
    time_window_seconds: int = Field(
        default=60, ge=1, le=3600, description="Time window for correlation"
    )
    include_spatial: bool = Field(default=True, description="Include spatial correlation")
    include_temporal: bool = Field(default=True, description="Include temporal correlation")


class CorrelationResponse(BaseModel):
    """Response model for correlation results."""

    correlations: list[dict[str, Any]] = Field(default_factory=list)
    total_alarms_analyzed: int = 0
    processing_time_ms: float = 0.0


class AggregatedAlarmsResponse(BaseModel):
    """Response model for aggregated alarms."""

    groups: list[dict[str, Any]] = Field(default_factory=list)
    total_groups: int = 0
    storm_status: str = "normal"
    storm_info: Optional[dict[str, Any]] = None


class MetricsResponse(BaseModel):
    """Metrics response model."""

    processor: dict[str, Any] = Field(default_factory=dict)
    correlator: dict[str, Any] = Field(default_factory=dict)
    aggregator: dict[str, Any] = Field(default_factory=dict)
    cep: dict[str, Any] = Field(default_factory=dict)
    websocket: dict[str, Any] = Field(default_factory=dict)


# Global service state
_start_time: Optional[datetime] = None
_settings: Optional[ServiceSettings] = None
_processor: Optional[AlarmProcessor] = None
_correlator: Optional[AlarmCorrelator] = None
_aggregator: Optional[AlarmAggregator] = None
_cep_engine: Optional[MockCEPEngine] = None
_shutdown_event: Optional[asyncio.Event] = None
_health_checker: Optional[HealthChecker] = None

# WebSocket connections
_ws_connections: set[WebSocket] = set()
_ws_message_queue: asyncio.Queue = asyncio.Queue(maxsize=10000)


class WebSocketManager:
    """Manages WebSocket connections for real-time alarm streaming."""

    def __init__(self, max_connections: int = 100):
        self.max_connections = max_connections
        self.connections: set[WebSocket] = set()
        self.subscriptions: dict[WebSocket, set[str]] = defaultdict(set)
        self._metrics = {
            "total_connections": 0,
            "total_messages_sent": 0,
            "connection_errors": 0,
        }

    async def connect(self, websocket: WebSocket) -> bool:
        """Accept a new WebSocket connection."""
        if len(self.connections) >= self.max_connections:
            return False

        await websocket.accept()
        self.connections.add(websocket)
        self._metrics["total_connections"] += 1
        return True

    def disconnect(self, websocket: WebSocket) -> None:
        """Remove a WebSocket connection."""
        self.connections.discard(websocket)
        self.subscriptions.pop(websocket, None)

    async def subscribe(self, websocket: WebSocket, topics: list[str]) -> None:
        """Subscribe a connection to topics."""
        self.subscriptions[websocket].update(topics)

    async def broadcast(self, message: dict[str, Any], topic: str = "alarms") -> int:
        """Broadcast a message to all subscribed connections."""
        sent_count = 0
        disconnected = []

        for ws in self.connections:
            # Check if subscribed to topic
            if topic not in self.subscriptions.get(ws, {"alarms"}):
                continue

            try:
                await asyncio.wait_for(ws.send_json(message), timeout=5.0)
                sent_count += 1
                self._metrics["total_messages_sent"] += 1
            except (asyncio.TimeoutError, Exception):
                disconnected.append(ws)
                self._metrics["connection_errors"] += 1

        # Clean up disconnected
        for ws in disconnected:
            self.disconnect(ws)

        return sent_count

    def get_metrics(self) -> dict[str, Any]:
        """Get WebSocket metrics."""
        return {
            **self._metrics,
            "active_connections": len(self.connections),
        }


_ws_manager = WebSocketManager()


def _convert_to_alarm_event(request: AlarmRequest) -> AlarmEvent:
    """Convert API request to AlarmEvent."""
    timestamp = datetime.now()
    if request.timestamp:
        try:
            timestamp = datetime.fromisoformat(request.timestamp)
        except ValueError:
            pass

    return AlarmEvent(
        device_id=request.device_id,
        alarm_type=AlarmType(request.alarm_type.lower()),
        severity=AlarmSeverity(request.severity.lower()),
        description=request.description,
        source=request.source,
        measured_value=request.measured_value,
        threshold_value=request.threshold_value,
        timestamp=timestamp,
        properties=request.properties,
    )


async def _process_and_broadcast(alarm: AlarmEvent) -> ProcessingResult:
    """Process an alarm and broadcast to WebSocket clients."""
    global _processor, _correlator, _aggregator, _cep_engine, _ws_manager

    # Process alarm
    result = await _processor.process(alarm)

    if not result.success:
        return result

    if result.alarm.is_duplicate:
        return result

    # Correlate
    if _correlator:
        correlations = await _correlator.correlate(result.alarm)
        if correlations:
            result.alarm.correlation_id = correlations[0].correlation_id

    # Aggregate
    if _aggregator:
        agg_result = await _aggregator.aggregate(result.alarm)
        if agg_result.group:
            result.actions_taken.append("aggregated")

    # CEP processing
    if _cep_engine:
        cep_outputs = await _cep_engine.process_event(result.alarm)
        for output in cep_outputs:
            # Broadcast CEP matches
            await _ws_manager.broadcast(
                {
                    "type": "pattern_match",
                    "data": output.output_event,
                },
                topic="patterns",
            )

    # Broadcast alarm to WebSocket clients
    await _ws_manager.broadcast(
        {
            "type": "alarm",
            "data": result.alarm.to_dict(),
        },
        topic="alarms",
    )

    return result


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """Application lifespan manager."""
    global _start_time, _settings, _processor, _correlator
    global _aggregator, _cep_engine, _shutdown_event, _ws_manager, _health_checker

    _start_time = datetime.now()
    _settings = get_settings()
    _shutdown_event = asyncio.Event()

    # Initialize authentication
    setup_service_auth(
        app,
        jwt_secret_key=(
            _settings.jwt_secret_key
            if hasattr(_settings, "jwt_secret_key")
            else "dev-secret-key-change-in-production"
        ),
        service_name="fcds-alarm-fusion",
    )

    # Initialize distributed tracing
    setup_tracing(
        service_name="fcds-alarm-fusion",
        console_export=True,
        sampling_rate=1.0,  # 100% sampling in development
    )

    # Initialize processor
    _processor = AlarmProcessor(
        dedupe_enabled=_settings.alarm.dedupe_enabled,
        dedupe_window_seconds=_settings.alarm.dedupe_window_seconds,
        dedupe_fields=_settings.alarm.dedupe_fields,
        enrichment_enabled=_settings.alarm.enrichment_enabled,
    )

    # Initialize correlator with default rules
    temporal_rule = TemporalRule(
        rule_id="default-temporal",
        name="Default Temporal Correlation",
        time_window_seconds=30,
        match_fields=["alarm_type"],
        min_alarm_count=2,
    )
    spatial_rule = SpatialRule(
        rule_id="default-spatial",
        name="Default Spatial Correlation",
        time_window_seconds=60,
        max_hop_distance=2,
    )
    _correlator = AlarmCorrelator(
        rules=[temporal_rule, spatial_rule],
        history_window_seconds=300,
    )

    # Initialize aggregator
    _aggregator = AlarmAggregator(
        group_by_fields=["device_id", "alarm_type"],
        time_window_seconds=60,
        min_group_size=3,
        storm_threshold=_settings.cep.max_events_per_window // 10,
        storm_window_seconds=_settings.cep.window_size_seconds,
    )

    # Initialize CEP engine
    _cep_engine = MockCEPEngine(
        window_size_seconds=_settings.cep.window_size_seconds,
        slide_interval_seconds=_settings.cep.slide_interval_seconds,
        max_events_per_window=_settings.cep.max_events_per_window,
        pattern_timeout_seconds=_settings.cep.pattern_timeout_seconds,
    )

    # Add default CEP patterns
    cascading_pattern = (
        PatternBuilder("cascading-failure")
        .named("Cascading Failure Detection")
        .matching_event("protection_trip")
        .where("severity", "in", ["critical", "major"])
        .min_occurrences(3)
        .within_seconds(30)
        .emit_as("cascading_failure_detected")
        .with_property("priority", "high")
        .build()
    )
    _cep_engine.add_rule(cascading_pattern)

    overload_pattern = (
        PatternBuilder("multiple-overload")
        .named("Multiple Overload Detection")
        .matching_event("overload")
        .min_occurrences(5)
        .within_seconds(60)
        .emit_as("system_overload")
        .build()
    )
    _cep_engine.add_rule(overload_pattern)

    # Start CEP engine
    await _cep_engine.start()

    # Initialize WebSocket manager
    _ws_manager = WebSocketManager(max_connections=_settings.websocket.max_connections)

    # Initialize health checker
    _health_checker = HealthChecker(
        service_name="fcds-alarm-fusion",
        version="1.0.0",
    )

    # Register health checks
    async def check_processor() -> tuple[bool, str]:
        """Check if alarm processor is initialized."""
        if _processor is None:
            return False, "Alarm processor not initialized"
        return True, "Alarm processor ready"

    async def check_correlator() -> tuple[bool, str]:
        """Check if alarm correlator is initialized."""
        if _correlator is None:
            return False, "Alarm correlator not initialized"
        return True, "Alarm correlator ready"

    async def check_aggregator() -> tuple[bool, str]:
        """Check if alarm aggregator is initialized."""
        if _aggregator is None:
            return False, "Alarm aggregator not initialized"
        return True, "Alarm aggregator ready"

    async def check_cep() -> tuple[bool, str]:
        """Check if CEP engine is initialized."""
        if _cep_engine is None:
            return False, "CEP engine not initialized"
        return True, "CEP engine ready"

    _health_checker.add_check(
        "processor", check_processor, timeout=2.0, required_for_readiness=True
    )
    _health_checker.add_check(
        "correlator", check_correlator, timeout=2.0, required_for_readiness=True
    )
    _health_checker.add_check(
        "aggregator", check_aggregator, timeout=2.0, required_for_readiness=True
    )
    _health_checker.add_check("cep_engine", check_cep, timeout=2.0, required_for_readiness=True)

    print(f"FCDS Alarm Fusion Service started on {_settings.host}:{_settings.port}")

    yield

    # Cleanup
    print("Shutting down FCDS Alarm Fusion Service...")
    if _cep_engine:
        await _cep_engine.stop()
    _shutdown_event.set()


# Create FastAPI application
app = FastAPI(
    title="FCDS Alarm Fusion Service",
    description="Alarm aggregation, correlation, and CEP for Grid AutoPilot",
    version="1.0.0",
    lifespan=lifespan,
)

# Add CORS middleware - 安全性修复：从配置读取允许的 origins
_config = get_settings()
if _config.enable_cors:
    app.add_middleware(
        CORSMiddleware,
        allow_origins=_config.cors_allowed_origins,
        allow_credentials=_config.cors_allow_credentials,
        allow_methods=["*"],
        allow_headers=["*"],
    )

# Setup global error handlers
setup_fastapi_error_handlers(app)

# Setup FastAPI tracing
setup_fastapi_tracing(app, service_name="fcds-alarm-fusion")


# Health & Readiness Endpoints
@app.get("/health")
async def health_check() -> dict:
    """Detailed health check with all component statuses."""
    if _health_checker is None:
        raise ServiceUnavailableError("fcds-alarm-fusion", "Health checker not initialized")
    return _health_checker.health()


@app.get("/health/live")
async def liveness_check() -> dict:
    """Kubernetes liveness probe - is service running?"""
    if _health_checker is None:
        raise ServiceUnavailableError("fcds-alarm-fusion", "Health checker not initialized")
    return _health_checker.liveness()


@app.get("/health/ready")
async def readiness_check() -> dict:
    """Kubernetes readiness probe - is service ready for traffic?"""
    if _health_checker is None:
        raise ServiceUnavailableError("fcds-alarm-fusion", "Health checker not initialized")
    return _health_checker.readiness()


@app.get("/metrics", response_model=MetricsResponse)
async def get_metrics() -> MetricsResponse:
    """Get service metrics."""
    return MetricsResponse(
        processor=_processor.get_metrics() if _processor else {},
        correlator=_correlator.get_metrics() if _correlator else {},
        aggregator=_aggregator.get_metrics() if _aggregator else {},
        cep=_cep_engine.get_metrics() if _cep_engine else {},
        websocket=_ws_manager.get_metrics(),
    )


# Alarm Endpoints
@app.post("/v1/alarms", response_model=AlarmResponse)
async def receive_alarm(
    request: AlarmRequest,
    current_user: TokenData = Depends(get_current_user_with_org),
) -> AlarmResponse:
    """
    Receive and process a single alarm event.

    The alarm will be:
    1. Deduplicated against recent alarms
    2. Enriched with device information
    3. Correlated with other alarms
    4. Aggregated into groups if applicable
    5. Processed through CEP patterns
    6. Broadcast to WebSocket subscribers
    """
    add_span_attribute("user_id", current_user.user_id)
    add_span_attribute("organization_id", str(current_user.organization_id))

    if _processor is None:
        raise HTTPException(status_code=503, detail="Service not initialized")

    try:
        alarm = _convert_to_alarm_event(request)
        result = await _process_and_broadcast(alarm)

        return AlarmResponse(
            alarm_id=result.alarm.alarm_id,
            device_id=result.alarm.device_id,
            alarm_type=result.alarm.alarm_type.value,
            severity=result.alarm.severity.value,
            processing_status=result.alarm.processing_status.value,
            is_duplicate=result.alarm.is_duplicate,
            correlation_id=result.alarm.correlation_id,
            group_id=None,
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.post("/v1/alarms/batch", response_model=list[AlarmResponse])
async def receive_alarm_batch(
    request: AlarmBatchRequest,
    current_user: TokenData = Depends(get_current_user_with_org),
) -> list[AlarmResponse]:
    """
    Receive and process a batch of alarm events.
    """
    add_span_attribute("user_id", current_user.user_id)
    add_span_attribute("organization_id", str(current_user.organization_id))

    if _processor is None:
        raise HTTPException(status_code=503, detail="Service not initialized")

    responses = []
    for alarm_req in request.alarms:
        try:
            alarm = _convert_to_alarm_event(alarm_req)
            result = await _process_and_broadcast(alarm)
            responses.append(
                AlarmResponse(
                    alarm_id=result.alarm.alarm_id,
                    device_id=result.alarm.device_id,
                    alarm_type=result.alarm.alarm_type.value,
                    severity=result.alarm.severity.value,
                    processing_status=result.alarm.processing_status.value,
                    is_duplicate=result.alarm.is_duplicate,
                    correlation_id=result.alarm.correlation_id,
                    group_id=None,
                )
            )
        except ValueError as e:
            logger.warning(f"Batch alarm failed for device {alarm_req.device_id}: {e}")
            responses.append(
                AlarmResponse(
                    alarm_id=f"error-{alarm_req.device_id}",
                    device_id=alarm_req.device_id,
                    alarm_type=alarm_req.alarm_type,
                    severity=alarm_req.severity,
                    processing_status="error",
                    is_duplicate=False,
                )
            )

    return responses


# Correlation Endpoints
@app.post("/v1/correlate", response_model=CorrelationResponse)
async def correlate_alarms(
    request: CorrelationRequest,
    current_user: TokenData = Depends(get_current_user_with_org),
) -> CorrelationResponse:
    """
    Manually trigger correlation analysis for alarms.

    Returns correlation groups and root cause analysis.
    """
    add_span_attribute("user_id", current_user.user_id)
    add_span_attribute("organization_id", str(current_user.organization_id))

    if _correlator is None:
        raise HTTPException(status_code=503, detail="Service not initialized")

    start_time = datetime.now()

    # Get correlations from the correlator
    correlations: list[CorrelationResult] = []
    for alarm_id in request.alarm_ids:
        alarm_correlations = _correlator.get_correlations_for_alarm(alarm_id)
        for corr in alarm_correlations:
            if corr not in correlations:
                correlations.append(corr)

    processing_time = (datetime.now() - start_time).total_seconds() * 1000

    return CorrelationResponse(
        correlations=[c.model_dump() for c in correlations],
        total_alarms_analyzed=len(request.alarm_ids),
        processing_time_ms=processing_time,
    )


# Aggregation Endpoints
@app.get("/v1/aggregated", response_model=AggregatedAlarmsResponse)
async def get_aggregated_alarms(
    current_user: TokenData = Depends(get_current_user_with_org),
    min_count: int = Query(default=1, ge=1, description="Minimum alarm count"),
    include_inactive: bool = Query(default=False, description="Include inactive groups"),
    limit: int = Query(default=100, ge=1, le=1000, description="Maximum groups to return"),
) -> AggregatedAlarmsResponse:
    """
    Get aggregated alarm groups.

    Returns groups of alarms that have been aggregated based on
    configured grouping criteria.
    """
    add_span_attribute("user_id", current_user.user_id)
    add_span_attribute("organization_id", str(current_user.organization_id))

    if _aggregator is None:
        raise HTTPException(status_code=503, detail="Service not initialized")

    groups = _aggregator.get_aggregated_alarms(
        min_count=min_count,
        include_inactive=include_inactive,
    )[:limit]

    storm = _aggregator.get_current_storm()

    return AggregatedAlarmsResponse(
        groups=[g.model_dump() for g in groups],
        total_groups=len(groups),
        storm_status=storm.status.value if storm else "normal",
        storm_info=storm.model_dump() if storm else None,
    )


@app.get("/v1/aggregated/{group_id}")
async def get_alarm_group(
    group_id: str,
    current_user: TokenData = Depends(get_current_user_with_org),
) -> dict[str, Any]:
    """Get a specific alarm group by ID."""
    add_span_attribute("user_id", current_user.user_id)
    add_span_attribute("organization_id", str(current_user.organization_id))

    if _aggregator is None:
        raise HTTPException(status_code=503, detail="Service not initialized")

    group = _aggregator.get_group(group_id)
    if not group:
        raise HTTPException(status_code=404, detail=f"Group {group_id} not found")

    return group.model_dump()


# CEP Endpoints
@app.get("/v1/cep/patterns")
async def get_cep_patterns(
    current_user: TokenData = Depends(get_current_user_with_org),
) -> dict[str, Any]:
    """Get active CEP patterns."""
    add_span_attribute("user_id", current_user.user_id)
    add_span_attribute("organization_id", str(current_user.organization_id))

    if _cep_engine is None:
        raise HTTPException(status_code=503, detail="Service not initialized")

    patterns = _cep_engine.get_active_patterns()
    return {
        "patterns": [p.model_dump() for p in patterns],
        "total": len(patterns),
    }


@app.get("/v1/cep/matches")
async def get_cep_matches(
    current_user: TokenData = Depends(get_current_user_with_org),
    limit: int = Query(default=100, ge=1, le=1000),
) -> dict[str, Any]:
    """Get recent CEP pattern matches."""
    add_span_attribute("user_id", current_user.user_id)
    add_span_attribute("organization_id", str(current_user.organization_id))

    if _cep_engine is None:
        raise HTTPException(status_code=503, detail="Service not initialized")

    matches = _cep_engine.get_recent_matches(limit=limit)
    return {
        "matches": [m.model_dump() for m in matches],
        "total": len(matches),
    }


# WebSocket Endpoint
@app.websocket("/ws/alarms")
async def alarm_websocket(websocket: WebSocket) -> None:
    """
    WebSocket endpoint for real-time alarm streaming.

    Clients can subscribe to:
    - 'alarms': All processed alarms
    - 'patterns': CEP pattern matches
    - 'storms': Storm detection events
    - 'aggregated': Aggregated alarm groups

    Message format:
    {
        "type": "subscribe",
        "topics": ["alarms", "patterns"]
    }
    """
    # Accept connection
    accepted = await _ws_manager.connect(websocket)
    if not accepted:
        await websocket.close(code=1013, reason="Max connections reached")
        return

    # Default subscription
    await _ws_manager.subscribe(websocket, ["alarms"])

    try:
        # Send welcome message
        await websocket.send_json(
            {
                "type": "connected",
                "message": "Connected to FCDS Alarm Fusion Service",
                "timestamp": datetime.now().isoformat(),
            }
        )

        # Message handling loop
        while True:
            try:
                data = await websocket.receive_json()
                msg_type = data.get("type", "")

                if msg_type == "subscribe":
                    topics = data.get("topics", ["alarms"])
                    await _ws_manager.subscribe(websocket, topics)
                    await websocket.send_json(
                        {
                            "type": "subscribed",
                            "topics": topics,
                        }
                    )

                elif msg_type == "ping":
                    await websocket.send_json(
                        {
                            "type": "pong",
                            "timestamp": datetime.now().isoformat(),
                        }
                    )

            except json.JSONDecodeError:
                await websocket.send_json(
                    {
                        "type": "error",
                        "message": "Invalid JSON",
                    }
                )

    except WebSocketDisconnect:
        pass
    finally:
        _ws_manager.disconnect(websocket)


# Signal handlers
def handle_shutdown(signum: int, frame: Any) -> None:
    """Handle shutdown signals."""
    print(f"Received signal {signum}, initiating shutdown...")
    if _shutdown_event:
        _shutdown_event.set()


def main() -> None:
    """Main entry point."""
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
