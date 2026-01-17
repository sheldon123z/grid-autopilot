#!/bin/bash
# Database backup script for user management migration

set -e

# Configuration
DB_HOST="${DB_HOST:-localhost}"
DB_PORT="${DB_PORT:-5432}"
DB_NAME="${DB_NAME:-grid_autopilot}"
DB_USER="${DB_USER:-postgres}"
BACKUP_DIR="${BACKUP_DIR:-./backups}"
TIMESTAMP=$(date +%Y%m%d_%H%M%S)
BACKUP_FILE="${BACKUP_DIR}/backup_${DB_NAME}_${TIMESTAMP}.sql"

# Create backup directory if not exists
mkdir -p "${BACKUP_DIR}"

echo "=========================================="
echo "Database Backup Script"
echo "=========================================="
echo "Database: ${DB_NAME}"
echo "Host: ${DB_HOST}:${DB_PORT}"
echo "Backup file: ${BACKUP_FILE}"
echo "=========================================="

# Full database backup
echo "Starting full database backup..."
pg_dump -h "${DB_HOST}" -p "${DB_PORT}" -U "${DB_USER}" -d "${DB_NAME}" \
    --format=custom \
    --compress=9 \
    --verbose \
    --file="${BACKUP_FILE}.dump"

# Also create plain SQL backup for easier inspection
pg_dump -h "${DB_HOST}" -p "${DB_PORT}" -U "${DB_USER}" -d "${DB_NAME}" \
    --format=plain \
    --verbose \
    --file="${BACKUP_FILE}"

echo "=========================================="
echo "Backup completed successfully!"
echo "Custom format: ${BACKUP_FILE}.dump"
echo "Plain SQL: ${BACKUP_FILE}"
echo "=========================================="

# Export key tables to CSV for additional safety
echo "Exporting key tables to CSV..."
CSV_DIR="${BACKUP_DIR}/csv_${TIMESTAMP}"
mkdir -p "${CSV_DIR}"

# List of tables to export (add business tables as needed)
TABLES=(
    "organizations"
    "users"
    "roles"
    "permissions"
    "role_permissions"
    "user_roles"
)

for table in "${TABLES[@]}"; do
    if psql -h "${DB_HOST}" -p "${DB_PORT}" -U "${DB_USER}" -d "${DB_NAME}" \
        -c "SELECT COUNT(*) FROM ${table}" > /dev/null 2>&1; then
        echo "Exporting ${table}..."
        psql -h "${DB_HOST}" -p "${DB_PORT}" -U "${DB_USER}" -d "${DB_NAME}" \
            -c "COPY ${table} TO STDOUT WITH CSV HEADER" > "${CSV_DIR}/${table}.csv"
    else
        echo "Table ${table} does not exist yet, skipping..."
    fi
done

echo "CSV exports completed: ${CSV_DIR}"
echo "=========================================="
echo "Backup process completed!"
echo "=========================================="

# Display backup size
du -h "${BACKUP_FILE}.dump"
du -h "${BACKUP_FILE}"
du -sh "${CSV_DIR}"
