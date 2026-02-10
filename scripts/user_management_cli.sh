#!/bin/bash
# User Management CLI - Simplified command interface

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"
SERVICE_DIR="${PROJECT_ROOT}/services/user_management"

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Print colored output
print_info() {
    echo -e "${BLUE}ℹ${NC} $1"
}

print_success() {
    echo -e "${GREEN}✓${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}⚠${NC} $1"
}

print_error() {
    echo -e "${RED}✗${NC} $1"
}

print_header() {
    echo ""
    echo "=========================================="
    echo "$1"
    echo "=========================================="
}

# Show help
show_help() {
    cat << EOF
User Management CLI

Usage: $0 <command> [options]

Commands:
    setup           - Setup service (install dependencies)
    migrate         - Run database migration (backup + migrate + verify)
    rollback        - Rollback migration (interactive)
    backup          - Create database backup
    restore <file>  - Restore from backup
    verify          - Verify migration status
    test            - Run tests
    status          - Show current migration status
    clean           - Clean up test databases and backups (>30 days)
    help            - Show this help message

Examples:
    $0 setup                                    # First time setup
    $0 migrate                                  # Run migration
    $0 verify                                   # Check migration status
    $0 test                                     # Run all tests
    $0 restore backups/backup_20260117.sql.dump # Restore from backup

Environment Variables:
    DB_HOST         - Database host (default: localhost)
    DB_PORT         - Database port (default: 5432)
    DB_NAME         - Database name (default: grid_autopilot)
    DB_USER         - Database user (default: postgres)
    BACKUP_DIR      - Backup directory (default: ./backups)

EOF
}

# Setup service
setup_service() {
    print_header "Setting Up User Management Service"

    # Check Python version
    print_info "Checking Python version..."
    if ! command -v python3 &> /dev/null; then
        print_error "Python 3 not found. Please install Python 3.11+"
        exit 1
    fi
    python_version=$(python3 --version | cut -d' ' -f2)
    print_success "Python ${python_version} found"

    # Install dependencies
    print_info "Installing dependencies..."
    cd "${SERVICE_DIR}"
    pip install -r requirements.txt > /dev/null 2>&1
    print_success "Dependencies installed"

    # Create .env if not exists
    if [ ! -f "${SERVICE_DIR}/.env" ]; then
        print_info "Creating .env file from template..."
        cp "${SERVICE_DIR}/.env.example" "${SERVICE_DIR}/.env"
        print_warning "Please edit .env file with your database credentials"
        print_warning "File location: ${SERVICE_DIR}/.env"
    else
        print_success ".env file already exists"
    fi

    # Create backup directory
    mkdir -p "${SERVICE_DIR}/backups"
    print_success "Backup directory created"

    print_success "Setup completed!"
    print_info "Next steps:"
    echo "  1. Edit ${SERVICE_DIR}/.env with your database credentials"
    echo "  2. Run: $0 migrate"
}

# Run migration
run_migration() {
    print_header "Running Database Migration"
    bash "${SCRIPT_DIR}/migrate_database.sh"
}

# Rollback migration
rollback_migration() {
    print_header "Rolling Back Migration"
    bash "${SCRIPT_DIR}/rollback_migration.sh"
}

# Create backup
create_backup() {
    print_header "Creating Database Backup"
    bash "${SCRIPT_DIR}/backup_database.sh"
}

# Restore from backup
restore_backup() {
    if [ -z "$1" ]; then
        print_error "Please specify backup file"
        echo "Usage: $0 restore <backup_file>"
        echo ""
        echo "Available backups:"
        ls -lht "${SERVICE_DIR}/backups"/*.dump 2>/dev/null | head -n 10 || echo "No backups found"
        exit 1
    fi

    print_header "Restoring Database from Backup"
    bash "${SCRIPT_DIR}/restore_database.sh" "$1"
}

# Verify migration
verify_migration() {
    print_header "Verifying Migration Status"
    bash "${SCRIPT_DIR}/verify_migration.sh"
}

# Run tests
run_tests() {
    print_header "Running Tests"

    cd "${SERVICE_DIR}"

    # Check if pytest is installed
    if ! command -v pytest &> /dev/null; then
        print_error "pytest not found. Installing..."
        pip install pytest pytest-asyncio pytest-cov
    fi

    # Run tests
    print_info "Running migration tests..."
    pytest tests/test_migrations.py -v

    print_success "All tests passed!"
}

# Show migration status
show_status() {
    print_header "Current Migration Status"

    cd "${SERVICE_DIR}"

    # Check if alembic is installed
    if ! command -v alembic &> /dev/null; then
        print_error "Alembic not found. Please run: $0 setup"
        exit 1
    fi

    # Show current revision
    print_info "Current database revision:"
    alembic current

    echo ""
    print_info "Migration history:"
    alembic history

    echo ""
    print_info "Database tables:"
    psql -h "${DB_HOST:-localhost}" -p "${DB_PORT:-5432}" -U "${DB_USER:-postgres}" -d "${DB_NAME:-grid_autopilot}" \
        -c "\dt" 2>/dev/null || print_warning "Cannot connect to database"
}

# Clean up old backups
clean_backups() {
    print_header "Cleaning Up Old Data"

    # Clean old backups (>30 days)
    print_info "Removing backups older than 30 days..."
    find "${SERVICE_DIR}/backups" -name "*.dump" -mtime +30 -delete 2>/dev/null || true
    find "${SERVICE_DIR}/backups" -name "*.sql" -mtime +30 -delete 2>/dev/null || true
    find "${SERVICE_DIR}/backups" -type d -name "csv_*" -mtime +30 -exec rm -rf {} + 2>/dev/null || true
    print_success "Old backups cleaned"

    # Clean test database
    print_info "Cleaning test database..."
    psql -h "${DB_HOST:-localhost}" -p "${DB_PORT:-5432}" -U "${DB_USER:-postgres}" \
        -c "DROP DATABASE IF EXISTS grid_autopilot_test;" 2>/dev/null || print_warning "Test database not found"
    print_success "Test database cleaned"

    # Clean Python cache
    print_info "Cleaning Python cache..."
    find "${SERVICE_DIR}" -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
    find "${SERVICE_DIR}" -type f -name "*.pyc" -delete 2>/dev/null || true
    print_success "Python cache cleaned"

    print_success "Cleanup completed!"
}

# Main command dispatcher
case "$1" in
    setup)
        setup_service
        ;;
    migrate)
        run_migration
        ;;
    rollback)
        rollback_migration
        ;;
    backup)
        create_backup
        ;;
    restore)
        restore_backup "$2"
        ;;
    verify)
        verify_migration
        ;;
    test)
        run_tests
        ;;
    status)
        show_status
        ;;
    clean)
        clean_backups
        ;;
    help|--help|-h)
        show_help
        ;;
    *)
        print_error "Unknown command: $1"
        echo ""
        show_help
        exit 1
        ;;
esac
