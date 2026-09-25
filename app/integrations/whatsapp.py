import hmac
import hashlib
from typing import Dict, Any, Tuple, Optional
from app.config import settings
from app.business_brain import get_business_brain
from app.trust_system import decide_publishing_autonomy, evaluate_content_risk
from app.qa_system import run_prepublish_qa_gate
from app.kill_switches import check_kill_switch_allows_autonomous_action
from app.database import get_supabase_client
from app.model_router import call_model_with_retry

_processed_webhook_events: set = set()
_in_memory_whatsapp_messages: list = []

def verify_whatsapp_webhook_signature(payload_bytes: bytes, signature_header: str) -> bool:
    """
    Validates WhatsApp Meta webhook signature (X-Hub-Signature-256).
    """
    if not settings.META_APP_SECRET:
        # If secret unconfigured in dev, allow signature check gracefully
        return True

    if not signature_header or not signature_header.startswith("sha256="):
        return False

    expected_sig = signature_header.split("sha256=")[1]
    mac = hmac.new(settings.META_APP_SECRET.encode("utf-8"), payload_bytes, hashlib.sha256)
    computed_sig = mac.hexdigest()

    return hmac.compare_digest(computed_sig, expected_sig)

def process_whatsapp_inbound_message(
    business_id: str,
    event_id: str,
    sender_phone: str,
    message_text: str
) -> Dict[str, Any]:
    """
    Idempotent WhatsApp message processor:
    - Idempotency check (duplicate event_id ignored)
    - AI reply generation
    - Risk & QA evaluation
    - Decision: Send Cloud API reply vs Escalating to human approval
    """
    # 1. Idempotency Check
    if event_id in _processed_webhook_events:
        return {
            "status": "duplicate_ignored",
            "event_id": event_id,
            "message": "Duplicate WhatsApp webhook event ignored."
        }

    _processed_webhook_events.add(event_id)

    brain = get_business_brain(business_id)

    # 2. AI Reply Generation
    system_prompt = (
        f"You are the WhatsApp customer support assistant for {brain.get('name')}.\n"
        f"Brand Voice: {brain.get('brand_voice')}\n"
        f"Operating Hours: {brain.get('operating_hours')}\n"
        "Generate a polite, accurate, concise customer support reply (1-3 sentences).\n"
        "Never promise unauthorized refunds or make legal commitments."
    )

    user_prompt = f"Customer Message: {message_text}"

    try:
        ai_reply = call_model_with_retry("qa_agent", system_prompt, user_prompt, expect_json=False)
    except Exception as e:
        print(f"[WhatsApp] Reply model error: {e}")
        ai_reply = f"Thank you for reaching out to {brain.get('name')}. A team member will assist you shortly."

    # 3. Risk & QA Evaluation
    qa_passed, qa_reasons = run_prepublish_qa_gate(business_id, ai_reply)
    can_autonomously_send, decision_reason, risk_level = decide_publishing_autonomy(
        business_id, "whatsapp", "message", ai_reply, qa_passed
    )

    ks_allowed, ks_reason = check_kill_switch_allows_autonomous_action(business_id)
    if not ks_allowed:
        can_autonomously_send = False
        decision_reason = ks_reason

    msg_record = {
        "event_id": event_id,
        "business_id": business_id,
        "sender_phone": sender_phone,
        "message_body": message_text,
        "ai_reply": ai_reply,
        "direction": "inbound",
        "can_autonomously_send": can_autonomously_send,
        "decision_reason": decision_reason,
        "risk_level": risk_level,
        "status": "sent" if can_autonomously_send else "pending_approval"
    }

    client = get_supabase_client()
    if client:
        try:
            client.table("whatsapp_messages").insert(msg_record).execute()
        except Exception as e:
            print(f"[WhatsApp] DB insert error: {e}")

    _in_memory_whatsapp_messages.append(msg_record)

    return {
        "event_id": event_id,
        "business_id": business_id,
        "sender_phone": sender_phone,
        "inbound_message": message_text,
        "ai_reply": ai_reply,
        "can_autonomously_send": can_autonomously_send,
        "decision_reason": decision_reason,
        "risk_level": risk_level,
        "status": msg_record["status"]
    }
