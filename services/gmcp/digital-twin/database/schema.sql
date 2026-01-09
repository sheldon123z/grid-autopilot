-- ============================================================================
-- Digital Twin Service - Database Schema
-- ============================================================================
-- Purpose: 3D visualization, real-time state mapping, simulation and playback
-- Database: PostgreSQL 14+
-- Extensions: PostGIS (for spatial data), pgcrypto (UUID generation)
-- ============================================================================

-- Enable required extensions
CREATE EXTENSION IF NOT EXISTS "pgcrypto";
CREATE EXTENSION IF NOT EXISTS "postgis";

-- ============================================================================
-- 1. 3D ASSET MODELS
-- ============================================================================

-- 3D model library (reusable 3D assets for equipment types)
CREATE TABLE IF NOT EXISTS asset_models (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    model_code VARCHAR(100) NOT NULL UNIQUE,  -- e.g., "TRANSFORMER_220KV_TYPE_A"
    name VARCHAR(255) NOT NULL,
    equipment_type VARCHAR(50) NOT NULL,  -- transformer, breaker, busbar, etc.
    manufacturer VARCHAR(100),
    model_version VARCHAR(50) DEFAULT '1.0',

    -- 3D asset references (stored in object storage, paths stored here)
    geometry_url TEXT NOT NULL,  -- Path to 3D geometry file (GLB/GLTF)
    texture_urls JSONB DEFAULT '[]'::jsonb,  -- Array of texture file paths
    lod_urls JSONB DEFAULT '{}'::jsonb,  -- Level of Detail models: {lod0: url, lod1: url, ...}

    -- Bounding box for collision detection and culling
    bbox_min_x DOUBLE PRECISION,
    bbox_min_y DOUBLE PRECISION,
    bbox_min_z DOUBLE PRECISION,
    bbox_max_x DOUBLE PRECISION,
    bbox_max_y DOUBLE PRECISION,
    bbox_max_z DOUBLE PRECISION,

    -- Visual properties
    default_color VARCHAR(20),  -- Hex color code
    transparency REAL DEFAULT 1.0 CHECK (transparency >= 0 AND transparency <= 1),

    -- Metadata
    file_size_bytes BIGINT,
    polygon_count INTEGER,
    vertex_count INTEGER,
    material_count INTEGER,

    -- Status and tags
    status VARCHAR(20) DEFAULT 'active' CHECK (status IN ('active', 'deprecated', 'testing')),
    tags VARCHAR(50)[] DEFAULT '{}',
    metadata JSONB DEFAULT '{}'::jsonb,

    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    created_by VARCHAR(100),

    -- Constraints
    CONSTRAINT valid_equipment_type CHECK (
        equipment_type IN (
            'substation', 'transformer', 'busbar', 'breaker', 'disconnector',
            'capacitor', 'reactor', 'line', 'tower', 'generator', 'load',
            'meter', 'sensor', 'building', 'fence', 'marker'
        )
    )
);

-- Indexes for asset_models
CREATE INDEX IF NOT EXISTS idx_asset_models_equipment_type ON asset_models(equipment_type);
CREATE INDEX IF NOT EXISTS idx_asset_models_status ON asset_models(status);
CREATE INDEX IF NOT EXISTS idx_asset_models_tags ON asset_models USING GIN(tags);


-- ============================================================================
-- 2. EQUIPMENT-TO-3D MODEL MAPPING
-- ============================================================================

