# Digital Twin Service - Entity Relationship Diagram

## Overview

This document provides the entity relationship diagram (ERD) for the Digital Twin service database schema. The schema is designed to support:

- 3D visualization of grid equipment
- Real-time topology and state mapping
- Simulation and scenario playback
- Integration with power flow analysis

## ERD Diagram (Mermaid)

```mermaid
erDiagram
    %% ========================================================================
    %% 1. 3D ASSET MODELS & INSTANCES
    %% ========================================================================

    ASSET_MODELS ||--o{ EQUIPMENT_3D_INSTANCES : "has many"
    ASSET_MODELS {
        uuid id PK
        varchar model_code UK "e.g. TRANSFORMER_220KV_TYPE_A"
        varchar name
        varchar equipment_type "FK to equipment type"
        varchar manufacturer
        text geometry_url "Path to GLB/GLTF file"
        jsonb texture_urls "Array of texture paths"
        jsonb lod_urls "Level-of-detail models"
        double bbox_min_x "Bounding box min"
        double bbox_max_x "Bounding box max"
        varchar default_color
        float transparency
        bigint file_size_bytes
        int polygon_count
        varchar status "active/deprecated/testing"
        varchar[] tags
        jsonb metadata
        timestamp created_at
        timestamp updated_at
    }

    EQUIPMENT_3D_INSTANCES }o--|| SCENE_CONFIGURATIONS : "belongs to"
    EQUIPMENT_3D_INSTANCES }o--o| EQUIPMENT_3D_INSTANCES : "parent-child"
    EQUIPMENT_3D_INSTANCES {
        uuid id PK
        varchar equipment_id "References physical equipment"
        varchar equipment_type
        uuid asset_model_id FK
        double position_x "3D position"
        double position_y
        double position_z
        double rotation_x "Euler angles"
        double rotation_y
        double rotation_z
        double scale_x
        double scale_y
        double scale_z
        geography geo_location "PostGIS geography"
        double geo_elevation
        varchar override_color
        float opacity
        boolean visible
        varchar highlight_state "none/selected/alarm/warning"
        varchar animation_state
        float animation_progress
        uuid parent_instance_id FK "Self-reference"
        uuid scene_id FK
        jsonb custom_properties
        timestamp created_at
        timestamp updated_at
    }

    %% ========================================================================
    %% 2. SCENE CONFIGURATIONS
    %% ========================================================================

    SCENE_CONFIGURATIONS ||--o{ SCENE_VIEWPOINTS : "has many"
    SCENE_CONFIGURATIONS ||--o{ EQUIPMENT_ANNOTATIONS : "has many"
    SCENE_CONFIGURATIONS {
        uuid id PK
        varchar name
        text description
        varchar scene_type "substation/region/network"
        varchar[] substation_ids "Equipment scope"
        varchar region
        varchar[] voltage_levels
        varchar camera_type "perspective/orthographic"
        double camera_position_x
        double camera_position_y
        double camera_position_z
        double camera_target_x
        double camera_target_y
        double camera_target_z
        float camera_fov "Field of view"
        varchar ambient_light_color
        float ambient_light_intensity
        jsonb directional_lights
        varchar background_color
        varchar background_type
        text background_url
        boolean show_grid
        boolean shadows
        boolean lod_enabled
        jsonb lod_distances
        boolean is_default
        boolean is_public
        varchar owner_id
        text thumbnail_url
        varchar[] tags
        jsonb metadata
        timestamp created_at
        timestamp updated_at
    }

    SCENE_VIEWPOINTS {
        uuid id PK
        uuid scene_id FK
        varchar name
        text description
        double camera_position_x
        double camera_position_y
        double camera_position_z
        double camera_target_x
        double camera_target_y
        double camera_target_z
        float camera_fov
        int display_order
        text thumbnail_url
        timestamp created_at
        timestamp updated_at
    }

    %% ========================================================================
    %% 3. REAL-TIME STATE
    %% ========================================================================

    REALTIME_STATE_SNAPSHOTS {
        varchar equipment_id PK
        varchar equipment_type
        varchar status "normal/alarm/warning/fault"
        varchar switch_position "open/closed"
        boolean is_energized
        double voltage_kv
        double current_a
        double active_power_mw
        double reactive_power_mvar
        double temperature_c
        double load_percent
        int active_alarms_count
        varchar highest_alarm_severity
        varchar[] alarm_ids
        varchar color_code "Computed display color"
        boolean blink_enabled
        varchar animation_state
        varchar data_quality "good/uncertain/bad"
        timestamp last_updated
        varchar update_source
        varchar island_id
        jsonb metadata
        timestamp updated_at
    }

    STATE_HISTORY {
        uuid id PK
        timestamp snapshot_time "When snapshot was taken"
        varchar snapshot_type "periodic/event_triggered/manual"
        jsonb equipment_states "All equipment states"
        varchar topology_version
        int total_equipment
        int energized_equipment
        int alarm_count
        varchar trigger_event_id
        varchar trigger_event_type
        text description
        varchar[] tags
        jsonb metadata
        timestamp created_at
        varchar created_by
    }

    %% ========================================================================
    %% 4. SIMULATION
    %% ========================================================================

    SIMULATION_SCENARIOS ||--o{ SIMULATION_EXECUTIONS : "has many"
    SIMULATION_SCENARIOS }o--o| STATE_HISTORY : "initial state"
    SIMULATION_SCENARIOS {
        uuid id PK
        varchar name
        text description
        varchar scenario_type "fault_simulation/switching_operation"
        uuid initial_state_snapshot_id FK
        varchar base_topology_version
        varchar[] affected_equipment
        jsonb operation_sequence "Steps to execute"
        int simulation_duration_seconds
        float time_scale "1.0=real-time, >1=fast-forward"
        boolean power_flow_enabled
        boolean risk_check_enabled
        boolean alarm_simulation_enabled
        jsonb expected_results
        jsonb success_criteria
        varchar status "draft/validated/active/archived"
        varchar validation_status
        text validation_errors
        varchar category
        varchar difficulty_level "basic/intermediate/advanced"
        varchar[] tags
        varchar created_by
        varchar owner_team
        boolean is_public
        text thumbnail_url
        jsonb metadata
        timestamp created_at
        timestamp updated_at
    }

    SIMULATION_EXECUTIONS ||--o| SIMULATION_RECORDINGS : "has one"
    SIMULATION_EXECUTIONS {
        uuid id PK
        uuid scenario_id FK
        varchar execution_name
        timestamp started_at
        timestamp completed_at
        float duration_seconds
        varchar status "pending/running/completed/failed"
        float progress_percent
        varchar outcome "success/failure/partial"
        boolean success_criteria_met
        jsonb result_summary
        boolean recording_enabled
        uuid recording_id "Circular FK"
        float fps_average
        float computation_time_ms
        text error_message
        text error_stack
        varchar executed_by
        varchar execution_mode "interactive/batch/automated"
        jsonb metadata
        timestamp created_at
        timestamp updated_at
    }

    SIMULATION_RECORDINGS ||--o{ RECORDING_KEYFRAMES : "has many"
    SIMULATION_RECORDINGS {
        uuid id PK
        uuid execution_id FK
        varchar name
        text description
        varchar recording_type "simulation/incident_replay/training"
        float duration_seconds
        timestamp start_timestamp
        timestamp end_timestamp
        int keyframe_count
        text storage_url "Object storage reference"
        varchar storage_format "jsonl/parquet/binary"
        bigint storage_size_bytes
        float playback_speed
        boolean loop_enabled
        boolean auto_play
        boolean camera_path_recorded
        jsonb camera_keyframes
        jsonb event_markers "Important moments"
        float compression_ratio
        varchar quality_level "low/medium/high/lossless"
        boolean is_public
        varchar owner_id
        varchar[] shared_with
        text thumbnail_url
        text preview_url
        varchar[] tags
        jsonb metadata
        timestamp created_at
        timestamp updated_at
    }

    RECORDING_KEYFRAMES {
        uuid id PK
        uuid recording_id FK
        float time_offset_seconds "Offset from start"
        int frame_number
        jsonb equipment_states "State changes at this time"
        jsonb camera_state "Camera pose if recorded"
        jsonb events "Events at this time"
        boolean is_major_keyframe "Full state vs delta"
        timestamp created_at
    }

    %% ========================================================================
    %% 5. POWER FLOW INTEGRATION
    %% ========================================================================

    POWER_FLOW_RESULTS }o--o| SIMULATION_SCENARIOS : "optional"
    POWER_FLOW_RESULTS {
        uuid id PK
        varchar analysis_id "External service reference"
        timestamp analysis_timestamp
        varchar analysis_type "steady_state/dynamic/short_circuit"
        uuid scenario_id FK "Optional"
        varchar topology_version
        varchar status "pending/running/completed/failed"
        varchar convergence_status
        int iterations
        jsonb equipment_results "Per-equipment results"
        double total_generation_mw
        double total_load_mw
        double total_losses_mw
        int voltage_violations
        int current_violations
        int power_violations
        jsonb violation_details
        float computation_time_ms
        jsonb metadata
        timestamp created_at
    }

    %% ========================================================================
    %% 6. ANNOTATIONS
    %% ========================================================================

    EQUIPMENT_ANNOTATIONS {
        uuid id PK
        varchar equipment_id "FK to equipment"
        uuid scene_id FK "Optional"
        varchar annotation_type "note/label/measurement/issue"
        varchar title
        text content
        double position_x "3D anchor position"
        double position_y
        double position_z
        varchar color
        varchar icon
        int font_size
        boolean visible
        boolean always_on_top
        varchar created_by
        varchar assigned_to
        varchar status "active/resolved/archived"
        varchar priority "low/medium/high/critical"
        varchar[] tags
        jsonb metadata
        timestamp created_at
        timestamp updated_at
    }
```

