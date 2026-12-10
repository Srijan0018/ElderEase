"""Voice-first conversation endpoint (audio or typed text in, full task out)."""

from __future__ import annotations

import json
import logging

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from pydantic import ValidationError

from app.api.deps import get_current_user
from app.db.store import Store, get_store
from app.schemas.common import PageContext
from app.schemas.voice import VoiceTurnResponse
from app.services.conversation_service import handle_voice_turn
from app.services import speech_service
from app.core.config import settings
from app.providers.speech_groq import MIME_EXTENSIONS
from app.services.demo_data import demo_scenarios

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/voice", tags=["voice"])


@router.post("/transcribe")
async def transcribe_audio(
    file: UploadFile = File(...),
    language: str = Form(default="auto", pattern="^(auto|en|hi|kn)$"),
    prompt: str | None = Form(default=None, max_length=300),
    user: dict = Depends(get_current_user),
) -> dict:
    # The floating microphone must never silently return a demo transcript.
    del user
    if settings.resolve_speech_provider() == "demo":
        raise HTTPException(status_code=503, detail="Live speech transcription is not configured. Set SPEECH_PROVIDER=groq and GROQ_API_KEY on the server.")
    mime = (file.content_type or "").split(";")[0].strip().lower()
    if mime not in MIME_EXTENSIONS:
        raise HTTPException(status_code=415, detail="Unsupported audio format. Please use a WebM recording.")
    audio = await file.read(speech_service.MAX_AUDIO_BYTES + 1)
    if not audio:
        raise HTTPException(status_code=422, detail="No audio was received. Please record again.")
    if len(audio) > speech_service.MAX_AUDIO_BYTES:
        raise HTTPException(status_code=413, detail="Audio exceeds the 20 MB limit.")
    result = await speech_service.transcribe(audio=audio, mime_type=mime, language=None if language == "auto" else language, prompt=prompt)
    if result.simulated or not result.text.strip():
        raise HTTPException(status_code=422, detail="No live speech transcript was returned.")
    return {"transcript": result.text, "language": result.language or None, "provider": result.provider,
            "model": result.model, "status": "completed", "duration_ms": result.duration_ms,
            "language_detection": result.detected_by, "simulated": False}


@router.post("/turn", response_model=VoiceTurnResponse)
async def voice_turn(
    audio: UploadFile | None = File(default=None),
    transcript: str | None = Form(default=None),
    language: str = Form(default="auto", pattern="^(auto|kn|en|hi)$"),
    task_id: str | None = Form(default=None),
    transcription_language: str | None = Form(default=None, pattern="^(en|hi|kn)$"),
    page_context: str | None = Form(default=None),
    demo_scenario: str | None = Form(default=None),
    user: dict = Depends(get_current_user),
    store: Store = Depends(get_store),
) -> VoiceTurnResponse:
    page: PageContext | None = None
    if page_context:
        if len(page_context) > 200_000:
            raise HTTPException(status_code=413, detail="The page description is too large.")
        try:
            page = PageContext.model_validate_json(page_context)
        except ValidationError as exc:
            logger.info("Rejected page_context with %s validation errors", exc.error_count())
            raise HTTPException(
                status_code=422,
                detail="The page description sent by the extension was not valid.",
            ) from exc

    audio_bytes = await audio.read() if audio else None
    mime_type = (audio.content_type if audio else "") or "audio/webm"

    return await handle_voice_turn(
        store=store,
        user=user,
        audio=audio_bytes,
        mime_type=mime_type,
        typed_text=transcript,
        language_request=language,
        task_id=task_id,
        page=page,
        demo_scenario=demo_scenario,
        transcription_language=transcription_language,
    )


@router.get("/demo-scenarios")
def list_demo_scenarios() -> dict[str, object]:
    return {
        "simulated": True,
        "notes": (
            "These pre-written sentences are used only by the demo speech provider. "
            "They are not transcripts of your microphone audio."
        ),
        "scenarios": demo_scenarios(),
    }
