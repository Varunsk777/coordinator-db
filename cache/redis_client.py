import redis
from config.settings import REDIS_CONFIG

redis_client = redis.Redis(**REDIS_CONFIG, decode_responses=True)

# Lock handling
def acquire_lock(lock_key, timeout=5):
    return redis_client.set(lock_key, "1", nx=True, ex=timeout)

def release_lock(lock_key):
    redis_client.delete(lock_key)

# Idempotency
def check_idempotency(key):
    return redis_client.get(f"idempotency:{key}")

def store_idempotency(key, response):
    redis_client.set(f"idempotency:{key}", response, ex=300)