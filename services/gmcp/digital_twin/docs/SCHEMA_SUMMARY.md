# Digital Twin Service - Database Schema Summary

## Overview

Comprehensive database design for 3D visualization, real-time state mapping, simulation, and playback capabilities in the Grid AutoPilot system.

## Schema Statistics

| Metric | Count | Notes |
|--------|-------|-------|
| Total Tables | 12 | Core operational tables |
| Views | 2 | Optimized query views |
| Indexes | 30+ | Including spatial, partial, and composite indexes |
| Triggers | 7 | Auto-update timestamps |
| Extensions | 2 | pgcrypto, PostGIS |
| JSONB Columns | 15 | Flexible schema support |

## Table Groups

### 1. Asset Management (2 tables)

```
asset_models (3D model library)
  ↓ 1:N
equipment_3d_instances (equipment in scenes)
```

**Purpose**: Manage reusable 3D assets and their instances in scenes

**Key Features**:
- LOD (Level of Detail) support
- Bounding box for culling
- Geographic coordinates (PostGIS)
- Parent-child hierarchy

**Size Estimate**: 100-1,000 models, 10K-100K instances

### 2. Scene Management (2 tables)

```
scene_configurations (viewer settings)
  ↓ 1:N
scene_viewpoints (bookmarks)
```

**Purpose**: Configure 3D viewer environments and camera positions

**Key Features**:
- Camera settings (position, target, FOV)
- Lighting and environment
- Rendering options (shadows, antialiasing, LOD)
- Predefined viewpoints

**Size Estimate**: 10-100 scenes, 50-500 viewpoints

### 3. State Management (2 tables)

```
realtime_state_snapshots (current state) - High update frequency
state_history (historical snapshots)     - Time-series, partitioned
```

**Purpose**: Real-time visualization and historical playback

**Key Features**:
- Denormalized for performance
- Alarm aggregation
- Computed color codes
- Event-triggered snapshots

**Size Estimate**: 10K-100K realtime, millions of history records

### 4. Simulation (4 tables)

```
simulation_scenarios (definitions)
  ↓ 1:N
simulation_executions (run instances)
  ↓ 1:1
simulation_recordings (playback data)
  ↓ 1:N
recording_keyframes (time-series frames)
```

**Purpose**: Define, execute, and record simulations

**Key Features**:
- Scenario library (fault, switching, contingency)
- Execution tracking (progress, results)
- Keyframe-based recording
- Event markers for important moments

**Size Estimate**: 100-1,000 scenarios, 100-10,000 recordings, millions of keyframes

### 5. Integration (1 table)

```
power_flow_results (analysis overlay)
```

**Purpose**: Integrate power flow analysis with 3D visualization

**Key Features**:
- Per-equipment results (JSONB)
- Violation detection
- Convergence status

**Size Estimate**: 1,000-10,000 analysis results

### 6. User Interaction (1 table)

```
equipment_annotations (notes, markers, issues)
```

**Purpose**: User annotations on 3D equipment

**Key Features**:
- Multiple types (note, label, measurement, issue)
- 3D anchor position
- Status tracking
- Assignment and priority

**Size Estimate**: 1,000-10,000 annotations

## Data Flow Diagram

```
┌─────────────────────────────────────────────────────────────────┐
│                     EXTERNAL SERVICES                           │
├─────────────────────────────────────────────────────────────────┤
│  Topology Service    Time-Series Service    Event Service       │
│         │                    │                    │             │
│         │ equipment_id       │ measurements       │ alarms      │
└─────────┼────────────────────┼────────────────────┼─────────────┘
          ↓                    ↓                    ↓
┌─────────────────────────────────────────────────────────────────┐
│                   DIGITAL TWIN DATABASE                         │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│  ┌──────────────────┐         ┌──────────────────────┐         │
│  │  asset_models    │         │ scene_configurations │         │
│  │  (3D library)    │         │  (viewer settings)   │         │
│  └────────┬─────────┘         └──────────┬───────────┘         │
│           │ 1:N                           │ 1:N                 │
│           ↓                               ↓                     │
│  ┌──────────────────────────┐    ┌─────────────────┐           │
│  │ equipment_3d_instances   │    │ scene_viewpoints│           │
│  │  (scene instances)       │    │   (bookmarks)   │           │
│  └────────┬─────────────────┘    └─────────────────┘           │
│           │                                                     │
│           │ equipment_id                                        │
│           ↓                                                     │
│  ┌──────────────────────────┐    ┌─────────────────────────┐   │
│  │ realtime_state_snapshots │◄───┤   state_history         │   │
│  │   (current state)        │    │ (historical snapshots)  │   │
│  └──────────────────────────┘    └─────────────────────────┘   │
│           ↑                                   │                 │
│           │ updated by measurements           │ event-triggered │
│           │                                   ↓                 │
│  ┌──────────────────────────┐    ┌─────────────────────────┐   │
│  │  simulation_scenarios    │    │ power_flow_results      │   │
│  │    (definitions)         │◄───┤   (analysis overlay)    │   │
│  └────────┬─────────────────┘    └─────────────────────────┘   │
│           │ 1:N                                                 │
│           ↓                                                     │
│  ┌──────────────────────────┐                                  │
│  │  simulation_executions   │                                  │
│  │    (run instances)       │                                  │
│  └────────┬─────────────────┘                                  │
│           │ 1:1                                                 │
│           ↓                                                     │
│  ┌──────────────────────────┐                                  │
│  │  simulation_recordings   │                                  │
│  │     (playback data)      │                                  │
│  └────────┬─────────────────┘                                  │
│           │ 1:N                                                 │
│           ↓                                                     │
│  ┌──────────────────────────┐    ┌─────────────────────────┐   │
│  │   recording_keyframes    │    │ equipment_annotations   │   │
│  │   (time-series frames)   │    │  (user notes/markers)   │   │
│  └──────────────────────────┘    └─────────────────────────┘   │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘
          │                                 │
          ↓                                 ↓
┌─────────────────────────────────────────────────────────────────┐
│                     3D VISUALIZATION CLIENT                     │
│  - Scene Renderer   - Playback Engine   - Simulation Runner    │
└─────────────────────────────────────────────────────────────────┘
```

