#!/bin/bash
#
# User Management System Rollback Script
# Handles rollback of user-management service in case of deployment issues
#
# Usage:
#   ./scripts/rollback_user_management.sh <environment> [options]
#
# Options:
#   --to-version <version>    Rollback to specific version
#   --db-only                 Only rollback database
#   --service-only            Only rollback service (skip database)
#   --dry-run                 Show what would be rolled back
#

set -e  # Exit on error

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Configuration
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"
SERVICE_NAME="user-management"
NAMESPACE="grid-autopilot"

# Parse arguments
ENVIRONMENT="${1:-dev}"
TARGET_VERSION=""
DB_ONLY=false
SERVICE_ONLY=false
DRY_RUN=false

shift || true
while [[ $# -gt 0 ]]; do
  case $1 in
    --to-version)
      TARGET_VERSION="$2"
      shift 2
      ;;
    --db-only)
      DB_ONLY=true
      shift
      ;;
    --service-only)
      SERVICE_ONLY=true
      shift
      ;;
    --dry-run)
      DRY_RUN=true
      shift
      ;;
    *)
      echo -e "${RED}Unknown option: $1${NC}"
      exit 1
      ;;
  esac
done

# Helper functions
log_info() {
  echo -e "${BLUE}[INFO]${NC} $1"
}

log_success() {
  echo -e "${GREEN}[SUCCESS]${NC} $1"
}

log_warning() {
  echo -e "${YELLOW}[WARNING]${NC} $1"
}

log_error() {
  echo -e "${RED}[ERROR]${NC} $1"
}

# Confirm rollback
confirm_rollback() {
  if [[ "$DRY_RUN" == "true" ]]; then
    return 0
  fi

  log_warning "=========================================="
  log_warning "  ROLLBACK CONFIRMATION REQUIRED"
  log_warning "=========================================="
  log_warning "Environment: $ENVIRONMENT"
  log_warning "Service: $SERVICE_NAME"
  log_warning "Target version: ${TARGET_VERSION:-previous}"
  log_warning "Database rollback: $([ "$SERVICE_ONLY" == "true" ] && echo "NO" || echo "YES")"
  log_warning "Service rollback: $([ "$DB_ONLY" == "true" ] && echo "NO" || echo "YES")"
  log_warning "=========================================="
  echo
  read -p "Are you sure you want to proceed? (type 'yes' to confirm): " confirmation

  if [[ "$confirmation" != "yes" ]]; then
    log_error "Rollback cancelled"
    exit 1
  fi
}

# Get current deployment info
get_current_deployment() {
  log_info "Getting current deployment info..."

  if [[ "$DRY_RUN" == "true" ]]; then
    log_info "[DRY RUN] Would get deployment info"
    return 0
  fi

  # Get current Helm release
  local current_release
  current_release=$(helm list -n "$NAMESPACE" -o json | jq -r ".[] | select(.name == \"$SERVICE_NAME\") | .revision")

  if [[ -z "$current_release" ]]; then
    log_error "No deployment found for $SERVICE_NAME in namespace $NAMESPACE"
    exit 1
  fi

  log_info "Current release revision: $current_release"

  # Get image version
  local current_image
  current_image=$(kubectl get deployment "$SERVICE_NAME" -n "$NAMESPACE" -o jsonpath='{.spec.template.spec.containers[0].image}')
  log_info "Current image: $current_image"

  # Get database version
  cd "${PROJECT_ROOT}/services/${SERVICE_NAME}"
  local current_db_version
  current_db_version=$(alembic current 2>&1 | tail -1)
  log_info "Current database version: $current_db_version"

  # Save current state
  cat > "${PROJECT_ROOT}/.rollback_source" <<EOF
Revision: $current_release
Image: $current_image
DB Version: $current_db_version
Timestamp: $(date -u +'%Y-%m-%dT%H:%M:%SZ')
EOF
}

# Rollback database
rollback_database() {
  if [[ "$SERVICE_ONLY" == "true" ]]; then
    log_info "Skipping database rollback (--service-only flag set)"
    return 0
  fi

  log_info "Rolling back database..."

  if [[ "$DRY_RUN" == "true" ]]; then
    log_info "[DRY RUN] Would rollback database"
    return 0
  fi

  cd "${PROJECT_ROOT}/services/${SERVICE_NAME}"

  # Get current version
  local current_version
  current_version=$(alembic current 2>&1 | tail -1 | awk '{print $1}')

  # Determine target version
  if [[ -n "$TARGET_VERSION" ]]; then
    log_info "Rolling back to specified version: $TARGET_VERSION"
    alembic downgrade "$TARGET_VERSION"
  else
    log_info "Rolling back one migration..."
    alembic downgrade -1
  fi

  # Show new version
  local new_version
  new_version=$(alembic current 2>&1 | tail -1)
  log_info "New database version: $new_version"

  log_success "Database rollback completed"
}

