# Digital Twin Service - Database Documentation

## Overview

This directory contains the database schema and related documentation for the Digital Twin service, which provides 3D visualization, real-time state mapping, simulation, and playback capabilities for the Grid AutoPilot system.

## Quick Start

### 1. Database Setup

```bash
# Create database
createdb digital_twin

# Enable extensions
psql digital_twin -c "CREATE EXTENSION IF NOT EXISTS pgcrypto"
psql digital_twin -c "CREATE EXTENSION IF NOT EXISTS postgis"

# Apply schema
psql digital_twin < database/schema.sql
```

### 2. Using Alembic Migrations (Recommended)

```bash
# Install dependencies
pip install -r requirements.txt

# Run migrations
cd services/gmcp/digital-twin
alembic upgrade head

# Check current version
alembic current
```

### 3. Verify Installation

```bash
# List tables
psql digital_twin -c "\dt"

# Check extensions
psql digital_twin -c "\dx"

# Verify views
psql digital_twin -c "\dv"
```

## Database Architecture

### Technology Stack

- **PostgreSQL 14+**: Primary database
- **PostGIS**: Spatial data support (geography, GIST indexes)
- **pgcrypto**: UUID generation
- **TimescaleDB** (optional): For time-series optimization of state_history

### Schema Organization

The schema is organized into 8 functional areas:

1. **3D Asset Models** (`asset_models`)
   - Reusable 3D model library
   - GLB/GLTF geometry files
   - LOD (Level of Detail) variants
   - Bounding boxes and metadata

2. **Equipment-to-3D Mapping** (`equipment_3d_instances`)
   - Physical equipment → 3D scene instances
   - Position, rotation, scale (transformation matrix)
   - Geographic coordinates (PostGIS)
   - Visual state (color, opacity, highlights)
   - Parent-child hierarchy

3. **Scene Configurations** (`scene_configurations`, `scene_viewpoints`)
   - 3D viewer settings (camera, lighting, environment)
   - Predefined viewpoints/bookmarks
   - Scene scope (substations, regions, voltage levels)

4. **Real-Time State** (`realtime_state_snapshots`, `state_history`)
   - Current operational state (denormalized for performance)
   - Historical snapshots for playback
   - Alarm aggregation

5. **Simulation** (`simulation_scenarios`, `simulation_executions`)
   - Scenario definitions (fault simulations, switching operations)
   - Execution records (timing, status, results)
   - Integration with power flow and risk checks

6. **Recording & Playback** (`simulation_recordings`, `recording_keyframes`)
   - Time-series keyframes for playback
   - Event markers
   - Camera path recording

7. **Power Flow Integration** (`power_flow_results`)
   - Overlay analysis results on 3D visualization
   - Violation detection

8. **User Interactions** (`equipment_annotations`)
   - Notes, labels, markers on equipment
   - Issue tracking

## Key Tables

### Core Tables

| Table | Purpose | Size Estimate | Query Frequency |
|-------|---------|---------------|-----------------|
| `asset_models` | 3D model library | 100-1,000 rows | Low (cached) |
| `equipment_3d_instances` | Equipment in scenes | 10K-100K rows | High (read) |
| `scene_configurations` | Scene settings | 10-100 rows | Medium |
| `realtime_state_snapshots` | Current state | 10K-100K rows | Very High (read/write) |
| `state_history` | Historical snapshots | Millions of rows | Medium (partitioned) |
| `simulation_scenarios` | Scenario definitions | 100-1,000 rows | Low |
| `simulation_recordings` | Playback data | 100-10,000 rows | Medium |
| `recording_keyframes` | Time-series frames | Millions of rows | High (streaming) |

### Performance-Critical Tables

1. **realtime_state_snapshots**: Denormalized for fast reads, updated every 1-5 seconds
2. **equipment_3d_instances**: Heavily indexed for spatial queries and scene loading
3. **recording_keyframes**: Consider partitioning by recording_id for large datasets

## Data Model Highlights

### 3D Transformation

Equipment instances store full 3D transformation:

