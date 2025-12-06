"""
In-Memory Cache Service
"""
from typing import Any, Optional
from datetime import datetime, timedelta
import threading

from common.logging_utils import get_logger

logger = get_logger(__name__)


class InMemoryCache:
    """Thread-safe in-memory cache with TTL"""
    
    _instance = None
    _lock = threading.Lock()
    
    def __new__(cls):
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
                    cls._instance._cache = {}
                    cls._instance._cache_lock = threading.Lock()
        return cls._instance
    
    def get(self, key: str) -> Optional[Any]:
        """Get value from cache"""
        with self._cache_lock:
            if key in self._cache:
                entry = self._cache[key]
                if datetime.now() < entry['expires']:
                    return entry['value']
                else:
                    # Expired
                    del self._cache[key]
        return None
    
    def set(self, key: str, value: Any, ttl_seconds: int = 300):
        """Set value in cache with TTL (default 5 minutes)"""
        with self._cache_lock:
            self._cache[key] = {
                'value': value,
                'expires': datetime.now() + timedelta(seconds=ttl_seconds)
            }
    
    def delete(self, key: str):
        """Remove key from cache"""
        with self._cache_lock:
            self._cache.pop(key, None)
    
    def clear(self):
        """Clear entire cache"""
        with self._cache_lock:
            self._cache.clear()
            logger.info("Cache cleared")
    
    def cleanup_expired(self):
        """Remove expired entries"""
        now = datetime.now()
        with self._cache_lock:
            expired_keys = [
                key for key, entry in self._cache.items()
                if now >= entry['expires']
            ]
            for key in expired_keys:
                del self._cache[key]
            
            if expired_keys:
                logger.debug(f"Cleaned up {len(expired_keys)} expired cache entries")
    
    def get_stats(self) -> dict:
        """Get cache statistics"""
        with self._cache_lock:
            total_entries = len(self._cache)
            now = datetime.now()
            expired_entries = sum(
                1 for entry in self._cache.values()
                if now >= entry['expires']
            )
            
            return {
                'total_entries': total_entries,
                'active_entries': total_entries - expired_entries,
                'expired_entries': expired_entries
            }


# Global cache instance
cache = InMemoryCache()


# Helper functions
def get_cached(key: str) -> Optional[Any]:
    """Get value from cache"""
    return cache.get(key)


def set_cached(key: str, value: Any, ttl_seconds: int = 300):
    """Set value in cache"""
    cache.set(key, value, ttl_seconds)


def delete_cached(key: str):
    """Delete value from cache"""
    cache.delete(key)


def clear_cache():
    """Clear entire cache"""
    cache.clear()