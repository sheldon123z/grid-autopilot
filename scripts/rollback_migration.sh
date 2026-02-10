#!/bin/bash
# Database migration rollback script

set -e

# Configuration
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"
SERVICE_DIR="${PROJECT_ROOT}/services/user_management"
DB_HOST="${DB_HOST:-localhost}"
DB_PORT="${DB_PORT:-5432}"
DB_NAME="${DB_NAME:-grid_autopilot}"
DB_USER="${DB_USER:-postgres}"

cd "${SERVICE_DIR}"

echo "=========================================="
echo "Database Migration Rollback Script"
echo "=========================================="
echo "Service: user-management"
echo "Database: ${DB_NAME}"
echo "Host: ${DB_HOST}:${DB_PORT}"
echo "=========================================="

# Display current migration status
echo "Current migration status:"
alembic current

echo "=========================================="
echo "Rollback Options:"
echo "=========================================="
echo "1. Rollback one migration (alembic downgrade -1)"
echo "2. Rollback to base (alembic downgrade base) - removes all user management tables"
echo "3. Restore from backup (restore_database.sh)"
echo "=========================================="
echo "Choose rollback method (1/2/3):"
read -r choice

case $choice in
    1)
        echo "Rolling back one migration..."
        alembic downgrade -1
        echo "Rollback completed!"
        alembic current
        ;;
    2)
        echo "WARNING: This will remove all user management tables!"
        echo "Press Ctrl+C to cancel, or wait 5 seconds to continue..."
        sleep 5
        echo "Rolling back to base..."
        alembic downgrade base
        echo "Rollback completed!"
        alembic current
        ;;
    3)
        echo "Available backups:"
        ls -lht ./backups/backup_${DB_NAME}_*.sql.dump 2>/dev/null | head -n 10 || {
            echo "No backups found!"
            exit 1
        }
        echo "Enter backup file path:"
        read -r backup_file
        if [ ! -f "$backup_file" ]; then
            echo "Error: Backup file not found: $backup_file"
            exit 1
        fi
        bash "${SCRIPT_DIR}/restore_database.sh" "$backup_file"
        ;;
    *)
        echo "Invalid choice!"
        exit 1
        ;;
esac

echo "=========================================="
echo "Rollback process completed!"
echo "=========================================="

# Verify database state
echo "Verifying database state..."
psql -h "${DB_HOST}" -p "${DB_PORT}" -U "${DB_USER}" -d "${DB_NAME}" \
    -c "SELECT table_name FROM information_schema.tables WHERE table_schema = 'public' ORDER BY table_name;"

echo "=========================================="
