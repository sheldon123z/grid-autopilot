#!/bin/bash

#################################################
# E2E Test Runner for Authentication System
#################################################

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Configuration
BACKEND_URL="${API_BASE_URL:-http://localhost:8001}"
FRONTEND_URL="${BASE_URL:-http://localhost:5173}"
TIMEOUT=30

echo -e "${BLUE}========================================${NC}"
echo -e "${BLUE}  User Auth E2E Test Runner${NC}"
echo -e "${BLUE}========================================${NC}"
echo ""

#################################################
# Helper Functions
#################################################

check_service() {
    local url=$1
    local name=$2
    echo -e "${YELLOW}Checking $name at $url...${NC}"

    if curl -s --max-time 5 "$url" > /dev/null; then
        echo -e "${GREEN}✓ $name is running${NC}"
        return 0
    else
        echo -e "${RED}✗ $name is not responding${NC}"
        return 1
    fi
}

wait_for_service() {
    local url=$1
    local name=$2
    local max_attempts=30
    local attempt=1

    echo -e "${YELLOW}Waiting for $name to be ready...${NC}"

    while [ $attempt -le $max_attempts ]; do
        if curl -s --max-time 2 "$url" > /dev/null; then
            echo -e "${GREEN}✓ $name is ready${NC}"
            return 0
        fi
        echo -n "."
        sleep 2
        attempt=$((attempt + 1))
    done

    echo -e "${RED}✗ $name failed to start after ${max_attempts} attempts${NC}"
    return 1
}

#################################################
# Pre-flight Checks
#################################################

echo -e "${BLUE}1. Pre-flight Checks${NC}"
echo "-----------------------------------"

# Check if backend is running
if ! check_service "$BACKEND_URL/health" "Backend API"; then
    echo -e "${RED}Error: Backend is not running${NC}"
    echo "Please start the backend:"
    echo "  cd backend && uvicorn main:app --host 0.0.0.0 --port 8001"
    exit 1
fi

# Check if frontend is running
if ! check_service "$FRONTEND_URL" "Frontend"; then
    echo -e "${RED}Error: Frontend is not running${NC}"
    echo "Please start the frontend:"
    echo "  npm run dev"
    exit 1
fi

echo ""

#################################################
# Test Database Setup Check
#################################################

echo -e "${BLUE}2. Test Data Verification${NC}"
echo "-----------------------------------"

echo "Verifying test users exist..."

# Check if admin user exists
ADMIN_CHECK=$(curl -s -X POST "$BACKEND_URL/api/v1/auth/login" \
    -H "Content-Type: application/json" \
    -d '{"username":"admin","password":"Admin@123456"}' | grep -c "access_token" || true)

if [ "$ADMIN_CHECK" -eq 1 ]; then
    echo -e "${GREEN}✓ Admin user verified${NC}"
else
    echo -e "${YELLOW}⚠ Admin user not found or credentials incorrect${NC}"
    echo "Tests may fail. Please create test users as documented in README_AUTH_E2E.md"
fi

echo ""

#################################################
# Run Tests
#################################################

echo -e "${BLUE}3. Running E2E Tests${NC}"
echo "-----------------------------------"

# Parse command line arguments
TEST_FILTER=""
TEST_MODE="run"
BROWSER="chromium"

while [[ $# -gt 0 ]]; do
    case $1 in
        --ui)
            TEST_MODE="ui"
            shift
            ;;
        --debug)
            TEST_MODE="debug"
            shift
            ;;
        --headed)
            HEADED="--headed"
            shift
            ;;
        --browser)
            BROWSER="$2"
            shift 2
            ;;
        --filter|-g)
            TEST_FILTER="-g $2"
            shift 2
            ;;
        --auth)
            TEST_FILES="auth-flows.spec.ts"
            shift
            ;;
        --user)
            TEST_FILES="user-management-flows.spec.ts"
            shift
            ;;
        --tenant)
            TEST_FILES="multi-tenant-flows.spec.ts"
            shift
            ;;
        --help|-h)
            echo "Usage: $0 [OPTIONS]"
            echo ""
            echo "Options:"
            echo "  --ui              Run tests in UI mode"
            echo "  --debug           Run tests in debug mode"
            echo "  --headed          Run tests in headed mode (visible browser)"
            echo "  --browser <name>  Run on specific browser (chromium, firefox, webkit)"
            echo "  --filter <text>   Filter tests by name"
            echo "  --auth            Run only authentication tests"
            echo "  --user            Run only user management tests"
            echo "  --tenant          Run only multi-tenant tests"
            echo "  --help            Show this help message"
            echo ""
            echo "Examples:"
            echo "  $0                         # Run all tests"
            echo "  $0 --ui                    # Open UI mode"
            echo "  $0 --auth                  # Run auth tests only"
            echo "  $0 --filter \"login\"       # Run tests matching 'login'"
            echo "  $0 --browser firefox       # Run on Firefox"
            exit 0
            ;;
        *)
            echo -e "${RED}Unknown option: $1${NC}"
            echo "Use --help for usage information"
            exit 1
            ;;
    esac
done

# Set test files (default: all auth test files)
if [ -z "$TEST_FILES" ]; then
    TEST_FILES="auth-flows.spec.ts user-management-flows.spec.ts multi-tenant-flows.spec.ts"
fi

# Export environment variables for tests
export API_BASE_URL="$BACKEND_URL"
export BASE_URL="$FRONTEND_URL"

echo "Running tests with:"
echo "  Backend:  $BACKEND_URL"
echo "  Frontend: $FRONTEND_URL"
echo "  Browser:  $BROWSER"
echo "  Files:    $TEST_FILES"
if [ -n "$TEST_FILTER" ]; then
    echo "  Filter:   $TEST_FILTER"
fi
echo ""

# Run tests based on mode
case $TEST_MODE in
    ui)
        echo -e "${GREEN}Opening Playwright UI...${NC}"
        npx playwright test --ui $TEST_FILES
        ;;
    debug)
        echo -e "${GREEN}Starting debug mode...${NC}"
        npx playwright test --debug --project=$BROWSER $TEST_FILTER $TEST_FILES
        ;;
    run)
        echo -e "${GREEN}Running tests...${NC}"
        npx playwright test --project=$BROWSER $HEADED $TEST_FILTER $TEST_FILES

        # Check exit code
        if [ $? -eq 0 ]; then
            echo ""
            echo -e "${GREEN}========================================${NC}"
            echo -e "${GREEN}  ✓ All tests passed!${NC}"
            echo -e "${GREEN}========================================${NC}"
        else
            echo ""
            echo -e "${RED}========================================${NC}"
            echo -e "${RED}  ✗ Some tests failed${NC}"
            echo -e "${RED}========================================${NC}"
            echo ""
            echo "View test report:"
            echo "  npx playwright show-report"
            exit 1
        fi
        ;;
esac

echo ""

#################################################
# Post-Test Summary
#################################################

if [ "$TEST_MODE" = "run" ]; then
    echo -e "${BLUE}4. Test Report${NC}"
    echo "-----------------------------------"
    echo "HTML Report: playwright-report/index.html"
    echo "JSON Report: test-results/results.json"
    echo ""
    echo "To view HTML report:"
    echo "  npx playwright show-report"
    echo ""
    echo "To view trace for failed tests:"
    echo "  npx playwright show-trace test-results/*/trace.zip"
    echo ""
fi

echo -e "${BLUE}========================================${NC}"
echo -e "${BLUE}  Test run complete${NC}"
echo -e "${BLUE}========================================${NC}"
