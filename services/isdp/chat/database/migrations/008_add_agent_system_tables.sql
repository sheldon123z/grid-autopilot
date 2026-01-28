-- Migration: 008_add_agent_system_tables
-- Description: Add tables for multi-agent system: audit logs, interventions,
--              todo lists, agent configs, agent sessions
-- Date: 2026-01-28

-- ============================================================================
-- AGENT AUDIT LOGS TABLE (Partitioned by created_at)
-- ============================================================================
-- Records all agent invocations for audit, debugging, and analytics

CREATE TABLE IF NOT EXISTS agent_audit_logs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),

    -- Tracing
    trace_id VARCHAR(64) NOT NULL,
    span_id VARCHAR(64) NOT NULL,
    parent_span_id VARCHAR(64),

    -- Session context
    session_id UUID NOT NULL,
    user_id UUID REFERENCES users(id) ON DELETE SET NULL,

    -- Agent info
    caller_agent VARCHAR(100) NOT NULL,  -- supervisor / deep_research / knowledge_retrieval / brainstorm / user
    callee_agent VARCHAR(100) NOT NULL,  -- deep_research / knowledge_retrieval / brainstorm / tool_name

    -- Input/Output (truncated for storage)
    input_summary VARCHAR(500),
    output_summary VARCHAR(500),

    -- Execution metrics
    status VARCHAR(20) NOT NULL DEFAULT 'started',  -- started / completed / failed / cancelled
    error_message TEXT,
    duration_ms INT,
    tokens_input INT DEFAULT 0,
    tokens_output INT DEFAULT 0,

    -- Metadata
    metadata JSONB DEFAULT '{}',

    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
) PARTITION BY RANGE (created_at);

-- Create monthly partitions (current and next 3 months)
CREATE TABLE IF NOT EXISTS agent_audit_logs_2026_01
    PARTITION OF agent_audit_logs
    FOR VALUES FROM ('2026-01-01') TO ('2026-02-01');

CREATE TABLE IF NOT EXISTS agent_audit_logs_2026_02
    PARTITION OF agent_audit_logs
    FOR VALUES FROM ('2026-02-01') TO ('2026-03-01');

CREATE TABLE IF NOT EXISTS agent_audit_logs_2026_03
    PARTITION OF agent_audit_logs
    FOR VALUES FROM ('2026-03-01') TO ('2026-04-01');

CREATE TABLE IF NOT EXISTS agent_audit_logs_2026_04
    PARTITION OF agent_audit_logs
    FOR VALUES FROM ('2026-04-01') TO ('2026-05-01');

-- Indexes
CREATE INDEX IF NOT EXISTS idx_audit_logs_session
    ON agent_audit_logs (session_id);
CREATE INDEX IF NOT EXISTS idx_audit_logs_trace
    ON agent_audit_logs (trace_id);
CREATE INDEX IF NOT EXISTS idx_audit_logs_caller
    ON agent_audit_logs (caller_agent, created_at DESC);
CREATE INDEX IF NOT EXISTS idx_audit_logs_status
    ON agent_audit_logs (status, created_at DESC);


-- ============================================================================
-- AGENT INTERVENTIONS TABLE
-- ============================================================================
-- Records human intervention requests and responses

CREATE TABLE IF NOT EXISTS agent_interventions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),

    -- Context
    session_id UUID NOT NULL,
    user_id UUID REFERENCES users(id) ON DELETE SET NULL,

    -- Trigger info
    trigger_reason VARCHAR(50) NOT NULL,  -- critical_operation / low_confidence / failure_escalation / user_request / llm_suggestion
    trigger_type VARCHAR(100) NOT NULL,
    context_summary TEXT,
    context_snapshot JSONB DEFAULT '{}',

    -- Options
    options JSONB NOT NULL DEFAULT '[]',  -- Array of option strings
    recommended_option VARCHAR(200),

    -- Response
    selected_option VARCHAR(200),
    user_comment TEXT,
    responder_user_id UUID REFERENCES users(id) ON DELETE SET NULL,

    -- Scores
    confidence_score DECIMAL(3,2),
    urgency VARCHAR(10) NOT NULL DEFAULT 'medium',  -- high / medium / low

    -- Timing
    response_time_ms INT,
    timeout_minutes INT DEFAULT 10,

    -- Status
    status VARCHAR(20) NOT NULL DEFAULT 'pending',  -- pending / resolved / expired / delegated / escalated

    -- Delegation/Escalation
    delegated_to UUID REFERENCES users(id) ON DELETE SET NULL,
    escalation_level INT DEFAULT 0,  -- 0=none, 1=reminder, 2=supervisor, 3=emergency

    -- Timestamps
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    resolved_at TIMESTAMPTZ,

    -- Metadata
    metadata JSONB DEFAULT '{}'
);

