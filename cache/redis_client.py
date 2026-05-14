import json
from typing import Any, Optional

import redis
from loguru import logger

from core.config import settings


class RedisCache:
    """Cache-Aside pattern wrapper around Redis.

    Falls back to a no-op when Redis is not reachable so the app
    works without Redis (useful for local development / tests).
    """

    def __init__(self):
        self.available = False
        try:
            self.client = redis.Redis(
                host=settings.REDIS_HOST,
                port=settings.REDIS_PORT,
                db=settings.REDIS_DB,
                password=settings.REDIS_PASSWORD,
                decode_responses=True,
                socket_connect_timeout=2,
            )
            self.client.ping()
            self.available = True
            logger.info("Redis connected successfully")
        except Exception as e:
            logger.warning(f"Redis not available: {e}. Running without cache.")

    def get(self, key: str) -> Optional[Any]:
        if not self.available:
            return None
        try:
            data = self.client.get(key)
            return json.loads(data) if data else None
        except Exception as e:
            logger.error(f"Redis GET error for key '{key}': {e}")
            return None

    def set(self, key: str, value: Any, ttl: int = None) -> bool:
        if not self.available:
            return False
        try:
            self.client.setex(key, ttl or settings.CACHE_TTL, json.dumps(value))
            return True
        except Exception as e:
            logger.error(f"Redis SET error for key '{key}': {e}")
            return False

    def delete(self, *keys: str) -> bool:
        if not self.available:
            return False
        try:
            self.client.delete(*keys)
            return True
        except Exception as e:
            logger.error(f"Redis DELETE error: {e}")
            return False

    def flush_pattern(self, pattern: str):
        if not self.available:
            return
        try:
            keys = self.client.keys(pattern)
            if keys:
                self.client.delete(*keys)
        except Exception as e:
            logger.error(f"Redis FLUSH_PATTERN error: {e}")


cache = RedisCache()

CACHE_KEYS = {
    "doctors": "hospital:doctors:all",
    "patients": "hospital:patients:all",
    "appointments": "hospital:appointments:all",
}


def doctor_key(doctor_id: int) -> str:
    return f"hospital:doctors:{doctor_id}"


def patient_key(patient_id: int) -> str:
    return f"hospital:patients:{patient_id}"


def appointment_key(appt_id: int) -> str:
    return f"hospital:appointments:{appt_id}"
