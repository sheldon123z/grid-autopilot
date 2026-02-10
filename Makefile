.PHONY: help install test docker-up docker-down perf-test perf-test-demo perf-profile perf-profile-demo docs-check docs-migrate docs-migrate-execute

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
	@echo ""
	@echo "Documentation Management:"
	@echo "  docs-check           - Check documentation health (naming, metadata, outdated)"
	@echo "  docs-migrate         - Dry-run: Preview documentation reorganization"
	@echo "  docs-migrate-execute - Execute documentation reorganization"

install:
	cd services/user_management && python3 -m venv venv && . venv/bin/activate && pip install -r requirements.txt
	cd frontend && npm install

test:
	cd services/user_management && . venv/bin/activate && pytest tests/ -v --cov=.

docker-up:
	docker-compose up -d

docker-down:
	docker-compose down

db-migrate:
	cd services/user_management && . venv/bin/activate && alembic upgrade head

# Performance Testing Commands (Phase 4.2)
# ----------------------------------------

# Run load tests against a running service
# Usage: make perf-test HOST=http://localhost:8001
HOST ?= http://localhost:8001
PERF_USERS ?= 100
PERF_DURATION ?= 60

perf-test:
	@echo "Running performance load tests against $(HOST)..."
	cd services/user_management && python3 scripts/load_test.py \
		--all \
		--host $(HOST) \
		--users $(PERF_USERS) \
		--duration $(PERF_DURATION) \
		--report ../../docs/perf-results-$$(date +%Y%m%d-%H%M%S).json

# Run load tests in demo mode (no server required)
perf-test-demo:
	@echo "Running performance tests in DEMO mode..."
	cd services/user_management && python3 scripts/load_test.py \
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
	cd services/user_management && python3 scripts/profile_queries.py \
		--db-url "$(DB_URL)" \
		--verify-indexes \
		--report ../../docs/sql-profile-$$(date +%Y%m%d-%H%M%S).json

# Run SQL profiling in demo mode
perf-profile-demo:
	@echo "Running SQL profiling in DEMO mode..."
	cd services/user_management && python3 scripts/profile_queries.py \
		--demo \
		--report ../../docs/sql-profile-demo-$$(date +%Y%m%d-%H%M%S).json

# Run all performance tests (full suite)
perf-full: perf-test perf-profile
	@echo "Full performance test suite completed."

# Quick performance smoke test
perf-smoke:
	@echo "Running performance smoke test..."
	cd services/user_management && python3 scripts/load_test.py \
		--host $(HOST) \
		--test login \
		--users 10 \
		--duration 10

# Documentation Management Commands
# ----------------------------------

# Check documentation health
docs-check:
	@echo "🔍 检查文档健康度..."
	@python3 scripts/check-docs-health.py docs

# Preview documentation migration (dry-run)
docs-migrate:
	@echo "🔄 预览文档迁移（Dry Run）..."
	@python3 scripts/migrate-docs.py docs

# Execute documentation migration
docs-migrate-execute:
	@echo "⚠️  即将执行文档迁移，这会移动/重命名文件！"
	@read -p "确认执行? (y/N) " -n 1 -r; \
	echo; \
	if [[ $$REPLY =~ ^[Yy]$$ ]]; then \
		python3 scripts/migrate-docs.py docs --execute; \
		echo "✅ 迁移完成！"; \
		echo "💡 建议运行: make docs-check"; \
	else \
		echo "❌ 已取消"; \
	fi
