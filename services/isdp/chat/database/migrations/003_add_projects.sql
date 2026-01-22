-- Migration: 003_add_projects
-- Description: Add project workspace support with documents, memories, and vector embeddings
-- Date: 2024-01-22

-- Enable pgvector extension for embeddings
CREATE EXTENSION IF NOT EXISTS vector;

-- ============================================
-- Projects Table
-- ============================================
CREATE TABLE IF NOT EXISTS projects (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id VARCHAR(255) NOT NULL,
    name VARCHAR(255) NOT NULL,
    description TEXT,
    icon VARCHAR(50) DEFAULT '📁',
    settings JSONB DEFAULT '{}'::jsonb,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    archived_at TIMESTAMP WITH TIME ZONE
);

CREATE INDEX IF NOT EXISTS idx_projects_user_id ON projects(user_id);
CREATE INDEX IF NOT EXISTS idx_projects_created_at ON projects(created_at DESC);
CREATE INDEX IF NOT EXISTS idx_projects_archived ON projects(archived_at) WHERE archived_at IS NULL;

COMMENT ON TABLE projects IS '项目工作空间，用于组织会话、文档和记忆';
COMMENT ON COLUMN projects.settings IS '项目设置: {context_strategy, auto_summary, rag_enabled}';

-- ============================================
-- Project Documents Table
-- ============================================
CREATE TABLE IF NOT EXISTS project_documents (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    project_id UUID NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
    filename VARCHAR(500) NOT NULL,
    file_type VARCHAR(50) NOT NULL,
    file_size BIGINT NOT NULL,
    storage_path VARCHAR(1000) NOT NULL,
    processing_status VARCHAR(50) DEFAULT 'pending' CHECK (
        processing_status IN ('pending', 'processing', 'completed', 'failed')
    ),
    content_strategy VARCHAR(50) DEFAULT 'auto' CHECK (
        content_strategy IN ('full_text', 'summary', 'rag', 'auto')
    ),
    full_text TEXT,
    summary TEXT,
    chunk_count INTEGER DEFAULT 0,
    metadata JSONB DEFAULT '{}'::jsonb,
    error_message TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_documents_project_id ON project_documents(project_id);
CREATE INDEX IF NOT EXISTS idx_documents_status ON project_documents(processing_status);
CREATE INDEX IF NOT EXISTS idx_documents_created_at ON project_documents(created_at DESC);

COMMENT ON TABLE project_documents IS '项目文档，支持多种文件类型';
COMMENT ON COLUMN project_documents.content_strategy IS '内容注入策略: full_text(完整), summary(摘要), rag(检索), auto(自动)';
COMMENT ON COLUMN project_documents.metadata IS '文档元数据: {page_count, word_count, language, encoding}';

-- ============================================
-- Document Chunks Table (pgvector)
-- ============================================
CREATE TABLE IF NOT EXISTS document_chunks (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    document_id UUID NOT NULL REFERENCES project_documents(id) ON DELETE CASCADE,
    chunk_index INTEGER NOT NULL,
    content TEXT NOT NULL,
    embedding vector(1536),
    token_count INTEGER,
    metadata JSONB DEFAULT '{}'::jsonb,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_chunks_document_id ON document_chunks(document_id);
CREATE INDEX IF NOT EXISTS idx_chunks_index ON document_chunks(document_id, chunk_index);

-- IVFFlat index for vector similarity search (requires some data to build)
-- CREATE INDEX IF NOT EXISTS idx_chunks_embedding ON document_chunks
--     USING ivfflat (embedding vector_cosine_ops) WITH (lists = 100);

COMMENT ON TABLE document_chunks IS '文档分块，用于 RAG 检索';
COMMENT ON COLUMN document_chunks.embedding IS 'OpenAI text-embedding-3-small 或兼容模型的 1536 维向量';

-- ============================================
-- Project Memories Table
-- ============================================
CREATE TABLE IF NOT EXISTS project_memories (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    project_id UUID NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
    memory_type VARCHAR(50) NOT NULL CHECK (
        memory_type IN ('fact', 'preference', 'instruction', 'context', 'entity')
    ),
    content TEXT NOT NULL,
    source_message_id UUID,
    confidence REAL DEFAULT 1.0,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    expires_at TIMESTAMP WITH TIME ZONE
);

CREATE INDEX IF NOT EXISTS idx_memories_project_id ON project_memories(project_id);
CREATE INDEX IF NOT EXISTS idx_memories_type ON project_memories(memory_type);
CREATE INDEX IF NOT EXISTS idx_memories_expires ON project_memories(expires_at)
    WHERE expires_at IS NOT NULL;

COMMENT ON TABLE project_memories IS '项目记忆，从对话中提取的持久化信息';
COMMENT ON COLUMN project_memories.memory_type IS '记忆类型: fact(事实), preference(偏好), instruction(指令), context(上下文), entity(实体)';

-- ============================================
-- Modify chat_sessions Table
-- ============================================
ALTER TABLE chat_sessions
    ADD COLUMN IF NOT EXISTS project_id UUID REFERENCES projects(id) ON DELETE SET NULL;

CREATE INDEX IF NOT EXISTS idx_sessions_project_id ON chat_sessions(project_id)
    WHERE project_id IS NOT NULL;

COMMENT ON COLUMN chat_sessions.project_id IS '关联的项目工作空间 ID';

-- ============================================
-- Add updated_at trigger function
-- ============================================
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ language 'plpgsql';

-- Apply trigger to all tables with updated_at
DO $$
DECLARE
    tbl TEXT;
BEGIN
    FOR tbl IN SELECT unnest(ARRAY['projects', 'project_documents', 'chat_sessions']) LOOP
        EXECUTE format('
            DROP TRIGGER IF EXISTS update_%s_updated_at ON %s;
            CREATE TRIGGER update_%s_updated_at
                BEFORE UPDATE ON %s
                FOR EACH ROW
                EXECUTE FUNCTION update_updated_at_column();
        ', tbl, tbl, tbl, tbl);
    END LOOP;
END;
$$;

-- ============================================
-- Helper function for vector similarity search
-- ============================================
CREATE OR REPLACE FUNCTION search_document_chunks(
    p_project_id UUID,
    p_query_embedding vector(1536),
    p_limit INTEGER DEFAULT 5,
    p_similarity_threshold REAL DEFAULT 0.7
)
RETURNS TABLE (
    chunk_id UUID,
    document_id UUID,
    content TEXT,
    similarity REAL,
    filename VARCHAR(500)
) AS $$
BEGIN
    RETURN QUERY
    SELECT
        dc.id as chunk_id,
        dc.document_id,
        dc.content,
        (1 - (dc.embedding <=> p_query_embedding))::REAL as similarity,
        pd.filename
    FROM document_chunks dc
    JOIN project_documents pd ON dc.document_id = pd.id
    WHERE pd.project_id = p_project_id
      AND dc.embedding IS NOT NULL
      AND (1 - (dc.embedding <=> p_query_embedding)) >= p_similarity_threshold
    ORDER BY dc.embedding <=> p_query_embedding
    LIMIT p_limit;
END;
$$ LANGUAGE plpgsql;

COMMENT ON FUNCTION search_document_chunks IS 'RAG 向量相似度搜索函数';
