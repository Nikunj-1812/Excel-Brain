from typing import Dict, Any, List
from app.database import get_supabase_client

_in_memory_usage_logs: List[Dict[str, Any]] = []

def track_token_usage(
    business_id: str,
    provider: str,
    model: str,
    prompt_tokens: int = 0,
    completion_tokens: int = 0
) -> Dict[str, Any]:
    """
    Logs LLM token consumption per tenant.
    """
    total_tokens = prompt_tokens + completion_tokens
    record = {
        "business_id": business_id,
        "provider": provider,
        "model": model,
        "prompt_tokens": prompt_tokens,
        "completion_tokens": completion_tokens,
        "total_tokens": total_tokens
    }

    client = get_supabase_client()
    if client:
        try:
            client.table("usage_logs").insert(record).execute()
        except Exception as e:
            print(f"[UsageTracker] DB insert error: {e}")

    _in_memory_usage_logs.append(record)
    return record

def get_tenant_usage_summary(business_id: str) -> Dict[str, Any]:
    """
    Returns aggregated token consumption for a tenant.
    """
    tenant_records = [r for r in _in_memory_usage_logs if r.get("business_id") == business_id]
    total_tokens = sum(r.get("total_tokens", 0) for r in tenant_records)

    return {
        "business_id": business_id,
        "total_tokens_consumed": total_tokens,
        "call_count": len(tenant_records),
        "token_monthly_cap": 1000000,
        "cap_remaining": max(0, 1000000 - total_tokens)
    }
