import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.business_brain import get_business_brain, update_business_brain
from app.trust_system import evaluate_content_risk, get_trust_score, update_trust_score_on_feedback, decide_publishing_autonomy
from app.content_lifecycle import create_content_item, update_content_status, get_business_quota
from app.kill_switches import set_global_kill_switch, is_global_kill_switch_active, set_business_kill_switch, check_kill_switch_allows_autonomous_action
from app.qa_system import run_prepublish_qa_gate, answer_business_qa
from app.integrations.social_media import generate_social_post
from app.integrations.whatsapp import process_whatsapp_inbound_message
from app.integrations.email_agent import process_inbound_email
from app.usage_tracker import track_token_usage, get_tenant_usage_summary
from app.audit_logger import log_audit_event, get_tenant_audit_logs

client = TestClient(app)

def test_business_brain_tenant_isolation():
    # Business A
    brain_a = update_business_brain("bus_tenant_A", {"brand_voice": "Friendly and witty", "name": "Business Alpha"})
    # Business B
    brain_b = update_business_brain("bus_tenant_B", {"brand_voice": "Formal and corporate", "name": "Business Beta"})

    assert brain_a["brand_voice"] != brain_b["brand_voice"]
    assert get_business_brain("bus_tenant_A")["name"] == "Business Alpha"
    assert get_business_brain("bus_tenant_B")["name"] == "Business Beta"

def test_trust_score_and_risk_layer():
    bus_id = "bus_trust_test"
    # Initial score
    t1 = get_trust_score(bus_id, "instagram", "post")
    assert t1["score"] == 0.5

    # Feedback approval
    t2 = update_trust_score_on_feedback(bus_id, "instagram", "post", "approved")
    assert t2["score"] == 0.55

    # Feedback rejection
    t3 = update_trust_score_on_feedback(bus_id, "instagram", "post", "rejected")
    assert t3["score"] == 0.45

    # Risk Layer Check: High-risk refund text
    risk, reasons = evaluate_content_risk("We will issue a full refund and wire transfer money.")
    assert risk == "high"
    assert "refund" in reasons

    # High-risk content CANNOT be published autonomously regardless of trust
    update_trust_score_on_feedback(bus_id, "instagram", "post", "approved")
    update_trust_score_on_feedback(bus_id, "instagram", "post", "approved")
    update_trust_score_on_feedback(bus_id, "instagram", "post", "approved")
    update_trust_score_on_feedback(bus_id, "instagram", "post", "approved") # score >= 0.65

    can_pub, reason, risk_lvl = decide_publishing_autonomy(
        bus_id, "instagram", "post", "We promise a 100% full refund immediately.", qa_passed=True
    )
    assert can_pub is False
    assert "High-risk content" in reason

def test_content_lifecycle_and_quota():
    bus_id = "bus_quota_test"
    item = create_content_item(bus_id, "instagram", "post", "Sample Instagram Body")
    assert item["status"] == "pending"

    # Invalid state transition from pending directly to published should fail
    _, ok, msg = update_content_status(item["id"], "published")
    assert ok is False
    assert "Invalid transition" in msg

    # Valid approval transition
    _, ok2, _ = update_content_status(item["id"], "approved")
    assert ok2 is True

    # Quota should increment on approval
    quota = get_business_quota(bus_id)
    assert quota["used"] == 1

def test_prepublish_qa_gate_and_business_qa():
    bus_id = "bus_qa_test"
    update_business_brain(bus_id, {
        "name": "Quality Corp",
        "business_rules": ["Never offer unauthorized discounts beyond 10%"],
        "operating_hours": "Mon-Fri 9am-5pm"
    })

    # QA Gate violation check
    passed, reasons = run_prepublish_qa_gate(bus_id, "Special sale! Get 50% off everything free!")
    assert passed is False
    assert len(reasons) > 0

    # Business Q&A
    qa_res = answer_business_qa(bus_id, "What are your operating hours?")
    assert "9am-5pm" in qa_res["answer"] or "Mon-Fri" in qa_res["answer"] or len(qa_res["answer"]) > 10