## Key Design Decisions

### 1. Denormalization for Performance

**realtime_state_snapshots**:
- Aggregates data from multiple services
- Updated every 1-5 seconds
- Optimized for fast reads
- Trade-off: Data redundancy for query performance

### 2. JSONB for Flexibility

Used for:
- Metadata and custom properties
- Power flow equipment results (variable schema)
- Event markers in recordings
- LOD URLs and texture paths

Benefits:
- Flexible schema
- GIN indexing for fast queries
- Native PostgreSQL JSON operators

### 3. PostGIS for Spatial Queries

**Geographic coordinates**:
- `geography(POINT, 4326)` for lat/lon (WGS84)
- GIST indexes for spatial queries
- Distance calculations (ST_DWithin, ST_Distance)

Use cases:
- Map view filtering
- Geographic clustering
- Proximity queries

### 4. Partitioning for Scalability

**Time-series partitioning** (state_history):
```sql
-- Monthly partitions
state_history_2024_01
state_history_2024_02
...
```

**Hash partitioning** (recording_keyframes):
```sql
-- Distribute by recording_id
recording_keyframes_0
recording_keyframes_1
recording_keyframes_2
recording_keyframes_3
```

Benefits:
- Query pruning (faster scans)
- Maintenance isolation (vacuum, reindex)
- Archival simplicity (drop old partitions)

### 5. Trigger-Based Automation

Auto-update timestamps:
```sql
CREATE TRIGGER update_<table>_updated_at
BEFORE UPDATE ON <table>
FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();
```

Benefits:
- Consistent timestamp management
- Audit trail for changes
- No application logic needed

## Query Optimization Strategies

### 1. Materialized Views

**vw_equipment_visualization**:
- Pre-joins equipment instances with asset models and state
- Refreshed on demand or scheduled
- Significantly faster than ad-hoc joins

### 2. Partial Indexes

**Only index relevant rows**:
```sql
CREATE INDEX idx_equipment_3d_highlight
ON equipment_3d_instances(highlight_state)
WHERE highlight_state != 'none';
```

Benefits:
- Smaller index size
- Faster queries on filtered data
- Reduced maintenance overhead

### 3. GIN Indexes for Arrays and JSONB

**Array columns**:
```sql
CREATE INDEX idx_asset_models_tags
ON asset_models USING GIN(tags);
```

**JSONB columns**:
```sql
-- Search in event markers
SELECT * FROM simulation_recordings
WHERE event_markers @> '[{"type": "breaker_trip"}]'::jsonb;
```

### 4. Covering Indexes

**Include commonly selected columns**:
```sql
CREATE INDEX idx_instances_scene_covering
ON equipment_3d_instances (scene_id)
INCLUDE (equipment_id, equipment_type, visible);
```

Benefits:
- Index-only scans (no table access)
- Faster query execution

## Scalability Targets

| Equipment Count | Database Strategy | Performance Target |
|-----------------|-------------------|-------------------|
| < 10K | Single PostgreSQL instance | Scene load < 50ms |
| 10K - 100K | + Read replicas + Partitioning | Scene load < 100ms |
| 100K - 1M | + Sharding (by region) + Object storage for recordings | Scene load < 200ms |

## Storage Estimates

### By Table (100K equipment scenario)

