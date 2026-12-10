"""OCR orchestration + structured extraction from document text.

Extraction is deliberately conservative: only labelled values are extracted,
and every extracted field is returned with `needs_confirmation: true`. An OCR
result is not identity verification and is never saved to the profile
automatically.
"""

from __future__ import annotations

import logging
import re

from fastapi import HTTPException, status

from app.core.config import settings
from app.providers.base import OcrResult, ProviderError, ProviderUnavailable
from app.providers.ocr_demo import DemoOcrProvider
from app.providers.ocr_google import GoogleVisionOcrProvider
from app.providers.ocr_tesseract import TesseractOcrProvider, installed_languages, tesseract_available
from app.schemas.documents import OcrField, OcrResponse
from app.services.mapping_rules import normalize_text, parse_date

logger = logging.getLogger(__name__)

LABEL_PATTERNS: dict[str, list[str]] = {
    "full_name": [r"^(full )?name$", r"^name of (the )?(applicant|pensioner)$", r"^applicant name$",
                  r"^ಹೆಸರು$", r"^पूरा नाम$", r"^नाम$"],
    "date_of_birth": [r"^(date of birth|dob|birth date)$", r"^ಜನ್ಮ ದಿನಾಂಕ$", r"^जन्म तिथि$", r"^जन्म दिनांक$"],
    "address": [r"^(address|residential address|permanent address|full address|postal address)$",
                r"^ವಿಳಾಸ$", r"^पता$"],
    "phone": [r"^(phone|mobile|telephone|contact)( number| no)?$", r"^दूरवाणी$", r"^ಮೊಬೈಲ್$",
              r"^ದೂರವಾಣಿ$", r"^फ़ोन$", r"^फोन$", r"^मोबाइल$"],
    "email": [r"^(e-?mail)( address)?$", r"^ईमेल$", r"^ಇಮೇಲ್$"],
    "aadhaar_last4": [r"^aadhaar( number)?( last 4| last four)?$", r"^aadhar( number)?$",
                      r"^ಆಧಾರ್$", r"^आधार$"],
}

EMAIL_RE = re.compile(r"[\w.+-]+@[\w-]+\.[A-Za-z]{2,}")


def _matches_label(label: str, key: str) -> bool:
    normalized = normalize_text(label)
    return any(re.fullmatch(pattern, normalized, re.IGNORECASE) for pattern in LABEL_PATTERNS[key])


def _clean_value(value: str) -> str:
    value = value.strip().strip("-–—: ")
    value = re.sub(r"\s+", " ", value)
    return value[:250]


def extract_fields(text: str) -> list[OcrField]:
    lines = [line for line in (text or "").splitlines()]
    found: dict[str, str] = {}

    for index, raw_line in enumerate(lines):
        line = raw_line.strip()
        if not line or len(line) > 300:
            continue
        match = re.match(r"^([^:：]{2,60})[:：]\s*(.*)$", line)
        if match:
            label, value = match.group(1), match.group(2)
        else:
            match = re.match(r"^([A-Za-z\u0C80-\u0CFF\u0900-\u097F ]{2,40}?)\s{2,}(.+)$", line)
            if not match:
                continue
            label, value = match.group(1), match.group(2)
        for key in LABEL_PATTERNS:
            if key in found or not _matches_label(label, key):
                continue
            value = _clean_value(value)
            if not value and index + 1 < len(lines):
                value = _clean_value(lines[index + 1])
            if value:
                found[key] = value
            break

    if "email" not in found:
        email_match = EMAIL_RE.search(text or "")
        if email_match:
            found["email"] = email_match.group(0)

    fields: list[OcrField] = []
    labels = {
        "full_name": "Full name",
        "date_of_birth": "Date of birth",
        "address": "Address",
        "phone": "Phone number",
        "email": "Email",
        "aadhaar_last4": "Aadhaar (last 4 digits)",
    }
    for key, label in labels.items():
        if key not in found:
            continue
        value = found[key]
        if key == "date_of_birth":
            parsed = parse_date(value)
            if not parsed:
                continue
            value = parsed
        elif key == "phone":
            digits = re.sub(r"\D", "", value)
            if digits.startswith("91") and len(digits) == 12:
                digits = digits[2:]
            if len(digits) != 10:
                continue
            value = digits
        elif key == "aadhaar_last4":
            digits = re.sub(r"\D", "", value)
            if len(digits) < 4:
                continue
            value = digits[-4:]
        elif key == "full_name":
            if len(value) < 3 or any(ch.isdigit() for ch in value):
                continue
        fields.append(
            OcrField(
                field_key=key,
                label=label,
                value=value,
                confidence=None,
                needs_confirmation=True,
            )
        )
    return fields


