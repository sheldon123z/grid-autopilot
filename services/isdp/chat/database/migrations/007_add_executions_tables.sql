-- Migration: 007_add_executions_tables
-- Description: Add executions and execution_events tables for async task persistence
-- Date: 2026-01-27

-- ============================================================================
-- EXECUTIONS TABLE
-- ============================================================================
-- Stores execution records for background tasks with long-term retention

CREATE TABLE IF NOT EXISTS executions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    session_id UUID NOT NULL,
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    organization_id UUID REFERENCES organizations(id) ON DELETE SET NULL,

    -- Task information
    title VARCHAR(200),
    source VARCHAR(50) NOT NULL DEFAULT 'chat-agent',  -- chat-agent | autopilot
    source_ref VARCHAR(100),  -- Reference to originating session/ticket

    -- Status tracking
    status VARCHAR(50) NOT NULL DEFAULT 'pending',
    progress_percentage DECIMAL(5,2) DEFAULT 0 CHECK (progress_percentage >= 0 AND progress_percentage <= 100),
    current_step INT,
    total_steps INT,
    step_title VARCHAR(200),

    -- Duration estimation
    estimated_duration_seconds INT,  -- Estimated execution time in seconds
    actual_duration_seconds INT,     -- Actual duration (computed on completion)

    -- Results
    final_response TEXT,
    result_cards JSONB DEFAULT '[]'::jsonb,
    errors JSONB DEFAULT '[]'::jsonb,

    -- Timestamps
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    completed_at TIMESTAMPTZ,
    expires_at TIMESTAMPTZ,  -- For retention policy cleanup

    -- Status constraint
    CONSTRAINT valid_execution_status CHECK (status IN (
        'pending', 'running', 'paused', 'completed', 'failed', 'cancelled'
    ))
);

-- Indexes for common query patterns
CREATE INDEX IF NOT EXISTS idx_executions_user_id ON executions(user_id);
CREATE INDEX IF NOT EXISTS idx_executions_session_id ON executions(session_id);
CREATE INDEX IF NOT EXISTS idx_executions_status ON executions(status);
CREATE INDEX IF NOT EXISTS idx_executions_created_at ON executions(created_at DESC);
CREATE INDEX IF NOT EXISTS idx_executions_user_status ON executions(user_id, status);
CREATE INDEX IF NOT EXISTS idx_executions_expires_at ON executions(expires_at) WHERE expires_at IS NOT NULL;

-- ============================================================================
-- EXECUTION_EVENTS TABLE
-- ============================================================================
-- Stores execution events for audit trail and UI replay

CREATE TABLE IF NOT EXISTS execution_events (
    id BIGSERIAL PRIMARY KEY,
    execution_id UUID NOT NULL REFERENCES executions(id) ON DELETE CASCADE,
    event_type VARCHAR(50) NOT NULL,  -- status | tool_start | tool_end | card | message | error
    event_data JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Indexes for event queries
CREATE INDEX IF NOT EXISTS idx_execution_events_execution_id ON execution_events(execution_id);
CREATE INDEX IF NOT EXISTS idx_execution_events_created_at ON execution_events(created_at);

-- ============================================================================
-- NOTIFY TRIGGER FOR REAL-TIME UPDATES
-- ============================================================================
-- Triggers PostgreSQL NOTIFY on execution status/progress changes

CREATE OR REPLACE FUNCTION notify_execution_change() RETURNS TRIGGER AS $$
BEGIN
    -- Only notify on meaningful changes (status or progress)
    IF TG_OP = 'INSERT' OR
       OLD.status IS DISTINCT FROM NEW.status OR
       OLD.progress_percentage IS DISTINCT FROM NEW.progress_percentage THEN

        PERFORM pg_notify(
            'execution_updates',
            json_build_object(
                'execution_id', NEW.id,
                'user_id', NEW.user_id,
                'status', NEW.status,
                'progress', NEW.progress_percentage,
                'title', NEW.title,
                'step_title', NEW.step_title,
                'completed_at', NEW.completed_at,
                'operation', TG_OP
            )::text
        );
    END IF;

    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- Create trigger on executions table
DROP TRIGGER IF EXISTS execution_status_notify ON executions;
CREATE TRIGGER execution_status_notify
    AFTER INSERT OR UPDATE OF status, progress_percentage, step_title ON executions
    FOR EACH ROW EXECUTE FUNCTION notify_execution_change();

-- ============================================================================
-- UPDATED_AT AUTO-UPDATE TRIGGER
-- ============================================================================

CREATE OR REPLACE FUNCTION update_executions_updated_at() RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS executions_updated_at ON executions;
CREATE TRIGGER executions_updated_at
    BEFORE UPDATE ON executions
    FOR EACH ROW EXECUTE FUNCTION update_executions_updated_at();

-- ============================================================================
-- COMMENTS FOR DOCUMENTATION
-- ============================================================================

COMMENT ON TABLE executions IS 'Background task execution records with 30+ day retention for audit';
COMMENT ON TABLE execution_events IS 'Event stream for execution audit trail and UI replay';
COMMENT ON COLUMN executions.source IS 'Execution origin: chat-agent or autopilot';
COMMENT ON COLUMN executions.estimated_duration_seconds IS 'Estimated execution time based on task type';
COMMENT ON COLUMN executions.actual_duration_seconds IS 'Actual execution time, computed on completion';
COMMENT ON COLUMN executions.expires_at IS 'Retention policy expiration, default 30 days from creation';
COMMENT ON FUNCTION notify_execution_change() IS 'Triggers pg_notify on execution status/progress changes for WebSocket broadcast';
