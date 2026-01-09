# Digital Twin Service - Migration Strategy

## Overview

This document outlines the database migration strategy for the Digital Twin service, including initial setup, version management, rollback procedures, and production deployment considerations.

## Migration Tool

We use **Alembic** (SQLAlchemy's migration tool) for managing database schema changes. Alembic provides:

- Version-controlled schema changes
- Auto-generation of migrations from model changes
- Safe rollback capabilities
- Production-ready migration scripts

## Directory Structure

```
services/gmcp/digital-twin/
├── alembic/
│   ├── versions/           # Migration scripts
│   │   ├── 001_initial_schema.py
│   │   ├── 002_add_indexes.py
│   │   └── 003_partitioning.py
│   ├── env.py              # Alembic environment configuration
│   └── script.py.mako      # Migration template
├── alembic.ini             # Alembic configuration
├── database/
│   ├── schema.sql          # Reference schema (for documentation)
│   └── seed_data.sql       # Initial data
└── src/
    └── models.py           # SQLAlchemy models
```

## Initial Setup

### 1. Install Alembic

```bash
cd services/gmcp/digital-twin
pip install alembic psycopg2-binary sqlalchemy geoalchemy2
```

### 2. Initialize Alembic

```bash
# Initialize Alembic in the project
alembic init alembic

# This creates:
# - alembic.ini
# - alembic/ directory
# - alembic/env.py
```

### 3. Configure Alembic

Edit `alembic.ini`:

```ini
[alembic]
# Path to migration scripts
script_location = alembic

# Database connection string (use environment variable in production)
sqlalchemy.url = postgresql://user:password@localhost:5432/digital_twin

# Timezone settings
timezone = UTC

[loggers]
keys = root,sqlalchemy,alembic

[handlers]
keys = console

[formatters]
keys = generic

[logger_root]
level = WARN
handlers = console
qualname =

[logger_sqlalchemy]
level = WARN
handlers =
qualname = sqlalchemy.engine

[logger_alembic]
level = INFO
handlers =
qualname = alembic

[handler_console]
class = StreamHandler
args = (sys.stderr,)
level = NOTSET
formatter = generic

[formatter_generic]
format = %(levelname)-5.5s [%(name)s] %(message)s
datefmt = %H:%M:%S
```

Edit `alembic/env.py` to import models:

```python
from logging.config import fileConfig
from sqlalchemy import engine_from_config, pool
from alembic import context
import os
import sys

# Add project root to Python path
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

# Import your models
from src.models import Base

# Alembic Config object
config = context.config

# Setup logging
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

# Set target metadata for autogenerate
target_metadata = Base.metadata

def get_url():
    """Get database URL from environment or config."""
    return os.getenv("DATABASE_URL") or config.get_main_option("sqlalchemy.url")

def run_migrations_offline():
    """Run migrations in 'offline' mode."""
    url = get_url()
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        compare_type=True,
        compare_server_default=True,
    )

    with context.begin_transaction():
        context.run_migrations()

def run_migrations_online():
    """Run migrations in 'online' mode."""
    configuration = config.get_section(config.config_ini_section)
    configuration["sqlalchemy.url"] = get_url()
    connectable = engine_from_config(
        configuration,
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )

    with connectable.connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
            compare_type=True,
            compare_server_default=True,
        )

        with context.begin_transaction():
            context.run_migrations()

if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
```

## Migration Phases

### Phase 1: Core Schema (Initial Migration)

**Goal**: Create core tables for 3D assets and scene management.

**Migration**: `001_initial_schema.py`

```bash
# Create initial migration
alembic revision -m "initial schema - assets, scenes, equipment instances"
```

**Migration content**:

```python
"""initial schema - assets, scenes, equipment instances

Revision ID: 001_initial_schema
Revises:
Create Date: 2024-01-15 10:00:00.000000

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql
from geoalchemy2 import Geography

# revision identifiers
revision = '001_initial_schema'
down_revision = None
branch_labels = None
depends_on = None


def upgrade():
    # Enable extensions
    op.execute('CREATE EXTENSION IF NOT EXISTS "pgcrypto"')
    op.execute('CREATE EXTENSION IF NOT EXISTS "postgis"')

    # Create asset_models table
    op.create_table(
        'asset_models',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('model_code', sa.String(100), unique=True, nullable=False),
        sa.Column('name', sa.String(255), nullable=False),
        sa.Column('equipment_type', sa.String(50), nullable=False),
        sa.Column('manufacturer', sa.String(100)),
        sa.Column('model_version', sa.String(50), server_default='1.0'),
        sa.Column('geometry_url', sa.Text, nullable=False),
        sa.Column('texture_urls', postgresql.JSONB, server_default='[]'),
        sa.Column('lod_urls', postgresql.JSONB, server_default='{}'),
        sa.Column('bbox_min_x', sa.Double),
        sa.Column('bbox_min_y', sa.Double),
        sa.Column('bbox_min_z', sa.Double),
        sa.Column('bbox_max_x', sa.Double),
        sa.Column('bbox_max_y', sa.Double),
        sa.Column('bbox_max_z', sa.Double),
        sa.Column('default_color', sa.String(20)),
        sa.Column('transparency', sa.Float, server_default='1.0'),
        sa.Column('file_size_bytes', sa.BigInteger),
        sa.Column('polygon_count', sa.Integer),
        sa.Column('vertex_count', sa.Integer),
        sa.Column('material_count', sa.Integer),
        sa.Column('status', sa.String(20), server_default='active'),
        sa.Column('tags', postgresql.ARRAY(sa.String(50)), server_default='{}'),
        sa.Column('metadata', postgresql.JSONB, server_default='{}'),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column('created_by', sa.String(100)),
        sa.CheckConstraint("transparency >= 0 AND transparency <= 1"),
        sa.CheckConstraint("status IN ('active', 'deprecated', 'testing')"),
    )

    # Create scene_configurations table
    op.create_table(
        'scene_configurations',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('name', sa.String(255), nullable=False),
        sa.Column('description', sa.Text),
        sa.Column('scene_type', sa.String(50), server_default='substation'),
        sa.Column('substation_ids', postgresql.ARRAY(sa.String(100)), server_default='{}'),
        sa.Column('region', sa.String(100)),
        sa.Column('voltage_levels', postgresql.ARRAY(sa.String(20)), server_default='{}'),
        sa.Column('camera_type', sa.String(20), server_default='perspective'),
        sa.Column('camera_position_x', sa.Double, server_default='0'),
        sa.Column('camera_position_y', sa.Double, server_default='0'),
        sa.Column('camera_position_z', sa.Double, server_default='100'),
        sa.Column('camera_target_x', sa.Double, server_default='0'),
        sa.Column('camera_target_y', sa.Double, server_default='0'),
        sa.Column('camera_target_z', sa.Double, server_default='0'),
        sa.Column('camera_fov', sa.Float, server_default='60'),
        sa.Column('camera_near', sa.Float, server_default='0.1'),
        sa.Column('camera_far', sa.Float, server_default='10000'),
        sa.Column('ambient_light_color', sa.String(20), server_default='#ffffff'),
        sa.Column('ambient_light_intensity', sa.Float, server_default='0.5'),
        sa.Column('directional_lights', postgresql.JSONB, server_default='[]'),
        sa.Column('background_color', sa.String(20), server_default='#87CEEB'),
        sa.Column('background_type', sa.String(20), server_default='color'),
        sa.Column('background_url', sa.Text),
        sa.Column('show_grid', sa.Boolean, server_default='true'),
        sa.Column('grid_size', sa.Float, server_default='100'),
        sa.Column('grid_divisions', sa.Integer, server_default='10'),
        sa.Column('show_axes', sa.Boolean, server_default='false'),
        sa.Column('antialiasing', sa.Boolean, server_default='true'),
        sa.Column('shadows', sa.Boolean, server_default='true'),
        sa.Column('shadow_map_size', sa.Integer, server_default='2048'),
        sa.Column('lod_enabled', sa.Boolean, server_default='true'),
        sa.Column('lod_distances', postgresql.JSONB, server_default='[50, 100, 200]'),
        sa.Column('is_default', sa.Boolean, server_default='false'),
        sa.Column('is_public', sa.Boolean, server_default='true'),
        sa.Column('owner_id', sa.String(100)),
        sa.Column('thumbnail_url', sa.Text),
        sa.Column('tags', postgresql.ARRAY(sa.String(50)), server_default='{}'),
        sa.Column('metadata', postgresql.JSONB, server_default='{}'),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now()),
    )

    # Create equipment_3d_instances table
    op.create_table(
        'equipment_3d_instances',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('equipment_id', sa.String(100), nullable=False),
        sa.Column('equipment_type', sa.String(50), nullable=False),
        sa.Column('asset_model_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('position_x', sa.Double, nullable=False, server_default='0'),
        sa.Column('position_y', sa.Double, nullable=False, server_default='0'),
        sa.Column('position_z', sa.Double, nullable=False, server_default='0'),
        sa.Column('rotation_x', sa.Double, nullable=False, server_default='0'),
        sa.Column('rotation_y', sa.Double, nullable=False, server_default='0'),
        sa.Column('rotation_z', sa.Double, nullable=False, server_default='0'),
        sa.Column('scale_x', sa.Double, nullable=False, server_default='1.0'),
        sa.Column('scale_y', sa.Double, nullable=False, server_default='1.0'),
        sa.Column('scale_z', sa.Double, nullable=False, server_default='1.0'),
        sa.Column('geo_location', Geography('POINT', srid=4326)),
        sa.Column('geo_elevation', sa.Double),
        sa.Column('override_color', sa.String(20)),
        sa.Column('opacity', sa.Float, server_default='1.0'),
        sa.Column('visible', sa.Boolean, server_default='true'),
        sa.Column('highlight_state', sa.String(20), server_default='none'),
        sa.Column('animation_state', sa.String(50)),
        sa.Column('animation_progress', sa.Float, server_default='0'),
        sa.Column('parent_instance_id', postgresql.UUID(as_uuid=True)),
        sa.Column('scene_id', postgresql.UUID(as_uuid=True)),
        sa.Column('custom_properties', postgresql.JSONB, server_default='{}'),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.ForeignKeyConstraint(['asset_model_id'], ['asset_models.id'], ondelete='RESTRICT'),
        sa.ForeignKeyConstraint(['scene_id'], ['scene_configurations.id']),
        sa.ForeignKeyConstraint(['parent_instance_id'], ['equipment_3d_instances.id'], ondelete='CASCADE'),
        sa.UniqueConstraint('equipment_id', 'scene_id', name='unique_equipment_scene'),
        sa.CheckConstraint("opacity >= 0 AND opacity <= 1"),
        sa.CheckConstraint("animation_progress >= 0 AND animation_progress <= 1"),
    )

    # Create scene_viewpoints table
    op.create_table(
        'scene_viewpoints',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('scene_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('name', sa.String(255), nullable=False),
        sa.Column('description', sa.Text),
        sa.Column('camera_position_x', sa.Double, nullable=False),
        sa.Column('camera_position_y', sa.Double, nullable=False),
        sa.Column('camera_position_z', sa.Double, nullable=False),
        sa.Column('camera_target_x', sa.Double, nullable=False),
        sa.Column('camera_target_y', sa.Double, nullable=False),
        sa.Column('camera_target_z', sa.Double, nullable=False),
        sa.Column('camera_fov', sa.Float, server_default='60'),
        sa.Column('display_order', sa.Integer, server_default='0'),
        sa.Column('thumbnail_url', sa.Text),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.ForeignKeyConstraint(['scene_id'], ['scene_configurations.id'], ondelete='CASCADE'),
    )


def downgrade():
    op.drop_table('scene_viewpoints')
    op.drop_table('equipment_3d_instances')
    op.drop_table('scene_configurations')
    op.drop_table('asset_models')
    op.execute('DROP EXTENSION IF EXISTS "postgis"')
    op.execute('DROP EXTENSION IF EXISTS "pgcrypto"')
```

**Run migration**:

```bash
# Apply migration
alembic upgrade head

# Check current version
alembic current

# View migration history
alembic history
```

### Phase 2: Indexes and Performance

**Migration**: `002_add_indexes.py`

```bash
alembic revision -m "add indexes for performance"
```

**Migration content**:

```python
"""add indexes for performance

Revision ID: 002_add_indexes
Revises: 001_initial_schema
Create Date: 2024-01-15 11:00:00.000000

"""
from alembic import op

revision = '002_add_indexes'
down_revision = '001_initial_schema'
branch_labels = None
depends_on = None


def upgrade():
    # Asset models indexes
    op.create_index('idx_asset_models_equipment_type', 'asset_models', ['equipment_type'])
    op.create_index('idx_asset_models_status', 'asset_models', ['status'])
    op.create_index('idx_asset_models_tags', 'asset_models', ['tags'], postgresql_using='gin')

    # Equipment instances indexes
    op.create_index('idx_equipment_3d_equipment_id', 'equipment_3d_instances', ['equipment_id'])
    op.create_index('idx_equipment_3d_scene_id', 'equipment_3d_instances', ['scene_id'])
    op.create_index('idx_equipment_3d_parent', 'equipment_3d_instances', ['parent_instance_id'])
    op.create_index('idx_equipment_3d_geo_location', 'equipment_3d_instances', ['geo_location'], postgresql_using='gist')

    # Partial index for highlighted equipment
    op.execute("""
        CREATE INDEX idx_equipment_3d_highlight ON equipment_3d_instances(highlight_state)
        WHERE highlight_state != 'none'
    """)

    # Scene configurations indexes
    op.create_index('idx_scenes_type', 'scene_configurations', ['scene_type'])
    op.create_index('idx_scenes_owner', 'scene_configurations', ['owner_id'])
    op.create_index('idx_scenes_substation_ids', 'scene_configurations', ['substation_ids'], postgresql_using='gin')

    # Partial index for default scene
    op.execute("""
        CREATE INDEX idx_scenes_default ON scene_configurations(is_default)
        WHERE is_default = true
    """)

    # Scene viewpoints indexes
    op.create_index('idx_viewpoints_scene', 'scene_viewpoints', ['scene_id', 'display_order'])


def downgrade():
    op.drop_index('idx_viewpoints_scene')
    op.drop_index('idx_scenes_default')
    op.drop_index('idx_scenes_substation_ids')
    op.drop_index('idx_scenes_owner')
    op.drop_index('idx_scenes_type')
    op.drop_index('idx_equipment_3d_highlight')
    op.drop_index('idx_equipment_3d_geo_location')
    op.drop_index('idx_equipment_3d_parent')
    op.drop_index('idx_equipment_3d_scene_id')
    op.drop_index('idx_equipment_3d_equipment_id')
    op.drop_index('idx_asset_models_tags')
    op.drop_index('idx_asset_models_status')
    op.drop_index('idx_asset_models_equipment_type')
```

### Phase 3: State Management Tables

**Migration**: `003_state_management.py`

```bash
alembic revision -m "add state management tables"
```

Similar pattern for remaining table groups (realtime_state_snapshots, state_history, simulation tables, etc.)

### Phase 4: Triggers and Views

**Migration**: `004_triggers_and_views.py`

```python
def upgrade():
    # Create update timestamp trigger function
    op.execute("""
        CREATE OR REPLACE FUNCTION update_updated_at_column()
        RETURNS TRIGGER AS $$
        BEGIN
            NEW.updated_at = NOW();
            RETURN NEW;
        END;
        $$ LANGUAGE plpgsql;
    """)

    # Apply trigger to tables
    op.execute("""
        CREATE TRIGGER update_asset_models_updated_at
        BEFORE UPDATE ON asset_models
        FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();
    """)

    # Create views
    op.execute("""
        CREATE OR REPLACE VIEW vw_equipment_visualization AS
        SELECT ...
    """)
```

## Environment-Specific Configuration

### Development Environment

```bash
# .env.development
DATABASE_URL=postgresql://dev_user:dev_pass@localhost:5432/digital_twin_dev
```

### Staging Environment

```bash
# .env.staging
DATABASE_URL=postgresql://staging_user:staging_pass@staging-db:5432/digital_twin_staging
```

### Production Environment

```bash
# Use secrets management (AWS Secrets Manager, Vault, etc.)
DATABASE_URL=postgresql://prod_user:${DB_PASSWORD}@prod-db:5432/digital_twin_prod
```

## Migration Workflow

### Development Workflow

1. **Make model changes** in `src/models.py`
2. **Auto-generate migration**:
   ```bash
   alembic revision --autogenerate -m "description of changes"
   ```
3. **Review generated migration** (always verify!)
4. **Test migration**:
   ```bash
   alembic upgrade head
   alembic downgrade -1  # Test rollback
   alembic upgrade head  # Re-apply
   ```
5. **Commit migration file** to version control

### Testing Migrations

Create a test script:

```python
# tests/test_migrations.py
import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine

def test_migrations_up_down():
    """Test that migrations can be applied and rolled back."""
    alembic_cfg = Config("alembic.ini")
    alembic_cfg.set_main_option("sqlalchemy.url", "postgresql://test_user@localhost/digital_twin_test")

    # Apply all migrations
    command.upgrade(alembic_cfg, "head")

    # Rollback to base
    command.downgrade(alembic_cfg, "base")

    # Re-apply
    command.upgrade(alembic_cfg, "head")
```

### Production Deployment

**Pre-Deployment Checklist**:

1. Backup current database:
   ```bash
   pg_dump -h prod-db -U prod_user -Fc digital_twin_prod > backup_$(date +%Y%m%d_%H%M%S).dump
   ```

2. Review migration scripts in staging

3. Estimate migration duration (test on staging with production-size data)

4. Plan maintenance window if needed

**Deployment Steps**:

```bash
# 1. Set production database URL
export DATABASE_URL="postgresql://prod_user:password@prod-db:5432/digital_twin_prod"

# 2. Show current version
alembic current

# 3. Show pending migrations
alembic history

# 4. Dry-run (show SQL without executing)
alembic upgrade head --sql > migration.sql
# Review migration.sql

# 5. Apply migrations (with logging)
alembic upgrade head 2>&1 | tee migration_$(date +%Y%m%d_%H%M%S).log

# 6. Verify migration
alembic current
```

**Rollback Procedure** (if needed):

```bash
# Rollback to previous version
alembic downgrade -1

# Or rollback to specific version
alembic downgrade <revision_id>

# Restore from backup (last resort)
pg_restore -h prod-db -U prod_user -d digital_twin_prod backup_20240115_120000.dump
```

## Zero-Downtime Migrations

For production systems that require zero downtime:

### Strategy 1: Backward-Compatible Changes

**Add Column** (safe):
```python
def upgrade():
    # Add nullable column
    op.add_column('equipment_3d_instances', sa.Column('new_field', sa.String(100)))

    # Populate data (in batches)
    # Make non-nullable if needed (separate migration)
```

**Drop Column** (use multi-step):
```python
# Migration 1: Make column nullable, stop writing to it (deploy app)
# Migration 2: Remove column (after old app version retired)
```

### Strategy 2: Expand-Contract Pattern

**Rename Column**:

Step 1 (Expand):
```python
def upgrade():
    # Add new column
    op.add_column('table', sa.Column('new_name', sa.String(100)))
    # Copy data
    op.execute("UPDATE table SET new_name = old_name")
```

Step 2 (Deploy app that writes to both columns)

Step 3 (Contract):
```python
def upgrade():
    # Drop old column
    op.drop_column('table', 'old_name')
```

## Data Migration

For large data transformations, use batching:

```python
def upgrade():
    # Get connection
    connection = op.get_bind()

    # Process in batches
    batch_size = 1000
    offset = 0

    while True:
        result = connection.execute(f"""
            SELECT id, old_value
            FROM table
            ORDER BY id
            LIMIT {batch_size}
            OFFSET {offset}
        """)

        rows = result.fetchall()
        if not rows:
            break

        # Transform data
        for row in rows:
            new_value = transform(row.old_value)
            connection.execute(
                "UPDATE table SET new_value = %s WHERE id = %s",
                (new_value, row.id)
            )

        offset += batch_size
        print(f"Processed {offset} rows...")
```

## Monitoring and Alerts

### Track Migration Status

```sql
-- Create migration log table
CREATE TABLE migration_log (
    id SERIAL PRIMARY KEY,
    revision VARCHAR(50) NOT NULL,
    started_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    completed_at TIMESTAMP WITH TIME ZONE,
    status VARCHAR(20), -- running, completed, failed
    error_message TEXT
);
```

### Alert on Long-Running Migrations

```sql
-- Query to monitor active migrations
SELECT
    pid,
    now() - query_start AS duration,
    state,
    query
FROM pg_stat_activity
WHERE query LIKE '%alembic%'
  AND state != 'idle';
```

## Summary

### Best Practices

1. Always review auto-generated migrations
2. Test migrations on staging with production-size data
3. Include rollback procedures
4. Use transactions for data migrations
5. Monitor migration performance
6. Keep migrations small and focused
7. Never modify committed migrations (create new ones)
8. Document complex migrations

### Migration Timeline for Production

| Phase | Duration | Downtime |
|-------|----------|----------|
| Phase 1: Core schema | 5-10 min | No |
| Phase 2: Indexes | 10-20 min | No (use CONCURRENTLY) |
| Phase 3: State tables | 5-10 min | No |
| Phase 4: Triggers/Views | 2-5 min | No |

**Total estimated time**: 22-45 minutes for initial deployment