-- Indexes
CREATE INDEX IF NOT EXISTS idx_interventions_session
    ON agent_interventions (session_id);
CREATE INDEX IF NOT EXISTS idx_interventions_status
    ON agent_interventions (status) WHERE status = 'pending';
CREATE INDEX IF NOT EXISTS idx_interventions_user
    ON agent_interventions (user_id, created_at DESC);
CREATE INDEX IF NOT EXISTS idx_interventions_trigger
    ON agent_interventions (trigger_reason, created_at DESC);


-- ============================================================================
-- AGENT TODO LISTS TABLE
-- ============================================================================
-- Stores TodoLists created by Deep Research Agent

CREATE TABLE IF NOT EXISTS agent_todo_lists (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    session_id UUID NOT NULL,
    title VARCHAR(200),
    description TEXT,

    -- Progress
    total_items INT DEFAULT 0,
    completed_items INT DEFAULT 0,

    -- Status
    status VARCHAR(20) NOT NULL DEFAULT 'active',  -- active / completed / abandoned

    -- Timestamps
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    completed_at TIMESTAMPTZ
);

CREATE INDEX IF NOT EXISTS idx_todo_lists_session
    ON agent_todo_lists (session_id);


-- ============================================================================
-- AGENT TODO ITEMS TABLE
-- ============================================================================
-- Individual items within TodoLists

CREATE TABLE IF NOT EXISTS agent_todo_items (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    list_id UUID NOT NULL REFERENCES agent_todo_lists(id) ON DELETE CASCADE,
    session_id UUID NOT NULL,

    -- Task info
    description TEXT NOT NULL,
    status VARCHAR(20) NOT NULL DEFAULT 'pending',  -- pending / in_progress / completed / blocked / skipped
    priority INT DEFAULT 5,  -- 1=highest, 10=lowest

    -- Dependencies
    blocked_by UUID[] DEFAULT '{}',  -- Array of todo_item IDs this depends on

    -- Results
    result_summary TEXT,
    result_data JSONB DEFAULT '{}',

    -- Timestamps
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    completed_at TIMESTAMPTZ
);

CREATE INDEX IF NOT EXISTS idx_todo_items_list
    ON agent_todo_items (list_id);
CREATE INDEX IF NOT EXISTS idx_todo_items_session
    ON agent_todo_items (session_id);
CREATE INDEX IF NOT EXISTS idx_todo_items_status
    ON agent_todo_items (status) WHERE status IN ('pending', 'in_progress', 'blocked');


-- ============================================================================
-- AGENT SESSIONS TABLE
-- ============================================================================
-- Tracks agent-specific session state (extends general sessions)

CREATE TABLE IF NOT EXISTS agent_sessions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    session_id UUID NOT NULL UNIQUE,  -- Links to chat sessions
    user_id UUID REFERENCES users(id) ON DELETE CASCADE,

    -- Agent mode
    agent_mode BOOLEAN NOT NULL DEFAULT false,  -- Whether agent mode is active

    -- State
    supervisor_state JSONB DEFAULT '{}',
    active_agents JSONB DEFAULT '[]',

    -- Metrics
    total_agent_calls INT DEFAULT 0,
    total_interventions INT DEFAULT 0,
    total_tokens_input INT DEFAULT 0,
    total_tokens_output INT DEFAULT 0,
    total_duration_ms INT DEFAULT 0,

    -- Status
    status VARCHAR(20) NOT NULL DEFAULT 'active',  -- active / expired / completed

    -- Timestamps
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    last_activity_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    expires_at TIMESTAMPTZ  -- Session expiration time
);

CREATE INDEX IF NOT EXISTS idx_agent_sessions_session
    ON agent_sessions (session_id);
