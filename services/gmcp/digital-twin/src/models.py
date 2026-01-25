"""
SQLAlchemy models for Digital Twin Service.

These models map to the database schema defined in database/schema.sql
and provide ORM functionality for database interactions.
"""

from uuid import uuid4

from geoalchemy2 import Geography
from sqlalchemy import (
    ARRAY,
    BigInteger,
    Boolean,
    CheckConstraint,
    Column,
    DateTime,
    Double,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

Base = declarative_base()


# ============================================================================
# ENUMS (matching database constraints)
# ============================================================================

EQUIPMENT_TYPES = [
    "substation",
    "transformer",
    "busbar",
    "breaker",
    "disconnector",
    "capacitor",
    "reactor",
    "line",
    "tower",
    "generator",
    "load",
    "meter",
    "sensor",
    "building",
    "fence",
    "marker",
]

SCENE_TYPES = ["substation", "region", "network", "equipment_detail", "custom"]
CAMERA_TYPES = ["perspective", "orthographic"]
BACKGROUND_TYPES = ["color", "gradient", "skybox", "environment_map"]

STATUS_VALUES = ["normal", "alarm", "warning", "fault", "maintenance", "offline", "unknown"]
HIGHLIGHT_STATES = ["none", "selected", "hovered", "alarm", "warning", "normal"]

SCENARIO_TYPES = [
    "fault_simulation",
    "switching_operation",
    "contingency_analysis",
    "load_transfer",
    "restoration",
    "training",
    "custom",
]
EXECUTION_STATUSES = ["pending", "running", "completed", "failed", "cancelled", "paused"]
RECORDING_TYPES = ["simulation", "incident_replay", "training", "analysis", "custom"]
ANNOTATION_TYPES = ["note", "label", "measurement", "issue", "marker", "arrow", "highlight"]


# ============================================================================
# 1. 3D ASSET MODELS
# ============================================================================


class AssetModel(Base):
    """3D model library - reusable 3D assets for equipment types."""

    __tablename__ = "asset_models"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    model_code = Column(String(100), unique=True, nullable=False, index=True)
    name = Column(String(255), nullable=False)
    equipment_type = Column(String(50), nullable=False)
    manufacturer = Column(String(100))
    model_version = Column(String(50), default="1.0")

    # 3D asset references
    geometry_url = Column(Text, nullable=False)
    texture_urls = Column(JSONB, default=list)
    lod_urls = Column(JSONB, default=dict)

    # Bounding box
    bbox_min_x = Column(Double)
    bbox_min_y = Column(Double)
    bbox_min_z = Column(Double)
    bbox_max_x = Column(Double)
    bbox_max_y = Column(Double)
    bbox_max_z = Column(Double)

    # Visual properties
    default_color = Column(String(20))
    transparency = Column(Float, default=1.0)

    # Metadata
    file_size_bytes = Column(BigInteger)
    polygon_count = Column(Integer)
    vertex_count = Column(Integer)
    material_count = Column(Integer)

    # Status and tags
    status = Column(String(20), default="active")
    tags = Column(ARRAY(String(50)), default=list)
    metadata = Column(JSONB, default=dict)

    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    created_by = Column(String(100))

    # Relationships
    instances = relationship("Equipment3DInstance", back_populates="asset_model")

    __table_args__ = (
        CheckConstraint(f"equipment_type IN {tuple(EQUIPMENT_TYPES)}", name="valid_equipment_type"),
        CheckConstraint("status IN ('active', 'deprecated', 'testing')", name="valid_status"),
        CheckConstraint("transparency >= 0 AND transparency <= 1", name="valid_transparency"),
    )

    def __repr__(self):
        return f"<AssetModel(code={self.model_code}, type={self.equipment_type})>"


# ============================================================================
# 2. EQUIPMENT-TO-3D MODEL MAPPING
# ============================================================================


class Equipment3DInstance(Base):
    """Maps physical equipment to 3D model instances in the scene."""

    __tablename__ = "equipment_3d_instances"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    equipment_id = Column(String(100), nullable=False, index=True)
    equipment_type = Column(String(50), nullable=False)
    asset_model_id = Column(
        UUID(as_uuid=True), ForeignKey("asset_models.id", ondelete="RESTRICT"), nullable=False
    )

    # 3D transformation
    position_x = Column(Double, nullable=False, default=0)
    position_y = Column(Double, nullable=False, default=0)
    position_z = Column(Double, nullable=False, default=0)
    rotation_x = Column(Double, nullable=False, default=0)
    rotation_y = Column(Double, nullable=False, default=0)
    rotation_z = Column(Double, nullable=False, default=0)
    scale_x = Column(Double, nullable=False, default=1.0)
    scale_y = Column(Double, nullable=False, default=1.0)
    scale_z = Column(Double, nullable=False, default=1.0)

    # Geographic coordinates
    geo_location = Column(Geography("POINT", srid=4326))
    geo_elevation = Column(Double)

    # Visual state
    override_color = Column(String(20))
    opacity = Column(Float, default=1.0)
    visible = Column(Boolean, default=True)
    highlight_state = Column(String(20), default="none")

    # Animation state
    animation_state = Column(String(50))
    animation_progress = Column(Float, default=0)

    # Hierarchy
    parent_instance_id = Column(
        UUID(as_uuid=True), ForeignKey("equipment_3d_instances.id", ondelete="CASCADE")
    )
    scene_id = Column(UUID(as_uuid=True), ForeignKey("scene_configurations.id"))

    # Metadata
    custom_properties = Column(JSONB, default=dict)

    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    # Relationships
    asset_model = relationship("AssetModel", back_populates="instances")
    scene = relationship("SceneConfiguration", back_populates="equipment_instances")
    parent = relationship("Equipment3DInstance", remote_side=[id], backref="children")

    __table_args__ = (
        UniqueConstraint("equipment_id", "scene_id", name="unique_equipment_scene"),
        CheckConstraint(
            f"highlight_state IN {tuple(HIGHLIGHT_STATES)}", name="valid_highlight_state"
        ),
        CheckConstraint("opacity >= 0 AND opacity <= 1", name="valid_opacity"),
        CheckConstraint(
            "animation_progress >= 0 AND animation_progress <= 1", name="valid_animation_progress"
        ),
        Index("idx_equipment_3d_equipment_id", "equipment_id"),
        Index("idx_equipment_3d_scene_id", "scene_id"),
        Index("idx_equipment_3d_parent", "parent_instance_id"),
    )

    def __repr__(self):
        return f"<Equipment3DInstance(equipment_id={self.equipment_id}, scene_id={self.scene_id})>"


# ============================================================================
# 3. SCENE CONFIGURATIONS
# ============================================================================


class SceneConfiguration(Base):
    """3D scene configurations (different views of the grid)."""

    __tablename__ = "scene_configurations"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    name = Column(String(255), nullable=False)
    description = Column(Text)
    scene_type = Column(String(50), default="substation")

    # Scope
    substation_ids = Column(ARRAY(String(100)), default=list)
    region = Column(String(100))
    voltage_levels = Column(ARRAY(String(20)), default=list)

    # Camera configuration
    camera_type = Column(String(20), default="perspective")
    camera_position_x = Column(Double, default=0)
    camera_position_y = Column(Double, default=0)
    camera_position_z = Column(Double, default=100)
    camera_target_x = Column(Double, default=0)
    camera_target_y = Column(Double, default=0)
    camera_target_z = Column(Double, default=0)
    camera_fov = Column(Float, default=60)
    camera_near = Column(Float, default=0.1)
    camera_far = Column(Float, default=10000)

    # Lighting
    ambient_light_color = Column(String(20), default="#ffffff")
    ambient_light_intensity = Column(Float, default=0.5)
    directional_lights = Column(JSONB, default=list)

    # Environment
    background_color = Column(String(20), default="#87CEEB")
    background_type = Column(String(20), default="color")
    background_url = Column(Text)

    # Grid and helpers
    show_grid = Column(Boolean, default=True)
    grid_size = Column(Float, default=100)
    grid_divisions = Column(Integer, default=10)
    show_axes = Column(Boolean, default=False)

    # Rendering settings
    antialiasing = Column(Boolean, default=True)
    shadows = Column(Boolean, default=True)
    shadow_map_size = Column(Integer, default=2048)
    lod_enabled = Column(Boolean, default=True)
    lod_distances = Column(JSONB, default=[50, 100, 200])

    # Status
    is_default = Column(Boolean, default=False)
    is_public = Column(Boolean, default=True)
    owner_id = Column(String(100))

    # Metadata
    thumbnail_url = Column(Text)
    tags = Column(ARRAY(String(50)), default=list)
    metadata = Column(JSONB, default=dict)

    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    # Relationships
    equipment_instances = relationship("Equipment3DInstance", back_populates="scene")
    viewpoints = relationship(
        "SceneViewpoint", back_populates="scene", cascade="all, delete-orphan"
    )

    __table_args__ = (
        CheckConstraint(f"scene_type IN {tuple(SCENE_TYPES)}", name="valid_scene_type"),
        CheckConstraint(f"camera_type IN {tuple(CAMERA_TYPES)}", name="valid_camera_type"),
        CheckConstraint(
            f"background_type IN {tuple(BACKGROUND_TYPES)}", name="valid_background_type"
        ),
    )

    def __repr__(self):
        return f"<SceneConfiguration(name={self.name}, type={self.scene_type})>"


class SceneViewpoint(Base):
    """Predefined viewpoints/bookmarks for a scene."""

    __tablename__ = "scene_viewpoints"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    scene_id = Column(
        UUID(as_uuid=True),
        ForeignKey("scene_configurations.id", ondelete="CASCADE"),
        nullable=False,
    )
    name = Column(String(255), nullable=False)
    description = Column(Text)

    # Camera position
    camera_position_x = Column(Double, nullable=False)
    camera_position_y = Column(Double, nullable=False)
    camera_position_z = Column(Double, nullable=False)
    camera_target_x = Column(Double, nullable=False)
    camera_target_y = Column(Double, nullable=False)
    camera_target_z = Column(Double, nullable=False)
    camera_fov = Column(Float, default=60)

    # Display
    display_order = Column(Integer, default=0)
    thumbnail_url = Column(Text)

    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    # Relationships
    scene = relationship("SceneConfiguration", back_populates="viewpoints")

    __table_args__ = (Index("idx_viewpoints_scene", "scene_id", "display_order"),)

    def __repr__(self):
        return f"<SceneViewpoint(name={self.name}, scene_id={self.scene_id})>"


# ============================================================================
# 4. REAL-TIME STATE SNAPSHOTS
# ============================================================================


class RealtimeStateSnapshot(Base):
    """Aggregated real-time state for visualization (updated frequently)."""

    __tablename__ = "realtime_state_snapshots"

    equipment_id = Column(String(100), primary_key=True)
    equipment_type = Column(String(50), nullable=False)

    # Operational state
    status = Column(String(20), default="unknown")
    switch_position = Column(String(20))
    is_energized = Column(Boolean, default=False)

    # Measurements
    voltage_kv = Column(Double)
    current_a = Column(Double)
    active_power_mw = Column(Double)
    reactive_power_mvar = Column(Double)
    temperature_c = Column(Double)
    load_percent = Column(Double)

    # Alarms
    active_alarms_count = Column(Integer, default=0)
    highest_alarm_severity = Column(String(20))
    alarm_ids = Column(ARRAY(String(100)), default=list)

    # Visual representation
    color_code = Column(String(20))
    blink_enabled = Column(Boolean, default=False)
    animation_state = Column(String(50))

    # Quality
    data_quality = Column(String(20), default="unknown")
    last_updated = Column(DateTime(timezone=True), server_default=func.now())
    update_source = Column(String(100))

    # Topology
    island_id = Column(String(100))

    # Metadata
    metadata = Column(JSONB, default=dict)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    __table_args__ = (
        CheckConstraint(f"status IN {tuple(STATUS_VALUES)}", name="valid_status"),
        CheckConstraint(
            "data_quality IN ('good', 'uncertain', 'bad', 'unknown')", name="valid_data_quality"
        ),
        Index("idx_realtime_state_status", "status"),
        Index("idx_realtime_state_updated", "last_updated"),
    )

    def __repr__(self):
        return f"<RealtimeStateSnapshot(equipment_id={self.equipment_id}, status={self.status})>"


class StateHistory(Base):
    """Historical state snapshots (for playback and analysis)."""

    __tablename__ = "state_history"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    snapshot_time = Column(DateTime(timezone=True), nullable=False, index=True)
    snapshot_type = Column(String(50), default="periodic")

    # Snapshot data
    equipment_states = Column(JSONB, nullable=False)
    topology_version = Column(String(50))

    # Statistics
    total_equipment = Column(Integer)
    energized_equipment = Column(Integer)
    alarm_count = Column(Integer)

    # Trigger
    trigger_event_id = Column(String(100))
    trigger_event_type = Column(String(50))

    # Metadata
    description = Column(Text)
    tags = Column(ARRAY(String(50)), default=list)
    metadata = Column(JSONB, default=dict)

    created_at = Column(DateTime(timezone=True), server_default=func.now())
    created_by = Column(String(100))

    __table_args__ = (
        CheckConstraint(
            "snapshot_type IN ('periodic', 'event_triggered', 'manual', 'simulation')",
            name="valid_snapshot_type",
        ),
        Index("idx_state_history_time", "snapshot_time"),
        Index("idx_state_history_type", "snapshot_type"),
    )

    def __repr__(self):
        return f"<StateHistory(snapshot_time={self.snapshot_time}, type={self.snapshot_type})>"


# ============================================================================
# 5. SIMULATION SCENARIOS AND RECORDINGS
# ============================================================================


class SimulationScenario(Base):
    """Simulation scenario definitions."""

    __tablename__ = "simulation_scenarios"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    name = Column(String(255), nullable=False)
    description = Column(Text)
    scenario_type = Column(String(50), nullable=False)

    # Initial state
    initial_state_snapshot_id = Column(UUID(as_uuid=True), ForeignKey("state_history.id"))
    base_topology_version = Column(String(50))

    # Configuration
    affected_equipment = Column(ARRAY(String(100)), default=list)
    operation_sequence = Column(JSONB, nullable=False)

    # Time settings
    simulation_duration_seconds = Column(Integer)
    time_scale = Column(Float, default=1.0)

    # Integration
    power_flow_enabled = Column(Boolean, default=True)
    risk_check_enabled = Column(Boolean, default=True)
    alarm_simulation_enabled = Column(Boolean, default=True)

    # Expected outcomes
    expected_results = Column(JSONB, default=dict)
    success_criteria = Column(JSONB, default=dict)

    # Status
    status = Column(String(20), default="draft")
    validation_status = Column(String(20))
    validation_errors = Column(Text)

    # Categorization
    category = Column(String(50))
    difficulty_level = Column(String(20))
    tags = Column(ARRAY(String(50)), default=list)

    # Ownership
    created_by = Column(String(100))
    owner_team = Column(String(100))
    is_public = Column(Boolean, default=False)

    # Metadata
    thumbnail_url = Column(Text)
    metadata = Column(JSONB, default=dict)

    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    # Relationships
    executions = relationship(
        "SimulationExecution", back_populates="scenario", cascade="all, delete-orphan"
    )

    __table_args__ = (
        CheckConstraint(f"scenario_type IN {tuple(SCENARIO_TYPES)}", name="valid_scenario_type"),
        CheckConstraint(
            "status IN ('draft', 'validated', 'active', 'archived', 'deprecated')",
            name="valid_status",
        ),
        CheckConstraint(
            "difficulty_level IN ('basic', 'intermediate', 'advanced', 'expert')",
            name="valid_difficulty_level",
        ),
    )

    def __repr__(self):
        return f"<SimulationScenario(name={self.name}, type={self.scenario_type})>"


class SimulationExecution(Base):
    """Simulation execution records (instances of scenario runs)."""

    __tablename__ = "simulation_executions"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    scenario_id = Column(
        UUID(as_uuid=True),
        ForeignKey("simulation_scenarios.id", ondelete="CASCADE"),
        nullable=False,
    )
    execution_name = Column(String(255))

    # Timing
    started_at = Column(DateTime(timezone=True), nullable=False)
    completed_at = Column(DateTime(timezone=True))
    duration_seconds = Column(Float)

    # Status
    status = Column(String(20), default="running")
    progress_percent = Column(Float, default=0)

    # Results
    outcome = Column(String(20))
    success_criteria_met = Column(Boolean)
    result_summary = Column(JSONB, default=dict)

    # Recording
    recording_enabled = Column(Boolean, default=True)
    recording_id = Column(UUID(as_uuid=True))

    # Performance
    fps_average = Column(Float)
    computation_time_ms = Column(Float)

    # Error handling
    error_message = Column(Text)
    error_stack = Column(Text)

    # User context
    executed_by = Column(String(100))
    execution_mode = Column(String(20), default="interactive")

    # Metadata
    metadata = Column(JSONB, default=dict)

    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    # Relationships
    scenario = relationship("SimulationScenario", back_populates="executions")
    recording = relationship("SimulationRecording", back_populates="execution", uselist=False)

    __table_args__ = (
        CheckConstraint(f"status IN {tuple(EXECUTION_STATUSES)}", name="valid_status"),
        CheckConstraint(
            "outcome IN ('success', 'failure', 'partial', 'unknown')", name="valid_outcome"
        ),
        CheckConstraint(
            "execution_mode IN ('interactive', 'batch', 'automated', 'api')",
            name="valid_execution_mode",
        ),
        CheckConstraint(
            "progress_percent >= 0 AND progress_percent <= 100", name="valid_progress_percent"
        ),
    )

    def __repr__(self):
        return f"<SimulationExecution(scenario_id={self.scenario_id}, status={self.status})>"


class SimulationRecording(Base):
    """Simulation recordings (for playback and incident replay)."""

    __tablename__ = "simulation_recordings"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    execution_id = Column(
        UUID(as_uuid=True), ForeignKey("simulation_executions.id", ondelete="CASCADE")
    )
    name = Column(String(255), nullable=False)
    description = Column(Text)

    # Recording metadata
    recording_type = Column(String(50), default="simulation")
    duration_seconds = Column(Float, nullable=False)
    start_timestamp = Column(DateTime(timezone=True), nullable=False)
    end_timestamp = Column(DateTime(timezone=True), nullable=False)

    # Recording data
    keyframe_count = Column(Integer, default=0)
    storage_url = Column(Text)
    storage_format = Column(String(20), default="jsonl")
    storage_size_bytes = Column(BigInteger)

    # Playback settings
    playback_speed = Column(Float, default=1.0)
    loop_enabled = Column(Boolean, default=False)
    auto_play = Column(Boolean, default=False)

    # Camera recording
    camera_path_recorded = Column(Boolean, default=False)
    camera_keyframes = Column(JSONB, default=list)

    # Event markers
    event_markers = Column(JSONB, default=list)

    # Quality
    compression_ratio = Column(Float)
    quality_level = Column(String(20), default="high")

    # Access control
    is_public = Column(Boolean, default=False)
    owner_id = Column(String(100))
    shared_with = Column(ARRAY(String(100)), default=list)

    # Metadata
    thumbnail_url = Column(Text)
    preview_url = Column(Text)
    tags = Column(ARRAY(String(50)), default=list)
    metadata = Column(JSONB, default=dict)

    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    # Relationships
    execution = relationship("SimulationExecution", back_populates="recording")
    keyframes = relationship(
        "RecordingKeyframe", back_populates="recording", cascade="all, delete-orphan"
    )

    __table_args__ = (
        CheckConstraint(f"recording_type IN {tuple(RECORDING_TYPES)}", name="valid_recording_type"),
        CheckConstraint(
            "storage_format IN ('jsonl', 'parquet', 'binary', 'compressed')",
            name="valid_storage_format",
        ),
        CheckConstraint(
            "quality_level IN ('low', 'medium', 'high', 'lossless')", name="valid_quality_level"
        ),
    )

    def __repr__(self):
        return f"<SimulationRecording(name={self.name}, duration={self.duration_seconds}s)>"


class RecordingKeyframe(Base):
    """Recording keyframes (time-series data points)."""

    __tablename__ = "recording_keyframes"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    recording_id = Column(
        UUID(as_uuid=True),
        ForeignKey("simulation_recordings.id", ondelete="CASCADE"),
        nullable=False,
    )

    # Time information
    time_offset_seconds = Column(Float, nullable=False)
    frame_number = Column(Integer)

    # State data
    equipment_states = Column(JSONB, nullable=False)
    camera_state = Column(JSONB)

    # Events
    events = Column(JSONB, default=list)

    # Keyframe type
    is_major_keyframe = Column(Boolean, default=False)

    created_at = Column(DateTime(timezone=True), server_default=func.now())

    # Relationships
    recording = relationship("SimulationRecording", back_populates="keyframes")

    __table_args__ = (
        Index("idx_keyframes_recording", "recording_id", "time_offset_seconds"),
        Index("idx_keyframes_frame", "recording_id", "frame_number"),
    )

    def __repr__(self):
        return f"<RecordingKeyframe(recording_id={self.recording_id}, time={self.time_offset_seconds}s)>"


# ============================================================================
# 6. POWER FLOW AND ANALYSIS INTEGRATION
# ============================================================================


class PowerFlowResult(Base):
    """Power flow analysis results (for visualization overlay)."""

    __tablename__ = "power_flow_results"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    analysis_id = Column(String(100), nullable=False, index=True)
    analysis_timestamp = Column(DateTime(timezone=True), nullable=False, index=True)
    analysis_type = Column(String(50), default="steady_state")

    # Scope
    scenario_id = Column(UUID(as_uuid=True), ForeignKey("simulation_scenarios.id"))
    topology_version = Column(String(50))

    # Status
    status = Column(String(20), default="completed")
    convergence_status = Column(String(20))
    iterations = Column(Integer)

    # Results
    equipment_results = Column(JSONB, nullable=False)

    # System metrics
    total_generation_mw = Column(Double)
    total_load_mw = Column(Double)
    total_losses_mw = Column(Double)

    # Violations
    voltage_violations = Column(Integer, default=0)
    current_violations = Column(Integer, default=0)
    power_violations = Column(Integer, default=0)
    violation_details = Column(JSONB, default=list)

    # Metadata
    computation_time_ms = Column(Float)
    metadata = Column(JSONB, default=dict)

    created_at = Column(DateTime(timezone=True), server_default=func.now())

    __table_args__ = (
        CheckConstraint(
            "analysis_type IN ('steady_state', 'dynamic', 'short_circuit', 'harmonic', 'stability')",
            name="valid_analysis_type",
        ),
        CheckConstraint(
            "status IN ('pending', 'running', 'completed', 'failed', 'partial')",
            name="valid_status",
        ),
    )

    def __repr__(self):
        return f"<PowerFlowResult(analysis_id={self.analysis_id}, type={self.analysis_type})>"


# ============================================================================
# 7. USER INTERACTIONS AND ANNOTATIONS
# ============================================================================


class EquipmentAnnotation(Base):
    """User annotations on 3D equipment (notes, labels, markers)."""

    __tablename__ = "equipment_annotations"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    equipment_id = Column(String(100), nullable=False, index=True)
    scene_id = Column(UUID(as_uuid=True), ForeignKey("scene_configurations.id"))

    # Annotation type
    annotation_type = Column(String(50), default="note")

    # Content
    title = Column(String(255))
    content = Column(Text)

    # 3D position
    position_x = Column(Double)
    position_y = Column(Double)
    position_z = Column(Double)

    # Visual properties
    color = Column(String(20), default="#FFA500")
    icon = Column(String(50))
    font_size = Column(Integer, default=14)

    # Visibility
    visible = Column(Boolean, default=True)
    always_on_top = Column(Boolean, default=False)

    # User context
    created_by = Column(String(100))
    assigned_to = Column(String(100))

    # Status
    status = Column(String(20), default="active")
    priority = Column(String(20))

    # Metadata
    tags = Column(ARRAY(String(50)), default=list)
    metadata = Column(JSONB, default=dict)

    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    __table_args__ = (
        CheckConstraint(
            f"annotation_type IN {tuple(ANNOTATION_TYPES)}", name="valid_annotation_type"
        ),
        CheckConstraint(
            "status IN ('active', 'resolved', 'archived', 'deleted')", name="valid_status"
        ),
        CheckConstraint("priority IN ('low', 'medium', 'high', 'critical')", name="valid_priority"),
    )

    def __repr__(self):
        return (
            f"<EquipmentAnnotation(equipment_id={self.equipment_id}, type={self.annotation_type})>"
        )
