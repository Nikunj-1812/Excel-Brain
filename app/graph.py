import os
import io
import pandas as pd
from typing import TypedDict, Optional, List, Dict, Any
from langgraph.graph import StateGraph, END

from app.database import (
    download_storage_file,
    upload_storage_file,
    update_sheet_record,
    add_cleaning_logs,
    save_insight_record
)
from app.agents.detect_type import run_detect_type
from app.agents.clean import run_clean_agent
from app.agents.clean_report import run_clean_report
from app.agents.analyze import run_analyze_agent
from app.agents.chart_select import run_chart_select
from app.agents.insight_gen import run_insight_gen
from app.agents.error_handler import run_error_handler

class SheetState(TypedDict):
    sheet_id: str
    raw_df_ref: str
    sheet_type: Optional[str]
    cleaning_log: List[Dict[str, Any]]
    cleaned_df_ref: Optional[str]
    analysis: Optional[Dict[str, Any]]
    charts: Optional[List[Dict[str, Any]]]
    insights: Optional[str]
    chat_history: List[Dict[str, Any]]
    attempt_count: int
    error: Optional[str]

# Global cache of loaded DataFrames for in-memory graph execution
_df_cache: Dict[str, pd.DataFrame] = {}

def get_dataframe_from_ref(ref_path: str, bucket: str = "raw-sheets") -> pd.DataFrame:
    """Helper to load a pandas DataFrame from file path or storage reference."""
    if ref_path in _df_cache:
        return _df_cache[ref_path].copy()
    
    if os.path.exists(ref_path):
        if ref_path.endswith(".csv"):
            df = pd.read_csv(ref_path)
        else:
            df = pd.read_excel(ref_path)
        _df_cache[ref_path] = df
        return df.copy()

    file_bytes = download_storage_file(bucket, ref_path)
    buffer = io.BytesIO(file_bytes)
    if ref_path.endswith(".csv"):
        df = pd.read_csv(buffer)
    else:
        df = pd.read_excel(buffer)
    _df_cache[ref_path] = df
    return df.copy()

def save_dataframe_to_ref(df: pd.DataFrame, ref_path: str, bucket: str = "cleaned-sheets") -> str:
    """Helper to save a pandas DataFrame to storage reference."""
    _df_cache[ref_path] = df.copy()
    buffer = io.BytesIO()
    if ref_path.endswith(".csv"):
        df.to_csv(buffer, index=False)
    else:
        df.to_excel(buffer, index=False)
    content = buffer.getvalue()
    upload_storage_file(bucket, ref_path, content)
    return ref_path

# ── LANGGRAPH NODES ──────────────────────────────────────────────

def detect_type_node(state: SheetState) -> SheetState:
    sheet_id = state.get("sheet_id")
    update_sheet_record(sheet_id, status="cleaning")
    try:
        df = get_dataframe_from_ref(state["raw_df_ref"], bucket="raw-sheets")
        res = run_detect_type(df, sheet_id=sheet_id)
        state["sheet_type"] = res["sheet_type"]
        update_sheet_record(sheet_id, sheet_type=res["sheet_type"])
    except Exception as e:
        state["error"] = f"detect_type failed: {e}"
        state["sheet_type"] = "generic"
    return state

def clean_node(state: SheetState) -> SheetState:
    sheet_id = state.get("sheet_id")
    try:
        df = get_dataframe_from_ref(state["raw_df_ref"], bucket="raw-sheets")
        cleaned_df, logs = run_clean_agent(df, state.get("sheet_type", "generic"), sheet_id=sheet_id)
        
        cleaned_ref = f"cleaned_{sheet_id}.csv"
        save_dataframe_to_ref(cleaned_df, cleaned_ref, bucket="cleaned-sheets")
        
        state["cleaned_df_ref"] = cleaned_ref
        state["cleaning_log"] = logs
        add_cleaning_logs(sheet_id, logs)
        update_sheet_record(sheet_id, cleaned_storage_path=cleaned_ref)
    except Exception as e:
        state["error"] = f"clean failed: {e}"
    return state

def clean_report_node(state: SheetState) -> SheetState:
    # Pure Python, no LLM call
    logs = state.get("cleaning_log", [])
    report = run_clean_report(logs)
    # Store report summary in state
    state["analysis"] = {"clean_report": report}
    return state

