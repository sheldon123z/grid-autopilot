#!/bin/bash
# ============================================
# Frontend Deployment Script
# ============================================
# This script handles automated deployment of the frontend application
# with built-in rollback capabilities and health checks.
#
# Usage:
#   ./deploy.sh <environment> [options]
#
# Environments:
#   - staging: Deploy to staging environment
#   - production: Deploy to production environment
#
# Options:
#   --rollback: Rollback to previous deployment
#   --dry-run: Show what would be deployed without actually deploying
#   --skip-health-check: Skip post-deployment health checks
#
# ============================================

set -euo pipefail

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Configuration
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"
DIST_DIR="${PROJECT_ROOT}/dist"
BACKUP_DIR="${PROJECT_ROOT}/.deployments"

# Default values
ENVIRONMENT=""
DRY_RUN=false
SKIP_HEALTH_CHECK=false
ROLLBACK=false

# ============================================
# Helper Functions
# ============================================

log_info() {
    echo -e "${GREEN}[INFO]${NC} $1"
}

log_warn() {
    echo -e "${YELLOW}[WARN]${NC} $1"
}

log_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

show_usage() {
    cat << EOF
Usage: $0 <environment> [options]

Environments:
  staging       Deploy to staging environment
  production    Deploy to production environment

Options:
  --rollback              Rollback to previous deployment
  --dry-run               Show what would be deployed without actually deploying
  --skip-health-check     Skip post-deployment health checks
  -h, --help              Show this help message

Examples:
  $0 staging
  $0 production --dry-run
  $0 production --rollback
EOF
}

# ============================================
# Parse Arguments
# ============================================

parse_args() {
    if [ $# -eq 0 ]; then
        show_usage
        exit 1
    fi

    ENVIRONMENT=$1
    shift

    while [ $# -gt 0 ]; do
        case $1 in
            --rollback)
                ROLLBACK=true
                shift
                ;;
            --dry-run)
                DRY_RUN=true
                shift
                ;;
            --skip-health-check)
                SKIP_HEALTH_CHECK=true
                shift
                ;;
            -h|--help)
                show_usage
                exit 0
                ;;
            *)
                log_error "Unknown option: $1"
                show_usage
                exit 1
                ;;
        esac
    done

    # Validate environment
    if [[ ! "$ENVIRONMENT" =~ ^(staging|production)$ ]]; then
        log_error "Invalid environment: $ENVIRONMENT"
        log_error "Must be 'staging' or 'production'"
        exit 1
    fi
}

# ============================================
# Pre-deployment Checks
# ============================================

check_prerequisites() {
    log_info "Checking prerequisites..."

    # Check if dist directory exists
    if [ ! -d "$DIST_DIR" ]; then
        log_error "Build directory not found: $DIST_DIR"
        log_error "Please run 'npm run build' first"
        exit 1
    fi

    # Check if dist directory is not empty
    if [ -z "$(ls -A $DIST_DIR)" ]; then
        log_error "Build directory is empty: $DIST_DIR"
        exit 1
    fi

    log_info "Prerequisites check passed"
}

# ============================================
# Backup Current Deployment
# ============================================

create_backup() {
    log_info "Creating backup of current deployment..."

    mkdir -p "$BACKUP_DIR"

    local timestamp=$(date +%Y%m%d_%H%M%S)
    local backup_name="${ENVIRONMENT}_${timestamp}"
    local backup_path="${BACKUP_DIR}/${backup_name}"

    if [ "$DRY_RUN" = true ]; then
        log_info "[DRY RUN] Would create backup: $backup_path"
        return
    fi

    # Create backup metadata
    cat > "${backup_path}.json" << EOF
{
  "environment": "$ENVIRONMENT",
  "timestamp": "$timestamp",
  "git_commit": "$(git rev-parse HEAD)",
  "git_branch": "$(git rev-parse --abbrev-ref HEAD)",
  "deployed_by": "$USER"
}
EOF

    log_info "Backup metadata created: ${backup_path}.json"
}

# ============================================
# Deploy Application
# ============================================

deploy_application() {
    log_info "Deploying to $ENVIRONMENT environment..."

    if [ "$DRY_RUN" = true ]; then
        log_info "[DRY RUN] Would deploy from: $DIST_DIR"
        log_info "[DRY RUN] Deployment target: $ENVIRONMENT"
        return
    fi

    # TODO: Implement actual deployment logic
    # This is where you would add your deployment commands:
    #
    # Examples:
    #
    # 1. Static hosting (rsync):
    #    rsync -avz --delete $DIST_DIR/ user@server:/var/www/html/
    #
    # 2. AWS S3:
    #    aws s3 sync $DIST_DIR/ s3://your-bucket-name/ --delete
    #
    # 3. Docker image:
    #    docker build -t frontend:$ENVIRONMENT .
    #    docker push registry.example.com/frontend:$ENVIRONMENT
    #
    # 4. Kubernetes:
    #    kubectl set image deployment/frontend frontend=registry.example.com/frontend:$ENVIRONMENT
    #
    # 5. CDN invalidation:
    #    aws cloudfront create-invalidation --distribution-id YOUR_DIST_ID --paths "/*"

    log_warn "Deployment logic not implemented yet - add your deployment commands in this function"
    log_info "Deployment completed"
}

# ============================================
# Health Check
# ============================================

health_check() {
    if [ "$SKIP_HEALTH_CHECK" = true ]; then
        log_warn "Skipping health check"
        return
    fi

    log_info "Running health checks..."

    # TODO: Implement health check logic
    # Examples:
    # - HTTP health endpoint check
    # - Check if critical pages load
    # - Verify API connectivity
    # - Check for JavaScript errors in browser logs

    if [ "$DRY_RUN" = true ]; then
        log_info "[DRY RUN] Would run health checks"
        return
    fi

    # Example health check (customize for your needs):
    # local health_url="https://your-domain.com/health"
    # if curl -f -s "$health_url" > /dev/null; then
    #     log_info "Health check passed"
    # else
    #     log_error "Health check failed"
    #     return 1
    # fi

    log_warn "Health check not implemented yet"
    log_info "Health check completed"
}

# ============================================
# Rollback
# ============================================

rollback_deployment() {
    log_info "Rolling back deployment..."

    # Find latest backup
    local latest_backup=$(ls -t "${BACKUP_DIR}/${ENVIRONMENT}_"*.json 2>/dev/null | head -n1)

    if [ -z "$latest_backup" ]; then
        log_error "No backup found for rollback"
        exit 1
    fi

    log_info "Latest backup: $latest_backup"

    if [ "$DRY_RUN" = true ]; then
        log_info "[DRY RUN] Would rollback to: $latest_backup"
        return
    fi

    # TODO: Implement rollback logic
    # This would restore the previous deployment from backup

    log_warn "Rollback logic not implemented yet"
    log_info "Rollback completed"
}

# ============================================
# Main Execution
# ============================================

main() {
    parse_args "$@"

    log_info "Starting deployment process..."
    log_info "Environment: $ENVIRONMENT"
    log_info "Dry run: $DRY_RUN"
    log_info "Rollback: $ROLLBACK"

    if [ "$ROLLBACK" = true ]; then
        rollback_deployment
    else
        check_prerequisites
        create_backup
        deploy_application
        health_check
    fi

    log_info "Deployment process completed successfully!"
}

# Run main function
main "$@"
