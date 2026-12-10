"""Text-to-speech orchestration.

Google Cloud TTS is the preferred provider (Chirp 3: HD voices exist for
kn-IN, hi-IN and en-IN). When it is not configured or fails, we return
`provider: "browser"` and let the client use the browser's Web Speech API —
but only after the client checks that a voice for that language actually
exists. We never return silent or fabricated audio.
"""

from __future__ import annotations

import base64
import logging

from app.core.config import settings
from app.providers.base import ProviderError, ProviderUnavailable
from app.providers.tts_google import GoogleTtsProvider
from app.schemas.voice import TtsRequest, TtsResponse

logger = logging.getLogger(__name__)

BROWSER_WARNING = (
    "Server-side text-to-speech is not configured, so your browser's own voice will be used. "
    "ElderEase checks whether your browser has a Kannada/Hindi/English voice; if it does not, "
    "the words are shown on screen instead of being spoken."
)


def _browser_response(request: TtsRequest, warning: str = BROWSER_WARNING) -> TtsResponse:
    return TtsResponse(
        provider="browser",
        audio_base64=None,
        mime_type=None,
        language=request.language,
        voice_name=None,
        simulated=False,
        warning=warning,
    )


async def synthesize(request: TtsRequest) -> TtsResponse:
    provider = settings.resolve_tts_provider()
    if provider == "none":
        return TtsResponse(
            provider="none",
            language=request.language,
            warning="Text-to-speech is disabled by configuration. The message is shown on screen.",
        )
    if provider != "google":
        return _browser_response(request)

    try:
        client = GoogleTtsProvider()
        result = await client.synthesize(
            text=request.text,
            language=request.language,
            speaking_rate=request.speaking_rate,
            voice_name=request.voice_name,
        )
    except ProviderUnavailable as exc:
        logger.info("TTS falling back to browser: %s", exc)
        return _browser_response(request, f"Google Text-to-Speech is unavailable ({exc}). Using your browser's voice instead.")
    except ProviderError as exc:
        logger.warning("TTS provider error: %s", exc)
        return _browser_response(request, f"The Google voice could not speak this message. Using your browser's voice instead.")

    if not result.audio:
        return _browser_response(request, "The voice service returned no audio. Using your browser's voice instead.")

    return TtsResponse(
        provider="google",
        audio_base64=base64.b64encode(result.audio).decode("ascii"),
        mime_type=result.mime_type or "audio/mpeg",
        language=request.language,
        voice_name=result.voice_name,
        simulated=False,
        warning=None,
    )


def provider_status() -> dict[str, object]:
    resolved = settings.resolve_tts_provider()
    if resolved == "google":
        voices = settings.tts_voice_map
        notes = (
            "Google Cloud Text-to-Speech (Chirp 3: HD) configured. Voices: "
            + ", ".join(f"{code}={voice}" for code, voice in voices.items())
            + ". Chirp 3 voice list checked against Google documentation (2026-11); "
            "run a live synthesis test to confirm your project has access."
        )
        configured = settings.google_ready
    elif resolved == "none":
        notes = "Text-to-speech disabled."
        configured = False
    else:
        notes = (
            "No server TTS configured. The client uses the browser Web Speech API only after "
            "detecting a matching voice; otherwise the text is shown, not spoken."
        )
        configured = False
    return {
        "provider": resolved,
        "configured": configured,
        "simulated": False,
        "model": "chirp3-hd" if resolved == "google" else "browser-speech-synthesis",
        "notes": notes,
        "voices": settings.tts_voice_map if resolved == "google" else {},
    }
