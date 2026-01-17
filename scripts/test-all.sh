#!/bin/bash

# Grid AutoPilot - Comprehensive Test Runner
# This script runs all tests: backend unit, integration, E2E, and frontend

set -e  # Exit on error

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Test results
BACKEND_UNIT_PASSED=false
BACKEND_INTEGRATION_PASSED=false
BACKEND_E2E_PASSED=false
FRONTEND_PASSED=false

echo "========================================="
echo "Grid AutoPilot - Comprehensive Test Suite"
echo "========================================="
echo ""

# Function to print colored status
print_status() {
    if [ $1 -eq 0 ]; then
        echo -e "${GREEN}✓ $2 PASSED${NC}"
        return 0
    else
        echo -e "${RED}✗ $2 FAILED${NC}"
        return 1
    fi
}

# Check if test database exists, create if not
echo "Setting up test environment..."
psql -U postgres -lqt | cut -d \| -f 1 | grep -qw grid_autopilot_test
if [ $? -ne 0 ]; then
    echo "Creating test database..."
    psql -U postgres -c "CREATE DATABASE grid_autopilot_test;"
fi

# Backend Tests
echo ""
echo "========================================="
echo "1. Backend Unit Tests"
echo "========================================="
cd services/user-management

# Install dependencies if needed
if [ ! -d "venv" ]; then
    echo "Creating virtual environment..."
    python3 -m venv venv
    source venv/bin/activate
    pip install -r requirements.txt
else
    source venv/bin/activate
fi

# Run unit tests (excluding integration and e2e)
echo "Running backend unit tests..."
pytest tests/test_user_service.py tests/test_auth_service.py tests/test_repositories.py \
    -v --cov=. --cov-report=html --cov-report=term \
    --junit-xml=test-results/unit-tests.xml \
    2>&1 | tee test-results/unit-tests.log

if print_status $? "Backend Unit Tests"; then
    BACKEND_UNIT_PASSED=true
fi

# Integration Tests
echo ""
echo "========================================="
echo "2. Backend Integration Tests"
echo "========================================="
echo "Running backend integration tests..."
pytest tests/test_integration.py \
    -v --cov=. --cov-report=html --cov-report=term \
    --junit-xml=test-results/integration-tests.xml \
    2>&1 | tee test-results/integration-tests.log

if print_status $? "Backend Integration Tests"; then
    BACKEND_INTEGRATION_PASSED=true
fi

# E2E Tests
echo ""
echo "========================================="
echo "3. Backend E2E Tests"
echo "========================================="
echo "Running backend E2E tests..."
pytest tests/test_e2e.py \
    -v --cov=. --cov-report=html --cov-report=term \
    --junit-xml=test-results/e2e-tests.xml \
    2>&1 | tee test-results/e2e-tests.log

if print_status $? "Backend E2E Tests"; then
    BACKEND_E2E_PASSED=true
fi

# Calculate overall backend coverage
echo ""
echo "Calculating overall backend coverage..."
pytest tests/ -v --cov=. --cov-report=html --cov-report=term-missing \
    | tee test-results/coverage-summary.txt

cd ../..

# Frontend Tests
echo ""
echo "========================================="
echo "4. Frontend Tests"
echo "========================================="
cd frontend

# Install dependencies if needed
if [ ! -d "node_modules" ]; then
    echo "Installing frontend dependencies..."
    npm install
fi

# Run frontend tests
echo "Running frontend tests..."
npm run test -- --coverage --watchAll=false \
    2>&1 | tee test-results/frontend-tests.log

if print_status $? "Frontend Tests"; then
    FRONTEND_PASSED=true
fi

cd ..

# Generate Summary Report
echo ""
echo "========================================="
echo "Test Summary Report"
echo "========================================="
echo ""

TOTAL_PASSED=0
TOTAL_TESTS=4

if [ "$BACKEND_UNIT_PASSED" = true ]; then
    echo -e "${GREEN}✓ Backend Unit Tests: PASSED${NC}"
    TOTAL_PASSED=$((TOTAL_PASSED + 1))
else
    echo -e "${RED}✗ Backend Unit Tests: FAILED${NC}"
fi

if [ "$BACKEND_INTEGRATION_PASSED" = true ]; then
    echo -e "${GREEN}✓ Backend Integration Tests: PASSED${NC}"
    TOTAL_PASSED=$((TOTAL_PASSED + 1))
else
    echo -e "${RED}✗ Backend Integration Tests: FAILED${NC}"
fi

if [ "$BACKEND_E2E_PASSED" = true ]; then
    echo -e "${GREEN}✓ Backend E2E Tests: PASSED${NC}"
    TOTAL_PASSED=$((TOTAL_PASSED + 1))
else
    echo -e "${RED}✗ Backend E2E Tests: FAILED${NC}"
fi

if [ "$FRONTEND_PASSED" = true ]; then
    echo -e "${GREEN}✓ Frontend Tests: PASSED${NC}"
    TOTAL_PASSED=$((TOTAL_PASSED + 1))
else
    echo -e "${RED}✗ Frontend Tests: FAILED${NC}"
fi

echo ""
echo "========================================="
echo -e "Overall Result: ${TOTAL_PASSED}/${TOTAL_TESTS} test suites passed"
echo "========================================="

# Coverage reports
echo ""
echo "Coverage Reports:"
echo "  Backend: services/user-management/htmlcov/index.html"
echo "  Frontend: frontend/coverage/index.html"

# Exit with error if any tests failed
if [ $TOTAL_PASSED -eq $TOTAL_TESTS ]; then
    echo -e "${GREEN}All tests passed!${NC}"
    exit 0
else
    echo -e "${RED}Some tests failed. Please review the logs.${NC}"
    exit 1
fi
