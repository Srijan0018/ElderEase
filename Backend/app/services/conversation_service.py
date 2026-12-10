"""Voice-first task orchestration.

One user utterance drives the whole workflow: transcript → language → intent →
page analysis → approved-profile mapping → confirmation. The extension only
executes the approved, deterministic fill plan afterwards.

State machine (per task, persisted in the store):
idle → transcribing → understanding → inspecting_page → mapping →
awaiting_confirmation → filling → completed, with needs_clarification,
explained, cancelled and error as side states.
"""

from __future__ import annotations

import logging
from typing import Any

from fastapi import HTTPException, status

from app.db.store import Store
from app.models.enums import APPROVED_FACT_STATUSES, ProposalStatus, TaskState
from app.schemas.common import PageContext
from app.schemas.forms import (
    ApproveRequest,
    ApproveResponse,
    AssistantMessage,
    FieldProposal,
    FillPlanItem,
    FillResultRequest,
    FillResultResponse,
    FillSummary,
    MappingCounts,
    MissingField,
    PageSummary,
)
from app.schemas.voice import (
    IntentInfo,
    LanguageDetection,
    TaskRecord,
    TranscriptInfo,
    VoiceTurnResponse,
)
from app.services import i18n, speech_service
from app.services.intent_service import classify_intent, detect_language
from app.services.mapping_rules import match_field
from app.services.mapping_service import analyze_page

logger = logging.getLogger(__name__)

FILLABLE_STATES = {
    TaskState.AWAITING_CONFIRMATION.value,
    TaskState.NEEDS_CLARIFICATION.value,
    TaskState.MAPPING.value,
    TaskState.EXPLAINED.value,
}


def _page_summary(page: PageContext | None) -> PageSummary:
    if page is None:
        return PageSummary()
    return PageSummary(
        url=page.url or None,
        title=page.title or None,
        field_count=len(page.fields),
        form_found=bool(page.fields),
    )


def _proposal_dicts(proposals: list[FieldProposal]) -> list[dict[str, Any]]:
    return [item.model_dump() for item in proposals]


def _pick_explain_field(page: PageContext | None, transcript: str) -> tuple[Any, str | None]:
    """Choose the field the user most likely means when asking for an explanation."""
    if page is None or not page.fields:
        return None, None
    words = {word for word in transcript.lower().split() if len(word) > 2}
    best = None
    best_score = 0
    for field in page.fields:
        text = f"{field.label} {field.aria_label or ''} {field.name or ''}".lower()
        score = sum(1 for word in words if word in text)
        if score > best_score:
            best, best_score = field, score
    if best is None:
        # Default to the first unfillable-by-profile field, otherwise the first field.
        for field in page.fields:
            matches, blocked = match_field(field.display_label)
            if blocked or not matches:
                best = field
                break
        best = best or page.fields[0]
    key = None
    matches, blocked = match_field(f"{best.display_label} {best.help_text or ''}")
    if blocked:
        key = blocked[0][0]
    elif matches:
        key = matches[0][0]
    return best, key


def _last_message(task: dict[str, Any] | None) -> str | None:
    if not task:
        return None
    result = task.get("result") or {}
    message = result.get("last_message")
    return str(message) if message else None


