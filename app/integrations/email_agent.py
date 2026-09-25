import uuid
from typing import Dict, Any, List, Optional
from app.business_brain import get_business_brain
from app.trust_system import decide_publishing_autonomy, evaluate_content_risk
from app.qa_system import run_prepublish_qa_gate
from app.kill_switches import check_kill_switch_allows_autonomous_action
from app.database import get_supabase_client
from app.model_router import call_model_with_retry

_in_memory_emails: List[Dict[str, Any]] = []

def process_inbound_email(
    business_id: str,
    sender_email: str,
    recipient_email: str,
    subject: str,
    body: str,
    thread_id: Optional[str] = None
) -> Dict[str, Any]:
    """
    Email Communication Agent:
    - Thread & Priority understanding
    - Draft reply generation
    - Risk & QA check
    - Autonomous reply vs Manual approval decision
    """
    brain = get_business_brain(business_id)
    thread_id = thread_id or f"thread_{uuid.uuid4().hex[:8]}"

    # Priority Classification
    body_lower = body.lower()
    if any(kw in body_lower for kw in ["urgent", "asap", "legal", "complaint", "invoice", "refund", "pricing"]):
        priority = "high"
    else:
        priority = "normal"

    # AI Reply Generation
    system_prompt = (
        f"You are the email support manager for {brain.get('name')}.\n"
        f"Brand Voice: {brain.get('brand_voice')}\n"
        f"Operating Hours: {brain.get('operating_hours')}\n"
        "Draft a professional, helpful email reply. "
        "Output JSON matching: {\"subject\": str, \"reply_body\": str}"
    )

    user_prompt = f"Subject: {subject}\nFrom: {sender_email}\nBody: {body}"

    try:
        res = call_model_with_retry("insight_gen", system_prompt, user_prompt, expect_json=True)
        reply_subject = res.get("subject", f"Re: {subject}")
        reply_body = res.get("reply_body", f"Thank you for contacting {brain.get('name')}. We have received your request.")
    except Exception as e:
        print(f"[EmailAgent] Reply generation fallback: {e}")
        reply_subject = f"Re: {subject}"
        reply_body = f"Hello,\n\nThank you for reaching out to {brain.get('name')}. Our team is reviewing your message.\n\nBest regards,\n{brain.get('name')} Team"

    # QA & Risk Evaluation
    qa_passed, qa_reasons = run_prepublish_qa_gate(business_id, reply_body)
    can_autonomously_reply, decision_reason, risk_level = decide_publishing_autonomy(
        business_id, "email", "reply", reply_body, qa_passed
    )

    ks_allowed, ks_reason = check_kill_switch_allows_autonomous_action(business_id)
    if not ks_allowed:
        can_autonomously_reply = False
        decision_reason = ks_reason

    email_record = {
        "id": str(uuid.uuid4()),
        "business_id": business_id,
        "thread_id": thread_id,
        "sender": sender_email,
        "recipient": recipient_email,
        "subject": subject,
        "body": body,
        "reply_subject": reply_subject,
        "reply_body": reply_body,
        "priority": priority,
        "risk_level": risk_level,
        "can_autonomously_reply": can_autonomously_reply,
        "decision_reason": decision_reason,
        "status": "sent" if can_autonomously_reply else "pending_approval"
    }

    client = get_supabase_client()
    if client:
        try:
            client.table("email_messages").insert(email_record).execute()
        except Exception as e:
            print(f"[EmailAgent] DB insert error: {e}")

    _in_memory_emails.append(email_record)

    return email_record