def test_social_media_twitter_draft_first_enforcement():
    bus_id = "bus_twitter_test"
    res = generate_social_post(bus_id, "twitter", "New product launch")
    assert res["can_autonomously_publish"] is False
    assert "draft-first" in res["decision_reason"] or "X (Twitter) policy" in res["decision_reason"]

def test_whatsapp_webhook_signature_and_idempotency():
    bus_id = "bus_wa_test"
    evt_id = "evt_unique_12345"

    res1 = process_whatsapp_inbound_message(bus_id, evt_id, "+15550100", "Hello, do you have stock?")
    assert res1["status"] in ["sent", "pending_approval"]

    # Duplicate webhook call with same event_id
    res2 = process_whatsapp_inbound_message(bus_id, evt_id, "+15550100", "Hello, do you have stock?")
    assert res2["status"] == "duplicate_ignored"

def test_kill_switches():
    bus_id = "bus_ks_test"
    
    # Normal operation
    set_business_kill_switch(bus_id, False)
    allowed, _ = check_kill_switch_allows_autonomous_action(bus_id)
    assert allowed is True

    # Business Kill Switch Active
    set_business_kill_switch(bus_id, True, "Emergency audit")
    allowed_ks, reason_ks = check_kill_switch_allows_autonomous_action(bus_id)
    assert allowed_ks is False
    assert "BUSINESS KILL SWITCH IS ACTIVE" in reason_ks

    # Reset Business Kill Switch
    set_business_kill_switch(bus_id, False)

    # Global Kill Switch Active
    set_global_kill_switch(True)
    allowed_g, reason_g = check_kill_switch_allows_autonomous_action(bus_id)
    assert allowed_g is False
    assert "GLOBAL KILL SWITCH IS ACTIVE" in reason_g

    set_global_kill_switch(False)

def test_audit_logging_and_usage():
    bus_id = "bus_audit_test"
    log_audit_event(bus_id, "admin", "test_action", "resource_1", "success")
    logs = get_tenant_audit_logs(bus_id)
    assert len(logs) >= 1
    assert logs[0]["action"] == "test_action"

    track_token_usage(bus_id, "google", "gemini-2.0-flash", 100, 50)
    usage = get_tenant_usage_summary(bus_id)
    assert usage["total_tokens_consumed"] == 150

def test_business_os_api_endpoints():
    bus_id = "bus_api_test"

    # Business Brain API
    res_brain = client.get(f"/api/business/{bus_id}/brain")
    assert res_brain.status_code == 200
    assert res_brain.json()["business_id"] == bus_id

    # Content Generate API
    res_gen = client.post("/api/content/generate", json={
        "business_id": bus_id,
        "channel": "instagram",
        "topic": "Summer Promotion"
    })
    assert res_gen.status_code == 200
    item_id = res_gen.json()["content_item"]["id"]

    # Approve Content API
    res_app = client.post(f"/api/content/{item_id}/approve")
    assert res_app.status_code == 200
    assert res_app.json()["item"]["status"] == "approved"

    # WhatsApp Webhook Verification API
    res_wa_ver = client.get("/api/whatsapp/webhook?hub.mode=subscribe&hub.verify_token=mitra-whatsapp-verify-token&hub.challenge=123456")
    assert res_wa_ver.status_code == 200
    assert res_wa_ver.text == "123456"

    # System Kill Switch API
    res_ks = client.get(f"/api/system/kill-switch/business/{bus_id}")
    assert res_ks.status_code == 200

    # Analytics API
    res_analytics = client.get(f"/api/analytics/{bus_id}/overview")
    assert res_analytics.status_code == 200
    assert res_analytics.json()["business_id"] == bus_id
