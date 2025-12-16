import redis
import os

USER = os.getenv("USER", "error")
REDIS_HOST = f"{USER}-jega-redis"
REDIS_URL = os.getenv("REDIS_URL", f"redis://{REDIS_HOST}:6379/0")

redis_client = redis.from_url(REDIS_URL, decode_responses=True)