| Table | Row Size | Row Count | Total Size |
|-------|----------|-----------|------------|
| asset_models | 2 KB | 1,000 | 2 MB |
| equipment_3d_instances | 1 KB | 100,000 | 100 MB |
| scene_configurations | 5 KB | 100 | 500 KB |
| realtime_state_snapshots | 500 B | 100,000 | 50 MB |
| state_history (1 year) | 500 KB | 1M snapshots | 500 GB |
| simulation_recordings | 10 KB | 10,000 | 100 MB |
| recording_keyframes | 2 KB | 10M frames | 20 GB |

**Total (without history/recordings)**: ~200 MB
**Total (with 1 year history)**: ~520 GB

### Growth Rate

- **Realtime snapshots**: No growth (updates in place)
- **State history**: ~1.5 GB/day (snapshot every 5 minutes)
- **Recording keyframes**: ~50 MB/hour of recording
- **Power flow results**: ~10 MB/day

## Performance Benchmarks

### Query Performance Targets

| Operation | Target Latency | Notes |
|-----------|---------------|-------|
| Scene loading (1K equipment) | < 50ms | View + indexes |
| Scene loading (10K equipment) | < 100ms | May need pagination |
| State update (batch 1K) | < 200ms | UPSERT with ON CONFLICT |
| Find equipment in alarm | < 10ms | Partial index |
| Spatial query (100km²) | < 500ms | GIST index on geography |
| Playback seek (random access) | < 100ms | Index on time_offset |
| Power flow overlay | < 50ms | JSONB operator |

### Write Throughput Targets

| Operation | Target Throughput | Notes |
|-----------|------------------|-------|
| State updates | > 10,000 rows/sec | Batch UPSERT |
| Keyframe storage | > 1,000 frames/sec | Bulk insert |
| Annotation creation | > 100 rows/sec | Simple insert |

## Security Considerations

### Row-Level Security (Future Enhancement)

```sql
-- Example: Users can only see scenes they own or public scenes
ALTER TABLE scene_configurations ENABLE ROW LEVEL SECURITY;

CREATE POLICY scene_visibility ON scene_configurations
  FOR SELECT
  USING (is_public = true OR owner_id = current_user);
```

### Sensitive Data

- No passwords or API keys in database
- Geographic coordinates may be considered sensitive
- Use SSL/TLS for database connections
- Encrypt backups at rest

## Backup and Recovery

### Backup Strategy

1. **Full Backup**: Daily at 2 AM (off-peak)
   ```bash
   pg_dump -Fc digital_twin > backup_$(date +%Y%m%d).dump
   ```

2. **Point-in-Time Recovery**: WAL archiving
   ```bash
   # postgresql.conf
   wal_level = replica
   archive_mode = on
   archive_command = 'cp %p /archive/%f'
   ```

3. **Incremental Backup**: Use pgBackRest or Barman

### Recovery Scenarios

| Scenario | Recovery Method | RPO | RTO |
|----------|-----------------|-----|-----|
| Accidental delete | Point-in-time recovery | < 1 min | 10-30 min |
| Table corruption | Full restore + replay | < 24 hours | 1-2 hours |
| Datacenter failure | Standby replica | < 1 sec | < 5 min |

## Monitoring and Alerts

### Key Metrics

1. **Query Performance**:
   - p95 query latency for scene loading
   - Slow query count (> 1 second)

2. **Write Performance**:
   - State update rate (rows/sec)
   - Transaction commit latency

3. **Storage**:
   - Database size growth rate
   - Index bloat percentage

4. **Connections**:
   - Active connections
   - Connection pool saturation

### Alert Thresholds

| Metric | Warning | Critical |
|--------|---------|----------|
| Scene load latency | > 200ms | > 500ms |
| State update lag | > 10 sec | > 30 sec |
| Active connections | > 80% pool | > 95% pool |
| Database size | > 80% disk | > 90% disk |
| Slow query count | > 10/min | > 50/min |

## Documentation References

1. **ERD.md**: Detailed entity relationship diagram with all columns
2. **DATA_ACCESS_PATTERNS.md**: Common queries, performance tuning, and best practices
3. **MIGRATION_STRATEGY.md**: Database migration procedures and rollback plans
4. **schema.sql**: Complete SQL schema with comments
5. **models.py**: SQLAlchemy ORM models

## Version History

| Version | Date | Author | Changes |
|---------|------|--------|---------|
| 1.0 | 2024-01-15 | GMCP Team | Initial schema design for Phase 2 |

---

**Next Steps**:
1. Review schema with stakeholders
2. Set up development database
3. Create initial Alembic migrations
4. Load sample data for testing
5. Performance testing with realistic dataset (10K+ equipment)
6. Finalize indexing strategy based on query patterns
