import os
import uuid
import json
from typing import Dict, Any, List, Optional
from pathlib import Path
from supabase import create_client, Client
from app.config import settings

# Local storage fallback directory
LOCAL_STORAGE_DIR = Path("local_storage")
LOCAL_STORAGE_DIR.mkdir(exist_ok=True)
(LOCAL_STORAGE_DIR / "raw-sheets").mkdir(exist_ok=True)
(LOCAL_STORAGE_DIR / "cleaned-sheets").mkdir(exist_ok=True)

# In-memory database fallback for local dev/testing without Supabase
_in_memory_db = {
    "sheets": {},
    "cleaning_logs": {},
    "insights": {},
    "chat_messages": {},
    "model_call_logs": []
}

def get_supabase_client() -> Optional[Client]:
    """Return Supabase client if configured, else None."""
    if settings.SUPABASE_URL and settings.SUPABASE_SERVICE_ROLE_KEY:
        try:
            return create_client(settings.SUPABASE_URL, settings.SUPABASE_SERVICE_ROLE_KEY)
        except Exception as e:
            print(f"[Database] Warning: Failed to connect to Supabase: {e}")
            return None
    return None

# ── STORAGE OPERATIONS ───────────────────────────────────────────

def upload_storage_file(bucket: str, file_path: str, content: bytes) -> str:
    """Upload a file to Supabase storage, with local filesystem fallback."""
    client = get_supabase_client()
    if client:
        try:
            # Overwrite if exists
            client.storage.from_(bucket).upload(
                file_path, content, file_options={"upsert": "true"}
            )
            return file_path
        except Exception as e:
            print(f"[Storage] Supabase upload failed ({e}), using local storage fallback.")

    # Local fallback
    target_dir = LOCAL_STORAGE_DIR / bucket / Path(file_path).parent
    target_dir.mkdir(parents=True, exist_ok=True)
    target_path = LOCAL_STORAGE_DIR / bucket / file_path
    with open(target_path, "wb") as f:
        f.write(content)
    return file_path

def download_storage_file(bucket: str, file_path: str) -> bytes:
    """Download file bytes from Supabase storage or local filesystem fallback."""
    client = get_supabase_client()
    if client:
        try:
            res = client.storage.from_(bucket).download(file_path)
            if res:
                return res
        except Exception as e:
            print(f"[Storage] Supabase download failed ({e}), checking local storage.")

    # Local fallback
    target_path = LOCAL_STORAGE_DIR / bucket / file_path
    if target_path.exists():
        with open(target_path, "rb") as f:
            return f.read()
    raise FileNotFoundError(f"File not found in storage bucket '{bucket}': {file_path}")

def get_signed_url(bucket: str, file_path: str, expires_in: int = 3600) -> str:
    """Get signed URL for private bucket file."""
    client = get_supabase_client()
    if client:
        try:
            res = client.storage.from_(bucket).create_signed_url(file_path, expires_in)
            if isinstance(res, dict) and "signedURL" in res:
                return res["signedURL"]
            elif hasattr(res, "signed_url"):
                return res.signed_url
        except Exception as e:
            print(f"[Storage] Signed URL creation failed ({e}). Returning local link.")

    return f"/api/files/{bucket}/{file_path}"

# ── DATABASE OPERATIONS ──────────────────────────────────────────

def create_sheet_record(sheet_id: str, filename: str, raw_storage_path: str, status: str = "uploaded") -> Dict[str, Any]:
    """Create a new sheet record in DB."""
    data = {
        "id": sheet_id,
        "filename": filename,
        "raw_storage_path": raw_storage_path,
        "status": status,
        "created_at": "now()"
    }
    client = get_supabase_client()
    if client:
        try:
            res = client.table("sheets").insert({
                "id": sheet_id,
                "filename": filename,
                "raw_storage_path": raw_storage_path,
                "status": status
            }).execute()
            if res.data:
                return res.data[0]
        except Exception as e:
            print(f"[DB Error] create_sheet_record failed: {e}")

    _in_memory_db["sheets"][sheet_id] = data
    _in_memory_db["cleaning_logs"][sheet_id] = []
    _in_memory_db["chat_messages"][sheet_id] = []
    return data

def update_sheet_record(sheet_id: str, **kwargs) -> Dict[str, Any]:
    """Update fields of a sheet record."""
    client = get_supabase_client()
    if client:
        try:
            res = client.table("sheets").update(kwargs).eq("id", sheet_id).execute()
            if res.data:
                return res.data[0]
        except Exception as e:
            print(f"[DB Error] update_sheet_record failed: {e}")

    sheet = _in_memory_db["sheets"].get(sheet_id, {"id": sheet_id})
    sheet.update(kwargs)
    _in_memory_db["sheets"][sheet_id] = sheet
    return sheet

