"""Google Cloud Vision OCR provider (DOCUMENT_TEXT_DETECTION).

Language hints are advisory: Google documents Hindi/Kannada support in Vision,
but accuracy for Indian scripts depends on document quality. The extraction
service passes through only provider text; it never invents confidence scores
(Vision does not return a reliable per-field confidence here).
"""

from __future__ import annotations

import base64
import logging

import httpx

from app.core.config import settings
from app.providers.base import OcrResult, ProviderError, ProviderUnavailable
from app.services.google_auth import get_google_access_token

logger = logging.getLogger(__name__)

LANGUAGE_HINTS = {
    "kn": ["kn", "en"],
    "hi": ["hi", "en"],
    "en": ["en"],
    "auto": ["kn", "hi", "en"],
}


class GoogleVisionOcrProvider:
    name = "google"
    model = "DOCUMENT_TEXT_DETECTION"

    def __init__(self) -> None:
        if not (settings.google_vision_api_key or settings.google_ready):
            raise ProviderUnavailable(
                "Google Cloud Vision OCR is not configured (GOOGLE_VISION_API_KEY or Google Cloud credentials required)."
            )

    async def extract(self, *, content: bytes, mime_type: str, language: str) -> OcrResult:
        if not content:
            raise ProviderError("The uploaded file was empty.")
        hints = LANGUAGE_HINTS.get(language, LANGUAGE_HINTS["auto"])
        payload = {
            "requests": [
                {
                    "image": {"content": base64.b64encode(content).decode("ascii")},
                    "features": [{"type": "DOCUMENT_TEXT_DETECTION"}],
                    "imageContext": {"languageHints": hints},
                }
            ]
        }
        url = "https://vision.googleapis.com/v1/images:annotate"
        headers: dict[str, str] = {}
        params: dict[str, str] = {}
        if settings.google_vision_api_key:
            params["key"] = settings.google_vision_api_key
        else:
            token = get_google_access_token()
            if not token:
                raise ProviderUnavailable("Google credentials could not be loaded for Vision OCR.")
            headers["Authorization"] = f"Bearer {token}"

        try:
            async with httpx.AsyncClient(timeout=60) as client:
                response = await client.post(url, params=params, headers=headers, json=payload)
        except httpx.HTTPError as exc:
            logger.warning("Google Vision network error: %s", type(exc).__name__)
            raise ProviderError("The document service could not be reached.") from exc

        if response.status_code in (401, 403):
            raise ProviderUnavailable("Google Cloud rejected the credentials used for document scanning.")
        if response.status_code >= 400:
            logger.warning("Google Vision failed with status %s", response.status_code)
            raise ProviderError("The document could not be read. Try a clearer photo.")

        body = response.json()
        responses = body.get("responses") or [{}]
        first = responses[0] if responses else {}
        if first.get("error"):
            message = str(first["error"].get("message", "unknown error"))
            logger.warning("Vision per-image error: %s", message[:120])
            raise ProviderError(
                "The document could not be read. Try a clearer, well-lit photo of the whole page."
            )

        text = ""
        annotation = first.get("fullTextAnnotation") or {}
        if isinstance(annotation, dict):
            text = str(annotation.get("text") or "")
        if not text:
            text = "\n".join(
                str(item.get("description") or "") for item in (first.get("textAnnotations") or [])[:1]
            )

        warnings: list[str] = []
        if language == "auto":
            warnings.append("Language was auto-detected from the document; verify extracted values.")
        return OcrResult(
            text=text.strip()[:20000],
            provider=self.name,
            language=language,
            simulated=False,
            warnings=warnings,
        )
