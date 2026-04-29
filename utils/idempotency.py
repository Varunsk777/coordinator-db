import uuid

def generate_idempotency_key(user_id):
    return f"{user_id}-{uuid.uuid4()}"