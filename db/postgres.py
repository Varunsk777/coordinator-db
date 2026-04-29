import psycopg2
from config.settings import POSTGRES_CONFIG

def get_connection():
    conn = psycopg2.connect(**POSTGRES_CONFIG)
    conn.cursor().execute("SET search_path TO core;")
    return conn


def execute_query(query, params=None, fetch=False):
    conn = None
    try:
        conn = get_connection()
        with conn.cursor() as cur:
            cur.execute(query, params)
            if fetch:
                result = cur.fetchall()
            conn.commit()
            return result if fetch else None
    except Exception as e:
        print("DB ERROR:", e)
        raise
    finally:
        if conn:
            conn.close()