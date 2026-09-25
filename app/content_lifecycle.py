import uuid
from typing import Dict, Any, List, Optional, Tuple
from app.database import get_supabase_client
from app.trust_system import update_trust_score_on_feedback

# In-memory storage fallback for content items and quota
_in_memory_content_items: Dict[str, Dict[str, Any]] = {}
_in_memory_quotas: Dict[str, Dict[str, int]] = {}

VALID_TRANSITIONS = {
    "pending": ["approved", "rejected", "failed"],
    "approved": ["scheduled", "published", "failed"],
    "scheduled": ["published", "failed"],
    "rejected": ["pending", "failed_max_attempts"],
    "failed": ["pending", "failed_max_attempts"],
    "published": [],
    "failed_max_attempts": []
}

def create_content_item(
    business_id: str,
    channel: str,
    content_type: str,
    body: str,
    title: Optional[str] = None,
    media_urls: Optional[List[str]] = None,
    risk_level: str = "low",
    trust_score: float = 0.5
) -> Dict[str, Any]:
    """Create a new content item in 'pending' status."""
    item_id = str(uuid.uuid4())
    item = {
        "id": item_id,
        "business_id": business_id,
        "channel": channel.lower(),
        "content_type": content_type.lower(),
        "title": title or f"{channel.title()} Post",
        "body": body,
        "media_urls": media_urls or [],
        "status": "pending",
        "attempt_count": 1,
        "risk_level": risk_level,
        "trust_score_at_generation": trust_score,
        "rejection_reason": None,
        "scheduled_at": None,
        "published_at": None
    }

    client = get_supabase_client()
    if client:
        try:
            client.table("content_items").insert(item).execute()
        except Exception as e:
            print(f"[ContentLifecycle] DB create error: {e}")

    _in_memory_content_items[item_id] = item
    return item

def update_content_status(
    item_id: str,
    new_status: str,
    rejection_reason: Optional[str] = None,
    scheduled_at: Optional[str] = None
) -> Tuple[Dict[str, Any], bool, str]:
    """
    Transitions content item status adhering to state machine rules.
    Updates trust scores and post quota accordingly.
    """
    item = _in_memory_content_items.get(item_id)
    client = get_supabase_client()

    if not item and client:
        try:
            res = client.table("content_items").select("*").eq("id", item_id).execute()
            if res.data:
                item = res.data[0]
        except Exception as e:
            print(f"[ContentLifecycle] DB fetch error: {e}")

    if not item:
        return {}, False, "Content item not found."

    current_status = item.get("status", "pending")
    allowed = VALID_TRANSITIONS.get(current_status, [])

    if new_status not in allowed:
        return item, False, f"Invalid transition from '{current_status}' to '{new_status}'."

    item["status"] = new_status
    if rejection_reason:
        item["rejection_reason"] = rejection_reason
    if scheduled_at:
        item["scheduled_at"] = scheduled_at

    business_id = item["business_id"]
    channel = item["channel"]
    content_type = item["content_type"]

    # Handle trust score & quota updates
    if new_status == "approved" or new_status == "published":
        update_trust_score_on_feedback(business_id, channel, content_type, "approved")
        increment_business_quota(business_id)
    elif new_status == "rejected":
        update_trust_score_on_feedback(business_id, channel, content_type, "rejected")

    # Persist to DB
    if client:
        try:
            client.table("content_items").update(item).eq("id", item_id).execute()
        except Exception as e:
            print(f"[ContentLifecycle] DB update error: {e}")

    _in_memory_content_items[item_id] = item
    return item, True, f"Status updated to '{new_status}'."

def increment_business_quota(business_id: str, monthly_limit: int = 15) -> Dict[str, int]:
    """Increments published post quota count for tenant."""
    quota = _in_memory_quotas.setdefault(business_id, {"used": 0, "limit": monthly_limit})
    quota["used"] += 1
    return quota

def get_business_quota(business_id: str, monthly_limit: int = 15) -> Dict[str, int]:
    """Returns current post quota usage for tenant."""
    return _in_memory_quotas.get(business_id, {"used": 0, "limit": monthly_limit})
