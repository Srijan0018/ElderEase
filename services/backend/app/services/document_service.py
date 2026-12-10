"""Private document storage (local filesystem for the demo deployment).

Files are stored outside the web root under `data/uploads/<user_id>/` and are
only served through an authenticated endpoint that checks ownership. For the
Supabase deployment the same metadata rows are used with a private storage
bucket (see database/migrations and docs/DEPLOYMENT.md).
"""

from __future__ import annotations

import logging
import uuid
from pathlib import Path

from fastapi import HTTPException, UploadFile

from app.core.config import settings
from app.db.store import Store, new_id

logger = logging.getLogger(__name__)

ALLOWED_TYPES = {
    "image/jpeg": ".jpg",
    "image/jpg": ".jpg",
    "image/png": ".png",
    "image/webp": ".webp",
    "application/pdf": ".pdf",
}

CHUNK_SIZE = 64 * 1024


def sanitize_filename(filename: str | None) -> str:
    name = (filename or "document").replace("\\", "/").split("/")[-1]
    name = "".join(char for char in name if char.isprintable()).strip()
    return (name or "document")[:120]


async def save_upload(store: Store, user_id: str, upload: UploadFile, doc_type: str) -> dict:
    mime_type = (upload.content_type or "").split(";")[0].strip().lower()
    if mime_type not in ALLOWED_TYPES:
        raise HTTPException(
            status_code=415,
            detail="Please upload a JPG, PNG, WEBP image or a PDF file.",
        )
    max_bytes = settings.max_upload_mb * 1024 * 1024
    suffix = ALLOWED_TYPES[mime_type]
    doc_id = new_id("doc")
    user_dir = settings.upload_dir / user_id
    user_dir.mkdir(parents=True, exist_ok=True)
    target = user_dir / f"{doc_id}_{uuid.uuid4().hex[:6]}{suffix}"

    size = 0
    try:
        with target.open("wb") as handle:
            while True:
                chunk = await upload.read(CHUNK_SIZE)
                if not chunk:
                    break
                size += len(chunk)
                if size > max_bytes:
                    handle.close()
                    target.unlink(missing_ok=True)
                    raise HTTPException(
                        status_code=413,
                        detail=f"The file is larger than the {settings.max_upload_mb} MB limit.",
                    )
                handle.write(chunk)
    except HTTPException:
        raise
    except OSError as exc:
        target.unlink(missing_ok=True)
        logger.error("Could not save upload: %s", type(exc).__name__)
        raise HTTPException(status_code=500, detail="The document could not be saved. Please try again.") from exc
    finally:
        await upload.close()

    if size == 0:
        target.unlink(missing_ok=True)
        raise HTTPException(status_code=422, detail="The uploaded file is empty.")

    return store.create_document(
        user_id,
        {
            "id": doc_id,
            "filename": sanitize_filename(upload.filename),
            "mime_type": mime_type,
            "size_bytes": size,
            "doc_type": (doc_type or "other")[:40],
            "storage_path": str(target),
        },
    )


def document_path(store: Store, user_id: str, document_id: str) -> tuple[dict, Path]:
    document = store.get_document(user_id, document_id)
    if not document:
        raise HTTPException(status_code=404, detail="That document was not found.")
    path = Path(document["storage_path"])
    if not path.exists():
        raise HTTPException(status_code=410, detail="The stored file is no longer available.")
    return document, path


def delete_document(store: Store, user_id: str, document_id: str) -> None:
    document = store.get_document(user_id, document_id)
    if not document:
        raise HTTPException(status_code=404, detail="That document was not found.")
    Path(document["storage_path"]).unlink(missing_ok=True)
    store.delete_document(user_id, document_id)


def delete_user_documents(store: Store, user_id: str) -> None:
    for document in store.list_documents(user_id):
        Path(document["storage_path"]).unlink(missing_ok=True)
    user_dir = settings.upload_dir / user_id
    if user_dir.exists():
        for leftover in user_dir.iterdir():
            leftover.unlink(missing_ok=True)
        user_dir.rmdir()
