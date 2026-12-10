"""Form analysis, field explanation and review-sheet PDF generation."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Response

from app.api.deps import get_current_user
from app.db.store import Store, get_store
from app.schemas.forms import (
    AnalyzeRequest,
    AnalyzeResponse,
    ExplainRequest,
    ExplainResponse,
    PdfRequest,
)
from app.services import i18n
from app.services.conversation_service import analyze_form
from app.services.mapping_rules import match_field
from app.services.pdf_service import build_pdf

router = APIRouter(prefix="/forms", tags=["forms"])


@router.post("/analyze", response_model=AnalyzeResponse)
def analyze(
    request: AnalyzeRequest,
    user: dict = Depends(get_current_user),
    store: Store = Depends(get_store),
) -> AnalyzeResponse:
    return analyze_form(
        store=store,
        user=user,
        task_id=request.task_id,
        page=request.page,
        language=request.language,
    )


@router.post("/explain", response_model=ExplainResponse)
def explain(request: ExplainRequest) -> ExplainResponse:
    field = request.field
    matches, blocked = match_field(f"{field.display_label} {field.help_text or ''}")
    key = blocked[0][0] if blocked else (matches[0][0] if matches else None)
    explanation = i18n.explain_field(
        key, field.type, field.display_label, field.help_text or "", request.language
    )
    return ExplainResponse(
        explanation=explanation,
        tts_text=explanation,
        language=request.language,
        matched_key=key,
        simulated=False,
    )


@router.post("/pdf")
def review_pdf(
    request: PdfRequest,
    user: dict = Depends(get_current_user),
    store: Store = Depends(get_store),
) -> Response:
    page_title = ""
    rows: list[tuple[str, str]] = []
    if request.task_id:
        task = store.get_task(user["id"], request.task_id)
        if not task:
            raise HTTPException(status_code=404, detail="That task could not be found.")
        page_title = task.get("page_title") or ""
        result = task.get("result") or {}
        plan = result.get("fill_plan") or []
        if not plan:
            text = i18n.t("not_ready", request.language)
            raise HTTPException(status_code=409, detail=text)
        rows = [(item.get("label", "Field"), str(item.get("value", ""))) for item in plan]
    if request.fields:
        rows = [(item.field_id, item.value) for item in request.fields]
    if not rows:
        raise HTTPException(status_code=400, detail="There are no approved values to put in the PDF.")

    title = "ElderEase AI — Application Review Sheet"
    subtitle = page_title or "Prepared from information you confirmed in ElderEase."
    note = (
        "ElderEase prepared this sheet for your records. It is not an official document, "
        "no form was submitted and nothing was signed. Check every value on the website "
        "before you submit the application yourself."
    )
    pdf = build_pdf(title, subtitle, rows, note)
    return Response(
        content=pdf,
        media_type="application/pdf",
        headers={
            "Content-Disposition": 'attachment; filename="elderease-review-sheet.pdf"',
            "Cache-Control": "private, no-store",
        },
    )
