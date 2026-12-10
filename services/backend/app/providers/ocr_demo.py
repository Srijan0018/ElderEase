"""Demo OCR provider — returns a fictional sample document, clearly labelled."""

from __future__ import annotations

from app.providers.base import OcrResult
from app.services.demo_data import DEMO_OCR_TEXT


class DemoOcrProvider:
    name = "demo"
    model = "demo-sample-document-v1"

    async def extract(self, *, content: bytes, mime_type: str, language: str) -> OcrResult:
        resolved = language if language in {"kn", "en", "hi"} else "en"
        return OcrResult(
            text=DEMO_OCR_TEXT[resolved],
            provider=self.name,
            language=resolved,
            simulated=True,
            warnings=[
                "Document scan is simulated in demo mode: this text comes from a pre-written fictional "
                "sample document, not from your uploaded file. No real OCR was performed."
            ],
        )
