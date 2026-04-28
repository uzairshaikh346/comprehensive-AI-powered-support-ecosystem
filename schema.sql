-- Customer Success Digital FTE - PostgreSQL CRM Schema
-- Step 1: Core CRM Tables

-- Enable required extensions
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pgvector";

-- ============================================================================
-- 1. CUSTOMERS
-- ============================================================================
CREATE TABLE customers (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    name VARCHAR(255),
    email VARCHAR(255),
    phone VARCHAR(50),
    metadata JSONB DEFAULT '{}',
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

-- ============================================================================
-- 2. CUSTOMER IDENTIFIERS
-- ============================================================================
CREATE TABLE customer_identifiers (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    customer_id UUID NOT NULL REFERENCES customers(id) ON DELETE CASCADE,
    channel VARCHAR(50) NOT NULL,  -- 'web', 'gmail', 'whatsapp'
    identifier VARCHAR(255) NOT NULL,  -- email, phone, whatsapp_id, etc.
    verified BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    UNIQUE(channel, identifier)
);

-- ============================================================================
-- 3. CONVERSATIONS
-- ============================================================================
CREATE TABLE conversations (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    customer_id UUID NOT NULL REFERENCES customers(id) ON DELETE SET NULL,
    channel VARCHAR(50) NOT NULL,
    status VARCHAR(50) DEFAULT 'open',  -- 'open', 'active', 'waiting', 'closed'
    context JSONB DEFAULT '{}',
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW(),
    closed_at TIMESTAMPTZ
);

-- ============================================================================
-- 4. MESSAGES
-- ============================================================================
CREATE TABLE messages (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    conversation_id UUID NOT NULL REFERENCES conversations(id) ON DELETE CASCADE,
    direction VARCHAR(10) NOT NULL,  -- 'inbound', 'outbound'
    channel VARCHAR(50) NOT NULL,
    sender VARCHAR(255),
    content TEXT,
    payload JSONB DEFAULT '{}',  -- attachments, metadata, rich text
    processed BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- ============================================================================
-- 5. TICKETS
-- ============================================================================
CREATE TABLE tickets (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    conversation_id UUID REFERENCES conversations(id) ON DELETE SET NULL,
    customer_id UUID NOT NULL REFERENCES customers(id) ON DELETE SET NULL,
    subject VARCHAR(500),
    description TEXT,
    status VARCHAR(50) DEFAULT 'new',  -- 'new', 'open', 'in_progress', 'pending', 'resolved', 'closed'
    priority VARCHAR(20) DEFAULT 'medium',  -- 'low', 'medium', 'high', 'critical'
    category VARCHAR(100),
    assigned_to VARCHAR(255),  -- agent name or 'ai'
    escalation_level INT DEFAULT 0,
    escalation_reason TEXT,
    sla_deadline TIMESTAMPTZ,
    resolved_at TIMESTAMPTZ,
    metadata JSONB DEFAULT '{}',
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

-- ============================================================================
-- 6. KNOWLEDGE BASE
-- ============================================================================
CREATE TABLE knowledge_base (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    title VARCHAR(500) NOT NULL,
    content TEXT NOT NULL,
    category VARCHAR(100),
    tags TEXT[],
    embedding vector(1536),  -- OpenAI text-embedding-3-small dimension
    metadata JSONB DEFAULT '{}',
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

-- ============================================================================
-- 7. CHANNEL CONFIGS
-- ============================================================================
CREATE TABLE channel_configs (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    channel VARCHAR(50) UNIQUE NOT NULL,  -- 'web', 'gmail', 'whatsapp'
    enabled BOOLEAN DEFAULT TRUE,
    config JSONB DEFAULT '{}',  -- webhook URLs, credentials, settings
    rate_limit_per_minute INT DEFAULT 60,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

-- ============================================================================
-- 8. AGENT METRICS
-- ============================================================================
CREATE TABLE agent_metrics (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    conversation_id UUID REFERENCES conversations(id) ON DELETE SET NULL,
    ticket_id UUID REFERENCES tickets(id) ON DELETE SET NULL,
    channel VARCHAR(50),
    response_time_seconds FLOAT,
    resolution_time_seconds FLOAT,
    first_response_time_seconds FLOAT,
    ai_confidence_score FLOAT,  -- 0.0 to 1.0
    escalation_triggered BOOLEAN DEFAULT FALSE,
    customer_satisfaction INT,  -- 1-5 rating
    tokens_used INT DEFAULT 0,
    model_used VARCHAR(100),
    metadata JSONB DEFAULT '{}',
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- ============================================================================
-- INDEXES
-- ============================================================================

-- customers
CREATE INDEX idx_customers_email ON customers(email);
CREATE INDEX idx_customers_created_at ON customers(created_at DESC);

-- customer_identifiers
CREATE INDEX idx_customer_identifiers_customer_id ON customer_identifiers(customer_id);
CREATE INDEX idx_customer_identifiers_channel_identifier ON customer_identifiers(channel, identifier);

-- conversations
CREATE INDEX idx_conversations_customer_id ON conversations(customer_id);
CREATE INDEX idx_conversations_status ON conversations(status);
CREATE INDEX idx_conversations_channel ON conversations(channel);
CREATE INDEX idx_conversations_created_at ON conversations(created_at DESC);

-- messages
CREATE INDEX idx_messages_conversation_id ON messages(conversation_id);
CREATE INDEX idx_messages_created_at ON messages(created_at DESC);
CREATE INDEX idx_messages_processed ON messages(processed) WHERE processed = FALSE;
CREATE INDEX idx_messages_direction ON messages(direction);

-- tickets
CREATE INDEX idx_tickets_customer_id ON tickets(customer_id);
CREATE INDEX idx_tickets_status ON tickets(status);
CREATE INDEX idx_tickets_priority ON tickets(priority);
CREATE INDEX idx_tickets_assigned_to ON tickets(assigned_to);
CREATE INDEX idx_tickets_created_at ON tickets(created_at DESC);
CREATE INDEX idx_tickets_escalation_level ON tickets(escalation_level) WHERE escalation_level > 0;

-- knowledge_base
CREATE INDEX idx_knowledge_base_category ON knowledge_base(category);
CREATE INDEX idx_knowledge_base_is_active ON knowledge_base(is_active) WHERE is_active = TRUE;
CREATE INDEX idx_knowledge_base_tags ON knowledge_base USING GIN(tags);

-- channel_configs
CREATE INDEX idx_channel_configs_channel ON channel_configs(channel);

-- agent_metrics
CREATE INDEX idx_agent_metrics_conversation_id ON agent_metrics(conversation_id);
CREATE INDEX idx_agent_metrics_ticket_id ON agent_metrics(ticket_id);
CREATE INDEX idx_agent_metrics_channel ON agent_metrics(channel);
CREATE INDEX idx_agent_metrics_created_at ON agent_metrics(created_at DESC);
CREATE INDEX idx_agent_metrics_escalation ON agent_metrics(escalation_triggered) WHERE escalation_triggered = TRUE;