async def handle_voice_turn(
    *,
    store: Store,
    user: dict[str, Any],
    audio: bytes | None,
    mime_type: str,
    typed_text: str | None,
    language_request: str,
    task_id: str | None,
    page: PageContext | None,
    demo_scenario: str | None = None,
) -> VoiceTurnResponse:
    warnings: list[str] = []

    if typed_text and typed_text.strip():
        transcript_text = typed_text.strip()[:1000]
        transcript = TranscriptInfo(
            original=transcript_text,
            corrected=transcript_text,
            provider="typed",
            model="user-typed-input",
            simulated=False,
            language="en",
            confidence=None,
        )
        provider_language: str | None = None
    elif audio:
        speech = await speech_service.transcribe(
            audio=audio,
            mime_type=mime_type,
            language=None if language_request == "auto" else language_request,
            demo_scenario=demo_scenario,
        )
        transcript = TranscriptInfo(
            original=speech.text,
            corrected=speech.text,
            provider=speech.provider,
            model=speech.model,
            simulated=speech.simulated,
            language=speech.language if speech.language in {"kn", "en", "hi"} else "en",
            confidence=speech.confidence,
        )
        provider_language = speech.language
        warnings.extend(speech.warnings)
    else:
        raise HTTPException(
            status_code=422,
            detail="No speech audio or typed text was received. Please try again.",
        )

    if language_request in {"kn", "en", "hi"}:
        language = language_request
        detection = LanguageDetection(requested=language_request, resolved=language, method="user_selected")
    else:
        detected, method = detect_language(transcript.original, fallback=transcript.language)
        if provider_language in {"kn", "en", "hi"}:
            language, method = provider_language, "provider"
        else:
            language = detected
        detection = LanguageDetection(requested="auto", resolved=language, method=method if method in {"script", "provider"} else "default")
    transcript.language = language

    task = store.get_task(user["id"], task_id) if task_id else None
    if task_id and task is None:
        raise HTTPException(status_code=404, detail="That task could not be found. Please start again.")
    if task is None:
        task = store.create_task(
            user["id"],
            {
                "state": TaskState.TRANSCRIBING.value,
                "language": language,
                "transcript": transcript.original,
                "page_url": (page.url if page else None),
                "page_title": (page.title if page else None),
            },
        )

    store.update_task(
        user["id"],
        task["id"],
        {
            "state": TaskState.UNDERSTANDING.value,
            "language": language,
            "transcript": transcript.original,
            "page_url": (page.url if page else None),
            "page_title": (page.title if page else None),
        },
    )

    intent = classify_intent(transcript.original)
    proposals: list[FieldProposal] = [FieldProposal(**item) for item in (task.get("proposals") or [])]
    missing: list[MissingField] = [MissingField(**item) for item in (task.get("missing") or [])]
    counts = MappingCounts()
    for item in proposals:
        if item.status == ProposalStatus.PROPOSED.value:
            counts.proposed += 1
        elif item.status == ProposalStatus.MISSING.value:
            counts.missing += 1
        elif item.status == ProposalStatus.UNCERTAIN.value:
            counts.uncertain += 1
        elif item.status == ProposalStatus.UNSUPPORTED.value:
            counts.unsupported += 1
        elif item.status == ProposalStatus.EXISTING_VALUE.value:
            counts.existing += 1

    state = TaskState(task["state"]) if task["state"] in TaskState._value2member_map_ else TaskState.NEEDS_CLARIFICATION
    message = ""
    clarification: str | None = None
    needs_confirmation = False

    if intent.name == "switch_language":
        lowered = transcript.original.lower()
        if "kannada" in lowered or "ಕನ್ನಡ" in lowered or "कन्नड़" in lowered:
            language = "kn"
        elif "hindi" in lowered or "हिंदी" in lowered or "हिन्दी" in lowered:
            language = "hi"
        elif "english" in lowered or "इंग्लिश" in lowered or "ಇಂಗ್ಲಿಷ್" in lowered:
            language = "en"
        detection = LanguageDetection(requested=language_request, resolved=language, method="user_selected")
        store.update_preferences(user["id"], {"language": language})
        message = i18n.t("language_switch", language)
        state = TaskState.NEEDS_CLARIFICATION

    elif intent.name == "stop":
        message = i18n.t("stopped", language)
        state = TaskState.CANCELLED
        proposals, missing = [], []

    elif intent.name == "decline":
        message = i18n.t("declined", language)
        state = TaskState.CANCELLED
        proposals, missing = [], []

    elif intent.name == "repeat":
        previous = _last_message(task)
        message = previous or i18n.t("repeat_requested", language)
        state = TaskState(task["state"]) if task["state"] in TaskState._value2member_map_ else TaskState.NEEDS_CLARIFICATION

    elif intent.name == "confirm":
        if proposals:
            message = i18n.t("confirmation_needed", language)
            state = TaskState.AWAITING_CONFIRMATION
            needs_confirmation = True
        else:
            message = i18n.t("not_ready", language)
            state = TaskState.NEEDS_CLARIFICATION

    elif intent.name == "explain_field":
        field, key = _pick_explain_field(page, transcript.original)
        if field is None:
            message = i18n.t("form_not_found", language)
            state = TaskState.NEEDS_CLARIFICATION
        else:
            explanation = i18n.explain_field(
                key, field.type, field.display_label, field.help_text or "", language
            )
            message = f"{explanation} {i18n.t('explanation_only', language)}".strip()
            state = TaskState.EXPLAINED
            proposals, missing = [], []

    elif intent.name in {"fill_form", "scan_document"} or intent.name == "unknown":
        if page is None or not page.fields:
            message = i18n.t("form_not_found", language) if page is not None else i18n.t("no_fields", language)
            state = TaskState.NEEDS_CLARIFICATION
            proposals, missing = [], []
        else:
            store.update_task(user["id"], task["id"], {"state": TaskState.INSPECTING_PAGE.value})
            facts = store.list_facts(user["id"])
            mapping = analyze_page(page, facts, language, approved_statuses=set(APPROVED_FACT_STATUSES))
            proposals = mapping.proposals
            missing = mapping.missing
            counts = mapping.counts
            warnings.extend(mapping.warnings)
            needs_confirmation = bool(counts.proposed or counts.uncertain or counts.missing)

            parts: list[str] = []
            if mapping.has_proposals:
                parts.append(
                    i18n.t(
                        "proposals_ready",
                        language,
                        proposed=counts.proposed,
                        missing=counts.missing + counts.uncertain,
                    )
                )
            else:
                parts.append(i18n.t("nothing_to_fill", language))
            for item in missing[:2]:
                parts.append(item.question)
            if mapping.has_proposals:
                parts.append(i18n.t("confirmation_needed", language))
            message = " ".join(part for part in parts if part).strip()
            state = TaskState.AWAITING_CONFIRMATION if needs_confirmation else TaskState.NEEDS_CLARIFICATION

    else:  # greeting / help
        message = i18n.t("greeting", language)
        if page is not None and page.fields:
            message = f"{message} {i18n.t('proposals_ready', language, proposed=len(page.fields), missing=0)}"
        state = TaskState.NEEDS_CLARIFICATION

    if not message:
        message = i18n.t("need_repeat", language)
        state = TaskState.NEEDS_CLARIFICATION

    if proposals and any(item.status in {ProposalStatus.MISSING.value, ProposalStatus.UNCERTAIN.value} for item in proposals):
        needs_confirmation = True

    store.update_task(
        user["id"],
        task["id"],
        {
            "state": state.value,
            "language": language,
            "transcript": transcript.original,
            "intent": intent.name,
            "proposals": _proposal_dicts(proposals),
            "missing": [item.model_dump() for item in missing],
            "result": {
                "last_message": message,
                "counts": counts.model_dump(),
                "warnings": warnings,
            },
        },
    )

    return VoiceTurnResponse(
        task_id=task["id"],
        state=state.value,  # type: ignore[arg-type]
        language=language,  # type: ignore[arg-type]
        language_detection=detection,
        transcript=transcript,
        intent=IntentInfo(name=intent.name, matched_phrase=intent.matched_phrase, method="rules"),
        assistant_message=AssistantMessage(text=message, language=language),  # type: ignore[arg-type]
        tts_text=message,
        page=_page_summary(page),
        proposals=proposals,
        missing=missing,
        needs_confirmation=needs_confirmation,
        clarification=clarification,
        counts=counts,
        simulated=transcript.simulated,
        warnings=warnings,
    )


