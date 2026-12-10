"""Speech-to-text orchestration + provider selection."""

from __future__ import annotations

import logging

from fastapi import HTTPException, status

from app.core.config import settings
from app.providers.base import ProviderError, ProviderUnavailable, SpeechResult
from app.providers.speech_demo import DemoSpeechProvider
from app.providers.speech_google import GoogleSpeechProvider
from app.providers.speech_openai import OpenAISpeechProvider
from app.providers.speech_groq import GroqSpeechProvider

logger = logging.getLogger(__name__)

MAX_AUDIO_BYTES = 20 * 1024 * 1024


def _provider():
    name = settings.resolve_speech_provider()
    try:
        if name == "groq":
            return GroqSpeechProvider()
        if name == "openai":
            return OpenAISpeechProvider()
        if name == "google":
            return GoogleSpeechProvider()
        if name == "demo":
            return DemoSpeechProvider()
        raise ProviderUnavailable("Unknown speech provider configured on the server.")
    except ProviderUnavailable as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(exc),
        ) from exc


async def transcribe(
    *,
    audio: bytes,
    mime_type: str,
    language: str | None,
    demo_scenario: str | None = None,
    filename: str = "speech.webm",
    prompt: str | None = None,
) -> SpeechResult:
    if not audio:
        raise HTTPException(status_code=422, detail="No audio was received. Please try recording again.")
    if len(audio) > MAX_AUDIO_BYTES:
        raise HTTPException(
            status_code=413,
            detail="The recording is too long. Please record a shorter message (under 20 MB).",
        )
    provider = _provider()
    try:
        if settings.resolve_speech_provider() == "demo":
            return await provider.transcribe(
                audio=audio, mime_type=mime_type, language=language,
                demo_scenario=demo_scenario, filename=filename,
            )
        if settings.resolve_speech_provider() == "groq":
            return await provider.transcribe(audio=audio, mime_type=mime_type, language=language, filename=filename, prompt=prompt)
        return await provider.transcribe(
            audio=audio, mime_type=mime_type, language=language, filename=filename
        )
    except ProviderUnavailable as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except ProviderError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


def provider_status() -> dict[str, object]:
    from app.models.enums import LANGUAGE_CODES

    resolved = settings.resolve_speech_provider()
    configured = (settings.groq_ready if resolved == "groq" else settings.openai_ready if resolved == "openai" else settings.google_ready if resolved == "google" else False)
    notes = {
        "groq": "Groq Whisper transcription; live language accuracy has not been verified.",
        "openai": (
            f"OpenAI transcription configured with model {settings.openai_transcription_model}. "
            "Live accuracy depends on audio quality and has not been measured by this build."
        ),
        "google": (
            f"Google Speech-to-Text v2 configured with model {settings.google_speech_model} "
            f"at {settings.google_speech_location}."
        ),
        "demo": (
            "Demo speech provider: transcripts are pre-written samples, clearly labelled simulated. "
            "Add OPENAI_API_KEY or Google Cloud credentials for real speech recognition."
        ),
    }.get(resolved, "")
    return {
        "provider": resolved,
        "configured": configured,
        "simulated": resolved == "demo",
        "model": (
            settings.groq_stt_model if resolved == "groq" else settings.openai_transcription_model
            if resolved == "openai"
            else settings.google_speech_model
            if resolved == "google"
            else "demo-scenario-v1"
        ),
        "notes": notes,
        "languages": list(LANGUAGE_CODES),
    }
