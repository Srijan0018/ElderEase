"""Google Cloud Speech-to-Text v2 provider (chirp_3 by default).

Verified 2026-12:
- API: `POST https://{location}-speech.googleapis.com/v2/projects/{project}/
  locations/{location}/recognizers/_:recognize`
- `chirp_3` supports kn-IN/en-IN/hi-IN, requires a regional/multi-regional
  endpoint (not `global`) and supports language-agnostic decoding via
  `languageCodes: ["auto"]`.
- Confidence scores from chirp models are not meaningful, so we do not report
  one (see the provider docs).
"""

from __future__ import annotations

import base64
import logging

import httpx

from app.core.config import settings
from app.providers.base import ProviderError, ProviderUnavailable, SpeechResult
from app.services.google_auth import get_google_access_token

logger = logging.getLogger(__name__)


class GoogleSpeechProvider:
    name = "google"

    def __init__(self) -> None:
        if not settings.google_ready:
            raise ProviderUnavailable(
                "Google Cloud Speech-to-Text is not configured "
                "(GOOGLE_CLOUD_PROJECT_ID + credentials are required)."
            )

    @property
    def model(self) -> str:
        return settings.google_speech_model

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
        token = get_google_access_token()
        if not token:
            raise ProviderUnavailable(
                "Google credentials could not be loaded. Check GOOGLE_APPLICATION_CREDENTIALS."
            )

        location = settings.google_speech_location or "asia-southeast1"
        project = settings.google_cloud_project_id
        url = (
            f"https://{location}-speech.googleapis.com/v2/projects/{project}"
            f"/locations/{location}/recognizers/_:recognize"
        )

        hint_languages = [f"{language}-IN"] if language in {"kn", "hi"} else (["en-IN"] if language == "en" else [])
        if self.model == "chirp_3" and not hint_languages:
            language_codes = ["auto"]
        elif self.model == "chirp_3":
            # Chirp 3 can be conditioned on expected locales.
            language_codes = hint_languages
        else:
            language_codes = hint_languages or ["en-IN"]

        payload = {
            "config": {
                "autoDecodingConfig": {},
                "languageCodes": language_codes,
                "model": self.model,
            },
            "content": base64.b64encode(audio).decode("ascii"),
        }
        if mime_type:
            payload["config"]["autoDecodingConfig"] = {}

        try:
            async with httpx.AsyncClient(timeout=90) as client:
                response = await client.post(
                    url, headers={"Authorization": f"Bearer {token}"}, json=payload
                )
        except httpx.HTTPError as exc:
            logger.warning("Google STT network error: %s", type(exc).__name__)
            raise ProviderError(
                "The speech service could not be reached. Please check the internet connection and try again."
            ) from exc

        if response.status_code in (401, 403):
            raise ProviderUnavailable("Google Cloud rejected the configured credentials or permissions.")
        if response.status_code >= 400:
            logger.warning("Google STT failed with status %s", response.status_code)
            raise ProviderError(
                "Google speech recognition could not process this recording. Please try again."
            )

        data = response.json()
        results = data.get("results") or []
        transcript = ""
        detected_language = language or "en"
        for result in results:
            alternatives = result.get("alternatives") or []
            if alternatives:
                transcript += alternatives[0].get("transcript", "")
                code = alternatives[0].get("languageCode") or ""
                if isinstance(code, str) and code[:2].lower() in {"kn", "en", "hi"}:
                    detected_language = code[:2].lower()
        transcript = transcript.strip()
        if not transcript:
            raise ProviderError(
                "No speech was recognised. Please speak a little louder and closer to the microphone."
            )

        return SpeechResult(
            text=transcript,
            language=detected_language,
            provider=self.name,
            model=self.model,
            simulated=False,
            confidence=None,  # chirp does not return a meaningful confidence score
            detected_by="provider" if not language else "user_selected",
            warnings=[],
        )
