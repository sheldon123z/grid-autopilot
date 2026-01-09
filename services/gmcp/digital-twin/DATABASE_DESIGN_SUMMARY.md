# Digital Twin Service - Database Design Summary

## Project Overview

**Service**: GMCP Digital Twin (电网数字孪生服务)
**Purpose**: 3D visualization, real-time state mapping, simulation, and playback for Grid AutoPilot
**Database**: PostgreSQL 14+ with PostGIS extension
**Design Date**: 2024-01-15

## Deliverables

This database design package includes:

### 1. Core Schema Files

| File | Description | Lines | Purpose |
|------|-------------|-------|---------|
| `database/schema.sql` | Complete SQL schema | 850+ | Production schema definition |
| `src/models.py` | SQLAlchemy ORM models | 700+ | Python ORM layer |
| `database/seed_data.sql` | Sample test data | 300+ | Development and testing |
| `alembic.ini` | Migration configuration | 80+ | Database versioning |

### 2. Documentation

| File | Description | Pages | Audience |
|------|-------------|-------|----------|
| `docs/ERD.md` | Entity Relationship Diagram | 15+ | Architects, Developers |
| `docs/DATA_ACCESS_PATTERNS.md` | Query patterns and optimization | 25+ | Backend Developers |
| `docs/MIGRATION_STRATEGY.md` | Migration procedures | 20+ | DevOps, DBA |
| `docs/SCHEMA_SUMMARY.md` | High-level design overview | 12+ | All stakeholders |
| `database/README.md` | Quick start guide | 8+ | Developers, DBA |

**Total Documentation**: 80+ pages of comprehensive database documentation

## Database Schema Overview

### Schema Statistics

```
Total Tables:        12 core tables
Views:               2 optimized views
Indexes:             30+ (B-tree, GIN, GIST, partial)
Triggers:            7 auto-update triggers
Extensions:          2 (pgcrypto, PostGIS)
JSONB Columns:       15 flexible schema columns
Constraints:         50+ check constraints
Foreign Keys:        15 referential integrity constraints
```

### Table Structure

```
┌─────────────────────────────────────────────────────────────┐
│                      ASSET MANAGEMENT                       │
├─────────────────────────────────────────────────────────────┤
│ asset_models (3D model library)                     1K rows │
│ equipment_3d_instances (equipment in scenes)      100K rows │
└─────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────┐
│                      SCENE MANAGEMENT                       │
├─────────────────────────────────────────────────────────────┤
│ scene_configurations (viewer settings)              100 rows│
│ scene_viewpoints (camera bookmarks)                 500 rows│
└─────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────┐
│                     STATE MANAGEMENT                        │
├─────────────────────────────────────────────────────────────┤
│ realtime_state_snapshots (current state)          100K rows │
│ state_history (historical snapshots)                 1M rows│
└─────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────┐
│              SIMULATION & PLAYBACK                          │
├─────────────────────────────────────────────────────────────┤
│ simulation_scenarios (definitions)                  1K rows │
│ simulation_executions (run instances)              10K rows │
│ simulation_recordings (playback data)              10K rows │
│ recording_keyframes (time-series frames)           10M rows │
└─────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────┐
│                    INTEGRATION                              │
├─────────────────────────────────────────────────────────────┤
│ power_flow_results (analysis overlay)              10K rows │
│ equipment_annotations (user notes/markers)         10K rows │
└─────────────────────────────────────────────────────────────┘
```

## Key Design Features

### 1. 3D Visualization Support

**Equipment Transformation**:
- Position (x, y, z) - World coordinates
- Rotation (rx, ry, rz) - Euler angles
- Scale (sx, sy, sz) - Scale factors
- Geographic coordinates (PostGIS geography)

**Visual State Management**:
- Real-time color coding based on operational status
- Highlight states (selected, hovered, alarm)
- Animation states (breaker opening, switch closing)
- Opacity and visibility controls

### 2. Real-Time Performance

**Denormalized State Table**:
- `realtime_state_snapshots`: Aggregates data from multiple services
- Updated every 1-5 seconds
- Optimized for fast reads (< 10ms query time)
- Partial indexes for alarm filtering

**Connection Pooling**:
- Pool size: 20 base connections
- Max overflow: 40 additional connections
- Pre-ping enabled for connection validation

### 3. Scalability Architecture

**Partitioning Strategy**:
- `state_history`: Monthly time-series partitions
- `recording_keyframes`: Hash partitioning by recording_id
- Automatic partition creation and archival

**Read Replica Support**:
- Primary: Write operations (state updates)
- Replica: Read operations (visualization, playback)
- Connection routing in application layer

### 4. Simulation Framework

**Scenario Management**:
- Predefined scenarios (fault, switching, contingency)
- Operation sequences (JSONB)
- Integration with power flow and risk checks

