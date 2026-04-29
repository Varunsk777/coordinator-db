# Coordinator Integration

## Overview
This module handles connection between redis and postgre db for User Agent and Coordinator agent interaction.

## Flow
1. User sends request
2. Idempotency check (Redis)
3. Lock station (Redis)
4. Check availability (PostgreSQL)
5. Insert reservation
6. Return response

## Run Example
```bash
python examples/sample_request.py

## How to use

Call:

reserve_slot(request, idempotency_key)

Input:
- vehicle_id
- station_id
- start_time
- end_time

Output:
{
  "status": "confirmed",
  "reservation_id": int
}
