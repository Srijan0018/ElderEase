"""Domain enums shared by schemas and services."""

from __future__ import annotations

from enum import Enum

LANGUAGE_CODES = ("kn", "en", "hi")


class Language(str, Enum):
    KANNADA = "kn"
    ENGLISH = "en"
    HINDI = "hi"


class FactStatus(str, Enum):
    UNVERIFIED = "unverified"
    USER_CONFIRMED = "user_confirmed"
    DOCUMENT_EXTRACTED = "document_extracted"
    DOCUMENT_CONFIRMED = "document_confirmed"
    REJECTED = "rejected"


APPROVED_FACT_STATUSES = {
    FactStatus.USER_CONFIRMED.value,
    FactStatus.DOCUMENT_CONFIRMED.value,
}

CONFIRMABLE_FACT_STATUSES = {
    FactStatus.UNVERIFIED.value,
    FactStatus.DOCUMENT_EXTRACTED.value,
}


class FactSource(str, Enum):
    USER_INPUT = "user_input"
    USER_SPEECH = "user_speech"
    DOCUMENT_OCR = "document_ocr"
    DEMO_SEED = "demo_seed"


class TaskState(str, Enum):
    IDLE = "idle"
    LISTENING = "listening"
    TRANSCRIBING = "transcribing"
    UNDERSTANDING = "understanding"
    INSPECTING_PAGE = "inspecting_page"
    MAPPING = "mapping"
    EXPLAINED = "explained"
    NEEDS_CLARIFICATION = "needs_clarification"
    AWAITING_CONFIRMATION = "awaiting_confirmation"
    FILLING = "filling"
    COMPLETED = "completed"
    CANCELLED = "cancelled"
    ERROR = "error"


class ProposalStatus(str, Enum):
    PROPOSED = "proposed"
    MISSING = "missing"
    UNCERTAIN = "uncertain"
    UNSUPPORTED = "unsupported"
    EXISTING_VALUE = "existing_value"
    BLOCKED = "blocked"


class ProposalSource(str, Enum):
    CONFIRMED_PROFILE = "confirmed_profile"
    DOCUMENT = "document"
    USER_SPEECH = "user_speech"
    USER_INPUT = "user_input"
    UNKNOWN = "unknown"


class FieldType(str, Enum):
    TEXT = "text"
    NUMBER = "number"
    DATE = "date"
    EMAIL = "email"
    TEL = "tel"
    TEXTAREA = "textarea"
    SELECT = "select"
    RADIO = "radio"
    CHECKBOX = "checkbox"
    PASSWORD = "password"
    FILE = "file"
    UNKNOWN = "unknown"


SENSITIVE_FACT_KEYS = {
    "full_name",
    "date_of_birth",
    "address",
    "address_line1",
    "address_line2",
    "phone",
    "email",
    "annual_income",
    "aadhaar_last4",
    "aadhaar_number",
    "bank_account_number",
    "ration_card_number",
}
