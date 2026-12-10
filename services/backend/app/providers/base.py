"""Provider abstractions: speech-to-text, text-to-speech and OCR.

Every provider returns an explicit result object with `simulated` metadata so a
demo/heuristic response can never be mistaken for a live provider call.
"""

from __future__ import annotations

from dataclasses import dataclass, field


class ProviderUnavailable(Exception):
    """Raised when a configured provider cannot be used (missing key, quota...)."""


class ProviderError(Exception):
    """Raised when a provider call fails and the user must be told honestly."""


@dataclass
class SpeechResult:
    text: str
    language: str
    provider: str
    model: str
    simulated: bool
    confidence: float | None = None
    duration_ms: int | None = None
    detected_by: str = "provider"
    warnings: list[str] = field(default_factory=list)


@dataclass
class TtsResult:
    provider: str
    audio: bytes | None
    mime_type: str | None
    voice_name: str | None
    simulated: bool = False
    warning: str | None = None


@dataclass
class OcrResult:
    text: str
    provider: str
    language: str
    simulated: bool
    warnings: list[str] = field(default_factory=list)