-- Maps physical equipment to 3D model instances in the scene
CREATE TABLE IF NOT EXISTS equipment_3d_instances (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    equipment_id VARCHAR(100) NOT NULL,  -- References equipment.id from topology service
    equipment_type VARCHAR(50) NOT NULL,
    asset_model_id UUID NOT NULL REFERENCES asset_models(id) ON DELETE RESTRICT,

    -- 3D transformation (position, rotation, scale)
    position_x DOUBLE PRECISION NOT NULL DEFAULT 0,
    position_y DOUBLE PRECISION NOT NULL DEFAULT 0,
    position_z DOUBLE PRECISION NOT NULL DEFAULT 0,
    rotation_x DOUBLE PRECISION NOT NULL DEFAULT 0,  -- Euler angles in degrees
    rotation_y DOUBLE PRECISION NOT NULL DEFAULT 0,
    rotation_z DOUBLE PRECISION NOT NULL DEFAULT 0,
    scale_x DOUBLE PRECISION NOT NULL DEFAULT 1.0,
    scale_y DOUBLE PRECISION NOT NULL DEFAULT 1.0,
    scale_z DOUBLE PRECISION NOT NULL DEFAULT 1.0,

    -- Geographic coordinates (for GIS integration)
    geo_location GEOGRAPHY(POINT, 4326),  -- PostGIS geography type (WGS84)
    geo_elevation DOUBLE PRECISION,

    -- Visual state
    override_color VARCHAR(20),  -- Override default color if needed
    opacity REAL DEFAULT 1.0 CHECK (opacity >= 0 AND opacity <= 1),
    visible BOOLEAN DEFAULT true,
    highlight_state VARCHAR(20) DEFAULT 'none' CHECK (
        highlight_state IN ('none', 'selected', 'hovered', 'alarm', 'warning', 'normal')
    ),

    -- Animation state
    animation_state VARCHAR(50),  -- Current animation name (e.g., "breaker_opening")
    animation_progress REAL DEFAULT 0 CHECK (animation_progress >= 0 AND animation_progress <= 1),

    -- Parent-child hierarchy (for complex equipment assemblies)
    parent_instance_id UUID REFERENCES equipment_3d_instances(id) ON DELETE CASCADE,
    scene_id UUID,  -- References scene_configurations.id

    -- Metadata
    custom_properties JSONB DEFAULT '{}'::jsonb,

    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),

    -- Ensure one instance per equipment per scene
    CONSTRAINT unique_equipment_scene UNIQUE (equipment_id, scene_id)
);

-- Indexes for equipment_3d_instances
CREATE INDEX IF NOT EXISTS idx_equipment_3d_equipment_id ON equipment_3d_instances(equipment_id);
CREATE INDEX IF NOT EXISTS idx_equipment_3d_scene_id ON equipment_3d_instances(scene_id);
CREATE INDEX IF NOT EXISTS idx_equipment_3d_parent ON equipment_3d_instances(parent_instance_id);
CREATE INDEX IF NOT EXISTS idx_equipment_3d_geo_location ON equipment_3d_instances USING GIST(geo_location);
CREATE INDEX IF NOT EXISTS idx_equipment_3d_highlight ON equipment_3d_instances(highlight_state) WHERE highlight_state != 'none';


-- ============================================================================
-- 3. SCENE CONFIGURATIONS
-- ============================================================================

