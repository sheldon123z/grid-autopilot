#!/bin/bash
#
# User Management System Deployment Script
# Handles deployment of user-management service to various environments
#
# Usage:
#   ./scripts/deploy_user_management.sh <environment> [options]
#
# Environments:
#   dev       - Development environment
#   staging   - Staging environment
#   prod      - Production environment
#
# Options:
#   --skip-tests    Skip running tests before deployment
#   --skip-backup   Skip database backup (not recommended for prod)
#   --dry-run       Show what would be deployed without actually deploying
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
DOCKER_REGISTRY="${DOCKER_REGISTRY:-harbor.example.com/grid-autopilot}"
NAMESPACE="grid-autopilot"

# Parse arguments
ENVIRONMENT="${1:-dev}"
SKIP_TESTS=false
SKIP_BACKUP=false
DRY_RUN=false

shift || true
while [[ $# -gt 0 ]]; do
  case $1 in
    --skip-tests)
      SKIP_TESTS=true
      shift
      ;;
    --skip-backup)
      SKIP_BACKUP=true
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

# Validate environment
if [[ ! "$ENVIRONMENT" =~ ^(dev|staging|prod)$ ]]; then
  echo -e "${RED}Error: Invalid environment '$ENVIRONMENT'${NC}"
  echo "Valid environments: dev, staging, prod"
  exit 1
fi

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

# Load environment-specific configuration
load_config() {
  local env_file="${PROJECT_ROOT}/configs/${ENVIRONMENT}.env"
  if [[ -f "$env_file" ]]; then
    log_info "Loading configuration from $env_file"
    # shellcheck disable=SC1090
    source "$env_file"
  else
    log_warning "No environment file found at $env_file, using defaults"
  fi
}

# Run tests
run_tests() {
  if [[ "$SKIP_TESTS" == "true" ]]; then
    log_warning "Skipping tests (--skip-tests flag set)"
    return 0
  fi

  log_info "Running tests..."
  cd "${PROJECT_ROOT}/services/${SERVICE_NAME}"

  # Run backend tests
  log_info "Running backend tests..."
  pytest tests/ --cov=. --cov-report=term-missing --cov-fail-under=90 || {
    log_error "Tests failed!"
    exit 1
  }

  log_success "All tests passed"
}

# Build Docker image
build_image() {
  local version="${VERSION:-$(git rev-parse --short HEAD)}"
  local image_tag="${DOCKER_REGISTRY}/${SERVICE_NAME}:${version}"
  local latest_tag="${DOCKER_REGISTRY}/${SERVICE_NAME}:${ENVIRONMENT}-latest"

  log_info "Building Docker image..."
  log_info "Tag: $image_tag"

  if [[ "$DRY_RUN" == "true" ]]; then
    log_info "[DRY RUN] Would build: $image_tag"
    return 0
  fi

  cd "${PROJECT_ROOT}/services/${SERVICE_NAME}"

  docker build \
    -t "$image_tag" \
    -t "$latest_tag" \
    --build-arg VERSION="$version" \
    --build-arg BUILD_DATE="$(date -u +'%Y-%m-%dT%H:%M:%SZ')" \
    .

  log_success "Docker image built: $image_tag"

  # Push to registry
  log_info "Pushing image to registry..."
  docker push "$image_tag"
  docker push "$latest_tag"
  log_success "Image pushed to registry"

  echo "$image_tag" > "${PROJECT_ROOT}/.last_deployed_image"
}

# Backup database
backup_database() {
  if [[ "$SKIP_BACKUP" == "true" ]]; then
    log_warning "Skipping database backup (--skip-backup flag set)"
    return 0
  fi

  if [[ "$ENVIRONMENT" != "prod" ]]; then
    log_info "Skipping backup for non-production environment"
    return 0
  fi

  log_info "Creating database backup..."

  if [[ "$DRY_RUN" == "true" ]]; then
    log_info "[DRY RUN] Would create database backup"
    return 0
  fi

  local backup_file="backup_${ENVIRONMENT}_$(date +%Y%m%d_%H%M%S).dump"
  local backup_dir="${PROJECT_ROOT}/backups"
  mkdir -p "$backup_dir"

  # Use pg_dump to create backup
  pg_dump \
    -h "${DB_HOST:-localhost}" \
    -U "${DB_USER:-postgres}" \
    -d "${DB_NAME:-grid_autopilot}" \
    -F c \
    -f "${backup_dir}/${backup_file}"

  log_success "Database backup created: ${backup_dir}/${backup_file}"

  # Keep only last 7 days of backups
  find "$backup_dir" -name "backup_${ENVIRONMENT}_*.dump" -mtime +7 -delete
}

