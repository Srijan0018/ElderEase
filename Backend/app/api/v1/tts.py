"""Text-to-speech synthesis and voice discovery."""

from __future__ import annotations

from fastapi import APIRouter

from app.core.config import settings
from app.schemas.voice import TtsRequest, TtsResponse
from app.services import tts_service

router = APIRouter(prefix="/tts", tags=["tts"])


@router.post("/synthesize", response_model=TtsResponse)
async def synthesize(request: TtsRequest) -> TtsResponse:
    return await tts_service.synthesize(request)


@router.get("/voices")
def voices() -> dict[str, object]:
    provider = settings.resolve_tts_provider()
    google_voices = settings.tts_voice_map
    languages = []
    for code, bcp47 in (("kn", "kn-IN"), ("hi", "hi-IN"), ("en", "en-IN")):
        languages.append(
            {
                "language": code,
                "bcp47": bcp47,
                "google_voice": google_voices.get(code) if provider == "google" else None,
                "browser_detection_required": provider != "google",
            }
        )
    return {
        "provider": provider,
        "configured": settings.google_ready if provider == "google" else False,
        "languages": languages,
        "notes": (
            "Google voices are only offered after checking that the configured voice name matches "
            "the language locale. Browser voices must be detected at runtime with speechSynthesis.getVoices(); "
            "many desktop browsers do not include Kannada or Hindi voices."
        ),
    }
