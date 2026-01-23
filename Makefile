.PHONY: help install test docker-up docker-down perf-test perf-test-demo perf-profile perf-profile-demo

help:
	@echo "Grid AutoPilot - Available Commands"
	@echo ""
	@echo "  install              - Install all dependencies"
	@echo "  test                 - Run all tests"
	@echo "  docker-up            - Start Docker containers"
	@echo "  docker-down          - Stop Docker containers"
	@echo "  db-migrate           - Run database migrations"
	@echo ""
	@echo "Performance Testing (Phase 4.2):"
	@echo "  perf-test            - Run load tests against running service"
	@echo "  perf-test-demo       - Run load tests in demo mode (no server)"
	@echo "  perf-profile         - Run SQL query profiling (requires DB_URL)"
	@echo "  perf-profile-demo    - Run SQL profiling in demo mode"

install:
	cd services/user-management && python3 -m venv venv && . venv/bin/activate && pip install -r requirements.txt
	cd frontend && npm install

test:
	cd services/user-management && . venv/bin/activate && pytest tests/ -v --cov=.

docker-up:
	docker-compose up -d

docker-down:
	docker-compose down

db-migrate:
	cd services/user-management && . venv/bin/activate && alembic upgrade head

# Performance Testing Commands (Phase 4.2)
# ----------------------------------------

# Run load tests against a running service
# Usage: make perf-test HOST=http://localhost:8001
HOST ?= http://localhost:8001
PERF_USERS ?= 100
PERF_DURATION ?= 60

perf-test:
	@echo "Running performance load tests against $(HOST)..."
	cd services/user-management && python3 scripts/load_test.py \
		--all \
		--host $(HOST) \
		--users $(PERF_USERS) \
		--duration $(PERF_DURATION) \
		--report ../../docs/perf-results-$$(date +%Y%m%d-%H%M%S).json

# Run load tests in demo mode (no server required)
perf-test-demo:
	@echo "Running performance tests in DEMO mode..."
	cd services/user-management && python3 scripts/load_test.py \
		--demo \
		--all \
		--report ../../docs/perf-results-demo-$$(date +%Y%m%d-%H%M%S).json

# Run SQL query profiling
# Usage: make perf-profile DB_URL=postgresql://user:pass@localhost/db
perf-profile:
ifndef DB_URL
	$(error DB_URL is required. Usage: make perf-profile DB_URL=postgresql://user:pass@localhost/db)
endif
	@echo "Running SQL query profiling..."
	cd services/user-management && python3 scripts/profile_queries.py \
		--db-url "$(DB_URL)" \
		--verify-indexes \
		--report ../../docs/sql-profile-$$(date +%Y%m%d-%H%M%S).json

# Run SQL profiling in demo mode
perf-profile-demo:
	@echo "Running SQL profiling in DEMO mode..."
	cd services/user-management && python3 scripts/profile_queries.py \
		--demo \
		--report ../../docs/sql-profile-demo-$$(date +%Y%m%d-%H%M%S).json

# Run all performance tests (full suite)
perf-full: perf-test perf-profile
	@echo "Full performance test suite completed."

# Quick performance smoke test
perf-smoke:
	@echo "Running performance smoke test..."
	cd services/user-management && python3 scripts/load_test.py \
		--host $(HOST) \
		--test login \
		--users 10 \
		--duration 10
