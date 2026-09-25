import re
from typing import Dict, Any, Tuple, List
from app.database import get_supabase_client


HIGH_RISK_KEYWORDS = [
    "refund", "chargeback", "legal", "sue", "lawyer", "court", "settlement",
    "compensation", "price match", "guarantee", "discount 50%", "wire transfer",
    "bank details", "password", "ssn", "confidential", "claim", "medical advice"
]

_in_memory_trust: Dict[Tuple[str, str, str], Dict[str, Any]] = {}

def evaluate_content_risk(content_text: str) -> Tuple[str, List[str]]:
    """
    Risk Layer Evaluation:
    Inspects text for high-risk financial, legal, sensitive, or security patterns.
    Returns (risk_level, detected_risk_reasons)
    """
    text_lower = content_text.lower()
    matched_risks = [kw for kw in HIGH_RISK_KEYWORDS if kw in text_lower]

    if matched_risks:
        return "high", matched_risks
    
    # Check for monetary amounts over $500 or percentage discounts > 20%
    if re.search(r"\$\d{3,}", text_lower) or re.search(r"\b[3-9]\0% discount", text_lower):
        return "medium", ["high_financial_commitment"]

    return "low", []

def get_trust_score(business_id: str, channel: str, content_type: str) -> Dict[str, Any]:
    """
    Retrieve scoped trust score for (business_id, channel, content_type).
    """
    key = (business_id, channel.lower(), content_type.lower())
    client = get_supabase_client()
    if client:
        try:
            res = client.table("trust_scores").select("*").eq("business_id", business_id).eq("channel", channel.lower()).eq("content_type", content_type.lower()).execute()
            if res.data and len(res.data) > 0:
                record = res.data[0]
                _in_memory_trust[key] = record
                return record
        except Exception as e:
            print(f"[TrustSystem] DB fetch error: {e}")

    if key not in _in_memory_trust:
        _in_memory_trust[key] = {
            "business_id": business_id,
            "channel": channel.lower(),
            "content_type": content_type.lower(),
            "score": 0.5,
            "autonomy_mode": "SEMI_AUTONOMOUS"
        }

    return _in_memory_trust[key]

def update_trust_score_on_feedback(business_id: str, channel: str, content_type: str, action: str) -> Dict[str, Any]:
    """
    Adjust trust score based on user feedback:
    - approval -> +0.05
    - rejection -> -0.10
    """
    current = get_trust_score(business_id, channel, content_type)
    score = current.get("score", 0.5)

    if action == "approved":
        score = min(1.0, score + 0.05)
    elif action == "rejected":
        score = max(0.0, score - 0.10)

    # Determine autonomy mode threshold
    if score >= 0.8:
        autonomy_mode = "AUTONOMOUS"
    elif score >= 0.5:
        autonomy_mode = "SEMI_AUTONOMOUS"
    else:
        autonomy_mode = "MANUAL"

    updated = {
        "business_id": business_id,
        "channel": channel.lower(),
        "content_type": content_type.lower(),
        "score": round(score, 2),
        "autonomy_mode": autonomy_mode
    }

    client = get_supabase_client()
    if client:
        try:
            client.table("trust_scores").upsert(updated, on_conflict="business_id,channel,content_type").execute()
        except Exception as e:
            print(f"[TrustSystem] DB update error: {e}")

    key = (business_id, channel.lower(), content_type.lower())
    _in_memory_trust[key] = updated
    return updated

def decide_publishing_autonomy(
    business_id: str,
    channel: str,
    content_type: str,
    content_text: str,
    qa_passed: bool
) -> Tuple[bool, str, str]:
    """
    Decides whether content can be published autonomously or requires manual approval.
    Returns: (can_publish_autonomously, reason, risk_level)
    """
    risk_level, risk_reasons = evaluate_content_risk(content_text)

    # HARD GUARDRAIL: High-risk content ALWAYS requires manual approval regardless of trust score!
    if risk_level == "high":
        return False, f"High-risk content detected ({', '.join(risk_reasons)}). Requires manual approval.", risk_level

    if not qa_passed:
        return False, "Content failed QA quality gate check. Requires manual approval.", risk_level

    trust = get_trust_score(business_id, channel, content_type)
    mode = trust.get("autonomy_mode", "MANUAL")
    score = trust.get("score", 0.5)

    if mode == "AUTONOMOUS" and score >= 0.8:
        return True, "Autonomous publishing approved by trust score.", risk_level
    elif mode == "SEMI_AUTONOMOUS" and risk_level == "low" and score >= 0.6:
        return True, "Semi-autonomous publishing approved for low-risk content.", risk_level
    else:
        return False, f"Autonomy mode is '{mode}' (score: {score}). Manual approval required.", risk_level
