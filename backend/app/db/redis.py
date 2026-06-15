import redis
import json
from app.core.config import settings

class RedisManager:
    def __init__(self):
        self.redis_client = redis.Redis(
            host=settings.REDIS_HOST,
            port=settings.REDIS_PORT,
            decode_responses=True
        )

    def get_chat_history(self, platform_id: str, limit: int = 5) -> str:
        """Fetch the last `limit` messages from Redis to provide context to the LLM"""
        key = f"chat_history:{platform_id}"
        messages = self.redis_client.lrange(key, -limit, -1)
        return "\n".join(messages) if messages else ""

    def add_message(self, platform_id: str, role: str, content: str, max_history: int = 20):
        """Add a new message to the history and trim to `max_history`"""
        key = f"chat_history:{platform_id}"
        message = f"{role}: {content}"
        self.redis_client.rpush(key, message)
        # Keep only the last `max_history` items
        self.redis_client.ltrim(key, -max_history, -1)
        # Expire history after 24 hours of inactivity
        self.redis_client.expire(key, 86400)

redis_manager = RedisManager()
