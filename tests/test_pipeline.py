import pytest
import os
import pandas as pd
import numpy as np
from app.agents.detect_type import detect_type_fallback, run_detect_type
from app.agents.clean import compute_column_stats, apply_cleaning, run_clean_agent
from app.agents.clean_report import run_clean_report
from app.agents.analyze import compute_cleaned_df_summary, run_analyze_agent
from app.agents.chart_select import fallback_chart_select, run_chart_select
from app.agents.insight_gen import fallback_insight_gen
from app.graph import run_pipeline_for_sheet

def test_detect_type_keyword_fallback():
    cols_sales = ["Order_ID", "Product", "Revenue", "Region"]
    res_sales = detect_type_fallback(cols_sales)
    assert res_sales["sheet_type"] == "sales"

    cols_student = ["Roll_No", "Marks", "Attendance", "Grade"]
    res_student = detect_type_fallback(cols_student)
    assert res_student["sheet_type"] == "student"

    cols_generic = ["Col_A", "Col_B", "Col_C"]
    res_generic = detect_type_fallback(cols_generic)
    assert res_generic["sheet_type"] == "generic"

def test_cleaning_agent_execution():
    df = pd.DataFrame({
        "revenue": [100.0, np.nan, 300.0, 400.0, 500.0],
        "category": ["A", "B", np.nan, "A", "A"]
    })
    stats = compute_column_stats(df)
    assert stats["revenue"]["null_count"] == 1
    assert stats["category"]["null_count"] == 1

    log = []
    strategy = {"revenue": "fill_mean", "category": "fill_mode"}
    cleaned_df = apply_cleaning(df, strategy, log)
    assert cleaned_df["revenue"].isna().sum() == 0
    assert cleaned_df["category"].isna().sum() == 0
    assert len(log) == 2

def test_clean_report_deterministic():
    log = [
        {"column": "revenue", "action": "fill_mean", "affected_rows": 5, "fill_value": 250.0},
        {"column": "category", "action": "fill_mode", "affected_rows": 2, "fill_value": "Sales"}
    ]
    report = run_clean_report(log)
    assert "2 columns cleaned" in report["summary"]
    assert len(report["per_column"]) == 2
    assert report["undo_payload"]["log_count"] == 2

def test_analysis_summary_precomputation():
    df = pd.DataFrame({
        "sales": [10, 20, 30, 40, 50, 1000],  # 1000 is outlier
        "marketing": [1, 2, 3, 4, 5, 6]
    })
    summary = compute_cleaned_df_summary(df)
    assert "numeric_describe" in summary
    assert "correlations" in summary
    assert len(summary["correlations"]) >= 1

def test_chart_select_rules():
    df = pd.DataFrame({
        "Date": ["2026-01-01", "2026-01-02"],
        "Revenue": [100, 200],
        "Region": ["North", "South"]
    })
    analysis = {"correlations": []}
    charts = fallback_chart_select(df, analysis)
    assert len(charts) >= 1
    assert any(c["type"] == "line" for c in charts)

def test_full_pipeline_sample_files():
    sample_path = "sample_sales.xlsx"
    if os.path.exists(sample_path):
        state = run_pipeline_for_sheet("test_sheet_123", sample_path)
        assert state["sheet_type"] in ["sales", "generic"]
        assert state["cleaned_df_ref"] is not None
        assert state["analysis"] is not None
        assert state["insights"] is not None
