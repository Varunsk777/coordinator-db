import sys
import traceback

from db.postgres import get_connection, execute_query
from cache.redis_client import redis_client
from core.reservation_service import reserve_slot
from models.request_response import ReservationRequest
from utils.idempotency import generate_idempotency_key


def test_postgres():
    print("\n[1] Testing PostgreSQL connection...")
    try:
        conn = get_connection()
        conn.close()
        print("✅ PostgreSQL connected")
        return True
    except Exception as e:
        print("❌ PostgreSQL failed:", e)
        return False


def test_redis():
    print("\n[2] Testing Redis connection...")
    try:
        redis_client.ping()
        print("✅ Redis connected")
        return True
    except Exception as e:
        print("❌ Redis failed:", e)
        return False


def setup_test_data():
    print("\n[3] Setting up test data...")

    try:
        # Insert user
        execute_query("""
        INSERT INTO core.users (name, email, password_hash)
        VALUES ('Test User', 'test@example.com', '123')
        ON CONFLICT DO NOTHING;
        """)

        # Insert vehicle
        execute_query("""
        INSERT INTO core.vehicles (user_id, registration_number, battery_capacity)
        VALUES (1, 'TEST1234', 50)
        ON CONFLICT DO NOTHING;
        """)

        # Insert station
        execute_query("""
        INSERT INTO core.stations (name)
        VALUES ('Test Station')
        ON CONFLICT DO NOTHING;
        """)

        # Insert charging point
        execute_query("""
        INSERT INTO core.charging_points (station_id, status)
        VALUES (1, 'AVAILABLE')
        ON CONFLICT DO NOTHING;
        """)

        print("✅ Test data ready")
        return True

    except Exception as e:
        print("❌ Data setup failed:", e)
        return False


def test_reservation():
    print("\n[4] Testing reservation flow...")

    try:
        request = ReservationRequest(
            vehicle_id=1,
            station_id=1,
            start_time="2026-04-30 10:00:00",
            end_time="2026-04-30 11:00:00",
            priority=1
        )

        key = generate_idempotency_key(request.vehicle_id)

        response = reserve_slot(request, key)

        print("✅ Reservation Response:")
        print(response)

        return True

    except Exception as e:
        print("❌ Reservation failed:", e)
        traceback.print_exc()
        return False


if __name__ == "__main__":
    print("🚀 Running Full System Test")

    if not test_postgres():
        sys.exit()

    if not test_redis():
        sys.exit()

    if not setup_test_data():
        sys.exit()

    if not test_reservation():
        sys.exit()

    print("\n🎉 ALL TESTS PASSED — SYSTEM WORKING")