## Key Relationships

### 1. Asset Model to Equipment Instance (1:N)
- One `AssetModel` can be instantiated many times in different scenes
- Each `Equipment3DInstance` references exactly one `AssetModel`
- Deletes are restricted (cannot delete AssetModel if instances exist)

### 2. Scene Configuration to Equipment Instance (1:N)
- One `SceneConfiguration` contains many `Equipment3DInstance` objects
- Equipment instances can have parent-child hierarchy (self-referencing)
- Cascade delete: deleting a scene removes all its instances

### 3. Scene Configuration to Viewpoints (1:N)
- Each scene can have multiple predefined viewpoints/bookmarks
- Cascade delete: deleting a scene removes its viewpoints

### 4. Simulation Scenario to Execution (1:N)
- One scenario can be executed multiple times
- Each execution records timing, status, and results
- Cascade delete: deleting scenario removes all executions

### 5. Simulation Execution to Recording (1:1)
- Each execution can optionally have one recording
- Recording stores keyframes for playback
- Cascade delete: deleting execution removes recording

### 6. Recording to Keyframes (1:N)
- One recording contains many keyframes (time-series data)
- Keyframes store state deltas and events
- Cascade delete: deleting recording removes all keyframes

### 7. State History to Simulation Scenarios (1:N)
- Historical snapshots can be used as initial states for scenarios
- Optional relationship

