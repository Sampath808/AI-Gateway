import time
import sqlite3
from ..config.settings import settings

class CircuitBreaker:
    def __init__(self, max_failures: int = 3, cooldown_seconds: int = 30):
        self.max_failures = max_failures
        self.cooldown_seconds = cooldown_seconds

    def _get_connection(self):
        return sqlite3.connect(settings.DATABASE_PATH)

    def record_failure(self, provider: str, error_type: str):
        conn = self._get_connection()
        cur = conn.cursor()
        cur.execute("""
            INSERT INTO provider_failures (provider, failure_type, created_at)
            VALUES (?, ?, ?)
        """, (provider, error_type, int(time.time())))
        conn.commit()
        conn.close()

    def is_open(self, provider: str) -> bool:
        """Returns True if the circuit is open (don't send requests)."""
        cutoff_time = int(time.time()) - self.cooldown_seconds
        conn = self._get_connection()
        cur = conn.cursor()
        
        # Count failures in the cooldown period
        cur.execute("""
            SELECT COUNT(*) FROM provider_failures
            WHERE provider = ? AND created_at >= ?
        """, (provider, cutoff_time))
        
        count = cur.fetchone()[0]
        conn.close()
        
        return count >= self.max_failures
        
circuit_breaker = CircuitBreaker()
