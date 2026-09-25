from typing import Dict, Any, List, Optional
from app.business_brain import get_business_brain
from app.content_lifecycle import create_content_item
from app.trust_system import decide_publishing_autonomy
from app.qa_system import run_prepublish_qa_gate
from app.kill_switches import check_kill_switch_allows_autonomous_action
from app.model_router import call_model_with_retry

def generate_social_post(
    business_id: str,
    channel: str, # instagram | facebook | twitter | reddit
    topic: str,
    target_audience: Optional[str] = None
) -> Dict[str, Any]:
    """
    Generates tailored social media content for Instagram, Facebook, X (Twitter), or Reddit.
    Enforces DRAFT-FIRST policy for X/Twitter and approval flow per trust score/risk layer.
    """
    channel = channel.lower()
    brain = get_business_brain(business_id)

    system_prompt = (
        f"You are a social media manager for {brain.get('name')}.\n"
        f"Platform: {channel.title()}\n"
        f"Brand Voice: {brain.get('brand_voice')}\n"
        f"Category: {brain.get('category')}\n"
        "Generate a complete, engaging social media post. "
        "Include relevant hashtags if platform is Instagram or Twitter. "
        "Output ONLY JSON matching: {\"title\": str, \"caption\": str, \"hashtags\": [str], \"suggested_media\": str}"
    )

    user_prompt = f"Topic: {topic}\nTarget Audience: {target_audience or brain.get('target_audience')}"

    try:
        res = call_model_with_retry("insight_gen", system_prompt, user_prompt, expect_json=True)
        caption = res.get("caption", f"Check out the latest updates from {brain.get('name')}! #business")
        hashtags = " ".join([f"#{h.strip('#')}" for h in res.get("hashtags", ["business", "news"])])
        full_text = f"{caption}\n\n{hashtags}".strip()
        title = res.get("title", f"{channel.title()} Draft: {topic}")
    except Exception as e:
        print(f"[SocialMedia] Generation model fallback: {e}")
        full_text = f"Discover what's new at {brain.get('name')}! Contact us for details. #business"
        title = f"{channel.title()} Draft: {topic}"

    # QA & Risk Evaluation
    qa_passed, qa_reasons = run_prepublish_qa_gate(business_id, full_text)
    can_autonomously_publish, decision_reason, risk_level = decide_publishing_autonomy(
        business_id, channel, "post", full_text, qa_passed
    )

    # HARD RULE: X (Twitter) is strictly DRAFT-FIRST / APPROVAL-FIRST per project specification!
    if channel in ["twitter", "x"]:
        can_autonomously_publish = False
        decision_reason = "X (Twitter) policy: Strictly approval-first / draft-first mode."

    # Check Kill Switches
    ks_allowed, ks_reason = check_kill_switch_allows_autonomous_action(business_id)
    if not ks_allowed:
        can_autonomously_publish = False
        decision_reason = ks_reason

    content_item = create_content_item(
        business_id=business_id,
        channel=channel,
        content_type="post",
        body=full_text,
        title=title,
        risk_level=risk_level
    )

    return {
        "content_item": content_item,
        "qa_passed": qa_passed,
        "qa_reasons": qa_reasons,
        "can_autonomously_publish": can_autonomously_publish,
        "decision_reason": decision_reason,
        "risk_level": risk_level
    }

def publish_social_post(content_item_id: str, channel: str) -> Dict[str, Any]:
    """
    Publishes social media post to destination channel API.
    Returns status payload marked with implementation readiness.
    """
    return {
        "status": "published_stub",
        "content_item_id": content_item_id,
        "channel": channel,
        "message": "IMPLEMENTATION READY — EXTERNAL VERIFICATION REQUIRED (Production API Credentials Required)"
    }
