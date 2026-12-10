"""Language identification + intent recognition.

Deliberately deterministic and explainable: phrase rules over the transcript.
No expected answer words are injected into speech recognition (which would bias
the provider); intent detection happens only after transcription.

An optional LLM refinement can be layered on top later without changing this
interface — the API always reports `method: "rules" | "llm" | "none"`.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

KANNADA_RE = re.compile(r"[\u0C80-\u0CFF]")
DEVANAGARI_RE = re.compile(r"[\u0900-\u097F]")
LATIN_RE = re.compile(r"[A-Za-z]")
PUNCT_RE = re.compile(r"[^\w\s\u0C80-\u0CFF\u0900-\u097F]", re.UNICODE)
SPACE_RE = re.compile(r"\s+")


def normalize(text: str) -> str:
    lowered = (text or "").lower()
    # Devanagari danda sits inside the Devanagari block, so strip it explicitly.
    lowered = lowered.replace("\u0964", " ").replace("\u0965", " ")
    cleaned = PUNCT_RE.sub(" ", lowered)
    return SPACE_RE.sub(" ", cleaned).strip()


ROMAN_KANNADA_HINTS = {
    "namaskara", "hejje", "tumbalu", "tumbisi", "beku", "nanage", "nanna", "nann",
    "sari", "beda", "dayavittu", "arji", "madbi", "maadi", "madi", "helu",
}
ROMAN_HINDI_HINTS = {
    "mujhe", "kijiye", "karen", "karna", "mera", "meri", "nahi", "haan", "dhanyavad",
    "batao", "samajh", "aavedan", "bhar", "bharna", "chahiye", "theek", "phir",
}


def detect_language(text: str, fallback: str = "en") -> tuple[str, str]:
    """Return (language, method) using script counts, then romanised hints."""
    kn = len(KANNADA_RE.findall(text or ""))
    hi = len(DEVANAGARI_RE.findall(text or ""))
    latin = len(LATIN_RE.findall(text or ""))
    if kn or hi:
        if kn >= hi and kn:
            return "kn", "script"
        return "hi", "script"
    tokens = set(normalize(text).split())
    kn_hits = len(tokens & ROMAN_KANNADA_HINTS)
    hi_hits = len(tokens & ROMAN_HINDI_HINTS)
    if kn_hits or hi_hits:
        if kn_hits > hi_hits:
            return "kn", "script"
        if hi_hits > kn_hits:
            return "hi", "script"
    if latin:
        return "en", "script"
    return fallback, "default"


INTENT_PHRASES: dict[str, list[str]] = {
    "switch_language": [
        "speak kannada", "speak in kannada", "speak english", "speak in english",
        "speak hindi", "speak in hindi", "ಕನ್ನಡದಲ್ಲಿ ಮಾತನಾಡಿ", "ಇಂಗ್ಲಿಷ್ ನಲ್ಲಿ",
        "कन्नड़ में बोलो", "हिंदी में बोलो", "अंग्रेजी में बोलो",
    ],
    "stop": [
        "stop listening", "stop", "cancel", "quiet", "be quiet",
        "ನಿಲ್ಲಿಸಿ", "ಸಾಕು", "ರದ್ದು ಮಾಡಿ", "रुक जाओ", "रोक दो", "बंद करो", "नहीं चाहिए",
        "bandh madi", "nillisi", "ruko", "band karo",
    ],
    "confirm": [
        "yes fill it", "yes please fill", "yes", "ok fill", "okay fill", "go ahead",
        "fill it", "fill the form", "please fill", "ಸರಿ ತುಂಬಿಸಿ", "ಹೌದು ತುಂಬಿಸಿ",
        "ಸರಿ", "ಹೌದು", "हाँ भर दो", "हाँ भर दीजिए", "हां भर दीजिए", "ठीक है भर दो",
        "हाँ", "हां", "ठीक है", "haan", "theek hai",
    ],
    "decline": [
        "no", "not now", "do not fill", "dont fill", "don't fill", "ಬೇಡ", "ಈಗ ಬೇಡ",
        "अभी नहीं", "नहीं भरो", "नहीं", "beda", "nahi",
    ],
    "repeat": [
        "repeat", "say again", "say that again", "again please", "ಪುನಃ ಹೇಳಿ",
        "ಮತ್ತೆ ಹೇಳಿ", "ದಯವಿಟ್ಟು ಪುನಃ", "फिर से बोलिए", "दोबारा कहिए", "phir se",
    ],
    "explain_field": [
        "what does this field mean", "what does this mean", "what is this field",
        "what should i write here", "what should i fill", "what do i write here",
        "explain this field", "explain this", "explain", "meaning of this",
        "ಈ ಪ್ರಶ್ನೆಯ ಅರ್ಥ ಏನು", "ಇದರ ಅರ್ಥ ಏನು", "ಈ ಜಾಗದಲ್ಲಿ ಏನು ಬರೆಯಬೇಕು", "ಅರ್ಥ ಏನು",
        "इस सवाल का मतलब क्या है", "इसका मतलब क्या है", "यहाँ क्या लिखना है", "मतलब क्या है",
        "samjhao", "matlab kya hai",
    ],
    "fill_form": [
        "help me fill this form", "help me fill the form", "fill this form", "fill the form",
        "help me fill", "complete this form", "fill this application", "help me apply",
        "use my saved information", "use my saved info", "use my information",
        "saved information", "saved details", "my details", "fill it for me",
        "ನನಗೆ ಈ ಅರ್ಜಿ ತುಂಬಲು ಸಹಾಯ ಮಾಡಿ", "ಈ ಅರ್ಜಿ ತುಂಬಲು ಸಹಾಯ ಮಾಡಿ", "ಈ ಅರ್ಜಿ ತುಂಬಿ",
        "ಫಾರ್ಮ್ ತುಂಬಿ", "ಈ ಫಾರ್ಮ್ ಭರ್ತಿ ಮಾಡಿ", "ನನ್ನ ಉಳಿಸಿದ ಮಾಹಿತಿ ಬಳಸಿ", "ನನ್ನ ಮಾಹಿತಿ ಬಳಸಿ",
        "ನನ್ನ ವಿವರ ಬಳಸಿ", "ಭರ್ತಿ ಮಾಡಿ",
        "मुझे यह फॉर्म भरने में मदद करें", "यह फॉर्म भरने में मदद करें", "फॉर्म भर दीजिए",
        "आवेदन भरने में मदद करें", "मेरी सहेजी गई जानकारी का उपयोग करें", "मेरे विवरण भर दो",
        "फॉर्म भरो", "भर दीजिए",
        "form bharna", "form bhar do", "form bharna hai", "aavedan bharna",
        "form tumbalu sahaya madi", "arji tumbalu sahaya madi", "nanage sahaya madi",
        "meri jankari use karo",
    ],
    "scan_document": [
        "scan this document", "scan document", "scan my document", "take a photo",
        "camera", "ದಾಖಲೆ ಸ್ಕ್ಯಾನ್ ಮಾಡಿ", "कागज़ स్కాన్ करें", "दस्तावेज़ स्कैन करें",
    ],
    "greeting": [
        "hello", "hi", "namaskara", "namaste", "good morning", "ನಮಸ್ಕಾರ", "नमस्ते",
    ],
    "help": [
        "what can you do", "help", "how do i use this", "ಸಹಾಯ", "मदद", "kaise use karu",
    ],
}

INTENT_PRIORITY = {
    "switch_language": 10,
    "stop": 9,
    "confirm": 8,
    "decline": 8,
    "repeat": 7,
    "explain_field": 6,
    "fill_form": 5,
    "scan_document": 4,
    "greeting": 3,
    "help": 2,
}

# Longer phrases are more specific ("yes fill it" beats "yes").
MIN_PHRASE_LENGTH = 2


@dataclass
class IntentResult:
    name: str
    matched_phrase: str | None
    method: str = "rules"
    score: float = 0.0


def classify_intent(text: str) -> IntentResult:
    normalized = normalize(text)
    if not normalized:
        return IntentResult("unknown", None, "none", 0.0)
    padded = f" {normalized} "
    best: IntentResult | None = None
    for intent, phrases in INTENT_PHRASES.items():
        for phrase in phrases:
            phrase_norm = normalize(phrase)
            if len(phrase_norm) < MIN_PHRASE_LENGTH:
                continue
            if f" {phrase_norm} " in padded or normalized == phrase_norm:
                score = len(phrase_norm.split()) + INTENT_PRIORITY.get(intent, 1) * 0.1
                if best is None or score > best.score:
                    best = IntentResult(intent, phrase, "rules", score)
    return best or IntentResult("unknown", None, "rules", 0.0)


def contains_kannada(text: str) -> bool:
    return bool(KANNADA_RE.search(text or ""))


def contains_devanagari(text: str) -> bool:
    return bool(DEVANAGARI_RE.search(text or ""))
