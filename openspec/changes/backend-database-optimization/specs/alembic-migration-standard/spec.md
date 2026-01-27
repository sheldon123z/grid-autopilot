## ADDED Requirements

### Requirement: Alembic as unified migration tool
All services that require database schema management SHALL use Alembic as the migration tool. Services currently using SQL scripts (chat, digital-twin) SHALL be migrated to Alembic. Each service with database tables SHALL have an `alembic/` directory with proper configuration.

#### Scenario: New service with database
- **WHEN** a new service requires database tables
- **THEN** developer initializes Alembic with `alembic init alembic` and configures env.py

#### Scenario: Existing SQL script service
- **WHEN** chat or digital-twin service SQL scripts are converted
- **THEN** existing schema.sql content becomes the initial Alembic migration

### Requirement: Environment variable driven configuration
The `alembic/env.py` file SHALL read the database URL from the application's settings module, which in turn reads from the `DATABASE_URL` environment variable. The `alembic.ini` file SHALL NOT contain hardcoded database credentials.

#### Scenario: Run migration with environment variable
- **WHEN** developer sets DATABASE_URL and runs `alembic upgrade head`
- **THEN** migration executes against the specified database

#### Scenario: Alembic.ini inspection
- **WHEN** alembic.ini is inspected
- **THEN** sqlalchemy.url is either empty or contains a placeholder, not real credentials

### Requirement: Migration naming convention
Migration files SHALL be named with a numeric prefix followed by a descriptive name: `NNN_description.py` where NNN is a zero-padded sequence number. The description SHALL clearly indicate what the migration does.

#### Scenario: Create new migration
- **WHEN** developer runs `alembic revision -m "add user preferences"`
- **THEN** file is created as `003_add_user_preferences.py` (next in sequence)

#### Scenario: Migration file inspection
- **WHEN** migrations directory is listed
- **THEN** files are in chronological order: 001_initial.py, 002_add_indexes.py, etc.

### Requirement: Rollback capability
Every migration SHALL include both `upgrade()` and `downgrade()` functions. The downgrade function SHALL reverse all changes made by the upgrade function to enable safe rollback.

#### Scenario: Rollback migration
- **WHEN** developer runs `alembic downgrade -1`
- **THEN** the last migration is reversed and database returns to previous state

#### Scenario: Full rollback
- **WHEN** developer runs `alembic downgrade base`
- **THEN** all migrations are reversed and database is empty (except for alembic_version table)

### Requirement: Async SQLAlchemy compatibility
The alembic/env.py SHALL be configured for async SQLAlchemy operations using `run_migrations_online()` with async engine. The configuration SHALL support `postgresql+asyncpg://` connection strings.

#### Scenario: Async migration execution
- **WHEN** migration runs with asyncpg driver URL
- **THEN** migration completes successfully using async connection

#### Scenario: Driver URL conversion
- **WHEN** DATABASE_URL uses `postgres://` scheme
- **THEN** env.py converts to `postgresql+asyncpg://` before connecting

### Requirement: Default data seeding
Initial migrations SHALL include creation of default data (organizations, roles, permissions) as part of the migration, not as separate SQL scripts. This ensures consistent initial state across environments.

#### Scenario: Fresh database initialization
- **WHEN** alembic upgrade head runs on empty database
- **THEN** tables are created AND default organization, roles, and permissions exist