```
Position: (x, y, z)          // World coordinates
Rotation: (rx, ry, rz)       // Euler angles (degrees)
Scale: (sx, sy, sz)          // Scale factors
```

Plus optional geographic coordinates:

```
geo_location: GEOGRAPHY(POINT, 4326)  // WGS84 lat/lon
geo_elevation: DOUBLE PRECISION       // Elevation in meters
```

### State Visualization

Equipment visual state is determined by:

```
display_color = override_color ?? state_color ?? asset_default_color
opacity = 0.0 - 1.0
highlight_state = none | selected | hovered | alarm | warning | normal
animation_state = "breaker_opening" | "switch_closing" | ...
```

### Recording Format

Recordings use keyframe-based compression:

- **Major keyframes**: Full state snapshot (every N seconds)
- **Delta keyframes**: Only changed equipment states
- **Event markers**: Important moments with labels

## Indexing Strategy

### B-tree Indexes

- Primary keys (UUID)
- Foreign keys
- Status fields
- Timestamp columns

### GIN Indexes

- JSONB columns (metadata, properties)
- Array columns (tags, alarm_ids, substation_ids)

### GIST Indexes

- PostGIS geography columns (geo_location)
- Spatial bounding boxes

### Partial Indexes

- `idx_equipment_3d_highlight`: Only highlighted equipment
- `idx_realtime_state_alarms`: Only equipment with active alarms
- `idx_scenes_default`: Only default scenes

## Scalability Considerations

### Partitioning

**state_history** (time-series partitioning):

```sql
-- Monthly partitions
CREATE TABLE state_history_2024_01 PARTITION OF state_history
  FOR VALUES FROM ('2024-01-01') TO ('2024-02-01');
```

**recording_keyframes** (by recording_id):

```sql
-- Hash partitioning for large recordings
CREATE TABLE recording_keyframes PARTITION BY HASH (recording_id);
CREATE TABLE recording_keyframes_0 PARTITION OF recording_keyframes FOR VALUES WITH (modulus 4, remainder 0);
-- ... partitions 1, 2, 3
```

### Connection Pooling

Recommended configuration:

```python
# SQLAlchemy engine
pool_size=20           # Base connections
max_overflow=40        # Additional under load
pool_recycle=3600      # Recycle after 1 hour
pool_pre_ping=True     # Verify before use
```

### Read Replicas

For read-heavy visualization queries:

- Primary: Write operations (state updates, simulation execution)
- Replica: Read operations (scene loading, playback)

## Data Retention Policy

| Data Type | Hot Storage | Archive | Delete |
|-----------|-------------|---------|--------|
| Realtime snapshots | Latest only | N/A | On update |
| State history | 90 days | S3 (1 year) | After 1 year |
| Simulation recordings | 30 days (training) | S3 (180 days for incidents) | Configurable |
| Power flow results | 60 days | N/A | After 60 days |
| Annotations | Indefinite | N/A | User-managed |

## Common Queries

### Load Scene for 3D Visualization

```sql
SELECT *
FROM vw_equipment_visualization
WHERE scene_id = :scene_id
  AND visible = true
ORDER BY position_z;
```

### Find Equipment in Alarm State

```sql
SELECT equipment_id, status, highest_alarm_severity, active_alarms_count
FROM realtime_state_snapshots
WHERE status IN ('alarm', 'fault')
  AND active_alarms_count > 0
ORDER BY highest_alarm_severity, active_alarms_count DESC;
```

### Geographic Query (Within Radius)

```sql
SELECT ei.*, ST_Distance(ei.geo_location, ST_Point(:lon, :lat, 4326)) AS distance
FROM equipment_3d_instances ei
WHERE ST_DWithin(ei.geo_location, ST_Point(:lon, :lat, 4326)::geography, :radius_meters)
ORDER BY distance;
```

### Playback Recording

```sql
SELECT time_offset_seconds, equipment_states, events
FROM recording_keyframes
WHERE recording_id = :recording_id
  AND time_offset_seconds BETWEEN :start AND :end
ORDER BY time_offset_seconds;
```

## Migration Management

### Initial Setup

