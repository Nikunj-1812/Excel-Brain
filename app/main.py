import uuid
import io
import pandas as pd
from typing import Dict, Any, List, Optional
from fastapi import FastAPI, File, UploadFile, BackgroundTasks, HTTPException, Path, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response, JSONResponse
from pydantic import BaseModel

from app.config import settings
from app.database import (
    create_sheet_record,
    update_sheet_record,
    get_sheet_record,
    upload_storage_file,
    download_storage_file,
    get_signed_url,
    get_cleaning_logs,
    get_insight_record,
    add_chat_message,
    get_chat_history
)
from app.graph import run_pipeline_for_sheet, get_dataframe_from_ref, save_dataframe_to_ref
from app.agents.qa_agent import run_qa_agent
from app.agents.clean_report import run_clean_report

from app.api.business_api import router as business_router
from app.api.content_api import router as content_router
from app.api.whatsapp_api import router as whatsapp_router
from app.api.email_api import router as email_router
from app.api.analytics_api import router as analytics_router
from app.api.system_api import router as system_router

app = FastAPI(
    title="Business AI Operating System API",
    description="Multi-tenant Business AI backend microservice with ExcelBrain, Business Brain, WhatsApp, Email, Social Media, and Governance",
    version="2.0.0"
)

# CORS middleware for Next.js frontend integration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount Business OS routers
app.include_router(business_router)
app.include_router(content_router)
app.include_router(whatsapp_router)
app.include_router(email_router)
app.include_router(analytics_router)
app.include_router(system_router)


class ChatRequest(BaseModel):
    question: str

class UndoRequest(BaseModel):
    sheet_id: str
    log_id: Optional[str] = None

@app.get("/health")
def health_check():
    return {"status": "ok", "service": "Sheet Brain Backend"}

@app.post("/upload")
async def upload_sheet(background_tasks: BackgroundTasks, file: UploadFile = File(...)):
    """
    POST /upload:
    Uploads .xlsx/.csv file, creates database record, and launches agent pipeline in background.
    """
    if not (file.filename.endswith(".csv") or file.filename.endswith(".xlsx") or file.filename.endswith(".xls")):
        raise HTTPException(status_code=400, detail="Invalid file type. Only .csv and .xlsx files are supported.")

    sheet_id = str(uuid.uuid4())
    ext = ".csv" if file.filename.endswith(".csv") else ".xlsx"
    raw_storage_path = f"raw_{sheet_id}{ext}"

    content = await file.read()
    upload_storage_file("raw-sheets", raw_storage_path, content)

    sheet_record = create_sheet_record(sheet_id, file.filename, raw_storage_path, status="uploaded")

    # Launch pipeline as background task
    background_tasks.add_task(run_pipeline_for_sheet, sheet_id, raw_storage_path)

    return {
        "sheet_id": sheet_id,
        "filename": file.filename,
        "status": "uploaded",
        "message": "File uploaded successfully. Analysis pipeline initiated."
    }

@app.get("/status/{sheet_id}")
def get_status(sheet_id: str):
    """
    GET /status/{sheet_id}:
    Returns processing status (uploaded | cleaning | analyzing | ready | error).
    """
    record = get_sheet_record(sheet_id)
    if not record:
        raise HTTPException(status_code=404, detail="Sheet not found")

    return {
        "sheet_id": sheet_id,
        "filename": record.get("filename"),
        "status": record.get("status", "uploaded"),
        "sheet_type": record.get("sheet_type"),
        "error_message": record.get("error_message")
    }

