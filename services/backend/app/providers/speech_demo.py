"""Demo speech provider — SIMULATED transcripts, clearly labelled.

It never pretends to have listened to the real audio. It returns one of the
fictional reference sentences in the requested language so the rest of the
pipeline (intent → form mapping → confirmation → fill) can be demonstrated
without API credentials.
"""

from __future__ import annotations

from app.providers.base import SpeechResult
from app.services.demo_data import DEMO_TRANSCRIPTS


class DemoSpeechProvider:
    name = "demo"

    model = "demo-scenario-v1"

    async def transcribe(
        self,
        *,
        audio: bytes,
        mime_type: str,
        language: str | None,
        filename: str = "speech.webm",
        demo_scenario: str | None = None,
    ) -> SpeechResult:
        resolved = language if language in {"kn", "en", "hi"} else "en"
        scenario = demo_scenario if demo_scenario in DEMO_TRANSCRIPTS else "fill_form"
        text = DEMO_TRANSCRIPTS[scenario][resolved]
        return SpeechResult(
            text=text,
            language=resolved,
            provider=self.name,
            model=self.model,
            simulated=True,
            confidence=None,
            detected_by="user_selected",
            warnings=[
                "Speech recognition is simulated in demo mode: this transcript is a pre-written "
                "sample, not the result of recognising your audio. Configure a speech provider for real recognition."
            ],
        )
