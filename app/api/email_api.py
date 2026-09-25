from fastapi import APIRouter
from pydantic import BaseModel
from typing import Optional
from app.integrations.email_agent import process_inbound_email
from app.audit_logger import log_audit_event

router = APIRouter(prefix="/api/email", tags=["Email Communication Agent"])

class InboundEmailRequest(BaseModel):
    business_id: str
    sender_email: str
    recipient_email: str
    subject: str
    body: str
    thread_id: Optional[str] = None

@router.post("/inbound")
def receive_email(req: InboundEmailRequest):
    res = process_inbound_email(
        req.business_id,
        req.sender_email,
        req.recipient_email,
        req.subject,
        req.body,
        req.thread_id
    )
    log_audit_event(req.business_id, "email_agent", "receive_email", f"thread_{res.get('thread_id')}", "success")
    return res
