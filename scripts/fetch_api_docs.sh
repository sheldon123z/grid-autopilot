#!/bin/bash
#
# Fetch OpenAPI schemas from running Grid AutoPilot services
#
# Usage:
#   ./scripts/fetch_api_docs.sh [service_name]
#   ./scripts/fetch_api_docs.sh all        # Fetch from all services
#

set -e

# Output directory
OUTPUT_DIR="docs/api"
mkdir -p "$OUTPUT_DIR"

# Service definitions: name:port
SERVICES=(
    "isdp-llm-engine:8000"
    "isdp-retrieval:8001"
    "isdp-scheduling:8002"
    "isdp-risk-check:8003"
    "isdp-ticket-gen:8004"
    "isdp-task-graph:8005"
    "gmcp-data-ingestion:9000"
    "gmcp-time-series:9001"
    "gmcp-vision:9002"
    "gmcp-nlp:9003"
    "gmcp-topology:9004"
    "gmcp-consistency:9005"
    "gmcp-knowledge:9006"
    "gmcp-digital-twin:9007"
    "fcds-alarm-fusion:7000"
    "fcds-situation:7003"
    "fcds-diagnosis:7001"
    "fcds-decision:7002"
)

# Colors for output
GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

fetch_schema() {
    local service_name=$1
    local port=$2
    local output_file="${OUTPUT_DIR}/${service_name}-openapi.json"

    echo -n "Fetching ${service_name} (port ${port})... "

    if curl -s --max-time 2 "http://localhost:${port}/openapi.json" -o "$output_file" 2>/dev/null; then
        if [ -s "$output_file" ]; then
            echo -e "${GREEN}✓${NC} Saved to $output_file"
            return 0
        else
            echo -e "${RED}✗${NC} Empty response"
            rm -f "$output_file"
            return 1
        fi
    else
        echo -e "${YELLOW}⚠${NC}  Service not running"
        return 1
    fi
}

# Main logic
if [ "$1" == "all" ] || [ -z "$1" ]; then
    echo "=========================================="
    echo "Fetching OpenAPI schemas from all services"
    echo "=========================================="
    echo

    success_count=0
    fail_count=0

    for service_def in "${SERVICES[@]}"; do
        IFS=':' read -r service_name port <<< "$service_def"
        if fetch_schema "$service_name" "$port"; then
            ((success_count++))
        else
            ((fail_count++))
        fi
    done

    echo
    echo "=========================================="
    echo "Summary:"
    echo "  ✓ Successful: $success_count/${#SERVICES[@]}"
    echo "  ✗ Failed: $fail_count/${#SERVICES[@]}"
    echo "  → Output: $OUTPUT_DIR"
    echo "=========================================="

else
    # Fetch specific service
    service_name=$1
    found=false

    for service_def in "${SERVICES[@]}"; do
        IFS=':' read -r svc_name port <<< "$service_def"
        if [ "$svc_name" == "$service_name" ]; then
            found=true
            fetch_schema "$service_name" "$port"
            break
        fi
    done

    if [ "$found" == "false" ]; then
        echo -e "${RED}Error:${NC} Service '$service_name' not found"
        echo
        echo "Available services:"
        for service_def in "${SERVICES[@]}"; do
            IFS=':' read -r svc_name port <<< "$service_def"
            echo "  - $svc_name (port $port)"
        done
        exit 1
    fi
fi

echo
echo "Tip: View interactive docs at http://localhost:<port>/docs"
