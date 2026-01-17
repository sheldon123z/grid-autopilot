.PHONY: help install test docker-up docker-down

help:
	@echo "Grid AutoPilot - Available Commands"
	@echo ""
	@echo "  install         - Install all dependencies"
	@echo "  test           - Run all tests"
	@echo "  docker-up      - Start Docker containers"
	@echo "  docker-down    - Stop Docker containers"
	@echo "  db-migrate     - Run database migrations"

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
