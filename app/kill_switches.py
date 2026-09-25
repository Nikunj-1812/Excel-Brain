from typing import Dict, Any, Tuple
from app.config import settings
from app.database import get_supabase_client

_in_memory_kill_switches: Dict[str, bool] = {}

def set_global_kill_switch(enabled: bool):
    """Enable or disable global kill switch across all tenants."""
    settings.GLOBAL_KILL_SWITCH_ENABLED = enabled

def is_global_kill_switch_active() -> bool:
    """Returns True if global kill switch is active."""
    return settings.GLOBAL_KILL_SWITCH_ENABLED

def set_business_kill_switch(business_id: str, enabled: bool, reason: str = ""):
    """Enable or disable per-business kill switch."""
    _in_memory_kill_switches[business_id] = enabled

    client = get_supabase_client()
    if client:
        try:
            client.table("kill_switches").upsert({
                "business_id": business_id,
                "is_active": enabled,
                "reason": reason
            }).execute()
        except Exception as e:
            print(f"[KillSwitch] DB update error: {e}")

def is_business_kill_switch_active(business_id: str) -> bool:
    """Returns True if per-business kill switch is active."""
    if is_global_kill_switch_active():
        return True

    client = get_supabase_client()
    if client:
        try:
            res = client.table("kill_switches").select("is_active").eq("business_id", business_id).execute()
            if res.data and len(res.data) > 0:
                active = res.data[0].get("is_active", False)
                _in_memory_kill_switches[business_id] = active
                return active
        except Exception as e:
            print(f"[KillSwitch] DB fetch error: {e}")

    return _in_memory_kill_switches.get(business_id, False)

def check_kill_switch_allows_autonomous_action(business_id: str) -> Tuple[bool, str]:
    """
    Checks whether autonomous actions are permitted or blocked by kill switches.
    Returns (is_allowed, reason).
    """
    if is_global_kill_switch_active():
        return False, "GLOBAL KILL SWITCH IS ACTIVE. Autonomous operations are paused globally."

    if is_business_kill_switch_active(business_id):
        return False, f"BUSINESS KILL SWITCH IS ACTIVE for tenant '{business_id}'. Autonomous operations are paused."

    return True, "Kill switch check passed. Autonomous action allowed."
