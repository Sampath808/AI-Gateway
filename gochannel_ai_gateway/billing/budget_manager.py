import sqlite3
from ..config.settings import settings

def check_budget_limit(tenant_id: str, channel_chatbot_id: str) -> bool:
    """Returns True if tenant/chatbot is within budget, False if exceeded limit."""
    conn = sqlite3.connect(settings.DATABASE_PATH)
    cur = conn.cursor()
    
    cur.execute("""
        SELECT monthly_limit, current_usage FROM budgets
        WHERE tenant_id = ? AND channel_chatbot_id = ?
    """, (tenant_id, channel_chatbot_id))
    
    row = cur.fetchone()
    conn.close()
    
    if not row:
        return True # No budget limit set for this tenant
        
    monthly_limit, current_usage = row
    if monthly_limit is not None and current_usage >= monthly_limit:
        return False
        
    return True
