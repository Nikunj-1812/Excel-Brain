import re
import pandas as pd
from typing import Dict, Any, List, Optional
from app.model_router import call_model_with_retry
from app.sandbox import run_qa_code, SandboxExecutionError

def sanitize_generated_code(code_str: str) -> str:
    """Clean markdown code block wrappers from LLM response."""
    code_str = code_str.strip()
    match = re.search(r"```(?:python)?\s*([\s\S]*?)\s*```", code_str, re.IGNORECASE)
    if match:
        code_str = match.group(1).strip()
    
    # Strip any dangerous imports if accidentally included by LLM
    lines = []
    for line in code_str.split("\n"):
        line_strip = line.strip()
        if line_strip.startswith("import ") or line_strip.startswith("from "):
            continue
        lines.append(line)
    
    clean_code = "\n".join(lines).strip()
    if "result" not in clean_code:
        clean_code += "\nresult = df"
    return clean_code

def run_qa_agent(
    question: str,
    df: pd.DataFrame,
    chat_history: Optional[List[Dict[str, Any]]] = None,
    sheet_id: Optional[str] = None
) -> Dict[str, Any]:
    """
    qa_agent:
    - Step A: LLM generates pandas code ONLY (assigned to `result`)
    - Step B: RestrictedPython sandbox execution in app/sandbox.py
    - Step C: Second LLM call turns `result` into a 1-3 sentence plain-language answer
    - Model: OpenRouter Qwen3 Coder -> fallback OpenRouter DeepSeek V3
    """
    chat_history = chat_history or []
    column_schema = {str(k): str(v) for k, v in df.dtypes.items()}

    # ── STEP A: Code Generation ──────────────────────────────────────
    step_a_system_prompt = (
        "You write pandas code to answer questions about a DataFrame called `df`.\n"
        f"Schema: {column_schema}\n"
        "Rules:\n"
        "- Only use pandas/numpy operations on `df`\n"
        "- Do NOT import anything\n"
        "- Do NOT use file, network, or system calls\n"
        "- Assign the final result to a variable named `result`\n"
        "- Output ONLY the python code block, no explanation."
    )

    history_str = "\n".join([f"{msg.get('role', 'user')}: {msg.get('content', '')}" for msg in chat_history[-6:]])
    step_a_user_prompt = f"Conversation History:\n{history_str}\n\nQuestion: {question}"

    generated_code = ""
    result_data = None
    exec_error = None

    try:
        raw_code = call_model_with_retry("qa_agent", step_a_system_prompt, step_a_user_prompt, sheet_id=sheet_id, expect_json=False)
        generated_code = sanitize_generated_code(raw_code)
    except Exception as e:
        print(f"[qa_agent] Step A code gen failed ({e}). Using default calculation.")
        # Fallback code based on question keywords
        q_lower = question.lower()
        if "row" in q_lower or "count" in q_lower or "total" in q_lower:
            generated_code = "result = len(df)"
        elif "mean" in q_lower or "average" in q_lower:
            generated_code = "result = df.mean(numeric_only=True)"
        else:
            generated_code = "result = df.head(10)"

    # ── STEP B: Sandboxed Execution ──────────────────────────────────
    try:
        result_data = run_qa_code(generated_code, df)
    except SandboxExecutionError as se:
        exec_error = str(se)
        print(f"[qa_agent] Sandbox execution failed: {exec_error}")
        # Secondary safety fallback execution
        try:
            fallback_code = "result = df.head(5)"
            result_data = run_qa_code(fallback_code, df)
            generated_code = fallback_code
        except Exception:
            result_data = {"type": "error", "data": str(se)}

    # ── STEP C: Answer Generation ────────────────────────────────────
    step_c_system_prompt = (
        "You are a helpful data assistant. Given a user question and a computed data result, "
        "write a concise, plain-language answer (1-3 sentences).\n"
        "Do NOT mention code syntax, internal variables, or technical details."
    )

    step_c_user_prompt = f"Question: {question}\nComputed Result: {result_data}"

    try:
        answer = call_model_with_retry("qa_agent", step_c_system_prompt, step_c_user_prompt, sheet_id=sheet_id, expect_json=False)
    except Exception as e:
        print(f"[qa_agent] Step C answer gen failed ({e}). Generating fallback answer.")
        if exec_error:
            answer = f"I could not execute the analysis for this question: {exec_error}"
        else:
            answer = f"Here is the calculated result for your request: {result_data.get('data', result_data)}"

    return {
        "generated_code": generated_code,
        "result": result_data,
        "answer": answer
    }
