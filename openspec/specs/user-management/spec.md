## MODIFIED Requirements

### Requirement: Database connection configuration
The user-management service SHALL read database connection configuration from the `DATABASE_URL` environment variable instead of hardcoded values in `alembic.ini`. The `alembic/env.py` file SHALL dynamically set the SQLAlchemy URL from the application settings module. A `.env` file SHALL be created for local development with proper credentials matching the Docker PostgreSQL container.

#### Scenario: Local development startup
- **WHEN** developer creates `.env` with `DATABASE_URL=postgresql+asyncpg://grid_user:grid_password_change_me@localhost:5432/grid_autopilot`
- **THEN** service connects to Docker PostgreSQL container successfully

#### Scenario: Alembic migration with environment variable
- **WHEN** developer runs `alembic upgrade head` with DATABASE_URL set
- **THEN** migrations apply to the specified database

#### Scenario: Production deployment (Railway)
- **WHEN** service is deployed to Railway with DATABASE_URL environment variable
- **THEN** service connects using Railway-provided PostgreSQL URL

#### Scenario: URL scheme conversion
- **WHEN** Railway provides `postgres://` URL scheme
- **THEN** config.py automatically converts to `postgresql+asyncpg://` for asyncpg driver

### Requirement: Alembic configuration file update
The `alembic.ini` file SHALL NOT contain real database credentials. The `sqlalchemy.url` setting SHALL be empty or use a placeholder, with the actual URL set dynamically in `env.py`.

#### Scenario: Inspect alembic.ini
- **WHEN** alembic.ini is reviewed for security
- **THEN** no actual database passwords are present in the file

#### Scenario: Version control safety
- **WHEN** alembic.ini is committed to git
- **THEN** no sensitive credentials are exposed
