from collections import defaultdict, deque
import time
from typing import Optional
import redis
from app.core.config import settings
from app.core.logging_config import logger


class MemoryCacheManager:
    """
    Manages short-term chat context and rate limiting via Redis,
    with automatic graceful fallback to an in-memory store when Redis is offline.
    """

    def __init__(self) -> None:
        self._client: Optional[redis.Redis] = None
        self._redis_checked = False
        self._memory_history: dict[str, deque[str]] = defaultdict(lambda: deque(maxlen=20))
        self._rate_windows: dict[str, deque[float]] = defaultdict(deque)

    def _get_client(self) -> Optional[redis.Redis]:
        if self._redis_checked:
            return self._client
        self._redis_checked = True
        try:
            client = redis.from_url(
                settings.REDIS_URL,
                decode_responses=True,
                socket_connect_timeout=0.5,
                socket_timeout=0.5,
            )
            client.ping()
            self._client = client
            logger.info("Connected to Redis for session memory and rate limiting.")
        except Exception:
            self._client = None
            logger.info("Redis unavailable; using in-memory session cache fallback.")
        return self._client

    def get_chat_history(self, session_key: str, limit: int = 6) -> str:
        client = self._get_client()
        key = f"chat_history:{session_key}"
        if client:
            try:
                messages = client.lrange(key, -limit, -1)
                return "\n".join(messages) if messages else ""
            except Exception:
                pass
        items = list(self._memory_history[key])[-limit:]
        return "\n".join(items)

    def add_message(self, session_key: str, role: str, content: str, max_history: int = 20) -> None:
        key = f"chat_history:{session_key}"
        entry = f"{role}: {content}"
        client = self._get_client()
        if client:
            try:
                client.rpush(key, entry)
                client.ltrim(key, -max_history, -1)
                client.expire(key, 86400)
                return
            except Exception:
                pass
        self._memory_history[key].append(entry)

    def clear_history(self, session_key: str) -> None:
        key = f"chat_history:{session_key}"
        client = self._get_client()
        if client:
            try:
                client.delete(key)
            except Exception:
                pass
        self._memory_history.pop(key, None)

    def check_rate_limit(self, identifier: str, limit_per_minute: int = 60) -> bool:
        """Returns True if request is allowed, False if rate limit exceeded."""
        now = time.time()
        window = self._rate_windows[identifier]
        while window and now - window[0] > 60.0:
            window.popleft()
        if len(window) >= limit_per_minute:
            return False
        window.append(now)
        return True


redis_manager = MemoryCacheManager()