### 8. Power Flow Results to Scenarios (N:1)
- Power flow analyses can be linked to simulation scenarios
- Optional relationship for validation

## Indexing Strategy

### Primary Indexes
- All primary keys are indexed (UUID with B-tree)
- Foreign keys are automatically indexed

### Query Optimization Indexes
1. **Equipment Lookup**: `idx_equipment_3d_equipment_id` on `equipment_3d_instances(equipment_id)`
2. **Scene Filtering**: `idx_equipment_3d_scene_id` on `equipment_3d_instances(scene_id)`
3. **Status Queries**: `idx_realtime_state_status` on `realtime_state_snapshots(status)`
4. **Time-Series**: `idx_state_history_time` on `state_history(snapshot_time DESC)`
5. **Spatial Queries**: PostGIS GIST index on `equipment_3d_instances(geo_location)`
6. **Tag Searches**: GIN indexes on array columns (tags, substation_ids)

### Partial Indexes
- `idx_equipment_3d_highlight` on highlighted equipment only
- `idx_realtime_state_alarms` on equipment with active alarms
- `idx_recordings_public` on public recordings only

## Data Consistency Rules

### Constraints
1. **Unique Constraints**:
   - `(equipment_id, scene_id)` in `equipment_3d_instances` - one instance per equipment per scene
   - `model_code` in `asset_models` - unique model identifiers

2. **Check Constraints**:
   - Enum validations (equipment_type, scene_type, status values)
   - Range validations (opacity 0-1, progress 0-100)

3. **Foreign Key Constraints**:
   - ON DELETE CASCADE: parent-child relationships
   - ON DELETE RESTRICT: asset_model references (protect shared resources)

### Data Quality
1. **Timestamps**: All tables have `created_at` and `updated_at` (auto-managed by triggers)
2. **Soft Deletes**: Status fields used instead of hard deletes where appropriate
3. **Audit Trail**: `created_by`, `updated_by` fields for user tracking

## Scalability Considerations

### Large Dataset Support
1. **Partitioning**:
   - `state_history`: Time-based partitioning (monthly/yearly)
   - `recording_keyframes`: Partition by `recording_id` for large recordings

2. **Archival Strategy**:
   - Move old state_history records to cold storage
   - Archive completed simulation executions after retention period

3. **Denormalization**:
   - `realtime_state_snapshots`: Denormalized for fast reads (updated by services)
   - `equipment_results` in `power_flow_results`: JSONB for flexible schema

### Query Performance
1. **Materialized Views**: Consider for complex aggregations
2. **Connection Pooling**: Use pgBouncer for high concurrency
3. **Read Replicas**: For read-heavy visualization queries

## Integration Points

### External References
1. **Topology Service**:
   - `equipment_id` references equipment from topology service
   - `topology_version` tracks topology changes

2. **Time-Series Service**:
   - Measurements populate `realtime_state_snapshots`
   - Time-series data used for animations

3. **Event Service**:
   - Alarms populate `alarm_ids` in snapshots
   - Events trigger state history snapshots

4. **Power Flow Service**:
   - Analysis results stored in `power_flow_results`
   - Linked to scenarios for validation

## Migration Path

### Phase 1: Core Tables
1. Create extensions (pgcrypto, PostGIS)
2. Create asset_models and equipment_3d_instances
3. Create scene_configurations and scene_viewpoints

### Phase 2: State Management
4. Create realtime_state_snapshots
5. Create state_history with partitioning

### Phase 3: Simulation
6. Create simulation_scenarios and simulation_executions
7. Create simulation_recordings and recording_keyframes

### Phase 4: Integration
8. Create power_flow_results
9. Create equipment_annotations

### Phase 5: Optimization
10. Create views (vw_equipment_visualization, vw_scene_summary)
11. Add triggers for auto-update timestamps
12. Add additional indexes based on query patterns
