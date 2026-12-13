import json
from redis import Redis
from app.config import settings

def get_redis() -> Redis:
    return Redis.from_url(settings.redis_url, decode_responses=True)

def cache_get(key: str):
    try:
        value = get_redis().get(key)
        return json.loads(value) if value else None
    except Exception:
        return None

def cache_set(key: str, value, ttl: int = 60) -> None:
    try:
        get_redis().setex(key, ttl, json.dumps(value, default=str))
    except Exception:
        # Cache is an optimization; API requests must still work if Redis is down.
        pass
