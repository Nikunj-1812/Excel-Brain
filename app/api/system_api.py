from fastapi import APIRouter
from pydantic import BaseModel
from typing import Optional
from app.kill_switches import (
    set_global_kill_switch,
    is_global_kill_switch_active,
    set_business_kill_switch,
    is_business_kill_switch_active
)
from app.trust_system import get_trust_score, update_trust_score_on_feedback
from app.audit_logger import get_tenant_audit_logs, log_audit_event
from app.usage_tracker import get_tenant_usage_summary

router = APIRouter(prefix="/api/system", tags=["System Controls & Governance"])

class GlobalKillSwitchRequest(BaseModel):
    enabled: bool

class BusinessKillSwitchRequest(BaseModel):
    business_id: str
    enabled: bool
    reason: Optional[str] = ""

class UpdateTrustRequest(BaseModel):
    business_id: str
    channel: str
    content_type: str
    action: str # approved | rejected

@router.get("/kill-switch/global")
def get_global_kill_switch():
    return {"global_kill_switch_active": is_global_kill_switch_active()}

@router.post("/kill-switch/global")
def toggle_global_kill_switch(req: GlobalKillSwitchRequest):
    set_global_kill_switch(req.enabled)
    log_audit_event("system", "admin", "toggle_global_kill_switch", "system", "success", {"enabled": req.enabled})
    return {"global_kill_switch_active": is_global_kill_switch_active()}

@router.get("/kill-switch/business/{business_id}")
def get_business_kill_switch(business_id: str):
    return {"business_id": business_id, "is_active": is_business_kill_switch_active(business_id)}

@router.post("/kill-switch/business")
def toggle_business_kill_switch(req: BusinessKillSwitchRequest):
    set_business_kill_switch(req.business_id, req.enabled, req.reason or "")
    log_audit_event(req.business_id, "admin", "toggle_business_kill_switch", f"business_{req.business_id}", "success", {"enabled": req.enabled})
    return {"business_id": req.business_id, "is_active": is_business_kill_switch_active(req.business_id)}

@router.get("/trust-scores/{business_id}")
def fetch_trust_score(business_id: str, channel: str = "instagram", content_type: str = "post"):
    return get_trust_score(business_id, channel, content_type)

@router.post("/trust-scores")
def adjust_trust_score(req: UpdateTrustRequest):
    updated = update_trust_score_on_feedback(req.business_id, req.channel, req.content_type, req.action)
    log_audit_event(req.business_id, "user", "adjust_trust_score", f"{req.channel}_{req.content_type}", "success", {"action": req.action})
    return updated

@router.get("/audit-logs/{business_id}")
def fetch_audit_logs(business_id: str):
    return get_tenant_audit_logs(business_id)

@router.get("/usage/{business_id}")
def fetch_usage(business_id: str):
    return get_tenant_usage_summary(business_id)
