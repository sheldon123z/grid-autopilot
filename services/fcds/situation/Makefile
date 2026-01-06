.PHONY: help install dev test lint format clean docker-build docker-run docker-stop

# Default target
help:
	@echo "FCDS Situation Awareness Service - Available Commands"
	@echo "======================================================"
	@echo "install       - Install dependencies"
	@echo "dev           - Run development server with auto-reload"
	@echo "test          - Run tests"
	@echo "test-cov      - Run tests with coverage"
	@echo "lint          - Run linting checks"
	@echo "format        - Format code"
	@echo "clean         - Clean generated files"
	@echo "docker-build  - Build Docker image"
	@echo "docker-run    - Run Docker container"
	@echo "docker-stop   - Stop Docker container"

# Install dependencies
install:
	pip install -r requirements.txt

# Run development server
dev:
	uvicorn main:app --reload --host 0.0.0.0 --port 8080 --log-level debug

# Run tests
test:
	pytest tests/ -v

# Run tests with coverage
test-cov:
	pytest tests/ -v --cov=. --cov-report=html --cov-report=term

# Lint code
lint:
	@echo "Running Ruff linting..."
	ruff check .
	@echo "Running type checking..."
	mypy . --ignore-missing-imports

# Format code
format:
	@echo "Formatting with Black..."
	black .
	@echo "Formatting with Ruff..."
	ruff check --fix .

# Clean generated files
clean:
	find . -type d -name __pycache__ -exec rm -rf {} +
	find . -type d -name .pytest_cache -exec rm -rf {} +
	find . -type d -name .mypy_cache -exec rm -rf {} +
	find . -type d -name htmlcov -exec rm -rf {} +
	find . -type f -name .coverage -delete
	find . -type f -name "*.pyc" -delete

# Docker commands
docker-build:
	docker build -t fcds-situation:latest .

docker-run:
	docker-compose up -d

docker-stop:
	docker-compose down

docker-logs:
	docker-compose logs -f situation

docker-clean:
	docker-compose down -v
	docker rmi fcds-situation:latest
