import sys
import threading
import queue
import pandas as pd
import numpy as np
import RestrictedPython
from typing import Any, Dict, List, Optional
from RestrictedPython import compile_restricted, safe_globals, utility_builtins
from app.config import settings

class SandboxExecutionError(Exception):
    """Raised when restricted execution fails, times out, or violates security rules."""
    pass

def _run_restricted_code(code_str: str, df: pd.DataFrame, out_queue: queue.Queue):
    """Execution target for worker thread."""
    try:
        # Compile code under RestrictedPython rules
        byte_code = compile_restricted(code_str, filename="<qa_agent>", mode="exec")

        # Prepare safe_globals
        restricted_globals = safe_globals.copy()
        restricted_globals.update(utility_builtins)
        
        # Provide RestrictedPython AST execution helpers
        restricted_globals.update({
            "_getitem_": lambda ob, index: ob[index],
            "_getiter_": lambda ob: iter(ob),
            "_write_": lambda ob: ob,
            "_getattr_": getattr,
            "_inplacevar_": lambda op, target, operand: target,
            "df": df,
            "pd": pd,
            "np": np,
            "result": None,
            "__builtins__": {
                **safe_globals.get("__builtins__", {}),
                "len": len,
                "range": range,
                "list": list,
                "dict": dict,
                "set": set,
                "tuple": tuple,
                "str": str,
                "int": int,
                "float": float,
                "bool": bool,
                "sum": sum,
                "min": min,
                "max": max,
                "abs": abs,
                "round": round,
                "sorted": sorted,
                "isinstance": isinstance,
                "type": type,
            }
        })

        # Local scope dictionary
        local_vars = {}

        exec(byte_code, restricted_globals, local_vars)

        # Retrieve result from local_vars or restricted_globals
        raw_result = local_vars.get("result", restricted_globals.get("result"))
        out_queue.put(("success", raw_result))

    except Exception as e:
        out_queue.put(("error", str(e)))

def run_qa_code(code_str: str, df: pd.DataFrame, timeout_seconds: int = None) -> Any:
    """
    Executes LLM-generated pandas code inside a RestrictedPython sandbox.
    Enforces timeout and caps result size.
    """
    if timeout_seconds is None:
        timeout_seconds = settings.QA_EXECUTION_TIMEOUT_SECONDS

    out_queue = queue.Queue()
    thread = threading.Thread(target=_run_restricted_code, args=(code_str, df.copy(), out_queue))
    thread.daemon = True
    thread.start()

    thread.join(timeout=timeout_seconds)
    if thread.is_alive():
        raise SandboxExecutionError(f"Q&A code execution timed out after {timeout_seconds} seconds.")

    if out_queue.empty():
        raise SandboxExecutionError("Execution completed without producing a result state.")

    status, payload = out_queue.get()
    if status == "error":
        raise SandboxExecutionError(f"Sandbox execution error: {payload}")

    return cap_and_format_result(payload)

def cap_and_format_result(result: Any) -> Any:
    """
    Cap result data size to max rows/cols and format as JSON-serializable structure.
    """
    max_rows = settings.QA_MAX_RESULT_ROWS  # 200
    max_cols = settings.QA_MAX_RESULT_COLS  # 50

    if isinstance(result, pd.DataFrame):
        df_capped = result.iloc[:max_rows, :max_cols]
        return {
            "type": "dataframe",
            "shape": [int(s) for s in result.shape],
            "data": json_safe(df_capped.to_dict(orient="records"))
        }
    elif isinstance(result, pd.Series):
        s_capped = result.head(max_rows)
        return {
            "type": "series",
            "length": len(result),
            "data": json_safe(s_capped.to_dict())
        }
    elif isinstance(result, (np.integer, np.floating)):
        return result.item()
    elif isinstance(result, np.ndarray):
        return json_safe(result[:max_rows].tolist())
    else:
        return json_safe(result)

def json_safe(obj: Any) -> Any:
    """Helper to convert pandas/numpy data structures to standard Python objects."""
    if isinstance(obj, dict):
        return {str(k): json_safe(v) for k, v in obj.items()}
    elif isinstance(obj, list):
        return [json_safe(x) for x in obj]
    elif isinstance(obj, (np.integer, np.int64, np.int32)):
        return int(obj)
    elif isinstance(obj, (np.floating, np.float64, np.float32)):
        return float(obj)
    elif pd.isna(obj):
        return None
    elif isinstance(obj, pd.Timestamp):
        return obj.isoformat()
    return obj
