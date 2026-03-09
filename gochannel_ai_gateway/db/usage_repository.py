import time
import sqlite3
from typing import Optional
from ..config.settings import settings

def _get_connection():
    return sqlite3.connect(settings.DATABASE_PATH)

def log_request(request_id: str, tenant_id: str, channel_chatbot_id: str, model: str, prompt_hash: str, cached: bool = False, trace_id: Optional[str] = None):
    conn = _get_connection()
    cur = conn.cursor()
    cur.execute("""
        INSERT INTO llm_requests
        (id, tenant_id, channel_chatbot_id, model, prompt_hash, created_at, trace_id, status, cached)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        request_id,
        tenant_id,
        channel_chatbot_id,
        model,
        prompt_hash,
        int(time.time()),
        trace_id,
        "completed",
        1 if cached else 0
    ))
    conn.commit()
    conn.close()

def log_usage(request_id: str, tenant_id: str, channel_chatbot_id: str, model: str, prompt_tokens: int, completion_tokens: int, total_tokens: int, latency_ms: int, cost: float):
    conn = _get_connection()
    cur = conn.cursor()
    cur.execute("""
        INSERT INTO llm_usage
        (request_id, tenant_id, channel_chatbot_id, model, prompt_tokens, completion_tokens, total_tokens, latency_ms, cost, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        request_id,
        tenant_id,
        channel_chatbot_id,
        model,
        prompt_tokens,
        completion_tokens,
        total_tokens,
        latency_ms,
        cost,
        int(time.time())
    ))
    
    # Update current budget usage
    cur.execute("""
        UPDATE budgets 
        SET current_usage = current_usage + ?, updated_at = ?
        WHERE tenant_id = ? AND channel_chatbot_id = ?
    """, (cost, int(time.time()), tenant_id, channel_chatbot_id))
    
    conn.commit()
    conn.close()

def log_stream_event(request_id: str, token_index: int, token: str, latency_ms: int):
    conn = _get_connection()
    cur = conn.cursor()
    cur.execute("""
        INSERT INTO llm_stream_events
        (request_id, token_index, token, created_at, latency_ms)
        VALUES (?, ?, ?, ?, ?)
    """, (
        request_id,
        token_index,
        token,
        int(time.time()),
        latency_ms
    ))
    conn.commit()
    conn.close()
