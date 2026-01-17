#!/bin/bash
# Database migration script with backup and rollback support

set -e

# Configuration
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"
SERVICE_DIR="${PROJECT_ROOT}/services/user-management"
DB_HOST="${DB_HOST:-localhost}"
DB_PORT="${DB_PORT:-5432}"
DB_NAME="${DB_NAME:-grid_autopilot}"
DB_USER="${DB_USER:-postgres}"

cd "${SERVICE_DIR}"

echo "=========================================="
echo "Database Migration Script"
echo "=========================================="
echo "Service: user-management"
echo "Database: ${DB_NAME}"
echo "Host: ${DB_HOST}:${DB_PORT}"
echo "=========================================="

# Step 1: Create backup before migration
echo "Step 1: Creating backup before migration..."
bash "${SCRIPT_DIR}/backup_database.sh"

# Store backup file path for potential rollback
LATEST_BACKUP=$(ls -t ./backups/backup_${DB_NAME}_*.sql.dump 2>/dev/null | head -n 1)
echo "Backup created: ${LATEST_BACKUP}"

# Step 2: Check current migration status
echo "=========================================="
echo "Step 2: Checking current migration status..."
alembic current

# Step 3: Run migrations
echo "=========================================="
echo "Step 3: Running database migrations..."
echo "Applying all pending migrations..."

if alembic upgrade head; then
    echo "Migrations applied successfully!"
else
    echo "=========================================="
    echo "ERROR: Migration failed!"
    echo "=========================================="
    echo "Rollback options:"
    echo "1. Automatic rollback to backup: bash ${SCRIPT_DIR}/restore_database.sh ${LATEST_BACKUP}"
    echo "2. Manual rollback: alembic downgrade -1"
    exit 1
fi

# Step 4: Verify migration
echo "=========================================="
echo "Step 4: Verifying migration..."

# Check tables exist
echo "Checking tables..."
psql -h "${DB_HOST}" -p "${DB_PORT}" -U "${DB_USER}" -d "${DB_NAME}" \
    -c "\dt" | grep -E "(organizations|users|roles|permissions|audit_logs)" || {
    echo "ERROR: Expected tables not found!"
    exit 1
}

# Check default organization exists
echo "Checking default organization..."
psql -h "${DB_HOST}" -p "${DB_PORT}" -U "${DB_USER}" -d "${DB_NAME}" \
    -c "SELECT COUNT(*) FROM organizations WHERE slug = 'default';" | grep -q "1" || {
    echo "ERROR: Default organization not found!"
    exit 1
}

# Check system roles exist
echo "Checking system roles..."
psql -h "${DB_HOST}" -p "${DB_PORT}" -U "${DB_USER}" -d "${DB_NAME}" \
    -c "SELECT COUNT(*) FROM roles WHERE is_system = TRUE;" | grep -q "[3-9]" || {
    echo "ERROR: System roles not found!"
    exit 1
}

# Check permissions exist
echo "Checking permissions..."
psql -h "${DB_HOST}" -p "${DB_PORT}" -U "${DB_USER}" -d "${DB_NAME}" \
    -c "SELECT COUNT(*) FROM permissions;" | grep -q "[1-9][0-9]" || {
    echo "ERROR: Permissions not found!"
    exit 1
}

echo "=========================================="
echo "Migration verification passed!"
echo "=========================================="

# Step 5: Display current status
echo "Current migration status:"
alembic current

echo "=========================================="
echo "Migration completed successfully!"
echo "=========================================="
echo "Backup location: ${LATEST_BACKUP}"
echo "To rollback: bash ${SCRIPT_DIR}/rollback_migration.sh"
echo "=========================================="
