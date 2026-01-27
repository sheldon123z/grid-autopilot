## MODIFIED Requirements

### Requirement: Unified database credentials format
The docker-compose.yml and docker-compose.dev.yml files SHALL use identical environment variable names for database configuration: `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_DB`. The development configuration SHALL use `grid_user` as the username and `grid_autopilot` as the database name to match production format.

#### Scenario: Development environment startup
- **WHEN** developer runs `docker-compose -f docker-compose.dev.yml up`
- **THEN** PostgreSQL container starts with username `grid_user` and database `grid_autopilot`

#### Scenario: Configuration consistency check
- **WHEN** comparing docker-compose.yml and docker-compose.dev.yml
- **THEN** both files use the same variable names (only values differ)

### Requirement: Environment variable substitution for credentials
Database passwords SHALL use environment variable substitution with default values: `${POSTGRES_PASSWORD:-grid_password_dev}`. This allows production deployments to override while providing sensible defaults for development.

#### Scenario: Development without .env file
- **WHEN** developer runs docker-compose without setting POSTGRES_PASSWORD
- **THEN** default development password is used

#### Scenario: Production deployment
- **WHEN** operator sets POSTGRES_PASSWORD environment variable
- **THEN** the custom password overrides the default

### Requirement: Service DATABASE_URL configuration
Each service in docker-compose SHALL have a `DATABASE_URL` environment variable that uses the container network hostname (`postgres`) and matches the PostgreSQL container credentials.

#### Scenario: Service database connection
- **WHEN** user-management service starts in Docker network
- **THEN** it connects to `postgresql://grid_user:${password}@postgres:5432/grid_autopilot`

#### Scenario: Service startup order
- **WHEN** docker-compose starts all services
- **THEN** services wait for PostgreSQL to be healthy before starting (depends_on with condition)
