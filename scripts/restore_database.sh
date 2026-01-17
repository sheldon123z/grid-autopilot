#!/bin/bash
# Database restore script for rollback

set -e

# Configuration
DB_HOST="${DB_HOST:-localhost}"
DB_PORT="${DB_PORT:-5432}"
DB_NAME="${DB_NAME:-grid_autopilot}"
DB_USER="${DB_USER:-postgres}"
BACKUP_FILE="$1"

if [ -z "$BACKUP_FILE" ]; then
    echo "Usage: $0 <backup_file>"
    echo "Example: $0 ./backups/backup_grid_autopilot_20260117_120000.sql.dump"
    exit 1
fi

if [ ! -f "$BACKUP_FILE" ]; then
    echo "Error: Backup file not found: $BACKUP_FILE"
    exit 1
fi

echo "=========================================="
echo "Database Restore Script"
echo "=========================================="
echo "Database: ${DB_NAME}"
echo "Host: ${DB_HOST}:${DB_PORT}"
echo "Backup file: ${BACKUP_FILE}"
echo "=========================================="
echo "WARNING: This will overwrite the current database!"
echo "Press Ctrl+C to cancel, or wait 10 seconds to continue..."
sleep 10

echo "Starting database restore..."

# Determine backup format
if [[ "$BACKUP_FILE" == *.dump ]]; then
    # Custom format restore
    echo "Restoring from custom format backup..."
    pg_restore -h "${DB_HOST}" -p "${DB_PORT}" -U "${DB_USER}" -d "${DB_NAME}" \
        --clean \
        --if-exists \
        --verbose \
        "${BACKUP_FILE}"
else
    # Plain SQL restore
    echo "Restoring from plain SQL backup..."
    psql -h "${DB_HOST}" -p "${DB_PORT}" -U "${DB_USER}" -d "${DB_NAME}" \
        -f "${BACKUP_FILE}"
fi

echo "=========================================="
echo "Database restore completed successfully!"
echo "=========================================="

# Verify tables
echo "Verifying tables..."
psql -h "${DB_HOST}" -p "${DB_PORT}" -U "${DB_USER}" -d "${DB_NAME}" \
    -c "\dt" | grep -E "(organizations|users|roles|permissions)"

echo "=========================================="
echo "Restore process completed!"
echo "=========================================="