@app.get("/dashboard/{sheet_id}")
def get_dashboard(sheet_id: str):
    """
    GET /dashboard/{sheet_id}:
    Returns full analysis dashboard payload including insights, charts, cleaning report, and data preview.
    """
    record = get_sheet_record(sheet_id)
    if not record:
        raise HTTPException(status_code=404, detail="Sheet not found")

    logs = get_cleaning_logs(sheet_id)
    insight_record = get_insight_record(sheet_id)

    # Load cleaned or raw dataframe preview
    cleaned_path = record.get("cleaned_storage_path")
    raw_path = record.get("raw_storage_path")
    active_path = cleaned_path or raw_path
    bucket = "cleaned-sheets" if cleaned_path else "raw-sheets"

    preview_rows = []
    columns = []
    dtypes = {}

    if active_path:
        try:
            df = get_dataframe_from_ref(active_path, bucket=bucket)
            columns = list(df.columns)
            dtypes = {str(k): str(v) for k, v in df.dtypes.items()}
            # Convert first 50 rows for preview
            sample_df = df.head(50)
            preview_rows = sample_df.to_dict(orient="records")
            preview_rows = [{str(k): (str(v) if pd.notna(v) else None) for k, v in r.items()} for r in preview_rows]
        except Exception as e:
            print(f"[Dashboard Error] Loading df preview failed: {e}")

    cleaning_report = run_clean_report(logs)

    raw_url = get_signed_url("raw-sheets", raw_path) if raw_path else ""
    cleaned_url = get_signed_url("cleaned-sheets", cleaned_path) if cleaned_path else ""

    summary_text = insight_record.get("summary", "") if insight_record else ""
    chart_configs = insight_record.get("chart_configs", []) if insight_record else []
    analysis_data = insight_record.get("analysis_data", {}) if insight_record else {}

    return {
        "sheet": record,
        "cleaning_report": cleaning_report,
        "cleaning_logs": logs,
        "analysis": analysis_data,
        "charts": chart_configs,
        "insights": summary_text,
        "preview": preview_rows,
        "columns": columns,
        "dtypes": dtypes,
        "raw_url": raw_url,
        "cleaned_url": cleaned_url
    }

@app.post("/chat/{sheet_id}")
def chat_with_sheet(sheet_id: str, request: ChatRequest):
    """
    POST /chat/{sheet_id}:
    Executes Q&A agent for follow-up natural-language questions.
    """
    record = get_sheet_record(sheet_id)
    if not record:
        raise HTTPException(status_code=404, detail="Sheet not found")

    cleaned_path = record.get("cleaned_storage_path") or record.get("raw_storage_path")
    bucket = "cleaned-sheets" if record.get("cleaned_storage_path") else "raw-sheets"

    if not cleaned_path:
        raise HTTPException(status_code=400, detail="Sheet file reference is missing.")

    df = get_dataframe_from_ref(cleaned_path, bucket=bucket)
    history = get_chat_history(sheet_id)

    # Record user message
    add_chat_message(sheet_id, role="user", content=request.question)

    # Run Q&A agent
    qa_response = run_qa_agent(
        question=request.question,
        df=df,
        chat_history=history,
        sheet_id=sheet_id
    )

    # Record assistant message
    add_chat_message(
        sheet_id,
        role="assistant",
        content=qa_response["answer"],
        generated_code=qa_response["generated_code"],
        result_data=qa_response["result"]
    )

    updated_history = get_chat_history(sheet_id)

    return {
        "question": request.question,
        "generated_code": qa_response["generated_code"],
        "result": qa_response["result"],
        "answer": qa_response["answer"],
        "chat_history": updated_history
    }

@app.post("/undo/{log_id}")
def undo_cleaning_action(log_id: str, undo_req: Optional[UndoRequest] = None):
    """
    POST /undo/{log_id}:
    Reverts a cleaning action or restores raw file reference.
    """
    sheet_id = undo_req.sheet_id if undo_req else None
    if not sheet_id:
        # Try finding sheet_id from log_id
        logs = get_cleaning_logs(log_id)
        if logs:
            sheet_id = logs[0].get("sheet_id")

    if not sheet_id:
        raise HTTPException(status_code=404, detail="Log entry or sheet ID not found.")

    record = get_sheet_record(sheet_id)
    if not record:
        raise HTTPException(status_code=404, detail="Sheet not found.")

    # Revert to raw dataset by removing cleaned_storage_path
    update_sheet_record(sheet_id, cleaned_storage_path=None)
    
    return {
        "message": f"Successfully reverted cleaning action {log_id}. Sheet restored to raw state.",
        "sheet_id": sheet_id,
        "status": "ready"
    }

@app.get("/api/files/{bucket}/{file_path:path}")
def serve_local_file(bucket: str, file_path: str):
    """Fallback endpoint to serve files from local storage if Supabase is offline."""
    try:
        content = download_storage_file(bucket, file_path)
        media_type = "text/csv" if file_path.endswith(".csv") else "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        return Response(content=content, media_type=media_type)
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="File not found in local storage.")