def approve_task(
    *, store: Store, user: dict[str, Any], task_id: str, request: ApproveRequest
) -> ApproveResponse:
    task = store.get_task(user["id"], task_id)
    if not task:
        raise HTTPException(status_code=404, detail="That task could not be found. Please start again.")
    language = task.get("language") or user.get("preferred_language") or "en"
    if task["state"] not in FILLABLE_STATES:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=i18n.t("not_ready", language),
        )

    proposals = {item["field_id"]: item for item in (task.get("proposals") or [])}
    if not proposals:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=i18n.t("not_ready", language))
    if not request.approved:
        message = i18n.t("declined", language)
        store.update_task(user["id"], task_id, {"state": TaskState.CANCELLED.value, "result": {"last_message": message}})
        return ApproveResponse(
            task_id=task_id,
            state=TaskState.CANCELLED.value,  # type: ignore[arg-type]
            fill_plan=[],
            assistant_message=AssistantMessage(text=message, language=language),  # type: ignore[arg-type]
            tts_text=message,
        )

    plan: list[FillPlanItem] = []
    seen: set[str] = set()
    for item in request.approved:
        proposal = proposals.get(item.field_id)
        if proposal is None:
            raise HTTPException(
                status_code=400,
                detail="One of the selected fields is not part of this task. Please review the form again.",
            )
        if item.field_id in seen:
            continue
        if proposal["status"] in {ProposalStatus.BLOCKED.value, ProposalStatus.UNSUPPORTED.value}:
            raise HTTPException(
                status_code=400,
                detail="A declaration, signature or unsupported field was selected. These must be completed by you.",
            )
        value = item.value.strip()
        if not value:
            continue
        seen.add(item.field_id)
        plan.append(
            FillPlanItem(
                field_id=item.field_id,
                label=proposal.get("label") or "Field",
                field_type=proposal.get("field_type") or "text",
                value=value[:500],
                requires_confirmation=bool(proposal.get("requires_confirmation", True)),
            )
        )

    if not plan:
        raise HTTPException(status_code=400, detail="No field values were selected to fill.")

    message = i18n.t("filling", language, count=len(plan))
    store.update_task(
        user["id"],
        task_id,
        {
            "state": TaskState.FILLING.value,
            "language": language,
            "result": {
                "fill_plan": [item.model_dump() for item in plan],
                "declined": request.declined,
                "last_message": message,
            },
        },
    )
    return ApproveResponse(
        task_id=task_id,
        state=TaskState.FILLING.value,  # type: ignore[arg-type]
        fill_plan=plan,
        assistant_message=AssistantMessage(text=message, language=language),  # type: ignore[arg-type]
        tts_text=message,
    )


