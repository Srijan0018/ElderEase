"""One-off document scan (not stored) for the camera/upload action."""

from __future__ import annotations

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile

from app.api.deps import get_current_user
from app.core.config import settings
from app.db.store import Store, get_store
from app.schemas.documents import OcrResponse
from app.services import ocr_service

router = APIRouter(prefix="/ocr", tags=["ocr"])

ALLOWED = {"image/jpeg", "image/jpg", "image/png", "image/webp", "application/pdf"}


@router.post("/extract", response_model=OcrResponse)
async def extract(
    file: UploadFile = File(...),
    language: str = Form("auto", pattern="^(auto|kn|en|hi)$"),
    doc_type: str = Form("auto"),
    user: dict = Depends(get_current_user),
    store: Store = Depends(get_store),
) -> OcrResponse:
    mime_type = (file.content_type or "").split(";")[0].strip().lower()
    if mime_type not in ALLOWED:
        raise HTTPException(status_code=415, detail="Please upload a JPG, PNG, WEBP image or a PDF file.")
    max_bytes = settings.max_upload_mb * 1024 * 1024
    content = await file.read(max_bytes + 1)
    await file.close()
    if len(content) > max_bytes:
        raise HTTPException(
            status_code=413,
            detail=f"The file is larger than the {settings.max_upload_mb} MB limit.",
        )
    response = await ocr_service.extract_document(content=content, mime_type=mime_type, language=language)
    store.add_activity(user["id"], "document", "Scanned a document (not stored).")
    return response
