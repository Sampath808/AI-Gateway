import os
import sqlite3

def init_db():
    # Keep it consistent with settings.py (which uses just the filename)
    db_path = os.path.join(os.path.dirname(__file__), "gochannel_gateway.db")
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    cur.execute("""
    CREATE TABLE IF NOT EXISTS tenants (
        id TEXT PRIMARY KEY,
        name TEXT NOT NULL,
        created_at INTEGER,
        status TEXT DEFAULT 'active'
    )
    """)

    cur.execute("""
    CREATE TABLE IF NOT EXISTS api_keys (
        id TEXT PRIMARY KEY,
        tenant_id TEXT,
        channel_chatbot_id TEXT,
        api_key TEXT UNIQUE,
        created_at INTEGER,
        status TEXT DEFAULT 'active',
        FOREIGN KEY (tenant_id) REFERENCES tenants(id)
    )
    """)

    cur.execute("""
    CREATE TABLE IF NOT EXISTS models (
        id TEXT PRIMARY KEY,
        provider TEXT,
        model_name TEXT,
        supports_streaming INTEGER DEFAULT 1,
        max_tokens INTEGER,
        created_at INTEGER
    )
    """)

    cur.execute("""
    CREATE TABLE IF NOT EXISTS model_pricing (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        model_id TEXT,
        input_price_per_1k REAL,
        output_price_per_1k REAL,
        created_at INTEGER,
        FOREIGN KEY (model_id) REFERENCES models(id)
    )
    """)

    cur.execute("""
    CREATE TABLE IF NOT EXISTS llm_requests (
        id TEXT PRIMARY KEY,
        tenant_id TEXT,
        channel_chatbot_id TEXT,
        model TEXT,
        prompt_hash TEXT,
        created_at INTEGER,
        trace_id TEXT,
        status TEXT,
        cached INTEGER DEFAULT 0,
        FOREIGN KEY (tenant_id) REFERENCES tenants(id)
    )
    """)

    cur.execute("""
    CREATE TABLE IF NOT EXISTS llm_usage (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        request_id TEXT,
        tenant_id TEXT,
        channel_chatbot_id TEXT,
        model TEXT,
        prompt_tokens INTEGER,
        completion_tokens INTEGER,
        total_tokens INTEGER,
        latency_ms INTEGER,
        cost REAL,
        created_at INTEGER,
        FOREIGN KEY (request_id) REFERENCES llm_requests(id)
    )
    """)

    cur.execute("""
    CREATE TABLE IF NOT EXISTS llm_stream_events (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        request_id TEXT,
        token_index INTEGER,
        token TEXT,
        created_at INTEGER,
        latency_ms INTEGER,
        FOREIGN KEY (request_id) REFERENCES llm_requests(id)
    )
    """)

    cur.execute("""
    CREATE TABLE IF NOT EXISTS prompt_logs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        request_id TEXT,
        tenant_id TEXT,
        channel_chatbot_id TEXT,
        model TEXT,
        prompt TEXT,
        response TEXT,
        created_at INTEGER,
        FOREIGN KEY (request_id) REFERENCES llm_requests(id)
    )
    """)

    cur.execute("""
    CREATE TABLE IF NOT EXISTS cache_entries (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        prompt_hash TEXT,
        model TEXT,
        response TEXT,
        created_at INTEGER,
        expires_at INTEGER
    )
    """)

    cur.execute("""
    CREATE TABLE IF NOT EXISTS budgets (
        tenant_id TEXT,
        channel_chatbot_id TEXT,
        monthly_limit REAL,
        current_usage REAL DEFAULT 0,
        updated_at INTEGER,
        PRIMARY KEY (tenant_id, channel_chatbot_id),
        FOREIGN KEY (tenant_id) REFERENCES tenants(id)
    )
    """)

    cur.execute("""
    CREATE TABLE IF NOT EXISTS provider_failures (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        provider TEXT,
        failure_type TEXT,
        created_at INTEGER
    )
    """)

    cur.execute("""
    CREATE TABLE IF NOT EXISTS agents (
        id TEXT PRIMARY KEY,
        tenant_id TEXT,
        channel_chatbot_id TEXT,
        name TEXT,
        description TEXT,
        created_at INTEGER,
        FOREIGN KEY (tenant_id) REFERENCES tenants(id)
    )
    """)

    cur.execute("""
    CREATE TABLE IF NOT EXISTS agent_runs (
        id TEXT PRIMARY KEY,
        agent_id TEXT,
        tenant_id TEXT,
        channel_chatbot_id TEXT,
        status TEXT,
        started_at INTEGER,
        finished_at INTEGER,
        FOREIGN KEY (agent_id) REFERENCES agents(id)
    )
    """)
    
    # Indexes
    cur.execute("CREATE INDEX IF NOT EXISTS idx_llm_requests_tenant ON llm_requests(tenant_id);")
    cur.execute("CREATE INDEX IF NOT EXISTS idx_usage_request ON llm_usage(request_id);")
    cur.execute("CREATE INDEX IF NOT EXISTS idx_stream_request ON llm_stream_events(request_id);")
    cur.execute("CREATE INDEX IF NOT EXISTS idx_cache_prompt ON cache_entries(prompt_hash);")

    conn.commit()
    conn.close()
    print("Database initialized.")

if __name__ == "__main__":
    init_db()
