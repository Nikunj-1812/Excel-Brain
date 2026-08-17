import pandas as pd
import numpy as np
from typing import Dict, Any, List, Tuple
from app.model_router import call_model_with_retry

def compute_column_stats(df: pd.DataFrame) -> Dict[str, Dict[str, Any]]:
    """Compute per-column null percentages, dtypes, and sample values for the cleaning agent."""
    stats = {}
    total_rows = len(df)
    for col in df.columns:
        null_count = int(df[col].isna().sum())
        null_pct = round((null_count / total_rows) * 100, 2) if total_rows > 0 else 0.0
        
        is_numeric = pd.api.types.is_numeric_dtype(df[col])
        skew = 0.0
        if is_numeric and total_rows > 2:
            try:
                skew = float(df[col].skew(skipna=True))
            except Exception:
                skew = 0.0

        samples = [str(x) for x in df[col].dropna().unique()[:5]]
        stats[str(col)] = {
            "null_pct": null_pct,
            "null_count": null_count,
            "dtype": str(df[col].dtype),
            "is_numeric": is_numeric,
            "skew": skew,
            "sample_values": samples
        }
    return stats

def fallback_cleaning_strategy(column_stats: Dict[str, Dict[str, Any]]) -> Dict[str, str]:
    """Deterministic rule-based strategy assignment fallback."""
    strategy = {}
    for col, stat in column_stats.items():
        if stat["null_count"] == 0:
            continue
        null_pct = stat["null_pct"]
        is_num = stat["is_numeric"]
        skew = stat.get("skew", 0.0)

        if null_pct > 60.0:
            strategy[col] = "drop_rows"
        elif is_num:
            if abs(skew) > 1.0:
                strategy[col] = "fill_median"
            else:
                strategy[col] = "fill_mean"
        else:
            strategy[col] = "fill_mode"
    return strategy

def apply_cleaning(df: pd.DataFrame, strategy: Dict[str, str], log: List[Dict[str, Any]]) -> pd.DataFrame:
    """
    Executes hand-written pandas data transformations based on LLM strategy labels.
    Never executes LLM-generated code directly.
    """
    df_clean = df.copy()
    for col, action in strategy.items():
        if col not in df_clean.columns:
            continue

        before_nulls = int(df_clean[col].isna().sum())
        if before_nulls == 0 and action != "drop_rows":
            continue

        if action == "fill_mean":
            numeric_col = pd.to_numeric(df_clean[col], errors='coerce')
            val = numeric_col.mean()
            if pd.notna(val):
                df_clean[col] = numeric_col.fillna(val)
                log.append({"column": col, "action": action, "affected_rows": before_nulls, "fill_value": round(float(val), 2)})
        elif action == "fill_median":
            numeric_col = pd.to_numeric(df_clean[col], errors='coerce')
            val = numeric_col.median()
            if pd.notna(val):
                df_clean[col] = numeric_col.fillna(val)
                log.append({"column": col, "action": action, "affected_rows": before_nulls, "fill_value": round(float(val), 2)})
        elif action == "fill_mode":
            mode_series = df_clean[col].mode(dropna=True)
            val = mode_series.iloc[0] if not mode_series.empty else "Unknown"
            df_clean[col] = df_clean[col].fillna(val)
            log.append({"column": col, "action": action, "affected_rows": before_nulls, "fill_value": str(val)})
        elif action == "drop_rows":
            before_rows = len(df_clean)
            df_clean = df_clean.dropna(subset=[col])
            dropped = before_rows - len(df_clean)
            if dropped > 0:
                log.append({"column": col, "action": action, "affected_rows": dropped})
        elif action == "fill_unknown":
            df_clean[col] = df_clean[col].fillna("Unknown")
            log.append({"column": col, "action": action, "affected_rows": before_nulls, "fill_value": "Unknown"})

    # Deduplicate rows as required
    before_dedupe = len(df_clean)
    df_clean = df_clean.drop_duplicates()
    deduped_rows = before_dedupe - len(df_clean)
    if deduped_rows > 0:
        log.append({"column": "ALL_COLUMNS", "action": "drop_duplicates", "affected_rows": deduped_rows})

    return df_clean

def run_clean_agent(df: pd.DataFrame, sheet_type: str, sheet_id: str = None) -> Tuple[pd.DataFrame, List[Dict[str, Any]]]:
    """
    clean node:
    - Inputs: column_stats, sheet_type
    - Model: Gemini 2.5 Flash-Lite -> fallback Groq Llama 3.1 8B
    - Output strategy dict -> applied by hand-written pandas function `apply_cleaning`
    - Returns (cleaned_df, cleaning_log)
    """
    column_stats = compute_column_stats(df)
    cleaning_log: List[Dict[str, Any]] = []

    # Filter columns with missing values or stats worth analyzing
    cols_to_clean = {k: v for k, v in column_stats.items() if v["null_count"] > 0}
    if not cols_to_clean:
        # Check for duplicates anyway
        df_clean = df.drop_duplicates()
        if len(df) != len(df_clean):
            cleaning_log.append({"column": "ALL_COLUMNS", "action": "drop_duplicates", "affected_rows": len(df) - len(df_clean)})
        return df_clean, cleaning_log

    system_prompt = (
        f"You are a data-cleaning strategist for a {sheet_type} spreadsheet. "
        "For each column provided, choose EXACTLY ONE strategy from: fill_mean, fill_median, fill_mode, drop_rows, fill_unknown.\n"
        "Rules:\n"
        "- Numeric column with low skew -> fill_mean\n"
        "- Numeric column with high outlier skew -> fill_median\n"
        "- Categorical column -> fill_mode (or fill_unknown if no clear mode)\n"
        "- If null_pct > 60%, prefer drop_rows for affected rows\n"
        "- Respond ONLY with JSON matching: {\"strategy\": {\"col_name\": \"fill_mean\"|\"fill_median\"|\"fill_mode\"|\"drop_rows\"|\"fill_unknown\"}}"
    )

    user_prompt = f"Sheet Type: {sheet_type}\nColumn Stats: {cols_to_clean}"

    try:
        res = call_model_with_retry("clean", system_prompt, user_prompt, sheet_id=sheet_id, expect_json=True)
        strategy = res.get("strategy", {})
        if not isinstance(strategy, dict):
            strategy = fallback_cleaning_strategy(cols_to_clean)
    except Exception as e:
        print(f"[clean] Model call failed ({e}), using fallback cleaning strategy.")
        strategy = fallback_cleaning_strategy(cols_to_clean)

    cleaned_df = apply_cleaning(df, strategy, cleaning_log)
    return cleaned_df, cleaning_log
