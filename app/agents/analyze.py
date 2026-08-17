import pandas as pd
import numpy as np
from typing import Dict, Any, List
from app.model_router import call_model_with_retry

def compute_cleaned_df_summary(df: pd.DataFrame) -> Dict[str, Any]:
    """
    Computes pandas statistical summary before prompting LLM:
    describe(), correlation matrix, top value counts, and z-score outliers.
    """
    num_cols = df.select_dtypes(include=[np.number]).columns.tolist()
    cat_cols = df.select_dtypes(include=['object', 'category']).columns.tolist()

    # 1. describe() summary
    describe_summary = {}
    if num_cols:
        desc = df[num_cols].describe().to_dict()
        describe_summary = {col: {stat: round(val, 2) for stat, val in stats.items()} for col, stats in desc.items()}

    # 2. correlations (|r| >= 0.3)
    correlations_list = []
    if len(num_cols) >= 2:
        corr_matrix = df[num_cols].corr()
        for i in range(len(num_cols)):
            for j in range(i + 1, len(num_cols)):
                col1, col2 = num_cols[i], num_cols[j]
                val = corr_matrix.loc[col1, col2]
                if pd.notna(val) and abs(val) >= 0.3:
                    correlations_list.append({
                        "col_a": col1,
                        "col_b": col2,
                        "coefficient": round(float(val), 2),
                        "interpretation": f"{'Strong' if abs(val) >= 0.7 else 'Moderate'} {'positive' if val > 0 else 'negative'} correlation"
                    })

    # 3. Categorical value counts
    value_counts_summary = {}
    for col in cat_cols[:5]:  # limit to top 5 categorical columns
        top_vc = df[col].value_counts().head(5).to_dict()
        value_counts_summary[col] = {str(k): int(v) for k, v in top_vc.items()}

    # 4. Outliers via z-score (|z| > 3.0)
    outliers_list = []
    for col in num_cols:
        col_std = df[col].std()
        if pd.notna(col_std) and col_std > 0:
            mean = df[col].mean()
            z_scores = (df[col] - mean) / col_std
            outlier_rows = df[abs(z_scores) > 3.0]
            for idx, row in outlier_rows.head(5).iterrows():
                outliers_list.append({
                    "column": col,
                    "row_index": int(idx),
                    "value": round(float(row[col]), 2),
                    "z_score": round(float(z_scores.loc[idx]), 2)
                })

    return {
        "numeric_describe": describe_summary,
        "correlations": correlations_list,
        "categorical_counts": value_counts_summary,
        "outliers": outliers_list,
        "row_count": len(df),
        "columns": list(df.columns)
    }

def fallback_analysis(df_summary: Dict[str, Any], sheet_type: str) -> Dict[str, Any]:
    """Deterministic fallback if analysis LLM fails."""
    trends = [f"Dataset contains {df_summary['row_count']} rows across {len(df_summary['columns'])} columns."]
    for col, counts in df_summary.get("categorical_counts", {}).items():
        if counts:
            top_k = list(counts.keys())[0]
            trends.append(f"Most frequent category for '{col}' is '{top_k}' with {counts[top_k]} occurrences.")

    return {
        "trends": trends,
        "outliers": df_summary.get("outliers", [])[:5],
        "correlations": df_summary.get("correlations", []),
        "top_performers": [],
        "bottom_performers": []
    }

def run_analyze_agent(df: pd.DataFrame, sheet_type: str, sheet_id: str = None) -> Dict[str, Any]:
    """
    analyze node:
    - Input: cleaned_df_summary, sheet_type
    - Model: Gemini 2.5 Flash -> fallback Groq Llama 3.3 70B
    - Output: {trends, outliers, correlations, top_performers, bottom_performers}
    """
    df_summary = compute_cleaned_df_summary(df)

    system_prompt = (
        f"You are a data analyst specializing in {sheet_type} data. "
        "Given the statistical summary below, identify:\n"
        "1. Notable trends (specific numbers, distributions)\n"
        "2. Outliers (column and value)\n"
        "3. Meaningful correlations (ignore weak ones under |0.3|)\n"
        "4. Top and bottom performers if the data supports ranking\n"
        "Be specific with numbers provided in the summary. Do NOT invent data not present in the summary.\n"
        "Respond ONLY with JSON matching: {\"trends\": [str], \"outliers\": [{\"column\": str, \"value\": float}], "
        "\"correlations\": [{\"col_a\": str, \"col_b\": str, \"coefficient\": float, \"interpretation\": str}], "
        "\"top_performers\": [{\"name\": str, \"metric\": str, \"value\": float}], "
        "\"bottom_performers\": [{\"name\": str, \"metric\": str, \"value\": float}]}"
    )

    user_prompt = f"Sheet Type: {sheet_type}\nStatistical Summary:\n{df_summary}"

    try:
        res = call_model_with_retry("analyze", system_prompt, user_prompt, sheet_id=sheet_id, expect_json=True)
        return {
            "trends": res.get("trends", []),
            "outliers": res.get("outliers", df_summary["outliers"]),
            "correlations": res.get("correlations", df_summary["correlations"]),
            "top_performers": res.get("top_performers", []),
            "bottom_performers": res.get("bottom_performers", [])
        }
    except Exception as e:
        print(f"[analyze] Model call failed ({e}), using fallback analysis.")
        return fallback_analysis(df_summary, sheet_type)