def analyze_node(state: SheetState) -> SheetState:
    sheet_id = state.get("sheet_id")
    update_sheet_record(sheet_id, status="analyzing")
    try:
        cleaned_ref = state.get("cleaned_df_ref") or state["raw_df_ref"]
        bucket = "cleaned-sheets" if state.get("cleaned_df_ref") else "raw-sheets"
        df = get_dataframe_from_ref(cleaned_ref, bucket=bucket)
        
        analysis_res = run_analyze_agent(df, state.get("sheet_type", "generic"), sheet_id=sheet_id)
        
        # Merge clean report into analysis dict
        clean_rep = state.get("analysis", {}).get("clean_report") if isinstance(state.get("analysis"), dict) else None
        if clean_rep:
            analysis_res["clean_report"] = clean_rep
            
        state["analysis"] = analysis_res
    except Exception as e:
        state["error"] = f"analyze failed: {e}"
    return state

def chart_select_node(state: SheetState) -> SheetState:
    sheet_id = state.get("sheet_id")
    try:
        cleaned_ref = state.get("cleaned_df_ref") or state["raw_df_ref"]
        bucket = "cleaned-sheets" if state.get("cleaned_df_ref") else "raw-sheets"
        df = get_dataframe_from_ref(cleaned_ref, bucket=bucket)
        
        charts = run_chart_select(df, state.get("analysis", {}), sheet_id=sheet_id)
        state["charts"] = charts
    except Exception as e:
        state["error"] = f"chart_select failed: {e}"
        state["charts"] = []
    return state

def insight_gen_node(state: SheetState) -> SheetState:
    sheet_id = state.get("sheet_id")
    try:
        insights_str = run_insight_gen(
            state.get("analysis", {}),
            state.get("charts", []),
            state.get("sheet_type", "generic"),
            sheet_id=sheet_id
        )
        state["insights"] = insights_str
        save_insight_record(sheet_id, insights_str, state.get("charts", []), state.get("analysis", {}))
        update_sheet_record(sheet_id, status="ready")
    except Exception as e:
        state["error"] = f"insight_gen failed: {e}"
        update_sheet_record(sheet_id, status="error", error_message=str(e))
    return state

def error_handler_node(state: SheetState) -> SheetState:
    state = run_error_handler(state)
    sheet_id = state.get("sheet_id")
    if state.get("attempt_count", 0) >= 5:
        update_sheet_record(sheet_id, status="error", error_message=state.get("error"))
    return state

# ── GRAPH CONSTRUCTION ───────────────────────────────────────────

def build_sheet_brain_graph():
    builder = StateGraph(SheetState)

    builder.add_node("detect_type", detect_type_node)
    builder.add_node("clean", clean_node)
    builder.add_node("clean_report", clean_report_node)
    builder.add_node("analyze", analyze_node)
    builder.add_node("chart_select", chart_select_node)
    builder.add_node("insight_gen", insight_gen_node)
    builder.add_node("error_handler", error_handler_node)

    builder.set_entry_point("detect_type")

    builder.add_conditional_edges(
        "detect_type",
        lambda s: "error_handler" if s.get("error") else "clean",
    )
    builder.add_edge("clean", "clean_report")
    builder.add_edge("clean_report", "analyze")
    builder.add_conditional_edges(
        "analyze",
        lambda s: "error_handler" if s.get("error") else "chart_select",
    )
    builder.add_edge("chart_select", "insight_gen")
    builder.add_edge("insight_gen", END)

    builder.add_conditional_edges(
        "error_handler",
        lambda s: END if s.get("attempt_count", 0) >= 5 else "clean",
    )

    return builder.compile()

sheet_brain_graph = build_sheet_brain_graph()

def run_pipeline_for_sheet(sheet_id: str, raw_storage_path: str) -> SheetState:
    """Run full agent pipeline for a sheet."""
    initial_state: SheetState = {
        "sheet_id": sheet_id,
        "raw_df_ref": raw_storage_path,
        "sheet_type": None,
        "cleaning_log": [],
        "cleaned_df_ref": None,
        "analysis": None,
        "charts": None,
        "insights": None,
        "chat_history": [],
        "attempt_count": 0,
        "error": None
    }
    final_state = sheet_brain_graph.invoke(initial_state)
    return final_state
