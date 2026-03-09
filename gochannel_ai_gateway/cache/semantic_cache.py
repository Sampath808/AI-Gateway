import redis
import hashlib
import json
import time
import sqlite3
from typing import Optional, Dict, Any
from ..config.settings import settings

class SemanticCache:
    def __init__(self):
        try:
            self.redis_client = redis.Redis(
                host=settings.REDIS_HOST,
                port=settings.REDIS_PORT,
                decode_responses=True
            )
            # Test connection
            self.redis_client.ping()
            self.enabled = True
        except redis.ConnectionError:
            self.enabled = False

    def _generate_key(self, prompt: str, model: str) -> str:
        prompt_hash = hashlib.sha256(prompt.encode()).hexdigest()
        return f"cache:{model}:{prompt_hash}"

    def get(self, prompt: str, model: str) -> Optional[Dict[str, Any]]:
        if not self.enabled:
            return None
            
        key = self._generate_key(prompt, model)
        cached_data = self.redis_client.get(key)
        
        if cached_data:
            return json.loads(cached_data)
        return None

    def set(self, prompt: str, model: str, response: Dict[str, Any], ttl_seconds: int = 3600):
        prompt_hash = hashlib.sha256(prompt.encode()).hexdigest()
        
        # 1. Save to Redis
        if self.enabled:
            key = self._generate_key(prompt, model)
            self.redis_client.setex(
                key,
                ttl_seconds,
                json.dumps(response)
            )
            
        # 2. Save metadata to SQLite for analytics
        conn = sqlite3.connect(settings.DATABASE_PATH)
        cur = conn.cursor()
        cur.execute("""
            INSERT INTO cache_entries
            (prompt_hash, model, response, created_at, expires_at)
            VALUES (?, ?, ?, ?, ?)
        """, (
            prompt_hash,
            model,
            json.dumps(response),
            int(time.time()),
            int(time.time()) + ttl_seconds
        ))
        conn.commit()
        conn.close()

semantic_cache = SemanticCache()
