"""Form analysis, mapping, approval and fill-result schemas."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

from app.schemas.common import LanguageCode, PageContext, PageField

ProposalStatusLiteral = Literal[
    "proposed", "missing", "uncertain", "unsupported", "existing_value", "blocked"
]
ProposalSourceLiteral = Literal[
    "confirmed_profile", "document", "user_speech", "user_input", "unknown"
]
TaskStateLiteral = Literal[
    "idle",
    "listening",
    "transcribing",
    "understanding",
    "inspecting_page",
    "mapping",
    "explained",
    "needs_clarification",
    "awaiting_confirmation",
    "filling",
    "completed",
    "cancelled",
    "error",
]


class FieldProposal(BaseModel):
    field_id: str
    label: str
    field_type: str
    proposed_value: str | None = None
    source: ProposalSourceLiteral = "unknown"
    status: ProposalStatusLiteral = "missing"
    requires_confirmation: bool = True
    explanation: str | None = None
    matched_key: str | None = None
    options: list[str] = Field(default_factory=list)


class MappingCounts(BaseModel):
    proposed: int = 0
    missing: int = 0
    uncertain: int = 0
    unsupported: int = 0
    existing: int = 0


class MissingField(BaseModel):
    field_id: str
    label: str
    question: str


class PageSummary(BaseModel):
    url: str | None = None
    title: str | None = None
    field_count: int = 0
    form_found: bool = False


class AnalyzeRequest(BaseModel):
    page: PageContext
    language: LanguageCode = "en"
    task_id: str | None = None


class AnalyzeResponse(BaseModel):
    task_id: str
    state: TaskStateLiteral
    language: LanguageCode
    page: PageSummary
    proposals: list[FieldProposal]
    missing: list[MissingField]
    counts: MappingCounts
    assistant_message: "AssistantMessage"
    tts_text: str
    warnings: list[str] = Field(default_factory=list)


class AssistantMessage(BaseModel):
    text: str
    language: LanguageCode


class ExplainRequest(BaseModel):
    field: PageField
    language: LanguageCode = "en"
    page_title: str = ""


class ExplainResponse(BaseModel):
    explanation: str
    tts_text: str
    language: LanguageCode
    matched_key: str | None = None
    simulated: bool = False


class ApproveField(BaseModel):
    field_id: str = Field(min_length=1, max_length=80)
    value: str = Field(min_length=1, max_length=500)


class ApproveRequest(BaseModel):
    approved: list[ApproveField] = Field(default_factory=list, max_length=120)
    declined: list[str] = Field(default_factory=list, max_length=120)


class FillPlanItem(BaseModel):
    field_id: str
    label: str
    field_type: str
    value: str
    requires_confirmation: bool


class ApproveResponse(BaseModel):
    task_id: str
    state: TaskStateLiteral
    fill_plan: list[FillPlanItem]
    assistant_message: AssistantMessage
    tts_text: str


class FillFailure(BaseModel):
    field_id: str
    error: str = Field(max_length=200)


class FillResultRequest(BaseModel):
    filled: list[str] = Field(default_factory=list, max_length=120)
    skipped: list[str] = Field(default_factory=list, max_length=120)
    failed: list[FillFailure] = Field(default_factory=list, max_length=120)


class FillSummary(BaseModel):
    filled: int
    skipped: int
    failed: int


class FillResultResponse(BaseModel):
    task_id: str
    state: TaskStateLiteral
    assistant_message: AssistantMessage
    tts_text: str
    summary: FillSummary


class PdfRequest(BaseModel):
    task_id: str | None = None
    language: LanguageCode = "en"
    fields: list[ApproveField] = Field(default_factory=list, max_length=120)


AnalyzeResponse.model_rebuild()
