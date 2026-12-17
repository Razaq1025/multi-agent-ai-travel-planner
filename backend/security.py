import time
from collections import defaultdict, deque
from typing import Any, Deque, Dict, Optional, Tuple


class InMemoryRateLimiter:
    """Simple sliding-window per-IP rate limiter (zero external dependencies)."""

    def __init__(self, max_requests: int = 30, window_seconds: int = 60):
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self._hits: Dict[str, Deque[float]] = defaultdict(deque)

    def allow(self, client_key: str) -> bool:
        now = time.time()
        bucket = self._hits[client_key]
        while bucket and now - bucket[0] > self.window_seconds:
            bucket.popleft()
        if len(bucket) >= self.max_requests:
            return False
        bucket.append(now)
        return True


class TTLCache:
    """Lightweight in-memory cache with time-to-live expiration."""

    def __init__(self, ttl_seconds: int = 300):
        self.ttl_seconds = ttl_seconds
        self._store: Dict[str, Tuple[float, Any]] = {}

    def get(self, key: str) -> Optional[Any]:
        entry = self._store.get(key)
        if not entry:
            return None
        expires_at, value = entry
        if time.time() > expires_at:
            self._store.pop(key, None)
            return None
        return value

    def set(self, key: str, value: Any) -> None:
        self._store[key] = (time.time() + self.ttl_seconds, value)


api_rate_limiter = InMemoryRateLimiter(max_requests=20, window_seconds=60)
plan_cache = TTLCache(ttl_seconds=300)