def get_sheet_record(sheet_id: str) -> Optional[Dict[str, Any]]:
    """Retrieve sheet record by ID."""
    client = get_supabase_client()
    if client:
        try:
            res = client.table("sheets").select("*").eq("id", sheet_id).execute()
            if res.data:
                return res.data[0]
        except Exception as e:
            print(f"[DB Error] get_sheet_record failed: {e}")

    return _in_memory_db["sheets"].get(sheet_id)

def add_cleaning_logs(sheet_id: str, logs: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Save cleaning log entries to DB."""
    records = []
    for log in logs:
        rec = {
            "id": str(uuid.uuid4()),
            "sheet_id": sheet_id,
            "column_name": log.get("column"),
            "action": log.get("action"),
            "affected_rows": log.get("affected_rows", 0),
            "before_value": str(log.get("before_value", "")) if "before_value" in log else None,
            "after_value": str(log.get("after_value", "")) if "after_value" in log else None
        }
        records.append(rec)

    client = get_supabase_client()
    if client and records:
        try:
            client.table("cleaning_logs").insert(records).execute()
        except Exception as e:
            print(f"[DB Error] add_cleaning_logs failed: {e}")

    _in_memory_db["cleaning_logs"].setdefault(sheet_id, []).extend(records)
    return records

def get_cleaning_logs(sheet_id: str) -> List[Dict[str, Any]]:
    """Get all cleaning log entries for a sheet."""
    client = get_supabase_client()
    if client:
        try:
            res = client.table("cleaning_logs").select("*").eq("sheet_id", sheet_id).execute()
            if res.data:
                return res.data
        except Exception as e:
            print(f"[DB Error] get_cleaning_logs failed: {e}")

    return _in_memory_db["cleaning_logs"].get(sheet_id, [])

def save_insight_record(sheet_id: str, summary: str, chart_configs: List[Dict[str, Any]], analysis_data: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """Save insights and chart configs to DB."""
    rec = {
        "id": str(uuid.uuid4()),
        "sheet_id": sheet_id,
        "summary": summary,
        "chart_configs": chart_configs,
        "analysis_data": analysis_data or {}
    }
    client = get_supabase_client()
    if client:
        try:
            client.table("insights").insert({
                "sheet_id": sheet_id,
                "summary": summary,
                "chart_configs": chart_configs,
                "analysis_data": analysis_data
            }).execute()
        except Exception as e:
            print(f"[DB Error] save_insight_record failed: {e}")

    _in_memory_db["insights"][sheet_id] = rec
    return rec

def get_insight_record(sheet_id: str) -> Optional[Dict[str, Any]]:
    """Retrieve insight record by sheet_id."""
    client = get_supabase_client()
    if client:
        try:
            res = client.table("insights").select("*").eq("sheet_id", sheet_id).execute()
            if res.data:
                return res.data[0]
        except Exception as e:
            print(f"[DB Error] get_insight_record failed: {e}")

    return _in_memory_db["insights"].get(sheet_id)

def add_chat_message(sheet_id: str, role: str, content: str, generated_code: Optional[str] = None, result_data: Optional[Any] = None) -> Dict[str, Any]:
    """Record a chat message in DB."""
    rec = {
        "id": str(uuid.uuid4()),
        "sheet_id": sheet_id,
        "role": role,
        "content": content,
        "generated_code": generated_code,
        "result_data": result_data
    }
    client = get_supabase_client()
    if client:
        try:
            client.table("chat_messages").insert({
                "sheet_id": sheet_id,
                "role": role,
                "content": content,
                "generated_code": generated_code,
                "result_data": result_data
            }).execute()
        except Exception as e:
            print(f"[DB Error] add_chat_message failed: {e}")

    _in_memory_db["chat_messages"].setdefault(sheet_id, []).append(rec)
    return rec

def get_chat_history(sheet_id: str) -> List[Dict[str, Any]]:
    """Retrieve chat history for a sheet."""
    client = get_supabase_client()
    if client:
        try:
            res = client.table("chat_messages").select("*").eq("sheet_id", sheet_id).order("created_at").execute()
            if res.data:
                return res.data
        except Exception as e:
            print(f"[DB Error] get_chat_history failed: {e}")

    return _in_memory_db["chat_messages"].get(sheet_id, [])

def log_model_call(sheet_id: Optional[str], task: str, model_used: str, attempt_number: int, status: str, error_message: Optional[str] = None):
    """Log an LLM invocation attempt to model_call_logs table."""
    rec = {
        "id": str(uuid.uuid4()),
        "sheet_id": sheet_id,
        "task": task,
        "model_used": model_used,
        "attempt_number": attempt_number,
        "status": status,
        "error_message": error_message
    }
    client = get_supabase_client()
    if client:
        try:
            client.table("model_call_logs").insert({
                "sheet_id": sheet_id,
                "task": task,
                "model_used": model_used,
                "attempt_number": attempt_number,
                "status": status,
                "error_message": error_message
            }).execute()
        except Exception as e:
            print(f"[DB Error] log_model_call failed: {e}")

    _in_memory_db["model_call_logs"].append(rec)
