"""Google Cloud Text-to-Speech provider (Chirp 3: HD voices).

Voice identifiers below were checked against the Google voice list (2026-11):
Kannada, Hindi and Indian English are available as `*-IN-Chirp3-HD-*` voices.
Chirp 3 voices ignore `pitch`, so we only send speaking rate, and we never claim
a voice exists for a language unless Google lists it. If a call fails the
service reports it honestly and the client may use its *detected* browser voice.
"""

from __future__ import annotations

import base64
import logging

import httpx

from app.core.config import settings
from app.providers.base import ProviderError, ProviderUnavailable, TtsResult
from app.services.google_auth import get_google_access_token

logger = logging.getLogger(__name__)

LOCALE_BY_LANGUAGE = {"kn": "kn-IN", "hi": "hi-IN", "en": "en-IN"}


class GoogleTtsProvider:
    name = "google"

    def __init__(self) -> None:
        if not settings.google_ready:
            raise ProviderUnavailable(
                "Google Cloud Text-to-Speech is not configured "
                "(GOOGLE_CLOUD_PROJECT_ID + credentials are required)."
            )

    def voice_for(self, language: str, requested: str | None = None) -> str:
        if requested and requested.strip():
            return requested.strip()
        max_chars = 1500
        return settings.tts_voice_map.get(language, settings.tts_voice_map["en"])[:max_chars]

    async def synthesize(
        self, *, text: str, language: str, speaking_rate: float, voice_name: str | None = None
    ) -> TtsResult:
        token = get_google_access_token()
        if not token:
            raise ProviderUnavailable("Google credentials could not be loaded for text-to-speech.")

        locale = LOCALE_BY_LANGUAGE.get(language, "en-IN")
        voice = self.voice_for(language, voice_name)
        if not voice.startswith(locale):
            # Guard against a misconfigured voice for the language: a kn-IN voice
            # cannot read Hindi text and vice versa.
            raise ProviderError(
                f"The configured voice '{voice}' does not match language {language} ({locale})."
            )

        rate = max(0.5, min(1.5, float(speaking_rate)))
        payload = {
            "input": {"text": text[:1500]},
            "voice": {"languageCode": locale, "name": voice},
            "audioConfig": {"audioEncoding": "MP3", "speakingRate": rate, "sampleRateHertz": 24000},
        }
        try:
            async with httpx.AsyncClient(timeout=45) as client:
                response = await client.post(
                    "https://texttospeech.googleapis.com/v1/text:synthesize",
                    headers={"Authorization": f"Bearer {token}"},
                    json=payload,
                )
        except httpx.HTTPError as exc:
            logger.warning("Google TTS network error: %s", type(exc).__name__)
            raise ProviderError("The voice service could not be reached.") from exc

        if response.status_code in (401, 403):
            raise ProviderUnavailable("Google Cloud rejected the credentials used for text-to-speech.")
        if response.status_code >= 400:
            logger.warning("Google TTS failed with status %s", response.status_code)
            raise ProviderError("The selected voice could not speak this text.")

        audio_b64 = response.json().get("audioContent")
        if not audio_b64:
            raise ProviderError("The voice service returned no audio.")
        return TtsResult(
            provider="google",
            audio=base64.b64decode(audio_b64),
            mime_type="audio/mpeg",
            voice_name=voice,
            simulated=False,
        )