-- 3D scene configurations (different views of the grid)
CREATE TABLE IF NOT EXISTS scene_configurations (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name VARCHAR(255) NOT NULL,
    description TEXT,
    scene_type VARCHAR(50) DEFAULT 'substation' CHECK (
        scene_type IN ('substation', 'region', 'network', 'equipment_detail', 'custom')
    ),

    -- Scope of the scene
    substation_ids VARCHAR(100)[] DEFAULT '{}',  -- Equipment in these substations
    region VARCHAR(100),
    voltage_levels VARCHAR(20)[] DEFAULT '{}',

    -- Camera configuration
    camera_type VARCHAR(20) DEFAULT 'perspective' CHECK (camera_type IN ('perspective', 'orthographic')),
    camera_position_x DOUBLE PRECISION DEFAULT 0,
    camera_position_y DOUBLE PRECISION DEFAULT 0,
    camera_position_z DOUBLE PRECISION DEFAULT 100,
    camera_target_x DOUBLE PRECISION DEFAULT 0,
    camera_target_y DOUBLE PRECISION DEFAULT 0,
    camera_target_z DOUBLE PRECISION DEFAULT 0,
    camera_fov REAL DEFAULT 60,  -- Field of view in degrees
    camera_near REAL DEFAULT 0.1,
    camera_far REAL DEFAULT 10000,

    -- Lighting configuration
    ambient_light_color VARCHAR(20) DEFAULT '#ffffff',
    ambient_light_intensity REAL DEFAULT 0.5,
    directional_lights JSONB DEFAULT '[]'::jsonb,  -- Array of directional light configs

    -- Environment
    background_color VARCHAR(20) DEFAULT '#87CEEB',  -- Sky blue
    background_type VARCHAR(20) DEFAULT 'color' CHECK (
        background_type IN ('color', 'gradient', 'skybox', 'environment_map')
    ),
    background_url TEXT,  -- For skybox/environment map

    -- Grid and helpers
    show_grid BOOLEAN DEFAULT true,
    grid_size REAL DEFAULT 100,
    grid_divisions INTEGER DEFAULT 10,
    show_axes BOOLEAN DEFAULT false,

    -- Rendering settings
    antialiasing BOOLEAN DEFAULT true,
    shadows BOOLEAN DEFAULT true,
    shadow_map_size INTEGER DEFAULT 2048,
    lod_enabled BOOLEAN DEFAULT true,
    lod_distances JSONB DEFAULT '[50, 100, 200]'::jsonb,  -- Distance thresholds for LOD

    -- Status
    is_default BOOLEAN DEFAULT false,
    is_public BOOLEAN DEFAULT true,
    owner_id VARCHAR(100),

    -- Metadata
    thumbnail_url TEXT,
    tags VARCHAR(50)[] DEFAULT '{}',
    metadata JSONB DEFAULT '{}'::jsonb,

    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Indexes for scene_configurations
CREATE INDEX IF NOT EXISTS idx_scenes_type ON scene_configurations(scene_type);
CREATE INDEX IF NOT EXISTS idx_scenes_default ON scene_configurations(is_default) WHERE is_default = true;
CREATE INDEX IF NOT EXISTS idx_scenes_owner ON scene_configurations(owner_id);
CREATE INDEX IF NOT EXISTS idx_scenes_substation_ids ON scene_configurations USING GIN(substation_ids);


-- Predefined viewpoints/bookmarks for a scene
CREATE TABLE IF NOT EXISTS scene_viewpoints (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    scene_id UUID NOT NULL REFERENCES scene_configurations(id) ON DELETE CASCADE,
    name VARCHAR(255) NOT NULL,
    description TEXT,

    -- Camera position for this viewpoint
    camera_position_x DOUBLE PRECISION NOT NULL,
    camera_position_y DOUBLE PRECISION NOT NULL,
    camera_position_z DOUBLE PRECISION NOT NULL,
    camera_target_x DOUBLE PRECISION NOT NULL,
    camera_target_y DOUBLE PRECISION NOT NULL,
    camera_target_z DOUBLE PRECISION NOT NULL,
    camera_fov REAL DEFAULT 60,

    -- Display order
    display_order INTEGER DEFAULT 0,

    -- Metadata
    thumbnail_url TEXT,

    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_viewpoints_scene ON scene_viewpoints(scene_id, display_order);


-- ============================================================================
-- 4. REAL-TIME STATE SNAPSHOTS
-- ============================================================================

-- Aggregated real-time state for visualization (updated frequently)
CREATE TABLE IF NOT EXISTS realtime_state_snapshots (
    equipment_id VARCHAR(100) PRIMARY KEY,  -- One row per equipment
    equipment_type VARCHAR(50) NOT NULL,

    -- Current operational state
    status VARCHAR(20) DEFAULT 'unknown' CHECK (
        status IN ('normal', 'alarm', 'warning', 'fault', 'maintenance', 'offline', 'unknown')
    ),
    switch_position VARCHAR(20),  -- For switches: open/closed/unknown
    is_energized BOOLEAN DEFAULT false,

    -- Latest measurements (denormalized for performance)
    voltage_kv DOUBLE PRECISION,
    current_a DOUBLE PRECISION,
    active_power_mw DOUBLE PRECISION,
    reactive_power_mvar DOUBLE PRECISION,
    temperature_c DOUBLE PRECISION,
    load_percent DOUBLE PRECISION,

    -- Alarm summary
    active_alarms_count INTEGER DEFAULT 0,
    highest_alarm_severity VARCHAR(20),  -- critical, major, minor, warning, info
    alarm_ids VARCHAR(100)[] DEFAULT '{}',

    -- Visual representation
    color_code VARCHAR(20),  -- Computed color based on state
    blink_enabled BOOLEAN DEFAULT false,  -- For alarm states
    animation_state VARCHAR(50),

    -- Quality indicators
    data_quality VARCHAR(20) DEFAULT 'unknown' CHECK (
        data_quality IN ('good', 'uncertain', 'bad', 'unknown')
    ),
    last_updated TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    update_source VARCHAR(100),  -- Which service last updated this

    -- Topology state
    island_id VARCHAR(100),

    -- Metadata
    metadata JSONB DEFAULT '{}'::jsonb,

    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Indexes for realtime_state_snapshots
CREATE INDEX IF NOT EXISTS idx_realtime_state_status ON realtime_state_snapshots(status);
CREATE INDEX IF NOT EXISTS idx_realtime_state_updated ON realtime_state_snapshots(last_updated);
CREATE INDEX IF NOT EXISTS idx_realtime_state_alarms ON realtime_state_snapshots(active_alarms_count) WHERE active_alarms_count > 0;


-- Historical state snapshots (for playback and analysis)
CREATE TABLE IF NOT EXISTS state_history (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    snapshot_time TIMESTAMP WITH TIME ZONE NOT NULL,
    snapshot_type VARCHAR(50) DEFAULT 'periodic' CHECK (
        snapshot_type IN ('periodic', 'event_triggered', 'manual', 'simulation')
    ),

    -- Snapshot data (all equipment states at this time)
    equipment_states JSONB NOT NULL,  -- Array of equipment state objects
    topology_version VARCHAR(50),

    -- Summary statistics
    total_equipment INTEGER,
    energized_equipment INTEGER,
    alarm_count INTEGER,

    -- Trigger information (if event_triggered)
    trigger_event_id VARCHAR(100),
    trigger_event_type VARCHAR(50),

    -- Metadata
    description TEXT,
    tags VARCHAR(50)[] DEFAULT '{}',
    metadata JSONB DEFAULT '{}'::jsonb,

    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    created_by VARCHAR(100)
);

-- Indexes for state_history (time-series partitioning recommended for production)
CREATE INDEX IF NOT EXISTS idx_state_history_time ON state_history(snapshot_time DESC);
CREATE INDEX IF NOT EXISTS idx_state_history_type ON state_history(snapshot_type);
CREATE INDEX IF NOT EXISTS idx_state_history_trigger ON state_history(trigger_event_id) WHERE trigger_event_id IS NOT NULL;


-- ============================================================================
-- 5. SIMULATION SCENARIOS AND RECORDINGS
-- ============================================================================

-- Simulation scenario definitions
CREATE TABLE IF NOT EXISTS simulation_scenarios (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name VARCHAR(255) NOT NULL,
    description TEXT,
    scenario_type VARCHAR(50) NOT NULL CHECK (
        scenario_type IN (
            'fault_simulation',      -- Fault scenarios
            'switching_operation',   -- Planned switching sequences
            'contingency_analysis',  -- N-1, N-2 contingency
            'load_transfer',         -- Load transfer operations
            'restoration',           -- System restoration after blackout
            'training',              -- Training scenarios
            'custom'
        )
    ),

    -- Initial state
    initial_state_snapshot_id UUID REFERENCES state_history(id),
    base_topology_version VARCHAR(50),

    -- Scenario configuration
    affected_equipment VARCHAR(100)[] DEFAULT '{}',  -- Equipment involved
    operation_sequence JSONB NOT NULL,  -- Array of operations to perform

    -- Time settings
    simulation_duration_seconds INTEGER,
    time_scale REAL DEFAULT 1.0,  -- 1.0 = real-time, >1 = fast-forward

    -- Integration with other services
    power_flow_enabled BOOLEAN DEFAULT true,
    risk_check_enabled BOOLEAN DEFAULT true,
    alarm_simulation_enabled BOOLEAN DEFAULT true,

    -- Expected outcomes
    expected_results JSONB DEFAULT '{}'::jsonb,
    success_criteria JSONB DEFAULT '{}'::jsonb,

    -- Status
    status VARCHAR(20) DEFAULT 'draft' CHECK (
        status IN ('draft', 'validated', 'active', 'archived', 'deprecated')
    ),
    validation_status VARCHAR(20),
    validation_errors TEXT,

    -- Categorization
    category VARCHAR(50),
    difficulty_level VARCHAR(20) CHECK (difficulty_level IN ('basic', 'intermediate', 'advanced', 'expert')),
    tags VARCHAR(50)[] DEFAULT '{}',

    -- Ownership
    created_by VARCHAR(100),
    owner_team VARCHAR(100),
    is_public BOOLEAN DEFAULT false,

    -- Metadata
    thumbnail_url TEXT,
    metadata JSONB DEFAULT '{}'::jsonb,

    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Indexes for simulation_scenarios
CREATE INDEX IF NOT EXISTS idx_scenarios_type ON simulation_scenarios(scenario_type);
CREATE INDEX IF NOT EXISTS idx_scenarios_status ON simulation_scenarios(status);
CREATE INDEX IF NOT EXISTS idx_scenarios_category ON simulation_scenarios(category);
CREATE INDEX IF NOT EXISTS idx_scenarios_tags ON simulation_scenarios USING GIN(tags);


-- Simulation execution records (instances of scenario runs)
CREATE TABLE IF NOT EXISTS simulation_executions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    scenario_id UUID NOT NULL REFERENCES simulation_scenarios(id) ON DELETE CASCADE,
    execution_name VARCHAR(255),

    -- Execution timing
    started_at TIMESTAMP WITH TIME ZONE NOT NULL,
    completed_at TIMESTAMP WITH TIME ZONE,
    duration_seconds REAL,

    -- Execution status
    status VARCHAR(20) DEFAULT 'running' CHECK (
        status IN ('pending', 'running', 'completed', 'failed', 'cancelled', 'paused')
    ),
    progress_percent REAL DEFAULT 0 CHECK (progress_percent >= 0 AND progress_percent <= 100),

    -- Results
    outcome VARCHAR(20) CHECK (outcome IN ('success', 'failure', 'partial', 'unknown')),
    success_criteria_met BOOLEAN,
    result_summary JSONB DEFAULT '{}'::jsonb,

    -- Recording
    recording_enabled BOOLEAN DEFAULT true,
    recording_id UUID,  -- References simulation_recordings.id (nullable, circular ref)

    -- Performance metrics
    fps_average REAL,
    computation_time_ms REAL,

    -- Error handling
    error_message TEXT,
    error_stack TEXT,

    -- User context
    executed_by VARCHAR(100),
    execution_mode VARCHAR(20) DEFAULT 'interactive' CHECK (
        execution_mode IN ('interactive', 'batch', 'automated', 'api')
    ),

    -- Metadata
    metadata JSONB DEFAULT '{}'::jsonb,

    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Indexes for simulation_executions
CREATE INDEX IF NOT EXISTS idx_executions_scenario ON simulation_executions(scenario_id);
CREATE INDEX IF NOT EXISTS idx_executions_status ON simulation_executions(status);
CREATE INDEX IF NOT EXISTS idx_executions_started ON simulation_executions(started_at DESC);
CREATE INDEX IF NOT EXISTS idx_executions_user ON simulation_executions(executed_by);


-- Simulation recordings (for playback and incident replay)
CREATE TABLE IF NOT EXISTS simulation_recordings (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    execution_id UUID REFERENCES simulation_executions(id) ON DELETE CASCADE,
    name VARCHAR(255) NOT NULL,
    description TEXT,

    -- Recording metadata
    recording_type VARCHAR(50) DEFAULT 'simulation' CHECK (
        recording_type IN ('simulation', 'incident_replay', 'training', 'analysis', 'custom')
    ),
    duration_seconds REAL NOT NULL,
    start_timestamp TIMESTAMP WITH TIME ZONE NOT NULL,
    end_timestamp TIMESTAMP WITH TIME ZONE NOT NULL,

    -- Recording data (stored as time-series keyframes)
    keyframe_count INTEGER DEFAULT 0,
    storage_url TEXT,  -- Reference to object storage for large recordings
    storage_format VARCHAR(20) DEFAULT 'jsonl' CHECK (
        storage_format IN ('jsonl', 'parquet', 'binary', 'compressed')
    ),
    storage_size_bytes BIGINT,

    -- Playback settings
    playback_speed REAL DEFAULT 1.0,
    loop_enabled BOOLEAN DEFAULT false,
    auto_play BOOLEAN DEFAULT false,

    -- Camera recording
    camera_path_recorded BOOLEAN DEFAULT false,
    camera_keyframes JSONB DEFAULT '[]'::jsonb,

    -- Event markers (important moments in the recording)
    event_markers JSONB DEFAULT '[]'::jsonb,  -- [{time: 5.5, label: "Breaker Trip", ...}]

    -- Quality and compression
    compression_ratio REAL,
    quality_level VARCHAR(20) DEFAULT 'high' CHECK (
        quality_level IN ('low', 'medium', 'high', 'lossless')
    ),

    -- Access control
    is_public BOOLEAN DEFAULT false,
    owner_id VARCHAR(100),
    shared_with VARCHAR(100)[] DEFAULT '{}',

    -- Metadata
    thumbnail_url TEXT,
    preview_url TEXT,  -- Short preview clip
    tags VARCHAR(50)[] DEFAULT '{}',
    metadata JSONB DEFAULT '{}'::jsonb,

    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Indexes for simulation_recordings
CREATE INDEX IF NOT EXISTS idx_recordings_execution ON simulation_recordings(execution_id);
CREATE INDEX IF NOT EXISTS idx_recordings_type ON simulation_recordings(recording_type);
CREATE INDEX IF NOT EXISTS idx_recordings_owner ON simulation_recordings(owner_id);
CREATE INDEX IF NOT EXISTS idx_recordings_public ON simulation_recordings(is_public) WHERE is_public = true;


-- Recording keyframes (time-series data points)
CREATE TABLE IF NOT EXISTS recording_keyframes (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    recording_id UUID NOT NULL REFERENCES simulation_recordings(id) ON DELETE CASCADE,

    -- Time information
    time_offset_seconds REAL NOT NULL,  -- Offset from recording start
    frame_number INTEGER,

    -- State data at this keyframe
    equipment_states JSONB NOT NULL,  -- Changed equipment states
    camera_state JSONB,  -- Camera position/rotation if recorded

    -- Event information
    events JSONB DEFAULT '[]'::jsonb,  -- Events that occurred at this time

    -- Keyframe type
    is_major_keyframe BOOLEAN DEFAULT false,  -- Full state vs delta

    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Indexes for recording_keyframes (consider partitioning by recording_id for large datasets)
CREATE INDEX IF NOT EXISTS idx_keyframes_recording ON recording_keyframes(recording_id, time_offset_seconds);
CREATE INDEX IF NOT EXISTS idx_keyframes_frame ON recording_keyframes(recording_id, frame_number);


-- ============================================================================
-- 6. POWER FLOW AND ANALYSIS INTEGRATION
-- ============================================================================

-- Power flow analysis results (for visualization overlay)
CREATE TABLE IF NOT EXISTS power_flow_results (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    analysis_id VARCHAR(100) NOT NULL,  -- References external analysis service
    analysis_timestamp TIMESTAMP WITH TIME ZONE NOT NULL,
    analysis_type VARCHAR(50) DEFAULT 'steady_state' CHECK (
        analysis_type IN ('steady_state', 'dynamic', 'short_circuit', 'harmonic', 'stability')
    ),

    -- Scope
    scenario_id UUID REFERENCES simulation_scenarios(id),
    topology_version VARCHAR(50),

    -- Results status
    status VARCHAR(20) DEFAULT 'completed' CHECK (
        status IN ('pending', 'running', 'completed', 'failed', 'partial')
    ),
    convergence_status VARCHAR(20),
    iterations INTEGER,

    -- Results data (per equipment)
    equipment_results JSONB NOT NULL,  -- {equipment_id: {voltage, current, power, ...}}

    -- System-level metrics
    total_generation_mw DOUBLE PRECISION,
    total_load_mw DOUBLE PRECISION,
    total_losses_mw DOUBLE PRECISION,

    -- Violation summary
    voltage_violations INTEGER DEFAULT 0,
    current_violations INTEGER DEFAULT 0,
    power_violations INTEGER DEFAULT 0,
    violation_details JSONB DEFAULT '[]'::jsonb,

    -- Metadata
    computation_time_ms REAL,
    metadata JSONB DEFAULT '{}'::jsonb,

    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Indexes for power_flow_results
CREATE INDEX IF NOT EXISTS idx_powerflow_analysis_id ON power_flow_results(analysis_id);
CREATE INDEX IF NOT EXISTS idx_powerflow_timestamp ON power_flow_results(analysis_timestamp DESC);
CREATE INDEX IF NOT EXISTS idx_powerflow_scenario ON power_flow_results(scenario_id);


-- ============================================================================
-- 7. USER INTERACTIONS AND ANNOTATIONS
-- ============================================================================

-- User annotations on 3D equipment (notes, labels, markers)
CREATE TABLE IF NOT EXISTS equipment_annotations (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    equipment_id VARCHAR(100) NOT NULL,
    scene_id UUID REFERENCES scene_configurations(id),

    -- Annotation type
    annotation_type VARCHAR(50) DEFAULT 'note' CHECK (
        annotation_type IN ('note', 'label', 'measurement', 'issue', 'marker', 'arrow', 'highlight')
    ),

    -- Content
    title VARCHAR(255),
    content TEXT,

    -- 3D position (where the annotation is anchored)
    position_x DOUBLE PRECISION,
    position_y DOUBLE PRECISION,
    position_z DOUBLE PRECISION,

    -- Visual properties
    color VARCHAR(20) DEFAULT '#FFA500',
    icon VARCHAR(50),
    font_size INTEGER DEFAULT 14,

    -- Visibility
    visible BOOLEAN DEFAULT true,
    always_on_top BOOLEAN DEFAULT false,

    -- User context
    created_by VARCHAR(100),
    assigned_to VARCHAR(100),

    -- Status (for issue tracking)
    status VARCHAR(20) DEFAULT 'active' CHECK (
        status IN ('active', 'resolved', 'archived', 'deleted')
    ),
    priority VARCHAR(20) CHECK (priority IN ('low', 'medium', 'high', 'critical')),

    -- Metadata
    tags VARCHAR(50)[] DEFAULT '{}',
    metadata JSONB DEFAULT '{}'::jsonb,

    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Indexes for equipment_annotations
CREATE INDEX IF NOT EXISTS idx_annotations_equipment ON equipment_annotations(equipment_id);
CREATE INDEX IF NOT EXISTS idx_annotations_scene ON equipment_annotations(scene_id);
CREATE INDEX IF NOT EXISTS idx_annotations_creator ON equipment_annotations(created_by);
CREATE INDEX IF NOT EXISTS idx_annotations_status ON equipment_annotations(status);


-- ============================================================================
-- 8. PERFORMANCE OPTIMIZATION
-- ============================================================================

-- Spatial index optimization view (for 3D frustum culling)
CREATE INDEX IF NOT EXISTS idx_equipment_3d_bbox ON equipment_3d_instances
    ((position_x - scale_x), (position_y - scale_y), (position_z - scale_z),
     (position_x + scale_x), (position_y + scale_y), (position_z + scale_z));


-- ============================================================================
-- 9. TRIGGERS AND AUTOMATION
-- ============================================================================

-- Auto-update timestamp trigger function
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- Apply updated_at triggers to all tables
CREATE TRIGGER update_asset_models_updated_at BEFORE UPDATE ON asset_models
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_equipment_3d_updated_at BEFORE UPDATE ON equipment_3d_instances
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_scenes_updated_at BEFORE UPDATE ON scene_configurations
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_scenarios_updated_at BEFORE UPDATE ON simulation_scenarios
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_executions_updated_at BEFORE UPDATE ON simulation_executions
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_recordings_updated_at BEFORE UPDATE ON simulation_recordings
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_annotations_updated_at BEFORE UPDATE ON equipment_annotations
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();


-- ============================================================================
-- 10. VIEWS FOR COMMON QUERIES
-- ============================================================================

-- View: Complete equipment visualization data (joins instance with real-time state)
CREATE OR REPLACE VIEW vw_equipment_visualization AS
SELECT
    ei.id AS instance_id,
    ei.equipment_id,
    ei.equipment_type,
    ei.scene_id,

    -- 3D properties
    am.model_code,
    am.geometry_url,
    am.texture_urls,
    ei.position_x, ei.position_y, ei.position_z,
    ei.rotation_x, ei.rotation_y, ei.rotation_z,
    ei.scale_x, ei.scale_y, ei.scale_z,

    -- Visual state
    COALESCE(ei.override_color, rss.color_code, am.default_color) AS display_color,
    ei.opacity,
    ei.visible,
    ei.highlight_state,

    -- Real-time state
    rss.status,
    rss.switch_position,
    rss.is_energized,
    rss.voltage_kv,
    rss.current_a,
    rss.active_power_mw,
    rss.load_percent,
    rss.active_alarms_count,
    rss.highest_alarm_severity,
    rss.last_updated,

    -- Metadata
    ei.custom_properties,
    am.metadata AS asset_metadata
FROM
    equipment_3d_instances ei
    JOIN asset_models am ON ei.asset_model_id = am.id
    LEFT JOIN realtime_state_snapshots rss ON ei.equipment_id = rss.equipment_id
WHERE
    ei.visible = true AND am.status = 'active';


-- View: Scene summary with equipment counts
CREATE OR REPLACE VIEW vw_scene_summary AS
SELECT
    sc.id AS scene_id,
    sc.name,
    sc.scene_type,
    sc.is_default,
    COUNT(DISTINCT ei.id) AS total_instances,
    COUNT(DISTINCT ei.equipment_id) AS total_equipment,
    COUNT(DISTINCT CASE WHEN rss.status = 'alarm' THEN ei.equipment_id END) AS alarm_count,
    COUNT(DISTINCT CASE WHEN rss.is_energized THEN ei.equipment_id END) AS energized_count,
    sc.created_at,
    sc.updated_at
FROM
    scene_configurations sc
    LEFT JOIN equipment_3d_instances ei ON sc.id = ei.scene_id
    LEFT JOIN realtime_state_snapshots rss ON ei.equipment_id = rss.equipment_id
GROUP BY
    sc.id, sc.name, sc.scene_type, sc.is_default, sc.created_at, sc.updated_at;


-- ============================================================================
-- 11. INITIAL DATA
-- ============================================================================

-- Insert a default scene configuration
INSERT INTO scene_configurations (name, description, scene_type, is_default)
VALUES ('默认场景', '系统默认3D可视化场景', 'network', true)
ON CONFLICT DO NOTHING;


-- ============================================================================
-- 12. COMMENTS FOR DOCUMENTATION
-- ============================================================================

COMMENT ON TABLE asset_models IS '3D模型资源库 - 存储可复用的设备3D模型';
COMMENT ON TABLE equipment_3d_instances IS '设备3D实例 - 物理设备到3D场景的映射';
COMMENT ON TABLE scene_configurations IS '场景配置 - 3D可视化场景设置';
COMMENT ON TABLE realtime_state_snapshots IS '实时状态快照 - 设备当前运行状态的聚合视图';
COMMENT ON TABLE state_history IS '历史状态快照 - 用于事故回放和时间旅行';
COMMENT ON TABLE simulation_scenarios IS '仿真场景定义 - 预定义的仿真场景配置';
COMMENT ON TABLE simulation_executions IS '仿真执行记录 - 仿真场景的运行实例';
COMMENT ON TABLE simulation_recordings IS '仿真录像 - 可回放的仿真过程记录';
COMMENT ON TABLE recording_keyframes IS '录像关键帧 - 时序数据点';
COMMENT ON TABLE power_flow_results IS '潮流计算结果 - 用于3D可视化叠加';
COMMENT ON TABLE equipment_annotations IS '设备标注 - 用户在3D场景中的注释和标记';
