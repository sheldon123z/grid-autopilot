## ADDED Requirements

### Requirement: Standard Dockerfile template
Every microservice SHALL have a Dockerfile that follows the standardized multi-stage build template. The template SHALL include: Python 3.11 base image, non-root user execution, health check endpoint, and proper layer caching for dependencies.

#### Scenario: Build service image
- **WHEN** developer runs `docker build -t service-name .` in a service directory
- **THEN** Docker builds successfully using the standard template

#### Scenario: Non-root execution
- **WHEN** container starts from the built image
- **THEN** the application process runs as `appuser` (non-root)

### Requirement: Health check endpoint
Every containerized service SHALL expose a `/health` endpoint that returns HTTP 200 with JSON `{"status": "healthy"}` when the service is ready to accept requests. The Dockerfile SHALL configure a HEALTHCHECK instruction using this endpoint.

#### Scenario: Health check passes
- **WHEN** service is running and ready
- **THEN** `curl http://localhost:8000/health` returns `{"status": "healthy"}` with HTTP 200

#### Scenario: Docker health check
- **WHEN** container is running
- **THEN** `docker ps` shows container as "healthy" after startup period

### Requirement: Consistent port exposure
All services SHALL expose port 8000 internally. The docker-compose files SHALL map each service to its designated external port (8001-8205) as defined in the service registry.

#### Scenario: Internal port consistency
- **WHEN** any service Dockerfile is inspected
- **THEN** EXPOSE instruction shows port 8000

#### Scenario: External port mapping
- **WHEN** docker-compose.yml is inspected
- **THEN** each service maps to its designated port (e.g., user-management: 8001:8000)

### Requirement: Service entry point requirement
Every service directory SHALL contain a `main.py` file that creates a FastAPI application instance. Services that are currently pure library code SHALL be wrapped with a minimal HTTP API layer.

#### Scenario: Service startup
- **WHEN** `uvicorn main:app` is executed in any service directory
- **THEN** the service starts successfully and responds to health checks

#### Scenario: Library to service conversion
- **WHEN** a pure library module (e.g., gmcp/fusion) needs to be deployed
- **THEN** a main.py wrapper exposes the library functionality via HTTP endpoints

### Requirement: Dependency manifest
Every service SHALL have a `requirements.txt` file listing all Python dependencies with pinned versions. The file SHALL be used by the Dockerfile for reproducible builds.

#### Scenario: Dependency installation
- **WHEN** `pip install -r requirements.txt` is executed
- **THEN** all dependencies install successfully with exact versions

#### Scenario: Missing requirements.txt
- **WHEN** a service lacks requirements.txt (e.g., isdp/retrieval)
- **THEN** the file SHALL be created by analyzing imports and adding appropriate packages
