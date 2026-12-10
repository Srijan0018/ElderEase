"""Groq Whisper transcription; audio is sent only from the backend."""
from __future__ import annotations

import httpx
from app.core.config import settings
from app.providers.base import ProviderError, ProviderUnavailable, SpeechResult

URL = "https://api.groq.com/openai/v1/audio/transcriptions"
MIME_EXTENSIONS = {"audio/webm": "webm", "audio/wav": "wav", "audio/x-wav": "wav", "audio/mpeg": "mp3", "audio/mp4": "mp4", "audio/ogg": "ogg", "audio/flac": "flac"}
LANGUAGES = {"english": "en", "hindi": "hi", "kannada": "kn", "en": "en", "hi": "hi", "kn": "kn"}


class GroqSpeechProvider:
    def __init__(self) -> None:
        if not settings.groq_ready:
            raise ProviderUnavailable("Groq speech is selected but GROQ_API_KEY is not configured on the server.")

    async def transcribe(self, *, audio: bytes, mime_type: str, language: str | None, filename: str = "speech.webm", prompt: str | None = None) -> SpeechResult:
        del filename
        if not audio:
            raise ProviderError("The recording is empty. Please try again.")
        mime = mime_type.split(';')[0].strip().lower()
        extension = MIME_EXTENSIONS.get(mime)
        if not extension:
            raise ProviderError("Unsupported audio format. Please record WebM audio in Chrome.")
        data = {"model": settings.groq_stt_model, "response_format": "verbose_json", "temperature": "0"}
        if language:
            if language not in {'en', 'hi', 'kn'}:
                raise ProviderError("Unsupported language selection.")
            data['language'] = language
        if prompt:
            data['prompt'] = prompt[:300]
        try:
            async with httpx.AsyncClient(timeout=httpx.Timeout(90.0, connect=10.0)) as client:
                response = await client.post(URL, headers={"Authorization": f"Bearer {settings.groq_api_key}"}, data=data, files={"file": (f"recording.{extension}", audio, mime)})
        except httpx.HTTPError as exc:
            raise ProviderUnavailable("Groq speech service could not be reached. Check your connection and try again.") from exc
        if response.status_code in (401, 403):
            raise ProviderUnavailable("Groq rejected the server API key or does not permit this model.")
        if response.status_code == 429:
            raise ProviderUnavailable("Groq speech service is rate limited. Please try again later.")
        if response.status_code >= 400:
            raise ProviderError(f"Groq could not transcribe this recording (HTTP {response.status_code}). Check audio format, language and model availability.")
        try:
            payload = response.json()
            text = payload.get('text', '').strip()
            raw_lang = payload.get('language')
            detected = LANGUAGES.get(raw_lang.lower()) if isinstance(raw_lang, str) else None
            duration = payload.get('duration')
        except (ValueError, AttributeError, TypeError) as exc:
            raise ProviderError("Groq returned an invalid transcription response.") from exc
        if not text:
            raise ProviderError("No speech was recognized. Please try again.")
        return SpeechResult(text=text, language=language or detected or "", provider="groq", model=settings.groq_stt_model,
                            simulated=False, duration_ms=int(duration * 1000) if isinstance(duration, (int, float)) and 0 <= duration < 3600 else None,
                            detected_by="user_selected" if language else "provider" if detected else "unknown")
