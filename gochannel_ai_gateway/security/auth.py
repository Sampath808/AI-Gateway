import sqlite3
from typing import Optional, Tuple
from ..config.settings import settings
from ..core.exception_handler import AuthenticationError

def validate_api_key(api_key: str) -> Tuple[str, str]:
    """
    Validates the provided API key against the database.
    Returns a tuple of (tenant_id, channel_chatbot_id) if valid.
    Raises AuthenticationError if invalid or missing.
    """
    if not api_key:
        raise AuthenticationError("API key is missing")

    conn = sqlite3.connect(settings.DATABASE_PATH)
    cur = conn.cursor()
    
    cur.execute("""
        SELECT tenant_id, channel_chatbot_id, status FROM api_keys
        WHERE api_key = ?
    """, (api_key,))
    
    row = cur.fetchone()
    conn.close()
    
    if not row:
        raise AuthenticationError("Invalid API key")
        
    tenant_id, channel_chatbot_id, status = row
    if status != 'active':
        raise AuthenticationError("API key is inactive")
        
    return tenant_id, channel_chatbot_id
