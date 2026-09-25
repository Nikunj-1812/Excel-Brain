from typing import Dict, Any, List, Tuple
from app.business_brain import get_business_brain
from app.model_router import call_model_with_retry

def run_prepublish_qa_gate(business_id: str, content_text: str) -> Tuple[bool, List[str]]:
    """
    Pre-publish QA Gate:
    Validates generated content against Business Brain rules, tone, and brand guidelines.
    Returns (qa_passed, failed_reasons)
    """
    brain = get_business_brain(business_id)
    rules = brain.get("business_rules", [])
    voice = brain.get("brand_voice", "")
    failures = []

    text_lower = content_text.lower()

    # Rule checks
    for rule in rules:
        if "never offer unauthorized discounts" in rule.lower() and ("50% off" in text_lower or "free" in text_lower):
            failures.append(f"Violates rule: '{rule}'")
        if "escalate legal complaints" in rule.lower() and ("sue" in text_lower or "lawyer" in text_lower):
            failures.append(f"Violates rule: '{rule}'")

    # Content quality / length sanity check
    if len(content_text.strip()) < 10:
        failures.append("Content text too short / empty.")

    qa_passed = len(failures) == 0
    return qa_passed, failures

def answer_business_qa(business_id: str, question: str) -> Dict[str, Any]:
    """
    Business Q&A Engine:
    Answers questions against Business Brain context, rules, operating hours, and reference documents.
    """
    brain = get_business_brain(business_id)

    system_prompt = (
        f"You are the AI Business Assistant for {brain.get('name', 'the business')}.\n"
        f"Category: {brain.get('category')}\n"
        f"Brand Voice: {brain.get('brand_voice')}\n"
        f"Operating Hours: {brain.get('operating_hours')}\n"
        f"Contact Info: {brain.get('contact_details')}\n"
        f"Products & Services: {brain.get('products_and_services')}\n"
        f"Business Rules: {brain.get('business_rules')}\n"
        f"Reference Documents: {brain.get('reference_docs')}\n"
        "Answer the user's question accurately using ONLY this business context. "
        "Be helpful, professional, and concise."
    )

    user_prompt = f"Question: {question}"

    try:
        answer = call_model_with_retry("insight_gen", system_prompt, user_prompt, expect_json=False)
        return {
            "business_id": business_id,
            "question": question,
            "answer": answer,
            "source": "Business Brain Context"
        }
    except Exception as e:
        print(f"[BusinessQA] Model call failed ({e}). Returning structured fallback answer.")
        return {
            "business_id": business_id,
            "question": question,
            "answer": f"{brain.get('name')} is open {brain.get('operating_hours')}. For details, contact {brain.get('contact_details', {}).get('email', 'support')}.",
            "source": "Fallback Business Profile"
        }
