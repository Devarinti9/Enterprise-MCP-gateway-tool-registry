from __future__ import annotations

import time
from collections import defaultdict, deque
from threading import Lock

from app.config import settings


class RateLimiter:
    def __init__(self) -> None:
        self._lock = Lock()
        self._events: dict[str, deque[float]] = defaultdict(deque)
        self._redis = None
        if settings.redis_enabled:
            try:
                import redis
                client = redis.Redis.from_url(settings.redis_url, decode_responses=True)
                client.ping()
                self._redis = client
            except Exception:
                self._redis = None

    def allow(self, key: str, limit: int, window_seconds: int = 60) -> bool:
        if self._redis is not None:
            bucket = f"rate:{key}:{int(time.time() // window_seconds)}"
            count = self._redis.incr(bucket)
            if count == 1:
                self._redis.expire(bucket, window_seconds + 1)
            return int(count) <= limit
        now = time.time()
        cutoff = now - window_seconds
        with self._lock:
            queue = self._events[key]
            while queue and queue[0] < cutoff:
                queue.popleft()
            if len(queue) >= limit:
                return False
            queue.append(now)
            return True


rate_limiter = RateLimiter()
