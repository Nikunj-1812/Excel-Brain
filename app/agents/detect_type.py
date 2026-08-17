import pandas as pd
from typing import Dict, Any, List
from app.model_router import call_model_with_retry

DOMAIN_SIGNATURES: Dict[str, List[str]] = {
    "student": ["roll_no", "attendance", "marks", "grade", "subject", "student"],
    "medical": ["patient_id", "diagnosis", "visit_date", "doctor", "patient", "medical"],
    "sales": ["revenue", "product", "region", "order_id", "sales", "price", "amount"],
    "hr": ["employee_id", "department", "leave", "salary", "employee", "joining_date"],
    "inventory": ["sku", "stock", "reorder_level", "inventory", "quantity"]
}

def detect_type_fallback(columns: List[str]) -> Dict[str, Any]:
    """Non-LLM keyword-matching fallback based on DOMAIN_SIGNATURES."""
    cols_lower = [str(c).lower().replace(" ", "_") for c in columns]
    best_domain = "generic"
    max_matches = 0

    for domain, keywords in DOMAIN_SIGNATURES.items():
        matches = sum(1 for kw in keywords if any(kw in col for col in cols_lower))
        if matches > max_matches:
            max_matches = matches
            best_domain = domain

    confidence = min(1.0, max_matches / 2.0) if max_matches > 0 else 0.0
    if confidence < 0.5:
        best_domain = "generic"

    return {
        "sheet_type": best_domain,
        "confidence": confidence,
        "matched_signals": [col for col in cols_lower if any(kw in col for kw in DOMAIN_SIGNATURES.get(best_domain, []))]
    }

def run_detect_type(df: pd.DataFrame, sheet_id: str = None) -> Dict[str, Any]:
    """
    detect_type node:
    - Input: columns, sample_rows (first 20), dtypes
    - Output: {sheet_type, confidence, matched_signals}
    - Model: Groq Llama 3.3 70B -> Gemini Flash-Lite
    - If confidence < 0.5, force sheet_type = "generic"
    """
    columns = list(df.columns)
    dtypes = {str(k): str(v) for k, v in df.dtypes.items()}
    sample_rows = df.head(20).to_dict(orient="records")
    # Sanitize sample rows for json serialization
    sample_rows_clean = []
    for r in sample_rows:
        sample_rows_clean.append({str(k): (str(v) if pd.notna(v) else None) for k, v in r.items()})

    system_prompt = (
        "You are a data classification agent. Given column names, sample rows, and data types, "
        "classify the sheet into exactly one domain from: sales, student, medical, hr, inventory, generic. "
        "Use column-name and value patterns as evidence. Respond ONLY with JSON matching this schema: "
        "{\"sheet_type\": \"sales\"|\"student\"|\"medical\"|\"hr\"|\"inventory\"|\"generic\", "
        "\"confidence\": float, \"matched_signals\": [str]}"
    )

    user_prompt = (
        f"Columns: {columns}\n"
        f"Data types: {dtypes}\n"
        f"Sample rows: {sample_rows_clean[:5]}"
    )

    try:
        result = call_model_with_retry("detect_type", system_prompt, user_prompt, sheet_id=sheet_id, expect_json=True)
        sheet_type = result.get("sheet_type", "generic").lower()
        confidence = float(result.get("confidence", 0.0))
        signals = result.get("matched_signals", [])

        if confidence < 0.5 or sheet_type not in ["sales", "student", "medical", "hr", "inventory", "generic"]:
            sheet_type = "generic"

        return {
            "sheet_type": sheet_type,
            "confidence": confidence,
            "matched_signals": signals
        }
    except Exception as e:
        print(f"[detect_type] Model call failed ({e}), using keyword matching fallback.")
        return detect_type_fallback(columns)
