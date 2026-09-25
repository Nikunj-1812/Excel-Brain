from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel
from typing import Dict, Any, Optional
from app.business_brain import get_business_brain, update_business_brain, add_business_doc
from app.qa_system import answer_business_qa
from app.audit_logger import log_audit_event

router = APIRouter(prefix="/api/business", tags=["Business Brain"])

class BusinessBrainUpdate(BaseModel):
    identity: Optional[str] = None
    brand_voice: Optional[str] = None
    tone: Optional[str] = None
    target_audience: Optional[str] = None
    operating_hours: Optional[str] = None

class AddDocRequest(BaseModel):
    title: str
    content: str

class QARequest(BaseModel):
    question: str

@router.get("/{business_id}/brain")
def get_brain(business_id: str):
    return get_business_brain(business_id)

@router.post("/{business_id}/brain")
def update_brain(business_id: str, updates: BusinessBrainUpdate):
    data = {k: v for k, v in updates.model_dump().items() if v is not None}
    updated = update_business_brain(business_id, data)
    log_audit_event(business_id, "user", "update", "business_brain", "success")
    return updated

@router.post("/{business_id}/docs")
def add_doc(business_id: str, req: AddDocRequest):
    updated = add_business_doc(business_id, req.title, req.content)
    log_audit_event(business_id, "user", "add_document", "business_brain", "success", {"title": req.title})
    return updated

@router.post("/{business_id}/qa")
def ask_question(business_id: str, req: QARequest):
    res = answer_business_qa(business_id, req.question)
    log_audit_event(business_id, "user", "ask_question", "business_qa", "success")
    return res