def complete_fill(
    *, store: Store, user: dict[str, Any], task_id: str, request: FillResultRequest
) -> FillResultResponse:
    task = store.get_task(user["id"], task_id)
    if not task:
        raise HTTPException(status_code=404, detail="That task could not be found. Please start again.")
    language = task.get("language") or "en"
    summary = FillSummary(filled=len(request.filled), skipped=len(request.skipped), failed=len(request.failed))
    result = task.get("result") or {}
    plan = result.get("fill_plan") or []
    plan_ids = {item.get("field_id") for item in plan}
    unknown = [field_id for field_id in request.filled if field_id not in plan_ids]
    if unknown:
        logger.warning("Fill report contained %s unknown field ids", len(unknown))

    if summary.failed:
        message = i18n.t("fill_partial", language, filled=summary.filled, failed=summary.failed)
    else:
        message = i18n.t("fill_complete", language, filled=summary.filled)

    page_title = (task.get("page_title") or "the form")[:120]
    store.update_task(
        user["id"],
        task_id,
        {
            "state": TaskState.COMPLETED.value,
            "result": {
                "fill_plan": plan,
                "summary": summary.model_dump(),
                "last_message": message,
            },
        },
    )
    store.add_activity(
        user["id"],
        "form_fill",
        f"Filled {summary.filled} field(s) on {page_title}.",
        {"filled": summary.filled, "skipped": summary.skipped, "failed": summary.failed},
    )
    return FillResultResponse(
        task_id=task_id,
        state=TaskState.COMPLETED.value,  # type: ignore[arg-type]
        assistant_message=AssistantMessage(text=message, language=language),  # type: ignore[arg-type]
        tts_text=message,
        summary=summary,
    )


def task_record(task: dict[str, Any]) -> TaskRecord:
    return TaskRecord(
        task_id=task["id"],
        state=task["state"],
        language=task.get("language") or "en",
        proposals=[FieldProposal(**item) for item in (task.get("proposals") or [])],
        missing=[MissingField(**item) for item in (task.get("missing") or [])],
        created_at=task["created_at"],
        updated_at=task["updated_at"],
    )


def analyze_form(
    *,
    store: Store,
    user: dict[str, Any],
    task_id: str | None,
    page: PageContext,
    language: str,
) -> "AnalyzeResponse":
    """Mapping-only entry point used by the extension's typed/review flow.

    It runs the same mapper as the voice path (no alternate rules), so a value
    proposed here is identical to one proposed by speaking.
    """
    from app.schemas.forms import AnalyzeResponse

    task = store.get_task(user["id"], task_id) if task_id else None
    if task is None:
        task = store.create_task(
            user["id"],
            {
                "state": TaskState.INSPECTING_PAGE.value,
                "language": language,
                "page_url": page.url,
                "page_title": page.title,
            },
        )
    facts = store.list_facts(user["id"])
    mapping = analyze_page(page, facts, language, approved_statuses=set(APPROVED_FACT_STATUSES))
    counts = mapping.counts
    parts: list[str] = []
    if mapping.has_proposals:
        parts.append(
            i18n.t(
                "proposals_ready",
                language,
                proposed=counts.proposed,
                missing=counts.missing + counts.uncertain,
            )
        )
    else:
        parts.append(i18n.t("nothing_to_fill", language))
    for item in mapping.missing[:2]:
        parts.append(item.question)
    if mapping.has_proposals:
        parts.append(i18n.t("confirmation_needed", language))
    message = " ".join(part for part in parts if part).strip()
    state = (
        TaskState.AWAITING_CONFIRMATION
        if (counts.proposed or counts.uncertain or counts.missing)
        else TaskState.NEEDS_CLARIFICATION
    )
    store.update_task(
        user["id"],
        task["id"],
        {
            "state": state.value,
            "language": language,
            "proposals": _proposal_dicts(mapping.proposals),
            "missing": [item.model_dump() for item in mapping.missing],
            "result": {"last_message": message, "counts": counts.model_dump()},
        },
    )
    return AnalyzeResponse(
        task_id=task["id"],
        state=state.value,  # type: ignore[arg-type]
        language=language,  # type: ignore[arg-type]
        page=mapping.page,
        proposals=mapping.proposals,
        missing=mapping.missing,
        counts=counts,
        assistant_message=AssistantMessage(text=message, language=language),  # type: ignore[arg-type]
        tts_text=message,
        warnings=mapping.warnings,
    )