**Recording & Playback**:
- Keyframe-based compression (major + delta frames)
- Event markers for important moments
- Camera path recording
- Streaming playback support

### 5. Spatial Queries

**PostGIS Integration**:
- Geographic coordinates (WGS84)
- GIST spatial indexes
- Distance calculations (ST_DWithin, ST_Distance)
- Bounding box queries for map view

### 6. Data Quality

**Constraints**:
- 50+ check constraints for data validation
- Foreign key constraints with cascade rules
- Unique constraints for business rules

**Audit Trail**:
- Automatic timestamp management (created_at, updated_at)
- User tracking (created_by, updated_by)
- Change history via triggers

## Performance Characteristics

### Query Performance Targets

| Operation | Target | Notes |
|-----------|--------|-------|
| Scene loading (1K equipment) | < 50ms | View + indexes |
| Scene loading (10K equipment) | < 100ms | May need pagination |
| State update (batch 1K) | < 200ms | UPSERT with ON CONFLICT |
| Find equipment in alarm | < 10ms | Partial index |
| Spatial query (100km²) | < 500ms | GIST index |
| Playback seek | < 100ms | Index on time_offset |

### Write Throughput Targets

| Operation | Target | Method |
|-----------|--------|--------|
| State updates | > 10,000 rows/sec | Batch UPSERT |
| Keyframe storage | > 1,000 frames/sec | Bulk insert |
| Annotation creation | > 100 rows/sec | Simple insert |

### Storage Estimates (100K Equipment)

| Component | Size | Growth Rate |
|-----------|------|-------------|
| Core tables | ~200 MB | Stable |
| State history (1 year) | ~500 GB | 1.5 GB/day |
| Recordings | ~20 GB | 50 MB/hour of recording |
| Total (with history) | ~520 GB | ~1.5 GB/day |

## Technology Stack

### Database Layer

- **PostgreSQL 14+**: Primary database
- **PostGIS 3.x**: Spatial data support
- **pgcrypto**: UUID generation
- **TimescaleDB** (optional): Time-series optimization

### ORM and Migrations

- **SQLAlchemy 2.x**: ORM layer
- **Alembic**: Schema migrations
- **GeoAlchemy2**: PostGIS integration

### Connection Pooling

- **pgBouncer**: Connection pooling (optional)
- **SQLAlchemy pool**: Built-in pooling
- **Connection limits**: 20 base + 40 overflow

## Integration Points

### External Services

1. **Topology Service**: Equipment references (equipment_id)
2. **Time-Series Service**: Measurements for state updates
3. **Event Service**: Alarms and events
4. **Power Flow Service**: Analysis results overlay

### Data Flow

```
External Services → realtime_state_snapshots (UPSERT)
                 ↓
         equipment_3d_instances (JOIN)
                 ↓
         vw_equipment_visualization (VIEW)
                 ↓
         3D Visualization Client
```

## Migration Strategy

### Development Workflow

1. Make model changes in `src/models.py`
2. Auto-generate migration: `alembic revision --autogenerate -m "description"`
3. Review and edit generated migration
4. Test: `alembic upgrade head` and `alembic downgrade -1`
5. Commit migration file

### Production Deployment

1. Backup database: `pg_dump -Fc digital_twin > backup.dump`
2. Review migrations: `alembic history`
3. Apply migrations: `alembic upgrade head`
4. Verify: `alembic current`
5. Monitor performance

### Rollback Procedure

```bash
# Rollback to previous version
alembic downgrade -1

# Or restore from backup (last resort)
pg_restore -d digital_twin backup.dump
```

## Data Retention Policy

| Data Type | Hot Storage | Archive | Delete |
|-----------|-------------|---------|--------|
| Realtime snapshots | Latest only | N/A | On update |
| State history | 90 days | S3 (1 year) | After 1 year |
| Simulation recordings | 30 days | S3 (180 days) | Configurable |
| Power flow results | 60 days | N/A | After 60 days |
| Annotations | Indefinite | N/A | User-managed |

## Monitoring and Alerts

### Key Metrics

1. **Query Performance**: p95 latency for scene loading
2. **Write Performance**: State update rate (rows/sec)
3. **Storage**: Database size growth rate
4. **Connections**: Active connections, pool saturation

### Alert Thresholds

| Metric | Warning | Critical |
|--------|---------|----------|
| Scene load latency | > 200ms | > 500ms |
| State update lag | > 10 sec | > 30 sec |
| Active connections | > 80% pool | > 95% pool |
| Database size | > 80% disk | > 90% disk |

## Quick Start Guide

### 1. Database Setup

```bash
# Create database
createdb digital_twin

# Apply schema
psql digital_twin < database/schema.sql

# Load seed data
psql digital_twin < database/seed_data.sql
```

### 2. Using Alembic (Recommended)

