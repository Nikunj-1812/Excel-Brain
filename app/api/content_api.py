from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Optional, List
from app.integrations.social_media import generate_social_post, publish_social_post
from app.content_lifecycle import update_content_status, get_business_quota
from app.audit_logger import log_audit_event

router = APIRouter(prefix="/api/content", tags=["Content & Approval Queue"])

class GenerateContentRequest(BaseModel):
    business_id: str
    channel: str # instagram | facebook | twitter | reddit
    topic: str
    target_audience: Optional[str] = None

class ApproveRejectRequest(BaseModel):
    reason: Optional[str] = None

@router.post("/generate")
def generate_content(req: GenerateContentRequest):
    res = generate_social_post(req.business_id, req.channel, req.topic, req.target_audience)
    log_audit_event(req.business_id, "agent", "generate_content", f"content_{req.channel}", "success")
    return res

@router.post("/{item_id}/approve")
def approve_content(item_id: str, req: Optional[ApproveRejectRequest] = None):
    item, ok, msg = update_content_status(item_id, "approved")
    if not ok:
        raise HTTPException(status_code=400, detail=msg)
    
    log_audit_event(item["business_id"], "user", "approve_content", f"content_item_{item_id}", "success")
    return {"message": msg, "item": item}

@router.post("/{item_id}/reject")
def reject_content(item_id: str, req: Optional[ApproveRejectRequest] = None):
    reason = req.reason if req else "Rejected by user"
    item, ok, msg = update_content_status(item_id, "rejected", rejection_reason=reason)
    if not ok:
        raise HTTPException(status_code=400, detail=msg)

    log_audit_event(item["business_id"], "user", "reject_content", f"content_item_{item_id}", "success", {"reason": reason})
    return {"message": msg, "item": item}

@router.get("/{business_id}/quota")
def get_quota(business_id: str):
    return get_business_quota(business_id)
