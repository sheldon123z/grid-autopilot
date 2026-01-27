-- Grid AutoPilot Database Initialization Script
-- This script runs on first PostgreSQL container startup

-- Create extensions
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pg_trgm";

-- Create schemas for different services
CREATE SCHEMA IF NOT EXISTS users;
CREATE SCHEMA IF NOT EXISTS gmcp;
CREATE SCHEMA IF NOT EXISTS isdp;
CREATE SCHEMA IF NOT EXISTS fcds;

-- Grant permissions
GRANT ALL ON SCHEMA users TO grid_user;
GRANT ALL ON SCHEMA gmcp TO grid_user;
GRANT ALL ON SCHEMA isdp TO grid_user;
GRANT ALL ON SCHEMA fcds TO grid_user;

-- Create audit log table
CREATE TABLE IF NOT EXISTS audit_log (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    table_name VARCHAR(100) NOT NULL,
    operation VARCHAR(10) NOT NULL,
    user_id UUID,
    old_data JSONB,
    new_data JSONB,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Create index for audit log
CREATE INDEX IF NOT EXISTS idx_audit_log_created_at ON audit_log(created_at DESC);
CREATE INDEX IF NOT EXISTS idx_audit_log_table_name ON audit_log(table_name);

-- Log initialization
DO $$
BEGIN
    RAISE NOTICE 'Grid AutoPilot database initialized successfully at %', NOW();
END $$;
