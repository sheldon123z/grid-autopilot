#!/bin/bash
# ==============================================================================
# Grid AutoPilot - Docker Image Build Script
# ==============================================================================
# Usage:
#   ./build.sh <platform> <service> <port>     # Build single service
#   ./build.sh --all                           # Build all services
#   ./build.sh --platform gmcp                 # Build all GMCP services
#   ./build.sh --list                          # List all services
#
# Examples:
#   ./build.sh gmcp data-ingestion 8001
#   ./build.sh isdp llm-engine 8101
#   ./build.sh fcds alarm-fusion 8201
#   ./build.sh --all
# ==============================================================================

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Script directory
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "${SCRIPT_DIR}/../.." && pwd)"

# Docker registry (can be overridden via environment)
REGISTRY="${DOCKER_REGISTRY:-grid-autopilot}"
TAG="${DOCKER_TAG:-latest}"

# Service definitions: platform:service:port
declare -A SERVICES=(
    # GMCP Platform (8001-8008)
    ["gmcp-data-ingestion"]="gmcp:data_ingestion:8001"
    ["gmcp-time-series"]="gmcp:time_series:8002"
    ["gmcp-vision"]="gmcp:vision:8003"
    ["gmcp-nlp"]="gmcp:nlp:8004"
    ["gmcp-topology"]="gmcp:topology:8005"
    ["gmcp-consistency"]="gmcp:consistency:8006"
    ["gmcp-knowledge"]="gmcp:knowledge:8007"
    ["gmcp-digital-twin"]="gmcp:digital_twin:8008"

    # ISDP Platform (8101-8112)
    ["isdp-llm-engine"]="isdp:llm_engine:8101"
    ["isdp-retrieval"]="isdp:retrieval:8102"
    ["isdp-scheduling"]="isdp:scheduling:8103"
    ["isdp-risk-check"]="isdp:risk_check:8104"
    ["isdp-ticket-gen"]="isdp:ticket_gen:8105"
    ["isdp-task-graph"]="isdp:task_graph:8106"
    ["isdp-autopilot"]="isdp:autopilot:8111"
    ["isdp-human-ai"]="isdp:human_ai:8112"
    ["isdp-chat"]="isdp:chat:8110"

    # FCDS Platform (8201-8206)
    ["fcds-alarm-fusion"]="fcds:alarm_fusion:8201"
    ["fcds-situation"]="fcds:situation:8202"
    ["fcds-diagnosis"]="fcds:diagnosis:8203"
    ["fcds-decision"]="fcds:decision:8204"
    ["fcds-explanation"]="fcds:explanation:8205"
    ["fcds-execution"]="fcds:execution:8206"
)

# Function to print colored output
print_info() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

print_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

print_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# Function to build a single service
build_service() {
    local platform=$1
    local service=$2
    local port=$3
    local image_name="${REGISTRY}/${platform}-${service}:${TAG}"

    print_info "Building ${platform}/${service} on port ${port}..."

    # Check if service directory exists
    if [ ! -d "${PROJECT_ROOT}/services/${platform}/${service}" ]; then
        print_error "Service directory not found: services/${platform}/${service}"
        return 1
    fi

    # Check if requirements.txt exists
    if [ ! -f "${PROJECT_ROOT}/services/${platform}/${service}/requirements.txt" ]; then
        print_warning "requirements.txt not found, creating empty file"
        touch "${PROJECT_ROOT}/services/${platform}/${service}/requirements.txt"
    fi

    # Build the image
    docker build \
        --build-arg PLATFORM="${platform}" \
        --build-arg SERVICE="${service}" \
        --build-arg SERVICE_PORT="${port}" \
        -f "${SCRIPT_DIR}/Dockerfile.template" \
        -t "${image_name}" \
        "${PROJECT_ROOT}"

    if [ $? -eq 0 ]; then
        print_success "Built ${image_name}"
        return 0
    else
        print_error "Failed to build ${image_name}"
        return 1
    fi
}

# Function to build all services for a platform
build_platform() {
    local platform=$1
    local success=0
    local failed=0

    print_info "Building all ${platform} services..."

    for key in "${!SERVICES[@]}"; do
        if [[ $key == ${platform}-* ]]; then
            IFS=':' read -r p s port <<< "${SERVICES[$key]}"
            if build_service "$p" "$s" "$port"; then
                ((success++))
            else
                ((failed++))
            fi
        fi
    done

    echo ""
    print_info "Platform ${platform}: ${success} succeeded, ${failed} failed"
}

# Function to build all services
build_all() {
    local success=0
    local failed=0

    print_info "Building all services..."
    echo ""

    for key in "${!SERVICES[@]}"; do
        IFS=':' read -r platform service port <<< "${SERVICES[$key]}"
        if build_service "$platform" "$service" "$port"; then
            ((success++))
        else
            ((failed++))
        fi
        echo ""
    done

    echo "=========================================="
    print_info "Build Summary: ${success} succeeded, ${failed} failed"
    echo "=========================================="
}

# Function to list all services
list_services() {
    echo "Available services:"
    echo "==================="
    printf "%-25s %-10s %-20s %s\n" "NAME" "PLATFORM" "SERVICE" "PORT"
    echo "-----------------------------------------------------------"

    for key in $(echo "${!SERVICES[@]}" | tr ' ' '\n' | sort); do
        IFS=':' read -r platform service port <<< "${SERVICES[$key]}"
        printf "%-25s %-10s %-20s %s\n" "$key" "$platform" "$service" "$port"
    done
}

# Function to show usage
show_usage() {
    cat << EOF
Grid AutoPilot Docker Build Script

Usage:
    $0 <platform> <service> <port>    Build single service
    $0 --all                          Build all services
    $0 --platform <name>              Build all services for a platform
    $0 --list                         List all services
    $0 --help                         Show this help

Platforms:
    gmcp    Grid Multi-modal Cognition Platform
    isdp    Intelligent Scheduling Decision Platform
    fcds    Fault Collaborative Decision System

Environment Variables:
    DOCKER_REGISTRY   Docker registry prefix (default: grid-autopilot)
    DOCKER_TAG        Image tag (default: latest)

Examples:
    $0 gmcp data-ingestion 8001
    $0 --platform gmcp
    $0 --all
EOF
}

# Main script logic
main() {
    cd "${PROJECT_ROOT}"

    case "$1" in
        --help|-h)
            show_usage
            ;;
        --list|-l)
            list_services
            ;;
        --all|-a)
            build_all
            ;;
        --platform|-p)
            if [ -z "$2" ]; then
                print_error "Platform name required"
                exit 1
            fi
            build_platform "$2"
            ;;
        *)
            if [ $# -lt 3 ]; then
                show_usage
                exit 1
            fi
            build_service "$1" "$2" "$3"
            ;;
    esac
}

main "$@"
