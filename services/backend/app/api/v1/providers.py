"""Honest provider/configuration status for the web app and extension."""

from __future__ import annotations

from fastapi import APIRouter

from app.core.config import settings
from app.schemas.voice import ProviderState, ProvidersStatus
from app.services import ocr_service, speech_service, tts_service

router = APIRouter(prefix="/providers", tags=["providers"])


def _state(payload: dict) -> ProviderState:
    return ProviderState(
        provider=str(payload.get("provider", "none")),
        configured=bool(payload.get("configured")),
        simulated=bool(payload.get("simulated")),
        model=str(payload["model"]) if payload.get("model") else None,
        notes=str(payload.get("notes", "")),
    )


@router.get("/status", response_model=ProvidersStatus)
def provider_status() -> ProvidersStatus:
    speech = speech_service.provider_status()
    tts = tts_service.provider_status()
    ocr = ocr_service.provider_status()
    llm_configured = (settings.llm_provider == "groq" and settings.groq_ready and bool(settings.groq_chat_model)) or (settings.llm_provider == "openai" and settings.openai_ready and bool(settings.openai_chat_model))
    return ProvidersStatus(
        demo_mode=settings.is_demo,
        environment=settings.environment,
        languages=["kn", "en", "hi"],
        speech=_state(speech),
        tts=_state(tts),
        ocr=_state(ocr),
        llm=ProviderState(
            provider=settings.llm_provider,
            configured=llm_configured,
            simulated=False,
            model=(settings.groq_chat_model if settings.llm_provider == "groq" else settings.openai_chat_model) or None,
            notes=(
                "Optional LLM refinement is disabled; field mapping uses the deterministic rules engine."
                if not llm_configured
                else "LLM provider configured for optional refinement; proposals are still validated by the rules engine."
            ),
        ),
        auth={
            "mode": settings.auth_mode_resolved,
            "configured": settings.auth_mode_resolved == "local" or bool(settings.supabase_url),
            "notes": (
                "Local PBKDF2 accounts + backend JWTs (demo-friendly)."
                if settings.auth_mode_resolved == "local"
                else "Supabase Auth JWTs are verified by the backend."
            ),
        },
        data={
            "backend": settings.data_backend,
            "notes": (
                "SQLite for local development; the Supabase/PostgreSQL migrations and RLS policies "
                "are in database/migrations for deployment."
                if settings.data_backend == "sqlite"
                else "Supabase REST storage with ownership filters."
            ),
        },
        accuracy={
            "wer_measured": False,
            "notes": (
                "No live provider accuracy benchmark has been run in this environment. "
                "docs/VOICE-ACCURACY.md contains the 30+ utterance test matrix, the WER procedure "
                "and instructions for recording real results with your own audio."
            ),
        },
    )


@router.get("/languages")
def languages() -> dict[str, object]:
    return {
        "languages": [
            {"code": "kn", "bcp47": "kn-IN", "name": "Kannada"},
            {"code": "en", "bcp47": "en-IN", "name": "English (India)"},
            {"code": "hi", "bcp47": "hi-IN", "name": "Hindi"},
        ],
        "auto_detection": {
            "speech": settings.resolve_speech_provider() in {"openai", "google", "groq"},
            "text_script": True,
            "notes": (
                "With Groq Whisper, OpenAI gpt-transcribe or Google chirp_3 the provider detects the spoken language; "
                "otherwise ElderEase guesses from the script of the transcript. User selection always wins."
            ),
        },
    }