CREATE INDEX IF NOT EXISTS idx_agent_sessions_user
    ON agent_sessions (user_id, created_at DESC);
CREATE INDEX IF NOT EXISTS idx_agent_sessions_status
    ON agent_sessions (status) WHERE status = 'active';


-- ============================================================================
-- AGENT CONFIGS TABLE
-- ============================================================================
-- Versioned agent configuration storage

CREATE TABLE IF NOT EXISTS agent_configs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),

    -- Config identity
    config_key VARCHAR(100) NOT NULL,  -- e.g., 'supervisor', 'deep_research'
    version INT NOT NULL DEFAULT 1,

    -- Config data
    config_data JSONB NOT NULL,
    schema_version VARCHAR(20) NOT NULL DEFAULT '1.0',

    -- Metadata
    description TEXT,
    created_by UUID REFERENCES users(id) ON DELETE SET NULL,
    is_active BOOLEAN NOT NULL DEFAULT true,

    -- Timestamps
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    -- Unique constraint: only one active config per key
    UNIQUE (config_key, version)
);

CREATE INDEX IF NOT EXISTS idx_agent_configs_key
    ON agent_configs (config_key, is_active) WHERE is_active = true;


-- ============================================================================
-- AGENT CHECKPOINTS TABLE
-- ============================================================================
-- State checkpoints for recovery and replay (supplements LangGraph checkpointer)

CREATE TABLE IF NOT EXISTS agent_checkpoints (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    session_id UUID NOT NULL,
    thread_id VARCHAR(100) NOT NULL,
    checkpoint_id VARCHAR(100) NOT NULL,

    -- State data
    state_data JSONB NOT NULL,
    state_size_bytes INT,
    is_compressed BOOLEAN DEFAULT false,

    -- Metadata
    step_label VARCHAR(200),
    agent_name VARCHAR(100),

    -- Timestamps
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    UNIQUE (session_id, checkpoint_id)
);

CREATE INDEX IF NOT EXISTS idx_checkpoints_session
    ON agent_checkpoints (session_id, created_at DESC);
CREATE INDEX IF NOT EXISTS idx_checkpoints_thread
    ON agent_checkpoints (thread_id, created_at DESC);


-- ============================================================================
-- UPDATE TRIGGER for updated_at columns
-- ============================================================================

CREATE OR REPLACE FUNCTION update_agent_updated_at()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trg_agent_todo_lists_updated_at
    BEFORE UPDATE ON agent_todo_lists
    FOR EACH ROW EXECUTE FUNCTION update_agent_updated_at();

CREATE TRIGGER trg_agent_todo_items_updated_at
    BEFORE UPDATE ON agent_todo_items
    FOR EACH ROW EXECUTE FUNCTION update_agent_updated_at();

CREATE TRIGGER trg_agent_sessions_updated_at
    BEFORE UPDATE ON agent_sessions
    FOR EACH ROW EXECUTE FUNCTION update_agent_updated_at();


-- ============================================================================
-- NOTIFICATION TRIGGERS for real-time updates
-- ============================================================================

-- Notify on intervention status change
CREATE OR REPLACE FUNCTION notify_intervention_change()
RETURNS TRIGGER AS $$
BEGIN
    PERFORM pg_notify(
        'agent_intervention_' || NEW.session_id::text,
        json_build_object(
            'id', NEW.id,
            'status', NEW.status,
            'trigger_reason', NEW.trigger_reason,
            'urgency', NEW.urgency
        )::text
    );
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trg_intervention_notify
    AFTER INSERT OR UPDATE OF status ON agent_interventions
    FOR EACH ROW EXECUTE FUNCTION notify_intervention_change();

-- Notify on todo item status change
CREATE OR REPLACE FUNCTION notify_todo_item_change()
RETURNS TRIGGER AS $$
BEGIN
    PERFORM pg_notify(
        'agent_todo_' || NEW.session_id::text,
        json_build_object(
            'id', NEW.id,
            'list_id', NEW.list_id,
            'status', NEW.status,
            'description', LEFT(NEW.description, 100)
        )::text
    );
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trg_todo_item_notify
    AFTER INSERT OR UPDATE OF status ON agent_todo_items
    FOR EACH ROW EXECUTE FUNCTION notify_todo_item_change();