# Run database migrations
run_migrations() {
  log_info "Running database migrations..."

  if [[ "$DRY_RUN" == "true" ]]; then
    log_info "[DRY RUN] Would run database migrations"
    return 0
  fi

  cd "${PROJECT_ROOT}/services/${SERVICE_NAME}"

  # Show current version
  current_version=$(alembic current 2>&1 | tail -1)
  log_info "Current database version: $current_version"

  # Run migrations
  alembic upgrade head

  # Show new version
  new_version=$(alembic current 2>&1 | tail -1)
  log_info "New database version: $new_version"

  log_success "Database migrations completed"
}

# Deploy to Kubernetes
deploy_k8s() {
  local version="${VERSION:-$(git rev-parse --short HEAD)}"
  local image_tag="${DOCKER_REGISTRY}/${SERVICE_NAME}:${version}"

  log_info "Deploying to Kubernetes..."
  log_info "Environment: $ENVIRONMENT"
  log_info "Namespace: $NAMESPACE"
  log_info "Image: $image_tag"

  if [[ "$DRY_RUN" == "true" ]]; then
    log_info "[DRY RUN] Would deploy to Kubernetes"
    return 0
  fi

  # Deploy using Helm
  helm upgrade --install "$SERVICE_NAME" \
    "${PROJECT_ROOT}/infrastructure/helm/${SERVICE_NAME}" \
    --namespace "$NAMESPACE" \
    --create-namespace \
    --set image.tag="$version" \
    --set environment="$ENVIRONMENT" \
    --set database.host="${DB_HOST}" \
    --set database.name="${DB_NAME}" \
    --set redis.host="${REDIS_HOST}" \
    --values "${PROJECT_ROOT}/infrastructure/helm/${SERVICE_NAME}/values.${ENVIRONMENT}.yaml" \
    --wait \
    --timeout 5m

  log_success "Deployment completed"
}

# Verify deployment
verify_deployment() {
  log_info "Verifying deployment..."

  if [[ "$DRY_RUN" == "true" ]]; then
    log_info "[DRY RUN] Would verify deployment"
    return 0
  fi

  # Wait for pods to be ready
  log_info "Waiting for pods to be ready..."
  kubectl wait \
    --for=condition=ready pod \
    -l app="$SERVICE_NAME" \
    -n "$NAMESPACE" \
    --timeout=300s

  # Get pod status
  kubectl get pods -n "$NAMESPACE" -l app="$SERVICE_NAME"

  # Check service health
  log_info "Checking service health..."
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

  log_success "Deployment verification completed"
}

# Run smoke tests
run_smoke_tests() {
  log_info "Running smoke tests..."

  if [[ "$DRY_RUN" == "true" ]]; then
    log_info "[DRY RUN] Would run smoke tests"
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

  log_info "API URL: $api_url"

  # Test authentication endpoint
  log_info "Testing authentication endpoint..."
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

  log_success "Smoke tests completed"
}

# Main deployment flow
main() {
  log_info "=========================================="
  log_info "  User Management System Deployment"
  log_info "=========================================="
  log_info "Environment: $ENVIRONMENT"
  log_info "Service: $SERVICE_NAME"
  log_info "Dry run: $DRY_RUN"
  log_info "=========================================="
  echo

  # Load configuration
  load_config

  # Step 1: Run tests
  run_tests

  # Step 2: Backup database (prod only)
  backup_database

  # Step 3: Build Docker image
  build_image

  # Step 4: Run database migrations
  run_migrations

  # Step 5: Deploy to Kubernetes
  deploy_k8s

  # Step 6: Verify deployment
  verify_deployment

  # Step 7: Run smoke tests
  run_smoke_tests

  echo
  log_success "=========================================="
  log_success "  Deployment completed successfully!"
  log_success "=========================================="

  # Save deployment info
  if [[ "$DRY_RUN" != "true" ]]; then
    cat > "${PROJECT_ROOT}/.last_deployment" <<EOF
Environment: $ENVIRONMENT
Service: $SERVICE_NAME
Version: ${VERSION:-$(git rev-parse --short HEAD)}
Deployed at: $(date -u +'%Y-%m-%dT%H:%M:%SZ')
Deployed by: $(whoami)
EOF
    log_info "Deployment info saved to .last_deployment"
  fi
}

# Run main function
main