```bash
# Install dependencies
pip install sqlalchemy alembic psycopg2-binary geoalchemy2

# Run migrations
cd services/gmcp/digital-twin
alembic upgrade head
```

### 3. Verify Installation

```bash
# List tables
psql digital_twin -c "\dt"

# Check record counts
psql digital_twin -c "SELECT 'asset_models' AS table_name, COUNT(*) FROM asset_models
                      UNION ALL SELECT 'equipment_3d_instances', COUNT(*) FROM equipment_3d_instances
                      UNION ALL SELECT 'scene_configurations', COUNT(*) FROM scene_configurations;"
```

### 4. Test Queries

```sql
-- Load scene equipment
SELECT * FROM vw_equipment_visualization WHERE scene_id = :scene_id LIMIT 10;

-- Find alarms
SELECT equipment_id, status, highest_alarm_severity
FROM realtime_state_snapshots
WHERE status IN ('alarm', 'fault')
ORDER BY active_alarms_count DESC;

-- Spatial query
SELECT equipment_id, ST_Distance(geo_location, ST_Point(116.4074, 39.9042, 4326)) AS distance
FROM equipment_3d_instances
WHERE geo_location IS NOT NULL
ORDER BY distance LIMIT 10;
```

## File Structure

```
services/gmcp/digital-twin/
├── database/
│   ├── README.md                    # Quick start guide
│   ├── schema.sql                   # Complete SQL schema
│   └── seed_data.sql                # Sample test data
├── docs/
│   ├── ERD.md                       # Entity relationship diagram
│   ├── DATA_ACCESS_PATTERNS.md      # Query patterns and optimization
│   ├── MIGRATION_STRATEGY.md        # Migration procedures
│   └── SCHEMA_SUMMARY.md            # High-level overview
├── src/
│   └── models.py                    # SQLAlchemy ORM models
├── alembic.ini                      # Migration configuration
└── DATABASE_DESIGN_SUMMARY.md       # This file
```

## Next Steps

### Development Phase

1. Review schema with stakeholders
2. Set up development database
3. Create initial Alembic migrations
4. Load sample data for testing
5. Implement repository layer (database access)
6. Build API endpoints

### Testing Phase

1. Unit tests for ORM models
2. Integration tests for complex queries
3. Performance testing with realistic dataset (10K+ equipment)
4. Load testing for concurrent users
5. Stress testing for state update throughput

### Production Readiness

1. Set up read replicas
2. Configure connection pooling (pgBouncer)
3. Enable partitioning for time-series tables
4. Set up monitoring and alerts
5. Implement backup and disaster recovery
6. Performance tuning based on actual usage patterns

## Support and Maintenance

### Documentation References

- **ERD**: Complete entity relationship diagram with all columns
- **Data Access Patterns**: Common queries and optimization techniques
- **Migration Strategy**: Step-by-step migration procedures
- **Schema Summary**: High-level design decisions and rationale

### Contact

For questions or issues:
1. Check the documentation in `docs/`
2. Review the specs in `/specs/gmcp/03_services/08_digital_twin.md`
3. Contact the GMCP development team

## Version History

| Version | Date | Author | Changes |
|---------|------|--------|---------|
| 1.0 | 2024-01-15 | Data Science Expert | Initial database design for Phase 2 |

---

**Database Design Package**: Complete
**Status**: Ready for Review
**Next Phase**: Implementation (Phase 2)
**Priority**: High (Core GMCP service)

---

## Design Highlights

### What Makes This Design Unique

1. **3D-First Architecture**: Native support for 3D transformations, LOD, and spatial queries
2. **Real-Time Performance**: Denormalized state table optimized for sub-10ms queries
3. **Simulation Framework**: Complete playback and recording infrastructure
4. **Scalability Built-In**: Partitioning, read replicas, and connection pooling from day 1
5. **Comprehensive Documentation**: 80+ pages covering all aspects from ERD to migration

### Design Philosophy

- **Performance over purity**: Denormalization where it improves query speed
- **Flexibility via JSONB**: Structured schema with flexible extension points
- **Production-ready**: Monitoring, migration, and maintenance procedures included
- **Developer-friendly**: Complete ORM models, seed data, and example queries

### Quality Metrics

- **Code Coverage**: Schema includes all requirements from specs
- **Documentation Coverage**: Every table, column, and design decision documented
- **Testing Support**: Seed data and test queries included
- **Production Readiness**: Migration strategy and monitoring plan included

## Conclusion

This database design provides a solid foundation for the Digital Twin service, with:

- Comprehensive schema supporting all functional requirements
- Performance optimizations for real-time visualization
- Scalability architecture for 100K+ equipment
- Complete documentation for development and operations
- Production-ready migration and monitoring strategies

The design is ready for review and implementation in Phase 2 of the Grid AutoPilot project.
