"""Document + OCR schemas."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

from app.schemas.common import LanguageRequest


class DocumentRecord(BaseModel):
    id: str
    filename: str
    mime_type: str
    size_bytes: int
    doc_type: str
    ocr_status: Literal["not_run", "completed", "failed"]
    ocr_provider: str | None = None
    created_at: str


class DocumentList(BaseModel):
    documents: list[DocumentRecord]
    max_upload_mb: int


class OcrField(BaseModel):
    field_key: str
    label: str
    value: str
    confidence: float | None = None
    needs_confirmation: Literal[True] = True


class OcrResponse(BaseModel):
    provider: str
    simulated: bool
    language: str
    text: str = Field(max_length=20000)
    fields: list[OcrField]
    warnings: list[str]


class OcrRequestQuery(BaseModel):
    language: LanguageRequest = "auto"
    doc_type: str = "auto"
