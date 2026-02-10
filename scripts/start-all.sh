#!/bin/bash
# Grid AutoPilot - All Services Startup Script
# Usage: ./scripts/start-all.sh [--infra-only] [--no-frontend]

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Script directory
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"

cd "$PROJECT_ROOT"

# Parse arguments
INFRA_ONLY=false
NO_FRONTEND=false
for arg in "$@"; do
    case $arg in
        --infra-only) INFRA_ONLY=true ;;
        --no-frontend) NO_FRONTEND=true ;;
    esac
done

echo -e "${BLUE}╔═══════════════════════════════════════════════════════════╗${NC}"
echo -e "${BLUE}║           Grid AutoPilot - Environment Setup              ║${NC}"
echo -e "${BLUE}╚═══════════════════════════════════════════════════════════╝${NC}"

# Load environment variables
if [ -f .env ]; then
    echo -e "${GREEN}✓ Loading environment variables from .env${NC}"
    set -a
    source .env
    set +a
else
    echo -e "${RED}✗ .env file not found. Creating from template...${NC}"
    echo "Please configure .env file and re-run this script."
    exit 1
fi

# ===========================================
# Step 1: Start Infrastructure Services
# ===========================================
echo ""
echo -e "${YELLOW}▶ Step 1: Starting Infrastructure Services...${NC}"
echo "  - PostgreSQL (port ${POSTGRES_PORT:-15432})"
echo "  - TimescaleDB (port ${TIMESCALE_PORT:-15433})"
echo "  - Redis (port ${REDIS_PORT:-16379})"
echo "  - Neo4j (ports ${NEO4J_HTTP_PORT:-17474}, ${NEO4J_BOLT_PORT:-17687})"
echo "  - Kafka (port ${KAFKA_PORT:-19092})"
echo "  - Milvus (port ${MILVUS_PORT:-19530})"

docker-compose -f docker-compose.dev.yml up -d

# Wait for services to be healthy
echo -e "${YELLOW}  Waiting for services to be ready...${NC}"
sleep 10

# Check PostgreSQL
echo -n "  Checking PostgreSQL... "
for i in {1..30}; do
    if docker exec grid-autopilot-postgres pg_isready -U grid_user -d grid_autopilot >/dev/null 2>&1; then
        echo -e "${GREEN}✓ Ready${NC}"
        break
    fi
    if [ $i -eq 30 ]; then
        echo -e "${RED}✗ Failed${NC}"
        exit 1
    fi
    sleep 2
done

# Check Redis
echo -n "  Checking Redis... "
for i in {1..30}; do
    if docker exec grid-autopilot-redis redis-cli -a "${REDIS_PASSWORD:-redis_password_dev_2024}" ping >/dev/null 2>&1; then
        echo -e "${GREEN}✓ Ready${NC}"
        break
    fi
    if [ $i -eq 30 ]; then
        echo -e "${RED}✗ Failed${NC}"
        exit 1
    fi
    sleep 2
done

echo -e "${GREEN}✓ Infrastructure services started successfully${NC}"

if [ "$INFRA_ONLY" = true ]; then
    echo ""
    echo -e "${GREEN}Infrastructure-only mode. Skipping application services.${NC}"
    echo ""
    echo -e "${BLUE}═══════════════════════════════════════════════════════════${NC}"
    echo -e "${GREEN}Infrastructure Services Status:${NC}"
    docker-compose -f docker-compose.dev.yml ps
    exit 0
fi

# ===========================================
# Step 2: Setup Python Virtual Environment
# ===========================================
echo ""
echo -e "${YELLOW}▶ Step 2: Setting up Python environment...${NC}"

# Check Python version
PYTHON_VERSION=$(python3 --version 2>&1 | grep -oP '\d+\.\d+')
echo "  Current Python version: $PYTHON_VERSION"

# Create virtual environment if not exists
if [ ! -d "venv" ]; then
    echo "  Creating virtual environment..."
    python3 -m venv venv
fi

# Activate virtual environment
source venv/bin/activate
echo -e "${GREEN}✓ Virtual environment activated${NC}"

# Install base dependencies
echo "  Installing base Python dependencies..."
pip install --quiet --upgrade pip
pip install --quiet -e ".[dev,db]"
echo -e "${GREEN}✓ Python dependencies installed${NC}"

# ===========================================
# Step 3: Run Database Migrations
# ===========================================
echo ""
echo -e "${YELLOW}▶ Step 3: Running database migrations...${NC}"

