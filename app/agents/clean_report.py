from typing import List, Dict, Any

def run_clean_report(cleaning_log: List[Dict[str, Any]]) -> Dict[str, Any]:
    """
    clean_report node:
    - Pure Python, NO LLM call. Deterministic diff summary + undo_payload from cleaning_log.
    """
    if not cleaning_log:
        return {
            "summary": "No null values or duplicate rows were found. Dataset is already clean.",
            "per_column": [],
            "undo_payload": {}
        }

    total_affected = 0
    total_dropped = 0
    cleaned_columns = set()
    per_column: List[Dict[str, Any]] = []

    for entry in cleaning_log:
        col = entry.get("column", "Unknown")
        action = entry.get("action", "")
        affected = entry.get("affected_rows", 0)
        fill_val = entry.get("fill_value")

        total_affected += affected
        if action == "drop_rows":
            total_dropped += affected
        if col != "ALL_COLUMNS":
            cleaned_columns.add(col)

        # Human readable description
        if action == "fill_mean":
            desc = f"Filled {affected} missing values in '{col}' with mean ({fill_val})"
        elif action == "fill_median":
            desc = f"Filled {affected} missing values in '{col}' with median ({fill_val})"
        elif action == "fill_mode":
            desc = f"Filled {affected} missing values in '{col}' with mode ('{fill_val}')"
        elif action == "fill_unknown":
            desc = f"Filled {affected} missing values in '{col}' with default label 'Unknown'"
        elif action == "drop_rows":
            desc = f"Dropped {affected} rows containing missing values in '{col}'"
        elif action == "drop_duplicates":
            desc = f"Removed {affected} duplicate rows from the dataset"
        else:
            desc = f"Performed action '{action}' on column '{col}' affecting {affected} rows"

        per_column.append({
            "column": col,
            "action": action,
            "affected_rows": affected,
            "description": desc,
            "fill_value": fill_val
        })

    num_cols = len(cleaned_columns)
    summary_str = f"{num_cols} column{'s' if num_cols != 1 else ''} cleaned, {total_affected} rows affected, {total_dropped} rows dropped."

    undo_payload = {
        "log_count": len(cleaning_log),
        "actions": cleaning_log
    }

    return {
        "summary": summary_str,
        "per_column": per_column,
        "undo_payload": undo_payload
    }
