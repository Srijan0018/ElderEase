"""Clearly-labelled demo fixtures.

Every value here is fictional and reserved for demonstration:
- the demo account is `demo@elderease.example`;
- names/addresses/numbers are invented, not real people's data;
- simulated transcripts/OCR output are flagged `simulated: true` in API responses.
"""

from __future__ import annotations

from typing import Any

DEMO_USER_ID = "usr_demo0000000001"
DEMO_EMAIL = "demo@elderease.example"
DEMO_FULL_NAME = "Manjula S. Rao"

DEMO_FACTS: list[dict[str, Any]] = [
    {"field_key": "full_name", "label": "Full name", "value": "Manjula S. Rao", "status": "user_confirmed"},
    {"field_key": "date_of_birth", "label": "Date of birth", "value": "1958-04-12", "status": "user_confirmed"},
    {
        "field_key": "address",
        "label": "Address",
        "value": "Flat 2B, Sample Residency, 12 Demo Street, Jayanagar, Bengaluru, Karnataka 560041",
        "status": "user_confirmed",
    },
    {"field_key": "city", "label": "City / District", "value": "Bengaluru", "status": "user_confirmed"},
    {"field_key": "state", "label": "State", "value": "Karnataka", "status": "user_confirmed"},
    {"field_key": "postal_code", "label": "PIN code", "value": "560041", "status": "user_confirmed"},
    {"field_key": "phone", "label": "Phone number", "value": "9876543210", "status": "user_confirmed"},
    {"field_key": "email", "label": "Email", "value": "manjula.rao@example.com", "status": "user_confirmed"},
    {"field_key": "annual_income", "label": "Annual income", "value": "180000", "status": "user_confirmed"},
    {"field_key": "occupation", "label": "Occupation", "value": "Retired school teacher", "status": "user_confirmed"},
    {"field_key": "gender", "label": "Gender", "value": "Female", "status": "user_confirmed"},
    {"field_key": "marital_status", "label": "Marital status", "value": "Widowed", "status": "user_confirmed"},
    {"field_key": "aadhaar_last4", "label": "Aadhaar (last 4 digits)", "value": "4321", "status": "document_confirmed"},
    {"field_key": "ration_card_number", "label": "Ration card number", "value": "RC-DEMO-88231", "status": "unverified"},
    {"field_key": "bank_account_number", "label": "Bank account number", "value": "001122334455", "status": "user_confirmed"},
    {"field_key": "ifsc_code", "label": "IFSC code", "value": "SBIN0001234", "status": "user_confirmed"},
    {"field_key": "spouse_name", "label": "Spouse's name", "value": "Late K. Rao", "status": "user_confirmed"},
]

# Simulated (not real) transcript fixtures used ONLY by the demo speech provider.
DEMO_TRANSCRIPTS: dict[str, dict[str, str]] = {
    "fill_form": {
        "kn": "ನನಗೆ ಈ ಅರ್ಜಿ ತುಂಬಲು ಸಹಾಯ ಮಾಡಿ.",
        "en": "Help me fill this form.",
        "hi": "मुझे यह फॉर्म भरने में मदद करें।",
    },
    "explain_field": {
        "kn": "ಈ ಪ್ರಶ್ನೆಯ ಅರ್ಥ ಏನು?",
        "en": "What does this field mean?",
        "hi": "इस सवाल का मतलब क्या है?",
    },
    "use_saved": {
        "kn": "ನನ್ನ ಉಳಿಸಿದ ಮಾಹಿತಿಯನ್ನು ಬಳಸಿ.",
        "en": "Use my saved information.",
        "hi": "मेरी सहेजी गई जानकारी का उपयोग करें।",
    },
    "confirm": {
        "kn": "ಸರಿ, ತುಂಬಿಸಿ.",
        "en": "Yes, please fill it.",
        "hi": "हाँ, भर दीजिए।",
    },
    "repeat": {
        "kn": "ದಯವಿಟ್ಟು ಪುನಃ ಹೇಳಿ.",
        "en": "Please say that again.",
        "hi": "कृपया फिर से बोलिए।",
    },
    "stop": {
        "kn": "ನಿಲ್ಲಿಸಿ.",
        "en": "Stop listening.",
        "hi": "रुकिए।",
    },
    "unclear": {
        "kn": "ಅದು... ಬೇರೆ ವಿಷಯ.",
        "en": "Something about the other thing.",
        "hi": "वह दूसरी बात है।",
    },
}

