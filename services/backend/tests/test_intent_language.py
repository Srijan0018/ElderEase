"""Intent + language identification tests (rules only, no provider needed)."""

from __future__ import annotations

import pytest

from app.services.intent_service import classify_intent, detect_language


@pytest.mark.parametrize(
    "utterance,intent",
    [
        ("Help me fill this form.", "fill_form"),
        ("Please use my saved information.", "fill_form"),
        ("What does this field mean?", "explain_field"),
        ("Please say that again.", "repeat"),
        ("Stop listening.", "stop"),
        ("Yes, please fill it.", "confirm"),
        ("No, not now.", "decline"),
        ("Hello", "greeting"),
        ("ನನಗೆ ಈ ಅರ್ಜಿ ತುಂಬಲು ಸಹಾಯ ಮಾಡಿ.", "fill_form"),
        ("ಈ ಪ್ರಶ್ನೆಯ ಅರ್ಥ ಏನು?", "explain_field"),
        ("ನನ್ನ ಉಳಿಸಿದ ಮಾಹಿತಿ ಬಳಸಿ.", "fill_form"),
        ("ದಯವಿಟ್ಟು ಪುನಃ ಹೇಳಿ.", "repeat"),
        ("ನಿಲ್ಲಿಸಿ.", "stop"),
        ("मुझे यह फॉर्म भरने में मदद करें।", "fill_form"),
        ("इस सवाल का मतलब क्या है?", "explain_field"),
        ("मेरी सहेजी गई जानकारी का उपयोग करें।", "fill_form"),
        ("फिर से बोलिए।", "repeat"),
        ("हाँ, भर दीजिए।", "confirm"),
        ("form bharna hai", "fill_form"),
        ("matlab kya hai", "explain_field"),
    ],
)
def test_intents(utterance: str, intent: str):
    assert classify_intent(utterance).name == intent


def test_unknown_intent():
    assert classify_intent("purple elephant").name == "unknown"
    assert classify_intent("").method == "none"


@pytest.mark.parametrize(
    "text,language",
    [
        ("ನನ್ನ ಹೆಸರು ಮಂಜುಳಾ", "kn"),
        ("मेरा नाम मंजुला है", "hi"),
        ("My name is Manjula", "en"),
        ("namaskara, nanage sahaya beku", "kn"),
        ("mujhe form bharna hai", "hi"),
    ],
)
def test_language_detection(text: str, language: str):
    detected, _method = detect_language(text)
    assert detected == language


def test_empty_text_falls_back():
    assert detect_language("", fallback="hi") == ("hi", "default")
