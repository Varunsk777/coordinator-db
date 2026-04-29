class ReservationRequest:
    def __init__(self, vehicle_id, station_id, start_time, end_time, priority):
        self.vehicle_id = vehicle_id
        self.station_id = station_id
        self.start_time = start_time
        self.end_time = end_time
        self.priority = priority


class ReservationResponse:
    def __init__(self, status, reservation_id=None, message=None):
        self.status = status
        self.reservation_id = reservation_id
        self.message = message