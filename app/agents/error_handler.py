from typing import Dict, Any

def run_error_handler(state: Dict[str, Any]) -> Dict[str, Any]:
    """
    error_handler node:
    - Pure Python control flow, NO LLM call.
    - Manages global attempt counter and sets final user-facing error when attempt_count >= 5.
    """
    attempt_count = state.get("attempt_count", 0)
    current_error = state.get("error", "An unexpected pipeline error occurred.")

    if attempt_count >= 5:
        user_facing_error = f"Pipeline execution failed after {attempt_count} attempts across model providers. Details: {current_error}"
        state["error"] = user_facing_error
        state["status"] = "error"
    else:
        # Increment attempt counter for re-entry
        state["attempt_count"] = attempt_count + 1

    return state
