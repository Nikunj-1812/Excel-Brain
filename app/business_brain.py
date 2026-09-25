import uuid
from typing import Dict, Any, List, Optional
from app.database import get_supabase_client

# In-memory tenant memory fallback
_in_memory_brains: Dict[str, Dict[str, Any]] = {}

def default_business_brain(business_id: str, name: str = "Default Business") -> Dict[str, Any]:
    """Returns default business brain profile structure."""
    return {
        "business_id": business_id,
        "name": name,
        "identity": f"{name} - Automated Business AI Profile",
        "category": "Retail & Services",
        "brand_voice": "Friendly, professional, helpful, and concise",
        "tone": "professional",
        "target_audience": "Small business owners, consumers, and clients",
        "primary_language": "English",
        "brand_colors": ["#1E40AF", "#3B82F6", "#F3F4F6"],
        "operating_hours": "Mon-Fri 9:00 AM - 6:00 PM EST",
        "location": "Global / Online",
        "contact_details": {"email": "support@business.com", "phone": "+1-800-555-0199"},
        "products_and_services": [
            {"name": "Core Product Service", "description": "High-quality business solution"}
        ],
        "business_rules": [
            "Never offer unauthorized discounts beyond 10%",
            "Always escalate legal complaints or refund demands to human manager",
            "Maintain respectful tone in all customer communications"
        ],
        "content_preferences": {
            "max_hashtags": 5,
            "emoji_usage": "moderate",
            "call_to_action": "Visit our website for more details"
        },
        "reference_docs": []
    }

def get_business_brain(business_id: str) -> Dict[str, Any]:
    """
    Retrieve Business Brain profile for a specific business_id.
    Strict tenant isolation: returns data only for the given business_id.
    """
    if not business_id:
        raise ValueError("business_id is required for tenant memory access.")

    client = get_supabase_client()
    if client:
        try:
            res = client.table("business_brain").select("*").eq("business_id", business_id).execute()
            if res.data and len(res.data) > 0:
                brain_data = res.data[0]
                _in_memory_brains[business_id] = brain_data
                return brain_data
        except Exception as e:
            print(f"[BusinessBrain] DB fetch error for tenant {business_id}: {e}")

    if business_id not in _in_memory_brains:
        _in_memory_brains[business_id] = default_business_brain(business_id)

    return _in_memory_brains[business_id]

def update_business_brain(business_id: str, updates: Dict[str, Any]) -> Dict[str, Any]:
    """
    Update Business Brain profile for a specific business_id.
    Enforces tenant scoping.
    """
    if not business_id:
        raise ValueError("business_id is required for updating business memory.")

    current = get_business_brain(business_id)
    current.update(updates)

    client = get_supabase_client()
    if client:
        try:
            client.table("business_brain").upsert({
                "business_id": business_id,
                **current
            }).execute()
        except Exception as e:
            print(f"[BusinessBrain] DB update error for tenant {business_id}: {e}")

    _in_memory_brains[business_id] = current
    return current

def add_business_doc(business_id: str, title: str, content: str) -> Dict[str, Any]:
    """Add reference document to a tenant's Business Brain."""
    brain = get_business_brain(business_id)
    doc_entry = {
        "id": str(uuid.uuid4()),
        "title": title,
        "content": content
    }
    docs = brain.get("reference_docs", [])
    docs.append(doc_entry)
    return update_business_brain(business_id, {"reference_docs": docs})
