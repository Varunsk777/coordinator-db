from db.postgres import get_connection
from cache.redis_client import redis_client

def test_postgres():
    try:
        conn = get_connection()
        print("PostgreSQL connected ✅")
        conn.close()
    except Exception as e:
        print("PostgreSQL failed ❌", e)

def test_redis():
    try:
        redis_client.ping()
        print("Redis connected ✅")
    except Exception as e:
        print("Redis failed ❌", e)

if __name__ == "__main__":
    test_postgres()
    test_redis()