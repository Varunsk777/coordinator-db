from core.reservation_service import reserve_slot
from models.request_response import ReservationRequest
from utils.idempotency import generate_idempotency_key

request = ReservationRequest(
    vehicle_id=1,
    station_id=1,
    start_time="2026-04-30 10:00:00",
    end_time="2026-04-30 11:00:00",
    priority=1
)

idempotency_key = generate_idempotency_key(request.vehicle_id)

response = reserve_slot(request, idempotency_key)

print(response)