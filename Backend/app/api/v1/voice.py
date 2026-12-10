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
from app.services.demo_data import demo_scenarios

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/voice", tags=["voice"])


@router.post("/turn", response_model=VoiceTurnResponse)
async def voice_turn(
    audio: UploadFile | None = File(default=None),
    transcript: str | None = Form(default=None),
    language: str = Form(default="auto", pattern="^(auto|kn|en|hi)$"),
    task_id: str | None = Form(default=None),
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
