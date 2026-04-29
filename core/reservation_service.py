import json
from db.postgres import execute_query
from cache.redis_client import acquire_lock, release_lock, check_idempotency, store_idempotency
from config.settings import RESERVATION_TTL_SECONDS

def reserve_slot(request, idempotency_key):

    # 1. Check idempotency
    cached = check_idempotency(idempotency_key)
    if cached:
        return json.loads(cached) # type: ignore

    lock_key = f"lock:station:{request.station_id}"

    # 2. Acquire lock (avoid race conditions)
    if not acquire_lock(lock_key):
        return {"status": "failed", "message": "System busy, retry"}

    try:
        # 3. Find available charging point
        query = """
        SELECT cp.point_id
        FROM charging_points cp
        WHERE cp.station_id = %s
        AND cp.status = 'AVAILABLE'
        AND NOT EXISTS (
            SELECT 1 FROM reservations r
            WHERE r.point_id = cp.point_id
            AND r.scheduled_start < %s
            AND r.scheduled_end > %s
        )
        LIMIT 1;
        """

        result = execute_query(
            query,
            (request.station_id, request.end_time, request.start_time),
            fetch=True
        )

        if not result:
            response = {"status": "failed", "message": "No slots available"}
            store_idempotency(idempotency_key, json.dumps(response))
            return response

        point_id = result[0][0]

        # 4. Insert reservation
        insert_query = """
        INSERT INTO core.reservations (
            vehicle_id, point_id, status,
            scheduled_start, scheduled_end, expires_at
        )
        VALUES (%s, %s, 'confirmed', %s, %s, NOW() + interval '5 minutes')
        RETURNING reservation_id;
        """

        res = execute_query(
            insert_query,
            (request.vehicle_id, point_id, request.start_time, request.end_time),
            fetch=True
        )

        if not res:
            response = {"status": "failed", "message": "Failed to create reservation"}
            store_idempotency(idempotency_key, json.dumps(response))
            return response

        reservation_id = res[0][0]

        response = {
            "status": "confirmed",
            "reservation_id": reservation_id,
            "point_id": point_id
        }

        # 5. Store idempotency result
        store_idempotency(idempotency_key, json.dumps(response))

        return response

    finally:
        release_lock(lock_key)