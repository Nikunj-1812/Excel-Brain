import hmac
import hashlib
from typing import Tuple
from app.config import settings

_idempotency_cache: set = set()

def verify_razorpay_signature(payload_bytes: bytes, signature_header: str) -> bool:
    """Validates Razorpay webhook signature."""
    if not settings.RAZORPAY_WEBHOOK_SECRET:
        return True

    if not signature_header:
        return False

    mac = hmac.new(settings.RAZORPAY_WEBHOOK_SECRET.encode("utf-8"), payload_bytes, hashlib.sha256)
    computed_sig = mac.hexdigest()
    return hmac.compare_digest(computed_sig, signature_header)

def is_event_idempotent(event_id: str) -> Tuple[bool, str]:
    """
    Idempotency Check:
    Ensures duplicate webhook event_ids are caught and rejected safely.
    """
    if event_id in _idempotency_cache:
        return False, f"Duplicate event '{event_id}' already processed."

    _idempotency_cache.add(event_id)
    return True, "Event is unique and accepted for processing."
