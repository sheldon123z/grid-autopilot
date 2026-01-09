"""
Simulation domain models.
"""

from datetime import datetime
from enum import Enum
from typing import Any

from pydantic import BaseModel, Field

from .state import StateUpdate


class ScenarioType(str, Enum):
    """Types of simulation scenarios."""

    FAULT = "fault"
    OPERATION = "operation"
    LOAD_CHANGE = "load_change"
    CONTINGENCY = "contingency"
    CUSTOM = "custom"


class EventType(str, Enum):
    """Types of events that can occur in simulation."""

    FAULT = "fault"
    SWITCH_OPERATION = "switch_operation"
    LOAD_CHANGE = "load_change"
    GENERATION_CHANGE = "generation_change"
    MEASUREMENT_CHANGE = "measurement_change"


class ParameterType(str, Enum):
    """Types of scenario parameters."""

    STRING = "string"
    NUMBER = "number"
    BOOLEAN = "boolean"
    EQUIPMENT_ID = "equipment_id"
    TIMESTAMP = "timestamp"


class ScenarioParameter(BaseModel):
    """Parameter definition for a scenario template."""

    name: str
    type: ParameterType
    required: bool = False
    default_value: Any = None
    description: str = ""
    min_value: float | None = None
    max_value: float | None = None
    allowed_values: list[Any] | None = None


class ScenarioEvent(BaseModel):
    """Event definition within a scenario."""

    event_id: str
    timestamp_offset_ms: int = Field(
        ..., description="Milliseconds from simulation start"
    )
    event_type: EventType
    target_equipment: str = Field(..., description="Target equipment ID")
    parameters: dict[str, Any] = Field(default_factory=dict)
    description: str = ""


class ScenarioTemplate(BaseModel):
    """Template for a simulation scenario."""

    id: str
    name: str
    description: str = ""
    scenario_type: ScenarioType
    parameters: list[ScenarioParameter] = Field(default_factory=list)
    events: list[ScenarioEvent] = Field(default_factory=list)
    default_duration_seconds: int = Field(default=300)
    created_at: datetime = Field(default_factory=datetime.now)
    updated_at: datetime = Field(default_factory=datetime.now)

    class Config:
        from_attributes = True


class SimulationStatus(str, Enum):
    """Simulation execution status."""

    PENDING = "pending"
    RUNNING = "running"
    PAUSED = "paused"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class SimulationFrame(BaseModel):
    """Single frame of simulation data."""

    frame_index: int
    timestamp_ms: int = Field(..., description="Simulation time in milliseconds")
    state_updates: list[StateUpdate] = Field(default_factory=list)
    power_flow_result: dict[str, Any] | None = Field(
        None, description="Power flow result if enabled"
    )
    is_keyframe: bool = Field(
        default=False, description="True if this is a full state frame"
    )


class Simulation(BaseModel):
    """Running or completed simulation instance."""

    id: str
    scenario_id: str
    scene_id: str | None = None
    status: SimulationStatus = SimulationStatus.PENDING
    parameter_values: dict[str, Any] = Field(default_factory=dict)
    duration_ms: int = Field(..., description="Total simulation duration")
    current_time_ms: int = Field(default=0, description="Current simulation time")
    playback_speed: float = Field(default=1.0)
    frame_count: int = Field(default=0)
    include_power_flow: bool = Field(default=True)
    started_at: datetime | None = None
    completed_at: datetime | None = None
    error_message: str | None = None
    created_at: datetime = Field(default_factory=datetime.now)

    class Config:
        from_attributes = True


class SimulationStartRequest(BaseModel):
    """Request to start a new simulation."""

    scenario_id: str
    scene_id: str | None = None
    parameter_values: dict[str, Any] = Field(default_factory=dict)
    duration_seconds: int = Field(default=300, ge=1, le=3600)
    playback_speed: float = Field(default=1.0, ge=0.1, le=10.0)
    include_power_flow: bool = Field(default=True)


class SimulationControlAction(str, Enum):
    """Simulation control actions."""

    PLAY = "play"
    PAUSE = "pause"
    STOP = "stop"
    SEEK = "seek"
    SET_SPEED = "set_speed"


class SimulationControlRequest(BaseModel):
    """Request to control simulation playback."""

    action: SimulationControlAction
    seek_time_ms: int | None = None
    playback_speed: float | None = Field(None, ge=0.1, le=10.0)


class EventInjectionRequest(BaseModel):
    """Request to inject an event during simulation (what-if analysis)."""

    event_type: EventType
    target_equipment: str
    parameters: dict[str, Any] = Field(default_factory=dict)


class SimulationFramesResponse(BaseModel):
    """Response containing simulation frames."""

    simulation_id: str
    frames: list[SimulationFrame]
    start_frame: int
    end_frame: int
    total_frames: int


class SimulationListResponse(BaseModel):
    """Response for simulation list endpoint."""

    items: list[Simulation]
    total: int