def _provider_chain() -> list[object]:
    resolved = settings.resolve_ocr_provider()
    providers: list[object] = []
    if resolved == "google":
        providers = [GoogleVisionOcrProvider()]
    elif resolved == "tesseract":
        providers = [TesseractOcrProvider()]
    elif resolved == "demo":
        providers = [DemoOcrProvider()]
    else:
        if settings.google_ready or settings.google_vision_api_key:
            providers.append(GoogleVisionOcrProvider())
        if tesseract_available():
            providers.append(TesseractOcrProvider())
        providers.append(DemoOcrProvider())
    return providers


async def extract_document(*, content: bytes, mime_type: str, language: str) -> OcrResponse:
    if not content:
        raise HTTPException(status_code=422, detail="The uploaded file is empty.")
    max_bytes = settings.max_upload_mb * 1024 * 1024
    if len(content) > max_bytes:
        raise HTTPException(
            status_code=413,
            detail=f"The file is larger than the {settings.max_upload_mb} MB limit.",
        )

    resolved_language = language if language in {"kn", "en", "hi"} else "en"
    chain = _provider_chain()
    last_unavailable: Exception | None = None
    result: OcrResult | None = None
    for provider in chain:
        try:
            result = await provider.extract(content=content, mime_type=mime_type, language=resolved_language)
            break
        except ProviderUnavailable as exc:
            last_unavailable = exc
            continue
        except ProviderError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc

    if result is None:
        detail = str(last_unavailable) if last_unavailable else "No OCR provider is available."
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=detail)

    fields = extract_fields(result.text)
    warnings = list(result.warnings)
    if result.simulated:
        warnings.append("This extraction is simulated demo data, not the content of your file.")
    if not fields:
        warnings.append(
            "No name, date of birth, address, phone, email or Aadhaar digits could be read reliably. "
            "Please check the scan or type the values yourself."
        )
    warnings.append(
        "Document scanning is not official verification. Check every value before using it in a form."
    )
    return OcrResponse(
        provider=result.provider,
        simulated=result.simulated,
        language=resolved_language,
        text=result.text,
        fields=fields,
        warnings=warnings,
    )


def provider_status() -> dict[str, object]:
    resolved = settings.resolve_ocr_provider()
    languages = installed_languages() if tesseract_available() else []
    if resolved == "google":
        configured = bool(settings.google_vision_api_key or settings.google_ready)
        notes = (
            "Google Cloud Vision (DOCUMENT_TEXT_DETECTION) configured. "
            "Kannada/Hindi recognition quality depends on image quality; every value requires confirmation."
        )
    elif resolved == "tesseract":
        configured = tesseract_available()
        notes = (
            "Local Tesseract OCR configured. Installed language packs: "
            + (", ".join(languages) if languages else "none detected")
        )
    elif resolved == "demo":
        configured = False
        notes = (
            "Demo OCR returns a pre-written fictional sample document, clearly labelled simulated. "
            "Configure Google Vision or install Tesseract for real OCR."
        )
    else:
        configured = bool(settings.google_vision_api_key or settings.google_ready or tesseract_available())
        notes = (
            "Auto: Google Vision when configured, otherwise local Tesseract when installed, "
            "otherwise clearly-labelled demo OCR."
        )
    return {
        "provider": resolved,
        "configured": configured,
        "simulated": resolved == "demo",
        "model": "google-vision" if resolved == "google" else ("tesseract" if resolved == "tesseract" else "demo-sample-document"),
        "notes": notes,
        "tesseract_languages": languages,
    }