DEMO_OCR_TEXT: dict[str, str] = {
    "en": (
        "GOVERNMENT OF KARNATAKA — SAMPLE / DEMONSTRATION DOCUMENT\n"
        "Name: Manjula S. Rao\n"
        "Date of Birth: 12/04/1958\n"
        "Address: Flat 2B, Sample Residency, 12 Demo Street, Jayanagar, Bengaluru 560041\n"
        "Phone: 9876543210\n"
        "Aadhaar (last 4): 4321\n"
        "This is a fictional sample document for the ElderEase demo, not a real identity document."
    ),
    "kn": (
        "ಕರ್ನಾಟಕ ಸರ್ಕಾರ — ಮಾದರಿ / ಪ್ರದರ್ಶನ ದಾಖಲೆ\n"
        "ಹೆಸರು: ಮಂಜುಳಾ ಎಸ್. ರಾವ್\n"
        "ಜನ್ಮ ದಿನಾಂಕ: 12/04/1958\n"
        "ವಿಳಾಸ: ಫ್ಲಾಟ್ 2ಬಿ, ಸ್ಯಾಂಪಲ್ ರೆಸಿಡೆನ್ಸಿ, ಜಯನಗರ, ಬೆಂಗಳೂರು 560041\n"
        "ದೂರವಾಣಿ: 9876543210\n"
        "ಇದು ಎಲ್ಡರ್ಈಸ್ ಪ್ರದರ್ಶನಕ್ಕಾಗಿ ಸೃಷ್ಟಿಸಿದ ಕಾಲ್ಪನಿಕ ಮಾದರಿ ದಾಖಲೆ."
    ),
    "hi": (
        "कर्नाटक सरकार — नमूना / प्रदर्शन दस्तावेज़\n"
        "नाम: मंजुला एस. राव\n"
        "जन्म तिथि: 12/04/1958\n"
        "पता: फ्लैट 2बी, सैंपल रेसिडेंसी, जयनगर, बेंगलुरु 560041\n"
        "फ़ोन: 9876543210\n"
        "यह एल्डरईज़ प्रदर्शन के लिए बनाया गया काल्पनिक नमूना दस्तावेज़ है।"
    ),
}

DEMO_OCR_FIELDS: list[dict[str, str]] = [
    {"field_key": "full_name", "label": "Full name", "value": "Manjula S. Rao"},
    {"field_key": "date_of_birth", "label": "Date of birth", "value": "1958-04-12"},
    {
        "field_key": "address",
        "label": "Address",
        "value": "Flat 2B, Sample Residency, 12 Demo Street, Jayanagar, Bengaluru, Karnataka 560041",
    },
    {"field_key": "phone", "label": "Phone number", "value": "9876543210"},
    {"field_key": "aadhaar_last4", "label": "Aadhaar (last 4 digits)", "value": "4321"},
]


def demo_scenarios() -> list[dict[str, str]]:
    """Bilingual list used by the extension/web to drive an honest demo."""
    labels = {
        "fill_form": {
            "kn": "ಈ ಅರ್ಜಿ ತುಂಬಲು ಸಹಾಯ ಮಾಡಿ",
            "en": "Help me fill this form",
            "hi": "यह फ़ॉर्म भरने में मदद करें",
        },
        "explain_field": {
            "kn": "ಈ ಪ್ರಶ್ನೆಯ ಅರ್ಥ ಏನು?",
            "en": "What does this field mean?",
            "hi": "इस सवाल का मतलब क्या है?",
        },
        "use_saved": {
            "kn": "ನನ್ನ ಉಳಿಸಿದ ಮಾಹಿತಿ ಬಳಸಿ",
            "en": "Use my saved information",
            "hi": "मेरी सहेजी जानकारी का उपयोग करें",
        },
    }
    scenarios = []
    for intent, per_language in labels.items():
        for language, label in per_language.items():
            scenarios.append(
                {
                    "id": intent,
                    "language": language,
                    "label": label,
                    "transcript": DEMO_TRANSCRIPTS[intent][language],
                }
            )
    return scenarios