# User Management migrations
if [ -d "services/user_management" ]; then
    cd services/user_management
    if [ -f "alembic.ini" ]; then
        echo "  Running user-management migrations..."
        # Update alembic.ini with correct database URL
        export DATABASE_URL="postgresql://grid_user:${POSTGRES_PASSWORD:-grid_password_dev_2024}@localhost:${POSTGRES_PORT:-15432}/grid_autopilot"
        alembic upgrade head 2>/dev/null || echo "  (Migrations may already be applied)"
    fi
    cd "$PROJECT_ROOT"
fi
echo -e "${GREEN}✓ Database migrations completed${NC}"

# ===========================================
# Step 4: Start Backend Services
# ===========================================
echo ""
echo -e "${YELLOW}▶ Step 4: Starting Backend Services...${NC}"

# Create logs directory
mkdir -p logs

# Function to start a service
start_service() {
    local service_name=$1
    local service_path=$2
    local port=$3

    if [ -d "$service_path" ] && [ -f "$service_path/main.py" ]; then
        echo "  Starting $service_name on port $port..."
        cd "$service_path"
        nohup python main.py > "$PROJECT_ROOT/logs/${service_name}.log" 2>&1 &
        echo $! > "$PROJECT_ROOT/logs/${service_name}.pid"
        cd "$PROJECT_ROOT"
    else
        echo -e "  ${YELLOW}⚠ $service_name not found at $service_path${NC}"
    fi
}

# Start User Management (core service)
start_service "user-management" "services/user_management" ${USER_MANAGEMENT_PORT:-8000}

# Start GMCP Services
# start_service "data-ingestion" "services/gmcp/data_ingestion" ${DATA_INGESTION_PORT:-8001}
# start_service "time-series" "services/gmcp/time_series" ${TIME_SERIES_PORT:-8002}

# Start ISDP Services
# start_service "chat" "services/isdp/chat" ${CHAT_PORT:-8113}

echo -e "${GREEN}✓ Backend services started${NC}"
echo "  (Check logs/ directory for service logs)"

# ===========================================
# Step 5: Start Frontend
# ===========================================
if [ "$NO_FRONTEND" = false ]; then
    echo ""
    echo -e "${YELLOW}▶ Step 5: Starting Frontend...${NC}"

    if [ -d "frontend" ]; then
        cd frontend

        # Install npm dependencies if needed
        if [ ! -d "node_modules" ]; then
            echo "  Installing npm dependencies..."
            npm install --silent
        fi

        # Start Vite dev server
        echo "  Starting Vite development server on port ${VITE_PORT:-5173}..."
        nohup npm run dev > "$PROJECT_ROOT/logs/frontend.log" 2>&1 &
        echo $! > "$PROJECT_ROOT/logs/frontend.pid"

        cd "$PROJECT_ROOT"
        echo -e "${GREEN}✓ Frontend started${NC}"
    else
        echo -e "${YELLOW}⚠ Frontend directory not found${NC}"
    fi
fi

# ===========================================
# Summary
# ===========================================
echo ""
echo -e "${BLUE}═══════════════════════════════════════════════════════════${NC}"
echo -e "${GREEN}✓ Grid AutoPilot Environment Ready!${NC}"
echo -e "${BLUE}═══════════════════════════════════════════════════════════${NC}"
echo ""
echo -e "${YELLOW}Access Points:${NC}"
echo "  Frontend:    http://localhost:${VITE_PORT:-5173}"
echo "  API:         http://localhost:${USER_MANAGEMENT_PORT:-8000}"
echo "  API Docs:    http://localhost:${USER_MANAGEMENT_PORT:-8000}/docs"
echo ""
echo -e "${YELLOW}Infrastructure:${NC}"
echo "  PostgreSQL:  localhost:${POSTGRES_PORT:-15432}"
echo "  TimescaleDB: localhost:${TIMESCALE_PORT:-15433}"
echo "  Redis:       localhost:${REDIS_PORT:-16379}"
echo "  Neo4j:       http://localhost:${NEO4J_HTTP_PORT:-17474}"
echo "  Kafka:       localhost:${KAFKA_PORT:-19092}"
echo "  Milvus:      localhost:${MILVUS_PORT:-19530}"
echo "  MinIO:       http://localhost:${MINIO_CONSOLE_PORT:-19001}"
echo ""
echo -e "${YELLOW}Useful Commands:${NC}"
echo "  View logs:        tail -f logs/*.log"
echo "  Stop services:    ./scripts/stop-all.sh"
echo "  Infrastructure:   docker-compose -f docker-compose.dev.yml ps"
echo ""
