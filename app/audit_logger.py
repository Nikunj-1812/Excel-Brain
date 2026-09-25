import uuid
import datetime
from typing import Dict, Any, Optional
from app.database import get_supabase_client

_in_memory_audit_logs: list = []

def log_audit_event(
    business_id: str,
    actor: str,
    action: str,
    resource: str,
    status: str,
    metadata: Optional[Dict[str, Any]] = None
) -> Dict[str, Any]:
    """
    Records structured audit event for security and compliance tracking.
    """
    record = {
        "id": str(uuid.uuid4()),
        "business_id": business_id,
        "actor": actor,
        "action": action,
        "resource": resource,
        "status": status,
        "metadata": metadata or {},
        "created_at": datetime.datetime.utcnow().isoformat()
    }

    client = get_supabase_client()
    if client:
        try:
            client.table("audit_logs").insert(record).execute()
        except Exception as e:
            print(f"[AuditLogger] DB insert error: {e}")

    _in_memory_audit_logs.append(record)
    return record

def get_tenant_audit_logs(business_id: str) -> list:
    """Returns audit logs for a specific business tenant."""
    return [r for r in _in_memory_audit_logs if r.get("business_id") == business_id]
