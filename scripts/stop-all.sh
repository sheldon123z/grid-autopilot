#!/bin/bash
# Grid AutoPilot - Stop All Services Script

set -e

RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m'

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"

cd "$PROJECT_ROOT"

echo -e "${YELLOW}Stopping Grid AutoPilot services...${NC}"

# Stop frontend
if pgrep -f "vite" > /dev/null 2>&1; then
    echo "  Stopping frontend..."
    pkill -f "vite" 2>/dev/null || true
fi

# Stop Python services
if pgrep -f "uvicorn main:app" > /dev/null 2>&1; then
    echo "  Stopping backend services..."
    pkill -f "uvicorn main:app" 2>/dev/null || true
fi

# Stop infrastructure (optional)
if [ "$1" == "--infra" ]; then
    echo "  Stopping infrastructure containers..."
    docker-compose -f docker-compose.dev.yml down
fi

echo -e "${GREEN}✓ All services stopped${NC}"
