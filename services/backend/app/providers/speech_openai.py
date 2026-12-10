"""OpenAI speech-to-text provider (current `/v1/audio/transcriptions` API).

Model note (verified 2026-12): OpenAI recommends `gpt-transcribe` for recorded
speech; `gpt-4o-transcribe*` and `whisper-1` are deprecated with a 2027-02-26
shutdown date. The model is configurable via OPENAI_TRANSCRIPTION_MODEL.

`gpt-transcribe` performs language detection server-side (returns a `languages`
array) and supports `languages` hints. Deprecated models accept a single
ISO-639-1 `language` hint. We only send hints in the form each model documents.
"""

from __future__ import annotations

import logging
from typing import Any

import httpx

from app.core.config import settings
from app.providers.base import ProviderError, ProviderUnavailable, SpeechResult

logger = logging.getLogger(__name__)

_SUPPORTED_MIME = {
    "audio/webm": "webm",
    "audio/ogg": "ogg",
    "audio/wav": "wav",
    "audio/x-wav": "wav",
    "audio/mpeg": "mp3",
    "audio/mp3": "mp3",
    "audio/mp4": "mp4",
    "audio/m4a": "m4a",
    "audio/x-m4a": "m4a",
    "audio/flac": "flac",
}

_MIN_WORDS_FOR_AUTO = 1


class OpenAISpeechProvider:
    name = "openai"

    def __init__(self) -> None:
        if not settings.openai_ready:
            raise ProviderUnavailable("OPENAI_API_KEY is not configured.")

    @property
    def model(self) -> str:
        return settings.openai_transcription_model

    async def transcribe(
        self,
        *,
        audio: bytes,
        mime_type: str,
        language: str | None,
        filename: str = "speech.webm",
    ) -> SpeechResult:
        if not audio:
            raise ProviderError("The recording was empty. Please try again.")
        if len(audio) > 25 * 1024 * 1024:
            raise ProviderError("The recording is too large (maximum 25 MB). Please record a shorter message.")

        suffix = _SUPPORTED_MIME.get(mime_type.split(";")[0].strip().lower())
        if suffix is None:
            raise ProviderError(
                "The recorded audio format is not supported by the transcription provider. "
                "Please use the microphone in Chrome, or type your request."
            )

        files = {"file": (f"{filename.rsplit('.', 1)[0]}.{suffix}", audio, mime_type)}
        data: dict[str, Any] = {"model": self.model, "response_format": "json"}
        if language and not self.model.startswith("gpt-transcribe"):
            data["language"] = language

        headers = {"Authorization": f"Bearer {settings.openai_api_key}"}
        url = f"{settings.openai_base_url.rstrip('/')}/audio/transcriptions"
        try:
            async with httpx.AsyncClient(timeout=90) as client:
                response = await client.post(url, headers=headers, files=files, data=data)
        except httpx.HTTPError as exc:
            logger.warning("OpenAI transcription network error: %s", type(exc).__name__)
            raise ProviderError(
                "The speech service could not be reached. Please check the internet connection and try again."
            ) from exc

        if response.status_code == 401:
            raise ProviderUnavailable("The configured OpenAI key was rejected by the provider.")
        if response.status_code == 429:
            raise ProviderError("The speech service is busy (rate limit). Please wait a moment and try again.")
        if response.status_code >= 400:
            logger.warning("OpenAI transcription failed with status %s", response.status_code)
            raise ProviderError(
                "The speech service could not transcribe this recording. Please try again or type your request."
            )

        try:
            payload = response.json()
        except ValueError as exc:
            raise ProviderError("The speech service returned an unreadable response.") from exc

        text = str(payload.get("text") or "").strip()
        if not text:
            raise ProviderError(
                "No speech was recognised. Please speak a little louder, closer to the microphone, and try again."
            )

        detected = payload.get("languages") or []
        resolved = language or "en"
        if isinstance(detected, list) and detected:
            code = detected[0]
            if isinstance(code, dict):
                code = code.get("code") or code.get("language")
            if isinstance(code, str) and code.lower()[:2] in {"kn", "en", "hi"}:
                resolved = code.lower()[:2]
            elif isinstance(code, str) and code:
                resolved = language or "en"

        return SpeechResult(
            text=text,
            language=resolved,
            provider=self.name,
            model=self.model,
            simulated=False,
            confidence=None,  # the API does not return a calibrated confidence score
            detected_by="provider" if (isinstance(detected, list) and detected) else "user_selected",
            warnings=[],
        )
