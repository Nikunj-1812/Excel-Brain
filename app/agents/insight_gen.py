from typing import Dict, Any, List
from app.model_router import call_model_with_retry

def fallback_insight_gen(analysis: Dict[str, Any], sheet_type: str) -> str:
    """Fallback plain-language narrative generator."""
    trends = analysis.get("trends", [])
    outliers = analysis.get("outliers", [])
    correlations = analysis.get("correlations", [])

    domain_titles = {
        "student": "Student Performance Overview",
        "medical": "Patient & Medical Records Summary",
        "sales": "Sales & Revenue Insight Summary",
        "hr": "Human Resources & Attendance Summary",
        "inventory": "Stock & Inventory Status Report",
        "generic": "Data Analysis Summary"
    }

    title = domain_titles.get(sheet_type.lower(), "Data Analysis Summary")
    body = [f"### {title}\n"]

    if trends:
        body.append("**Key Trends:**")
        for t in trends[:3]:
            body.append(f"- {t}")

    if correlations:
        body.append("\n**Key Relationships:**")
        for c in correlations[:2]:
            body.append(f"- {c['col_a']} and {c['col_b']} show a {c.get('interpretation', 'notable correlation')}.")

    if outliers:
        body.append("\n**Outliers Detected:**")
        for o in outliers[:2]:
            body.append(f"- An extreme value was observed in '{o.get('column', '')}' ({o.get('value', '')}).")

    body.append("\n**Recommendations:**")
    body.append("1. Monitor columns with high variance or potential outliers to maintain data quality.")
    body.append("2. Investigate identified key correlations to make data-driven operational decisions.")

    return "\n".join(body)

def run_insight_gen(analysis: Dict[str, Any], charts: List[Dict[str, Any]], sheet_type: str, sheet_id: str = None) -> str:
    """
    insight_gen node:
    - Input: analysis output + sheet_type
    - Output: insights string (markdown formatted, 150-300 words)
    - Model: Gemini 2.5 Flash -> fallback Mistral Small
    - Guardrail: Plain language, domain framed, no BI jargon, no invented numbers.
    """
    system_prompt = (
        f"You are writing a business summary for a non-technical {sheet_type} audience.\n"
        "Rules:\n"
        "- Plain language ONLY: No jargon (no 'DAX', no 'regression coefficient', no 'ANOVA').\n"
        "- Use framing appropriate to domain:\n"
        "  * student data -> talk about students, subjects, attendance\n"
        "  * sales data -> talk about products, regions, revenue\n"
        "  * medical data -> talk about patients, visit patterns\n"
        "  * hr data -> talk about employees, departments, leave\n"
        "  * inventory data -> talk about stock levels, SKUs, reorders\n"
        "  * generic -> neutral clear business language\n"
        "- Length: 150 to 300 words.\n"
        "- Include 2-3 concrete recommendations.\n"
        "- Do NOT invent numbers — only use numbers present in the analysis summary provided."
    )

    user_prompt = (
        f"Sheet Type: {sheet_type}\n"
        f"Analysis:\n{analysis}\n"
        f"Selected Charts:\n{charts}"
    )

    try:
        insights = call_model_with_retry("insight_gen", system_prompt, user_prompt, sheet_id=sheet_id, expect_json=False)
        if not insights or len(insights) < 50:
            return fallback_insight_gen(analysis, sheet_type)
        return insights
    except Exception as e:
        print(f"[insight_gen] Model call failed ({e}), using fallback insight generator.")
        return fallback_insight_gen(analysis, sheet_type)
