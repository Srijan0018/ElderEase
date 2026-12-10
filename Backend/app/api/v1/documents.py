"""Private document upload, listing, viewing and OCR."""

from __future__ import annotations

from fastapi import APIRouter, Depends, File, Form, Query, UploadFile
from fastapi.responses import FileResponse

from app.api.deps import get_current_user
from app.core.config import settings
from app.db.store import Store, get_store
from app.schemas.documents import DocumentList, DocumentRecord, OcrResponse
from app.services import ocr_service
from app.services.document_service import (
    delete_document,
    document_path,
    save_upload,
)

router = APIRouter(prefix="/documents", tags=["documents"])


def _record(document: dict) -> DocumentRecord:
    return DocumentRecord(
        id=document["id"],
        filename=document["filename"],
        mime_type=document["mime_type"],
        size_bytes=document["size_bytes"],
        doc_type=document["doc_type"],
        ocr_status=document.get("ocr_status") or "not_run",
        ocr_provider=document.get("ocr_provider"),
        created_at=document["created_at"],
    )


@router.get("", response_model=DocumentList)
def list_documents(user: dict = Depends(get_current_user), store: Store = Depends(get_store)) -> DocumentList:
    return DocumentList(
        documents=[_record(item) for item in store.list_documents(user["id"])],
        max_upload_mb=settings.max_upload_mb,
    )


@router.post("", response_model=DocumentRecord, status_code=201)
async def upload_document(
    file: UploadFile = File(...),
    doc_type: str = Form("other"),
    user: dict = Depends(get_current_user),
    store: Store = Depends(get_store),
) -> DocumentRecord:
    document = await save_upload(store, user["id"], file, doc_type)
    store.add_activity(user["id"], "document", f"Uploaded document: {document['filename']}.")
    return _record(document)


@router.get("/{document_id}/file")
def view_document(
    document_id: str,
    user: dict = Depends(get_current_user),
    store: Store = Depends(get_store),
) -> FileResponse:
    document, path = document_path(store, user["id"], document_id)
    return FileResponse(
        path,
        media_type=document["mime_type"],
        filename=document["filename"],
        content_disposition_type="inline",
        headers={"Cache-Control": "private, no-store"},
    )


@router.post("/{document_id}/ocr", response_model=OcrResponse)
async def ocr_document(
    document_id: str,
    language: str = Query("auto", pattern="^(auto|kn|en|hi)$"),
    user: dict = Depends(get_current_user),
    store: Store = Depends(get_store),
) -> OcrResponse:
    document, path = document_path(store, user["id"], document_id)
    content = path.read_bytes()
    try:
        response = await ocr_service.extract_document(
            content=content, mime_type=document["mime_type"], language=language
        )
    except Exception:
        store.update_document(user["id"], document_id, {"ocr_status": "failed"})
        raise
    store.update_document(
        user["id"],
        document_id,
        {"ocr_status": "completed", "ocr_provider": response.provider},
    )
    store.add_activity(user["id"], "document", f"Scanned document: {document['filename']}.")
    return response


@router.delete("/{document_id}", status_code=204)
def remove_document(
    document_id: str,
    user: dict = Depends(get_current_user),
    store: Store = Depends(get_store),
) -> None:
    delete_document(store, user["id"], document_id)
    store.add_activity(user["id"], "document", "Deleted a private document.")
