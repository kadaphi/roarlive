import redis
from config import settings
from typing import Optional

class CacheService:
    def __init__(self):
        self.client = redis.from_url(settings.REDIS_URL, decode_responses=True)
    
    def get(self, key: str) -> Optional[str]:
        try:
            return self.client.get(key)
        except Exception:
            return None
    
    def set(self, key: str, value: str, ex: int = 300):
        try:
            self.client.set(key, value, ex=ex)
        except Exception:
            pass
    
    def delete(self, key: str):
        try:
            self.client.delete(key)
        except Exception:
            pass
    
    def flush_pattern(self, pattern: str):
        try:
            keys = self.client.keys(pattern)
            if keys:
                self.client.delete(*keys)
        except Exception:
            pass
