# Digital Twin Service - Data Access Patterns

## Overview

This document describes common data access patterns for the Digital Twin service, including query examples, performance considerations, and best practices.

## Table of Contents

1. [Scene Loading and Rendering](#1-scene-loading-and-rendering)
2. [Real-Time State Updates](#2-real-time-state-updates)
3. [Simulation Execution](#3-simulation-execution)
4. [Playback and Recording](#4-playback-and-recording)
5. [Power Flow Integration](#5-power-flow-integration)
6. [User Interactions](#6-user-interactions)
7. [Performance Optimization](#7-performance-optimization)

---

## 1. Scene Loading and Rendering

### 1.1 Load Complete Scene for 3D Visualization

**Use Case**: Load all equipment instances with their 3D models and current state for a specific scene.

**Query Pattern**:
```sql
-- Using the pre-built view for optimal performance
SELECT *
FROM vw_equipment_visualization
WHERE scene_id = :scene_id
  AND visible = true
ORDER BY
  -- Render order: background objects first, then foreground
  CASE equipment_type
    WHEN 'building' THEN 1
    WHEN 'line' THEN 2
    WHEN 'transformer' THEN 3
    WHEN 'breaker' THEN 4
    ELSE 5
  END;
```

**SQLAlchemy (ORM)**:
```python
from sqlalchemy.orm import joinedload

def load_scene_equipment(session, scene_id: str):
    """Load all equipment instances for a scene with eager loading."""
    instances = (
        session.query(Equipment3DInstance)
        .options(
            joinedload(Equipment3DInstance.asset_model),
        )
        .filter(
            Equipment3DInstance.scene_id == scene_id,
            Equipment3DInstance.visible == True
        )
        .order_by(Equipment3DInstance.position_z)  # Z-order
        .all()
    )

    # Fetch real-time states in bulk
    equipment_ids = [inst.equipment_id for inst in instances]
    states = (
        session.query(RealtimeStateSnapshot)
        .filter(RealtimeStateSnapshot.equipment_id.in_(equipment_ids))
        .all()
    )
    state_dict = {s.equipment_id: s for s in states}

    # Combine instances with states
    return [(inst, state_dict.get(inst.equipment_id)) for inst in instances]
```

**Performance**:
- Expected rows: 1,000 - 10,000 per scene
- Query time: < 100ms with proper indexing
- Optimization: Use view `vw_equipment_visualization` for denormalized access

### 1.2 Load Scene Configuration and Camera Settings

**Use Case**: Initialize 3D viewer with scene settings.

**Query Pattern**:
```sql
SELECT
  sc.*,
  json_agg(json_build_object(
    'name', sv.name,
    'camera_position', json_build_object('x', sv.camera_position_x, 'y', sv.camera_position_y, 'z', sv.camera_position_z),
    'camera_target', json_build_object('x', sv.camera_target_x, 'y', sv.camera_target_y, 'z', sv.camera_target_z),
    'fov', sv.camera_fov
  ) ORDER BY sv.display_order) AS viewpoints
FROM scene_configurations sc
LEFT JOIN scene_viewpoints sv ON sc.id = sv.scene_id
WHERE sc.id = :scene_id
GROUP BY sc.id;
```

**SQLAlchemy (ORM)**:
```python
def load_scene_with_viewpoints(session, scene_id: str):
    """Load scene configuration with all viewpoints."""
    scene = (
        session.query(SceneConfiguration)
        .options(joinedload(SceneConfiguration.viewpoints))
        .filter(SceneConfiguration.id == scene_id)
        .one_or_none()
    )
    return scene
```

### 1.3 Spatial Query - Find Equipment in Geographic Area

**Use Case**: Find all equipment within a bounding box or radius (for map view).

**Query Pattern (Bounding Box)**:
```sql
SELECT
  ei.*,
  am.model_code,
  am.geometry_url
FROM equipment_3d_instances ei
JOIN asset_models am ON ei.asset_model_id = am.id
WHERE
  ei.scene_id = :scene_id
  AND ei.geo_location && ST_MakeEnvelope(:min_lon, :min_lat, :max_lon, :max_lat, 4326);
```

**Query Pattern (Radius)**:
```sql
SELECT
  ei.*,
  ST_Distance(ei.geo_location, ST_Point(:center_lon, :center_lat, 4326)) AS distance_meters
FROM equipment_3d_instances ei
WHERE
  ei.scene_id = :scene_id
  AND ST_DWithin(
    ei.geo_location,
    ST_Point(:center_lon, :center_lat, 4326)::geography,
    :radius_meters
  )
ORDER BY distance_meters;
```

**Performance**:
- Requires PostGIS GIST index on `geo_location`
- Sub-second performance for queries covering < 100 km²

---

## 2. Real-Time State Updates

### 2.1 Batch Update Equipment States

**Use Case**: Streaming updates from time-series service update visualization states.

**Query Pattern (UPSERT)**:
```sql
INSERT INTO realtime_state_snapshots (
  equipment_id, equipment_type, status, voltage_kv, current_a,
  active_power_mw, is_energized, color_code, last_updated, update_source
)
VALUES
  (:equipment_id1, :type1, :status1, :voltage1, :current1, :power1, :energized1, :color1, NOW(), :source),
  (:equipment_id2, :type2, :status2, :voltage2, :current2, :power2, :energized2, :color2, NOW(), :source),
  -- ... batch of 100-1000 rows
ON CONFLICT (equipment_id)
DO UPDATE SET
  status = EXCLUDED.status,
  voltage_kv = EXCLUDED.voltage_kv,
  current_a = EXCLUDED.current_a,
  active_power_mw = EXCLUDED.active_power_mw,
  is_energized = EXCLUDED.is_energized,
  color_code = EXCLUDED.color_code,
  last_updated = EXCLUDED.last_updated,
  update_source = EXCLUDED.update_source,
  updated_at = NOW();
```

**SQLAlchemy (Bulk Insert)**:
```python
from sqlalchemy.dialects.postgresql import insert

def batch_update_states(session, state_updates: List[Dict]):
    """Batch update equipment states efficiently."""
    stmt = insert(RealtimeStateSnapshot).values(state_updates)
    stmt = stmt.on_conflict_do_update(
        index_elements=['equipment_id'],
        set_={
            'status': stmt.excluded.status,
            'voltage_kv': stmt.excluded.voltage_kv,
            'current_a': stmt.excluded.current_a,
            'active_power_mw': stmt.excluded.active_power_mw,
            'is_energized': stmt.excluded.is_energized,
            'color_code': stmt.excluded.color_code,
            'last_updated': stmt.excluded.last_updated,
            'update_source': stmt.excluded.update_source,
            'updated_at': func.now()
        }
    )
    session.execute(stmt)
    session.commit()
```

**Performance**:
- Batch size: 1,000 rows per transaction
- Update frequency: Every 1-5 seconds
- Throughput: > 10,000 updates/sec

### 2.2 Get Equipment States by Status (Alarm Monitoring)

**Use Case**: Find all equipment in alarm/fault state for monitoring dashboard.

**Query Pattern**:
```sql
SELECT
  rss.equipment_id,
  rss.equipment_type,
  rss.status,
  rss.highest_alarm_severity,
  rss.active_alarms_count,
  rss.alarm_ids,
  ei.position_x,
  ei.position_y,
  ei.position_z,
  ei.scene_id
FROM realtime_state_snapshots rss
JOIN equipment_3d_instances ei ON rss.equipment_id = ei.equipment_id
WHERE
  rss.status IN ('alarm', 'fault', 'warning')
  AND rss.active_alarms_count > 0
ORDER BY
  CASE rss.highest_alarm_severity
    WHEN 'critical' THEN 1
    WHEN 'major' THEN 2
    WHEN 'minor' THEN 3
    ELSE 4
  END,
  rss.active_alarms_count DESC;
```

**Performance**:
- Use partial index: `idx_realtime_state_alarms`
- Expected rows: < 1,000 in normal operation
- Query time: < 10ms

### 2.3 Compute Color Codes Based on State

**Use Case**: Determine display color for equipment based on operational state.

**Application Logic** (recommended over triggers for flexibility):
```python
def compute_color_code(state: RealtimeStateSnapshot) -> str:
    """Compute display color based on equipment state."""
    # Priority order: alarm > warning > offline > normal
    if state.status == 'fault' or state.highest_alarm_severity == 'critical':
        return '#FF0000'  # Red
    elif state.status == 'alarm' or state.highest_alarm_severity in ['major', 'minor']:
        return '#FFA500'  # Orange
    elif state.status == 'warning':
        return '#FFFF00'  # Yellow
    elif state.status == 'offline':
        return '#808080'  # Gray
    elif state.status == 'maintenance':
        return '#0000FF'  # Blue
    elif state.is_energized:
        return '#00FF00'  # Green (energized)
    else:
        return '#404040'  # Dark gray (de-energized)
```

---

## 3. Simulation Execution

### 3.1 Create and Start Simulation

**Use Case**: User starts a simulation scenario.

**Transaction Pattern**:
```python
from datetime import datetime
from uuid import uuid4

def start_simulation(session, scenario_id: str, user_id: str):
    """Start a simulation execution."""
    # Load scenario
    scenario = session.query(SimulationScenario).filter_by(id=scenario_id).one()

    # Create execution record
    execution = SimulationExecution(
        id=uuid4(),
        scenario_id=scenario.id,
        execution_name=f"{scenario.name} - {datetime.now().strftime('%Y%m%d_%H%M%S')}",
        started_at=datetime.now(),
        status='running',
        progress_percent=0,
        executed_by=user_id,
        execution_mode='interactive',
        recording_enabled=True
    )
    session.add(execution)

    # Optionally create recording
    if execution.recording_enabled:
        recording = SimulationRecording(
            id=uuid4(),
            execution_id=execution.id,
            name=execution.execution_name,
            recording_type='simulation',
            start_timestamp=execution.started_at,
            end_timestamp=execution.started_at,  # Will update on completion
            duration_seconds=0,
            owner_id=user_id
        )
        session.add(recording)
        execution.recording_id = recording.id

    session.commit()
    return execution
```

### 3.2 Update Simulation Progress

**Use Case**: Update simulation execution status during run.

**Query Pattern**:
```sql
UPDATE simulation_executions
SET
  progress_percent = :progress,
  updated_at = NOW()
WHERE id = :execution_id;
```

**Performance**:
- Update frequency: Every 1-2 seconds during execution
- Use index on `id` (primary key)

### 3.3 Complete Simulation with Results

**Use Case**: Mark simulation as completed and store results.

**Transaction Pattern**:
```python
def complete_simulation(session, execution_id: str, outcome: str, results: dict):
    """Complete a simulation execution."""
    execution = session.query(SimulationExecution).filter_by(id=execution_id).one()

    execution.completed_at = datetime.now()
    execution.duration_seconds = (execution.completed_at - execution.started_at).total_seconds()
    execution.status = 'completed'
    execution.progress_percent = 100
    execution.outcome = outcome
    execution.result_summary = results

    # Update recording end time
    if execution.recording:
        execution.recording.end_timestamp = execution.completed_at
        execution.recording.duration_seconds = execution.duration_seconds

    session.commit()
```

---

## 4. Playback and Recording

### 4.1 Store Recording Keyframes (Streaming)

**Use Case**: Store keyframes during simulation execution.

**Batch Insert Pattern**:
```python
def add_keyframes_batch(session, recording_id: str, keyframes: List[Dict]):
    """Batch insert keyframes for efficient storage."""
    keyframe_objects = [
        RecordingKeyframe(
            id=uuid4(),
            recording_id=recording_id,
            time_offset_seconds=kf['time_offset'],
            frame_number=kf['frame_number'],
            equipment_states=kf['states'],
            camera_state=kf.get('camera_state'),
            events=kf.get('events', []),
            is_major_keyframe=kf.get('is_major', False)
        )
        for kf in keyframes
    ]
    session.bulk_save_objects(keyframe_objects)
    session.commit()

    # Update keyframe count
    session.query(SimulationRecording).filter_by(id=recording_id).update({
        'keyframe_count': SimulationRecording.keyframe_count + len(keyframes)
    })
    session.commit()
```

**Performance**:
- Batch size: 100-500 keyframes per insert
- Compression: Use `is_major_keyframe` to distinguish full snapshots from deltas
- Storage: Consider moving to object storage (S3/MinIO) for large recordings

### 4.2 Retrieve Keyframes for Playback

**Use Case**: Load keyframes within a time range for playback.

**Query Pattern**:
```sql
SELECT
  time_offset_seconds,
  frame_number,
  equipment_states,
  camera_state,
  events,
  is_major_keyframe
FROM recording_keyframes
WHERE
  recording_id = :recording_id
  AND time_offset_seconds BETWEEN :start_time AND :end_time
ORDER BY time_offset_seconds ASC;
```

**Optimization for Streaming Playback**:
```python
def stream_keyframes(session, recording_id: str, chunk_size: int = 100):
    """Stream keyframes in chunks for memory efficiency."""
    query = (
        session.query(RecordingKeyframe)
        .filter(RecordingKeyframe.recording_id == recording_id)
        .order_by(RecordingKeyframe.time_offset_seconds)
        .yield_per(chunk_size)  # Server-side cursor
    )

    for keyframe in query:
        yield keyframe
```

### 4.3 Find Recording by Event Markers

**Use Case**: Jump to specific events in a recording (e.g., "breaker trip" event).

**Query Pattern (JSONB Search)**:
```sql
SELECT
  id,
  name,
  duration_seconds,
  event_markers
FROM simulation_recordings
WHERE
  event_markers @> '[{"type": "breaker_trip"}]'::jsonb
ORDER BY created_at DESC;
```

**Extract Event Time**:
```sql
SELECT
  id,
  name,
  jsonb_array_elements(event_markers) AS marker
FROM simulation_recordings
WHERE id = :recording_id;
```

---

## 5. Power Flow Integration

### 5.1 Store Power Flow Results

**Use Case**: Store power flow analysis results linked to a scenario.

**Insert Pattern**:
```python
def store_power_flow_result(session, analysis_data: dict):
    """Store power flow analysis results."""
    result = PowerFlowResult(
        id=uuid4(),
        analysis_id=analysis_data['analysis_id'],
        analysis_timestamp=datetime.now(),
        analysis_type=analysis_data['type'],
        scenario_id=analysis_data.get('scenario_id'),
        topology_version=analysis_data['topology_version'],
        status='completed',
        convergence_status=analysis_data['convergence_status'],
        iterations=analysis_data['iterations'],
        equipment_results=analysis_data['equipment_results'],  # JSONB
        total_generation_mw=analysis_data['total_generation_mw'],
        total_load_mw=analysis_data['total_load_mw'],
        total_losses_mw=analysis_data['total_losses_mw'],
        voltage_violations=len(analysis_data['voltage_violations']),
        current_violations=len(analysis_data['current_violations']),
        violation_details=analysis_data['violations'],
        computation_time_ms=analysis_data['computation_time_ms']
    )
    session.add(result)
    session.commit()
    return result
```

### 5.2 Retrieve Power Flow Results for Visualization Overlay

**Use Case**: Get power flow results to overlay on 3D visualization.

**Query Pattern**:
```sql
SELECT
  pfr.equipment_results,
  pfr.analysis_timestamp,
  pfr.voltage_violations,
  pfr.current_violations
FROM power_flow_results pfr
WHERE
  pfr.scenario_id = :scenario_id
  AND pfr.status = 'completed'
ORDER BY pfr.analysis_timestamp DESC
LIMIT 1;
```

**Extract Per-Equipment Results** (JSONB):
```sql
SELECT
  equipment_id,
  (equipment_results->equipment_id)::jsonb AS result
FROM power_flow_results,
  jsonb_object_keys(equipment_results) AS equipment_id
WHERE id = :result_id;
```

---

## 6. User Interactions

### 6.1 Create Equipment Annotation

**Use Case**: User adds a note or marker to equipment in 3D view.

**Insert Pattern**:
```python
def create_annotation(session, annotation_data: dict, user_id: str):
    """Create a user annotation on equipment."""
    annotation = EquipmentAnnotation(
        id=uuid4(),
        equipment_id=annotation_data['equipment_id'],
        scene_id=annotation_data.get('scene_id'),
        annotation_type=annotation_data['type'],
        title=annotation_data['title'],
        content=annotation_data['content'],
        position_x=annotation_data['position']['x'],
        position_y=annotation_data['position']['y'],
        position_z=annotation_data['position']['z'],
        color=annotation_data.get('color', '#FFA500'),
        visible=True,
        created_by=user_id,
        status='active'
    )
    session.add(annotation)
    session.commit()
    return annotation
```

### 6.2 Query Annotations for Scene

**Use Case**: Load all visible annotations when rendering a scene.

**Query Pattern**:
```sql
SELECT
  ea.*,
  ei.equipment_type,
  ei.position_x AS equipment_x,
  ei.position_y AS equipment_y,
  ei.position_z AS equipment_z
FROM equipment_annotations ea
LEFT JOIN equipment_3d_instances ei ON ea.equipment_id = ei.equipment_id AND ei.scene_id = ea.scene_id
WHERE
  ea.scene_id = :scene_id
  AND ea.visible = true
  AND ea.status = 'active'
ORDER BY ea.created_at DESC;
```

---

## 7. Performance Optimization

### 7.1 Materialized View for Dashboard Summary

**Use Case**: Fast aggregation queries for monitoring dashboards.

**Create Materialized View**:
```sql
CREATE MATERIALIZED VIEW mv_equipment_status_summary AS
SELECT
  rss.status,
  rss.equipment_type,
  COUNT(*) AS count,
  SUM(CASE WHEN rss.is_energized THEN 1 ELSE 0 END) AS energized_count,
  SUM(rss.active_alarms_count) AS total_alarms,
  AVG(rss.load_percent) AS avg_load_percent,
  MAX(rss.last_updated) AS last_update_time
FROM realtime_state_snapshots rss
GROUP BY rss.status, rss.equipment_type;

CREATE UNIQUE INDEX ON mv_equipment_status_summary (status, equipment_type);
```

**Refresh Strategy**:
```sql
-- Refresh every 30 seconds (scheduled job)
REFRESH MATERIALIZED VIEW CONCURRENTLY mv_equipment_status_summary;
```

### 7.2 Partitioning for State History

**Use Case**: Improve query performance on large historical datasets.

**Table Partitioning** (PostgreSQL 12+):
```sql
-- Convert state_history to partitioned table
CREATE TABLE state_history_partitioned (
  LIKE state_history INCLUDING ALL
) PARTITION BY RANGE (snapshot_time);

-- Create monthly partitions
CREATE TABLE state_history_2024_01 PARTITION OF state_history_partitioned
  FOR VALUES FROM ('2024-01-01') TO ('2024-02-01');

CREATE TABLE state_history_2024_02 PARTITION OF state_history_partitioned
  FOR VALUES FROM ('2024-02-01') TO ('2024-03-01');

-- Create default partition for future data
CREATE TABLE state_history_default PARTITION OF state_history_partitioned DEFAULT;
```

**Partition Maintenance Script**:
```python
def create_next_month_partition(session):
    """Automatically create next month's partition."""
    next_month = datetime.now().replace(day=1) + timedelta(days=32)
    next_month = next_month.replace(day=1)
    month_after = (next_month + timedelta(days=32)).replace(day=1)

    partition_name = f"state_history_{next_month.strftime('%Y_%m')}"

    sql = f"""
    CREATE TABLE IF NOT EXISTS {partition_name}
    PARTITION OF state_history_partitioned
    FOR VALUES FROM ('{next_month.date()}') TO ('{month_after.date()}');
    """
    session.execute(sql)
    session.commit()
```

### 7.3 Connection Pooling Configuration

**SQLAlchemy Engine Setup**:
```python
from sqlalchemy import create_engine
from sqlalchemy.pool import QueuePool

engine = create_engine(
    'postgresql://user:password@localhost:5432/digital_twin',
    poolclass=QueuePool,
    pool_size=20,          # Base connection pool size
    max_overflow=40,       # Additional connections under load
    pool_timeout=30,       # Timeout waiting for connection
    pool_recycle=3600,     # Recycle connections after 1 hour
    pool_pre_ping=True,    # Verify connections before use
    echo=False,            # Disable SQL logging in production
    connect_args={
        'application_name': 'digital_twin_service',
        'options': '-c statement_timeout=30000'  # 30s query timeout
    }
)
```

### 7.4 Read Replica for Visualization Queries

**Use Case**: Offload read-heavy visualization queries to replica.

**Multi-Database Configuration**:
```python
from sqlalchemy.orm import sessionmaker

# Primary database (read-write)
primary_engine = create_engine('postgresql://primary_host/digital_twin')
PrimarySession = sessionmaker(bind=primary_engine)

# Read replica (read-only)
replica_engine = create_engine('postgresql://replica_host/digital_twin')
ReplicaSession = sessionmaker(bind=replica_engine)

# Usage
def load_scene_for_visualization(scene_id: str):
    """Use read replica for visualization queries."""
    session = ReplicaSession()
    try:
        # Read-only query
        return load_scene_equipment(session, scene_id)
    finally:
        session.close()

def update_equipment_state(state_data: dict):
    """Use primary database for writes."""
    session = PrimarySession()
    try:
        batch_update_states(session, [state_data])
    finally:
        session.close()
```

### 7.5 Query Performance Monitoring

**Use Case**: Identify slow queries for optimization.

**Enable pg_stat_statements**:
```sql
-- In postgresql.conf
shared_preload_libraries = 'pg_stat_statements'
pg_stat_statements.track = all

-- Query slow queries
SELECT
  query,
  calls,
  total_exec_time,
  mean_exec_time,
  max_exec_time,
  stddev_exec_time
FROM pg_stat_statements
WHERE dbid = (SELECT oid FROM pg_database WHERE datname = 'digital_twin')
ORDER BY mean_exec_time DESC
LIMIT 20;
```

---

## Summary

### Query Frequency by Pattern

| Pattern | Frequency | Optimization |
|---------|-----------|--------------|
| Scene loading | On-demand (user action) | View, eager loading |
| State updates | 1-5 seconds | Batch UPSERT, indexing |
| Simulation progress | 1-2 seconds | Simple UPDATE by PK |
| Keyframe storage | Continuous (streaming) | Bulk insert, partitioning |
| Alarm queries | Real-time (push) | Partial index, materialized view |
| Historical playback | On-demand | Partitioning, streaming cursors |

### Scaling Recommendations

1. **Up to 10K equipment**: Single PostgreSQL instance with proper indexing
2. **10K - 100K equipment**: Add read replicas, enable partitioning
3. **100K+ equipment**: Consider sharding by region/substation, move recordings to object storage

### Data Retention Policy

- **Realtime snapshots**: Keep latest state only (no retention)
- **State history**: Retain 90 days in hot storage, archive older to S3
- **Recordings**: Retain 30 days for training scenarios, 180 days for incidents
- **Power flow results**: Retain 60 days
- **Annotations**: No automatic deletion (user-managed)
