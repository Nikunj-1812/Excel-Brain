import pandas as pd
import numpy as np
from typing import Dict, Any, List
from app.model_router import call_model_with_retry

def fallback_chart_select(df: pd.DataFrame, analysis: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Deterministic rule-based chart selector fallback."""
    charts = []
    num_cols = df.select_dtypes(include=[np.number]).columns.tolist()
    cat_cols = df.select_dtypes(include=['object', 'category']).columns.tolist()
    date_cols = [col for col in df.columns if any(kw in col.lower() for kw in ['date', 'time', 'year', 'month', 'day'])]

    # Rule 1: Time-series + numeric -> line
    if date_cols and num_cols:
        charts.append({
            "type": "line",
            "x": date_cols[0],
            "y": num_cols[0],
            "title": f"{num_cols[0].title()} Over Time ({date_cols[0].title()})"
        })

    # Rule 2: Categorical + numeric -> bar
    if cat_cols and num_cols:
        cat_col = cat_cols[0]
        num_col = num_cols[0]
        unique_cats = df[cat_col].nunique()
        if unique_cats <= 6:
            charts.append({
                "type": "pie",
                "x": cat_col,
                "y": num_col,
                "title": f"{num_col.title()} Distribution by {cat_col.title()}"
            })
        else:
            charts.append({
                "type": "bar",
                "x": cat_col,
                "y": num_col,
                "title": f"{num_col.title()} by {cat_col.title()}"
            })

    # Rule 3: Two correlated numerics -> scatter
    correlations = analysis.get("correlations", [])
    if correlations:
        corr = correlations[0]
        charts.append({
            "type": "scatter",
            "x": corr["col_a"],
            "y": corr["col_b"],
            "title": f"{corr['col_b'].title()} vs {corr['col_a'].title()}"
        })

    # Rule 4: Single numeric distribution -> histogram
    if num_cols and len(charts) < 2:
        num_col = num_cols[-1]
        charts.append({
            "type": "histogram",
            "x": num_col,
            "y": "frequency",
            "title": f"Distribution of {num_col.title()}"
        })

    return charts

def run_chart_select(df: pd.DataFrame, analysis: Dict[str, Any], sheet_id: str = None) -> List[Dict[str, Any]]:
    """
    chart_select node:
    - Input: analysis findings + column dtypes
    - Model: Groq Llama 3.3 70B -> fallback Gemini Flash-Lite
    - Output: list of chart configurations (type, x, y, title)
    """
    dtypes = {str(k): str(v) for k, v in df.dtypes.items()}
    columns = list(df.columns)

    system_prompt = (
        "You are a visualization selector agent. Map analysis findings to 2-4 optimal chart configurations.\n"
        "Rules:\n"
        "- Time-series column present + numeric metric -> line\n"
        "- Categorical column + numeric aggregate -> bar\n"
        "- Single numeric distribution -> histogram\n"
        "- Two correlated numerics -> scatter\n"
        "- Categorical proportions (<= 6 categories) -> pie\n"
        "Respond ONLY with JSON matching: {\"charts\": [{\"type\": \"line\"|\"bar\"|\"histogram\"|\"scatter\"|\"pie\", "
        "\"x\": str, \"y\": str, \"title\": str}]}"
    )

    user_prompt = (
        f"Columns: {columns}\n"
        f"Data types: {dtypes}\n"
        f"Analysis findings:\n{analysis}"
    )

    try:
        res = call_model_with_retry("chart_select", system_prompt, user_prompt, sheet_id=sheet_id, expect_json=True)
        charts = res.get("charts", [])
        valid_charts = []
        for c in charts:
            if isinstance(c, dict) and "type" in c and "x" in c and "y" in c:
                valid_charts.append(c)

        if not valid_charts:
            valid_charts = fallback_chart_select(df, analysis)
        return valid_charts
    except Exception as e:
        print(f"[chart_select] Model call failed ({e}), using fallback chart selection.")
        return fallback_chart_select(df, analysis)
