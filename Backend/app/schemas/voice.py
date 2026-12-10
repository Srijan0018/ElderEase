"""Voice turn / transcript / TTS schemas."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

from app.schemas.common import LanguageCode, LanguageRequest
from app.schemas.forms import (
    AssistantMessage,
    FieldProposal,
    MappingCounts,
    MissingField,
    PageSummary,
    TaskStateLiteral,
)


class LanguageDetection(BaseModel):
    requested: LanguageRequest = "auto"
    resolved: LanguageCode = "en"
    method: Literal["user_selected", "script", "provider", "default"] = "default"


class TranscriptInfo(BaseModel):
    original: str = ""
    corrected: str = ""
    provider: str = "demo"
    model: str = ""
    simulated: bool = True
    language: LanguageCode = "en"
    confidence: float | None = None


class IntentInfo(BaseModel):
    name: str = "unknown"
    matched_phrase: str | None = None
    method: Literal["rules", "llm", "none"] = "rules"


class VoiceTurnResponse(BaseModel):
    task_id: str
    state: TaskStateLiteral
    language: LanguageCode
    language_detection: LanguageDetection
    transcript: TranscriptInfo
    intent: IntentInfo
    assistant_message: AssistantMessage
    tts_text: str
    page: PageSummary
    proposals: list[FieldProposal] = Field(default_factory=list)
    missing: list[MissingField] = Field(default_factory=list)
    needs_confirmation: bool = False
    clarification: str | None = None
    counts: MappingCounts = Field(default_factory=MappingCounts)
    simulated: bool = True
    warnings: list[str] = Field(default_factory=list)


class TtsRequest(BaseModel):
    text: str = Field(min_length=1, max_length=1500)
    language: LanguageCode = "en"
    speaking_rate: float = Field(default=0.95, ge=0.5, le=1.5)
    voice_name: str | None = Field(default=None, max_length=120)


class TtsResponse(BaseModel):
    provider: Literal["google", "browser", "none"]
    audio_base64: str | None = None
    mime_type: str | None = None
    language: LanguageCode
    voice_name: str | None = None
    simulated: bool = False
    warning: str | None = None


class TaskRecord(BaseModel):
    task_id: str
    state: TaskStateLiteral
    language: LanguageCode
    proposals: list[FieldProposal] = Field(default_factory=list)
    missing: list[MissingField] = Field(default_factory=list)
    created_at: str
    updated_at: str


class ProviderState(BaseModel):
    provider: str
    configured: bool
    simulated: bool
    model: str | None = None
    notes: str = ""


class ProvidersStatus(BaseModel):
    demo_mode: bool
    environment: str
    languages: list[LanguageCode]
    speech: ProviderState
    tts: ProviderState
    ocr: ProviderState
    llm: ProviderState
    auth: dict[str, object]
    data: dict[str, object]
    accuracy: dict[str, object]


class HealthResponse(BaseModel):
    status: Literal["ok"] = "ok"
    version: str
    environment: str
    demo_mode: bool
    time: str
