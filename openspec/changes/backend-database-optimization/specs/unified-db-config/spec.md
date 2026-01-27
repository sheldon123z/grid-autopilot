## ADDED Requirements

### Requirement: DATABASE_URL environment variable support
All services that require database connectivity SHALL read the database connection string from the `DATABASE_URL` environment variable. The system SHALL support both `postgres://` and `postgresql://` URL schemes and automatically convert them to the appropriate async driver format (`postgresql+asyncpg://`).

#### Scenario: Standard PostgreSQL URL
- **WHEN** DATABASE_URL is set to `postgresql://user:pass@host:5432/db`
- **THEN** the service connects successfully using asyncpg driver

#### Scenario: Heroku/Railway style URL
- **WHEN** DATABASE_URL is set to `postgres://user:pass@host:5432/db`
- **THEN** the service automatically converts to `postgresql+asyncpg://` and connects successfully

#### Scenario: Missing DATABASE_URL
- **WHEN** DATABASE_URL environment variable is not set
- **THEN** the service uses the default local development URL `postgresql+asyncpg://postgres:postgres@localhost:5432/grid_autopilot`

### Requirement: Environment-specific configuration files
Each service SHALL support a `.env` file for local development that is excluded from version control. The `.env` file SHALL contain at minimum: `DATABASE_URL`, `DEBUG`, and `JWT_SECRET_KEY`.

#### Scenario: Local development with .env
- **WHEN** developer runs service locally with `.env` file present
- **THEN** service reads configuration from `.env` file

#### Scenario: Production deployment without .env
- **WHEN** service is deployed to production (Railway/Docker)
- **THEN** service reads configuration from system environment variables

### Requirement: Unified credential format across environments
The docker-compose.yml and docker-compose.dev.yml files SHALL use consistent database credential variable names: `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_DB`. Development and production environments SHALL differ only in values, not in variable names or format.

#### Scenario: Docker compose development
- **WHEN** developer runs `docker-compose -f docker-compose.dev.yml up`
- **THEN** PostgreSQL container uses `grid_user` as username and `grid_autopilot` as database name

#### Scenario: Docker compose production
- **WHEN** operator deploys with `docker-compose up`
- **THEN** PostgreSQL container uses same variable names with production values from environment

### Requirement: Read-write split configuration
The database configuration SHALL support optional read-write split configuration through `RW_ENABLE`, `READ_REPLICA_URLS`, and `RW_LOAD_BALANCE_STRATEGY` environment variables. When disabled, all operations SHALL use the primary database.

#### Scenario: Read-write split disabled (default)
- **WHEN** RW_ENABLE is not set or set to false
- **THEN** all database operations use the primary DATABASE_URL

#### Scenario: Read-write split enabled
- **WHEN** RW_ENABLE is true and READ_REPLICA_URLS contains replica URLs
- **THEN** read operations are load-balanced across replicas according to RW_LOAD_BALANCE_STRATEGY
