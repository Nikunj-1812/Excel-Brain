from fastapi import APIRouter, Request, HTTPException, Query, Header
from typing import Dict, Any, Optional
from app.config import settings
from app.integrations.whatsapp import verify_whatsapp_webhook_signature, process_whatsapp_inbound_message
from app.audit_logger import log_audit_event

router = APIRouter(prefix="/api/whatsapp", tags=["WhatsApp Webhook"])

@router.get("/webhook")
def verify_webhook(
    hub_mode: Optional[str] = Query(None, alias="hub.mode"),
    hub_challenge: Optional[str] = Query(None, alias="hub.challenge"),
    hub_verify_token: Optional[str] = Query(None, alias="hub.verify_token")
):
    """GET verification endpoint for Meta WhatsApp Cloud API."""
    if hub_mode == "subscribe" and hub_verify_token == settings.WHATSAPP_VERIFY_TOKEN:
        return int(hub_challenge) if hub_challenge.isdigit() else hub_challenge
    raise HTTPException(status_code=403, detail="WhatsApp webhook verification failed.")

@router.post("/webhook")
async def receive_webhook(
    request: Request,
    x_hub_signature_256: Optional[str] = Header(None)
):
    """POST event handler for inbound WhatsApp webhook messages."""
    body_bytes = await request.body()

    if not verify_whatsapp_webhook_signature(body_bytes, x_hub_signature_256 or ""):
        raise HTTPException(status_code=401, detail="Invalid WhatsApp webhook signature.")

    payload = await request.json()

    # Parse inbound message if present
    business_id = payload.get("business_id", "default_business")
    event_id = payload.get("event_id", f"evt_{hash(body_bytes)}")
    entry = payload.get("entry", [])
    
    sender = payload.get("sender_phone", "+15550199")
    text = payload.get("message_body", "Hello support!")

    if entry and len(entry) > 0:
        changes = entry[0].get("changes", [])
        if changes:
            val = changes[0].get("value", {})
            messages = val.get("messages", [])
            if messages:
                sender = messages[0].get("from", sender)
                text = messages[0].get("text", {}).get("body", text)
                event_id = messages[0].get("id", event_id)

    res = process_whatsapp_inbound_message(business_id, event_id, sender, text)
    log_audit_event(business_id, "whatsapp_webhook", "receive_message", f"event_{event_id}", "success")
    return res
