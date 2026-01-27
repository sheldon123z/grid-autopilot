# Shared Alembic Templates

This directory contains standardized Alembic migration templates for Grid AutoPilot services.

## Files

- `env_template.py` - Template for `alembic/env.py` with DATABASE_URL support
- `script.py.mako` - Template for new migration files

## Usage

### Setting up Alembic for a new service

1. Initialize Alembic in your service directory:
   ```bash
   cd services/your-service
   alembic init alembic
   ```

2. Copy the env template:
   ```bash
   cp ../../shared/alembic/env_template.py alembic/env.py
   ```

3. Copy the script template:
   ```bash
   cp ../../shared/alembic/script.py.mako alembic/script.py.mako
   ```

4. Update `alembic/env.py`:
   - Import your service's config and Base
   - Customize the DATABASE_URL source

5. Update `alembic.ini`:
   - Set `sqlalchemy.url` to a placeholder (actual URL comes from env.py)
   ```ini
   sqlalchemy.url = driver://user:pass@localhost/dbname
   ```

### Running migrations

```bash
# Set DATABASE_URL environment variable
export DATABASE_URL=postgresql+asyncpg://user:pass@localhost:5432/dbname

# Or create a .env file with DATABASE_URL

# Create a new migration
alembic revision -m "add user table"

# Apply all migrations
alembic upgrade head

# Rollback last migration
alembic downgrade -1

# Show migration history
alembic history
```

## Best Practices

1. **Always include downgrade()**: Every migration should be reversible
2. **Use descriptive names**: `001_add_user_table.py` not `001_changes.py`
3. **Keep migrations small**: One logical change per migration
4. **Test migrations**: Run `upgrade` and `downgrade` in development
5. **Never modify applied migrations**: Create new migrations instead
