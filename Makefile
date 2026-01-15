.PHONY: help install dev lint format test test-cov clean docker-build docker-push k8s-deploy-dev k8s-deploy-prod \
        services-start services-start-gmcp services-start-isdp services-start-fcds services-stop services-status \
        debt-scan debt-report debt-quick

# Default target
help:
	@echo "Grid AutoPilot - 电网自主巡航系统"
	@echo ""
	@echo "Available commands:"
	@echo "  make install       - Install dependencies"
	@echo "  make dev           - Start development environment"
	@echo "  make lint          - Run linters"
	@echo "  make format        - Format code"
	@echo "  make test          - Run tests"
	@echo "  make test-cov      - Run tests with coverage"
	@echo "  make clean         - Clean build artifacts"
	@echo "  make docker-build  - Build Docker images"
	@echo "  make docker-push   - Push Docker images"
	@echo "  make k8s-deploy-dev  - Deploy to dev environment"
	@echo "  make k8s-deploy-prod - Deploy to production"
	@echo "  make benchmark     - Run evaluation benchmark suite"
	@echo ""
	@echo "Technical Debt:"
	@echo "  make debt-scan     - Run technical debt scanner"
	@echo "  make debt-report   - Generate debt reports"
	@echo "  make debt-quick    - Quick debt scan (TODO + smells only)"
	@echo ""
	@echo "Service Management:"
	@echo "  make services-start       - Start all backend services"
	@echo "  make services-start-gmcp  - Start GMCP subsystem services"
	@echo "  make services-start-isdp  - Start ISDP subsystem services"
	@echo "  make services-start-fcds  - Start FCDS subsystem services"
	@echo "  make services-stop        - Stop all backend services"
	@echo "  make services-status      - Show backend services status"

# Python environment
install:
	pip install -e ".[all]"
	pre-commit install

dev:
	@echo "Starting development environment..."
	docker-compose -f infrastructure/docker/docker-compose.dev.yml up -d

# Code quality
lint:
	ruff check .
	mypy .

format:
	black .
	ruff check --fix .

# Testing
test:
	pytest tests/unit -v

test-quick:
	@echo "Running quick tests..."
	pytest tests/unit/test_*.py \
	       tests/unit/shared \
	       tests/unit/agent \
	       tests/unit/feedback \
	       tests/unit/evaluation \
	       --ignore=tests/unit/shared/test_llm_factory.py \
	       -v --tb=short

test-cov:
	pytest tests/unit --cov=services --cov=shared --cov-report=html --cov-report=xml

test-integration:
	pytest tests/integration -v

test-e2e:
	pytest tests/e2e -v

benchmark:
	python -m services.isdp.evaluation.runner.cli run

# Technical Debt
debt-scan:
	@echo "Running technical debt scanner..."
	python scripts/debt_scan.py --save

debt-report:
	@echo "Generating technical debt reports..."
	python scripts/debt_scan.py --report --output-dir .debt/reports

debt-quick:
	@echo "Running quick debt scan..."
	python scripts/debt_scan.py --quick

# Cleanup
clean:
	find . -type d -name "__pycache__" -exec rm -rf {} +
	find . -type d -name ".pytest_cache" -exec rm -rf {} +
	find . -type d -name ".mypy_cache" -exec rm -rf {} +
	find . -type d -name "*.egg-info" -exec rm -rf {} +
	find . -type d -name "htmlcov" -exec rm -rf {} +
	find . -type f -name "*.pyc" -delete
	find . -type f -name ".coverage" -delete

# Docker
REGISTRY ?= ghcr.io
IMAGE_PREFIX ?= your-org/grid-autopilot
VERSION ?= $(shell git describe --tags --always --dirty)

docker-build:
	@for service_dir in services/*/*; do \
		if [ -f "$$service_dir/Dockerfile" ]; then \
			service_name=$$(echo $$service_dir | sed 's/services\///'); \
			echo "Building $(REGISTRY)/$(IMAGE_PREFIX)/$$service_name:$(VERSION)"; \
			docker build -t "$(REGISTRY)/$(IMAGE_PREFIX)/$$service_name:$(VERSION)" "$$service_dir"; \
		fi \
	done

docker-push:
	@for service_dir in services/*/*; do \
		if [ -f "$$service_dir/Dockerfile" ]; then \
			service_name=$$(echo $$service_dir | sed 's/services\///'); \
			echo "Pushing $(REGISTRY)/$(IMAGE_PREFIX)/$$service_name:$(VERSION)"; \
			docker push "$(REGISTRY)/$(IMAGE_PREFIX)/$$service_name:$(VERSION)"; \
		fi \
	done

# Kubernetes
k8s-deploy-dev:
	kubectl apply -k infrastructure/k8s/overlays/dev

k8s-deploy-prod:
	kubectl apply -k infrastructure/k8s/overlays/prod

k8s-status:
	kubectl get pods -n grid-autopilot

# Documentation
docs:
	mkdocs serve

docs-build:
	mkdocs build

# Database migrations
migrate:
	alembic upgrade head

migrate-new:
	@read -p "Migration message: " msg; \
	alembic revision --autogenerate -m "$$msg"

# Model training
train-topology:
	python -m services.gmcp.topology.train

train-llm:
	python -m services.isdp.llm_engine.train

# Utilities
check-secrets:
	@echo "Checking for exposed secrets..."
	git secrets --scan

update-deps:
	pip-compile pyproject.toml -o requirements.txt
	pip-compile pyproject.toml --extra dev -o requirements-dev.txt

# Service Management
services-start:
	python scripts/run_services.py --all

services-start-gmcp:
	python scripts/run_services.py --subsystem gmcp

services-start-isdp:
	python scripts/run_services.py --subsystem isdp

services-start-fcds:
	python scripts/run_services.py --subsystem fcds

services-stop:
	python scripts/run_services.py --stop

services-status:
	python scripts/run_services.py --status