# Rollback service
rollback_service() {
  if [[ "$DB_ONLY" == "true" ]]; then
    log_info "Skipping service rollback (--db-only flag set)"
    return 0
  fi

  log_info "Rolling back service..."

  if [[ "$DRY_RUN" == "true" ]]; then
    log_info "[DRY RUN] Would rollback service"
    return 0
  fi

  if [[ -n "$TARGET_VERSION" ]]; then
    # Rollback to specific version
    log_info "Rolling back to version: $TARGET_VERSION"

    local docker_registry="${DOCKER_REGISTRY:-harbor.example.com/grid-autopilot}"
    local image_tag="${docker_registry}/${SERVICE_NAME}:${TARGET_VERSION}"

    kubectl set image "deployment/${SERVICE_NAME}" \
      "${SERVICE_NAME}=${image_tag}" \
      -n "$NAMESPACE"

    log_info "Updated deployment to use image: $image_tag"
  else
    # Rollback to previous Helm release
    log_info "Rolling back to previous Helm release..."

    helm rollback "$SERVICE_NAME" 0 \
      -n "$NAMESPACE" \
      --wait \
      --timeout 5m

    log_success "Helm rollback completed"
  fi

  # Wait for rollout to complete
  log_info "Waiting for rollout to complete..."
  kubectl rollout status "deployment/${SERVICE_NAME}" \
    -n "$NAMESPACE" \
    --timeout=5m

  log_success "Service rollback completed"
}

# Verify rollback
verify_rollback() {
  log_info "Verifying rollback..."

  if [[ "$DRY_RUN" == "true" ]]; then
    log_info "[DRY RUN] Would verify rollback"
    return 0
  fi

  # Check pod status
  log_info "Checking pod status..."
  kubectl get pods -n "$NAMESPACE" -l app="$SERVICE_NAME"

  # Wait for pods to be ready
  kubectl wait \
    --for=condition=ready pod \
    -l app="$SERVICE_NAME" \
    -n "$NAMESPACE" \
    --timeout=300s

  # Get service URL
  local service_url
  service_url=$(kubectl get service "$SERVICE_NAME" -n "$NAMESPACE" -o jsonpath='{.status.loadBalancer.ingress[0].ip}')

  if [[ -n "$service_url" ]]; then
    log_info "Service URL: http://${service_url}"

    # Health check
    if curl -f "http://${service_url}/health" > /dev/null 2>&1; then
      log_success "Health check passed"
    else
      log_error "Health check failed"
      return 1
    fi
  else
    log_warning "Could not determine service URL"
  fi

  log_success "Rollback verification completed"
}

# Test rolled back version
test_rollback() {
  log_info "Testing rolled back version..."

  if [[ "$DRY_RUN" == "true" ]]; then
    log_info "[DRY RUN] Would test rollback"
    return 0
  fi

  # Get API URL
  local api_url
  if [[ "$ENVIRONMENT" == "prod" ]]; then
    api_url="${PROD_API_URL:-https://api.grid-autopilot.example.com}"
  elif [[ "$ENVIRONMENT" == "staging" ]]; then
    api_url="${STAGING_API_URL:-https://staging-api.grid-autopilot.example.com}"
  else
    api_url="${DEV_API_URL:-http://localhost:8000}"
  fi

  # Test authentication endpoint
  log_info "Testing authentication..."
  if curl -f "${api_url}/api/v1/auth/login" \
    -X POST \
    -H "Content-Type: application/json" \
    -d '{"username":"admin","password":"admin123","organization_id":1}' \
    > /dev/null 2>&1; then
    log_success "Authentication test passed"
  else
    log_error "Authentication test failed"
    return 1
  fi

  # Test user list endpoint
  log_info "Testing user list..."
  local token
  token=$(curl -s "${api_url}/api/v1/auth/login" \
    -X POST \
    -H "Content-Type: application/json" \
    -d '{"username":"admin","password":"admin123","organization_id":1}' \
    | jq -r '.access_token')

  if curl -f "${api_url}/api/v1/users" \
    -H "Authorization: Bearer $token" \
    > /dev/null 2>&1; then
    log_success "User list test passed"
  else
    log_error "User list test failed"
    return 1
  fi

  log_success "All tests passed"
}

# Record rollback
record_rollback() {
  if [[ "$DRY_RUN" == "true" ]]; then
    return 0
  fi

  local rollback_log="${PROJECT_ROOT}/logs/rollbacks.log"
  mkdir -p "$(dirname "$rollback_log")"

  cat >> "$rollback_log" <<EOF
========================================
Rollback executed at: $(date -u +'%Y-%m-%dT%H:%M:%SZ')
Environment: $ENVIRONMENT
Service: $SERVICE_NAME
Target version: ${TARGET_VERSION:-previous}
Database rollback: $([ "$SERVICE_ONLY" == "true" ] && echo "NO" || echo "YES")
Service rollback: $([ "$DB_ONLY" == "true" ] && echo "NO" || echo "YES")
Executed by: $(whoami)
========================================

EOF

  log_info "Rollback recorded in $rollback_log"
}

# Main rollback flow
main() {
  log_info "=========================================="
  log_info "  User Management System Rollback"
  log_info "=========================================="
  log_info "Environment: $ENVIRONMENT"
  log_info "Service: $SERVICE_NAME"
  log_info "Dry run: $DRY_RUN"
  log_info "=========================================="
  echo

  # Step 1: Confirm rollback
  confirm_rollback

  # Step 2: Get current deployment info
  get_current_deployment

  # Step 3: Rollback service
  rollback_service

  # Step 4: Rollback database
  rollback_database

  # Step 5: Verify rollback
  verify_rollback

  # Step 6: Test rolled back version
  test_rollback

  # Step 7: Record rollback
  record_rollback

  echo
  log_success "=========================================="
  log_success "  Rollback completed successfully!"
  log_success "=========================================="
  log_success ""
  log_success "Next steps:"
  log_success "1. Monitor the system for stability"
  log_success "2. Investigate the root cause of the issue"
  log_success "3. Fix the issue before attempting to redeploy"
  log_success ""
  log_success "To redeploy after fixing, run:"
  log_success "  ./scripts/deploy_user_management.sh $ENVIRONMENT"
}

# Run main function
main