```bash
# Initialize Alembic
alembic init alembic

# Generate initial migration
alembic revision --autogenerate -m "initial schema"

# Apply migrations
alembic upgrade head
```

### Creating New Migrations

```bash
# After modifying models.py
alembic revision --autogenerate -m "description of change"

# Review generated migration
# Edit alembic/versions/xxx_description.py if needed

# Test migration
alembic upgrade head
alembic downgrade -1  # Test rollback
alembic upgrade head  # Re-apply
```

### Production Deployment

```bash
# 1. Backup database
pg_dump -Fc digital_twin_prod > backup_$(date +%Y%m%d).dump

# 2. Review migrations
alembic history

# 3. Apply migrations
export DATABASE_URL="postgresql://prod_user:pass@prod-db/digital_twin_prod"
alembic upgrade head

# 4. Verify
alembic current
```

## Maintenance Tasks

### Daily

```sql
-- Update statistics for query planner
ANALYZE realtime_state_snapshots;
ANALYZE equipment_3d_instances;
```

### Weekly

```sql
-- Vacuum to reclaim space
VACUUM ANALYZE realtime_state_snapshots;

-- Check for slow queries
SELECT query, calls, mean_exec_time
FROM pg_stat_statements
WHERE dbid = (SELECT oid FROM pg_database WHERE datname = 'digital_twin')
ORDER BY mean_exec_time DESC
LIMIT 10;
```

### Monthly

```sql
-- Reindex heavily updated tables
REINDEX TABLE realtime_state_snapshots;

-- Archive old state_history
-- (Move to cold storage, see DATA_ACCESS_PATTERNS.md)
```

## Monitoring

### Key Metrics

1. **Query Performance**:
   - Average query time for scene loading (target: < 100ms)
   - State update throughput (target: > 10,000 updates/sec)

2. **Storage**:
   - Database size growth rate
   - Index bloat (check with `pgstattuple`)

3. **Connection Pool**:
   - Active connections
   - Wait time for connections

### Monitoring Queries

```sql
-- Active queries
SELECT pid, now() - query_start AS duration, state, query
FROM pg_stat_activity
WHERE state != 'idle'
ORDER BY duration DESC;

-- Table sizes
SELECT schemaname, tablename,
       pg_size_pretty(pg_total_relation_size(schemaname||'.'||tablename)) AS size
FROM pg_tables
WHERE schemaname = 'public'
ORDER BY pg_total_relation_size(schemaname||'.'||tablename) DESC;

-- Index usage
SELECT schemaname, tablename, indexname, idx_scan, idx_tup_read
FROM pg_stat_user_indexes
WHERE schemaname = 'public'
ORDER BY idx_scan;
```

## Troubleshooting

### Slow Queries

1. Check if indexes are used:
   ```sql
   EXPLAIN ANALYZE SELECT ...;
   ```

2. Update statistics:
   ```sql
   ANALYZE table_name;
   ```

3. Consider adding partial indexes for filtered queries

### High Write Load

1. Batch updates instead of individual writes
2. Use `COPY` for bulk inserts
3. Consider write-optimized settings (commit_delay, wal_buffers)

### Storage Growth

1. Enable auto-vacuum:
   ```sql
   ALTER TABLE realtime_state_snapshots SET (autovacuum_enabled = true);
   ```

2. Archive old data (state_history, recordings)

3. Drop unused indexes

## Documentation

- **ERD.md**: Entity relationship diagram and schema overview
- **DATA_ACCESS_PATTERNS.md**: Common queries and performance optimization
- **MIGRATION_STRATEGY.md**: Database migration procedures
- **schema.sql**: Complete SQL schema definition
- **../src/models.py**: SQLAlchemy ORM models

## Support

For questions or issues:

1. Check the documentation in `docs/`
2. Review the specs in `/specs/gmcp/03_services/08_digital_twin.md`
3. Contact the GMCP team

## Version History

| Version | Date | Changes |
|---------|------|---------|
| 1.0 | 2024-01-15 | Initial schema design |

---

**Database**: `digital_twin`
**Schema Version**: 1.0
**PostgreSQL Version**: 14+
**Required Extensions**: pgcrypto, PostGIS
