"""Explainable field-mapping rules (English + Kannada + Hindi + romanised).

A rule maps visible field wording to a semantic fact key. The mapping service
then decides whether the user has an approved value, a value needing
confirmation, or no value at all. No value is ever invented here.

This is intentionally a rules engine rather than an LLM: it is deterministic,
testable, offline and easy to explain to a reviewer. An LLM may later propose
extra candidates, but every proposal still passes through the same validation.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date


@dataclass(frozen=True)
class Rule:
    key: str
    weight: int
    patterns: tuple[str, ...]


# Rules that identify fields ElderEase must never fill automatically.
BLOCK_RULES: tuple[Rule, ...] = (
    Rule("declaration", 10, (r"\bdeclar", r"\bconsent\b", r"\bagree\b", r"\bundertaking\b",
                             "ಘೋಷಣ", "ಒಪ್ಪಿಗೆ", "ಘोषण", "सहमति")),
    Rule("signature", 10, (r"\bsignature\b", r"\bsign\b", "ಸಹಿ", "हस्ताक्षर")),
    Rule("office_use", 10, (r"office\s*use", r"for\s*official\s*use", r"\bverification\s*by\b",
                            "ಕಚೇರಿ ಬಳಕೆ", "कार्यालय उपयोग")),
    Rule("captcha", 10, (r"captcha", r"verification\s*code")),
    Rule("application_number", 8, (r"application\s*(no|number)", r"acknowledg", r"receipt",
                                   "ಅರ್ಜಿ ಸಂಖ್ಯೆ", "आवेदन संख्या")),
    Rule("bank_name", 8, (r"bank\s*name", r"branch\s*name", "ಬ್ಯಾಂಕ್ ಹೆಸರು", "बैंक का नाम")),
)

FIELD_RULES: tuple[Rule, ...] = (
    # --- identity -----------------------------------------------------
    Rule("father_name", 8, (r"father\s*s?\s*name", r"name\s*of\s*father",
                            "ತಂದೆಯ\s*ಹೆಸರು", "पिता\s*का\s*नाम")),
    Rule("spouse_name", 8, (r"spouse\s*s?\s*name", r"husband\s*s?\s*name", r"wife\s*s?\s*name",
                            "ಸಂಗಾತಿಯ\s*ಹೆಸರು", "ಗಂಡನ\s*ಹೆಸರು", "ಹೆಂಡತಿಯ\s*ಹೆಸರು",
                            "जीवनसाथी\s*का\s*नाम", "पति\s*का\s*नाम", "पत्नी\s*का\s*नाम")),
    Rule("full_name", 7, (r"full\s*name", r"applicant\s*s?\s*name",
                          r"name\s*of\s*(the\s*)?applicant", r"account\s*holder\s*name",
                          r"name\s*of\s*(the\s*)?pensioner", r"pensioner\s*s?\s*name",
                          "ಪೂರ್ಣ\s*ಹೆಸರು", "ಅರ್ಜುದಾರರ\s*ಹೆಸರು", "ಅರ್ಜಿದಾರರ\s*ಹೆಸರು",
                          "पूरा\s*नाम", "आवेदक\s*का\s*नाम", "नाम\s*पूरा")),
    Rule("full_name", 2, (r"^name$", r"\bname\b", "ಹೆಸರು", "नाम")),
    Rule("first_name", 6, (r"first\s*name", r"given\s*name", "ಮೊದಲ\s*ಹೆಸರು", "पहला\s*नाम")),
    Rule("last_name", 6, (r"last\s*name", r"surname", r"family\s*name", "ಕುಲನಾಮ", "उपनाम")),
    Rule("date_of_birth", 8, (r"date\s*of\s*birth", r"\bdob\b", r"birth\s*date", r"birthdate",
                              "ಜನ್ಮ\s*ದಿನಾಂಕ", "ಹುಟ್ಟಿದ\s*ದಿನಾಂಕ", "जन्म\s*तिथि", "जन्म\s*दिनांक")),
    Rule("age", 7, (r"^age$", r"\bage\b", "ವಯಸ್ಸು", "उम्र", "आयु")),
    Rule("gender", 7, (r"\bgender\b", r"\bsex\b", "ಲಿಂಗ", "लिंग")),
    Rule("marital_status", 8, (r"marital\s*status", r"marital", "ವೈವಾಹಿಕ", "वैवाहिक")),
    Rule("nationality", 7, (r"nationality", r"citizen", "ರಾಷ್ಟ್ರೀಯತೆ", "राष्ट्रीयता")),

    # --- contact / address -------------------------------------------
    Rule("address_line1", 7, (r"house\s*(no|number)", r"door\s*(no|number)", r"street",
                              r"address\s*line\s*1", r"building",
                              "ಮನೆ\s*ಸಂಖ್ಯೆ", "ರಸ್ತೆ", "ಮನೆ नंबर", "गली")),
    Rule("address", 8, (r"residential\s*address", r"permanent\s*address", r"full\s*address",
                        r"postal\s*address", r"communication\s*address", r"\baddress\b",
                        "ವಿಳಾಸ", "पता", "पूरा पता")),
    Rule("city", 8, (r"\bcity\b", r"\btown\b", r"\bdistrict\b", r"\bvillage\b", r"taluk", r"tehsil",
                     "ನಗರ", "ಜಿಲ್ಲೆ", "ಗ್ರಾಮ", "शहर", "जिला", "गाँव")),
    Rule("state", 8, (r"^state$", r"\bstate\b", r"ರಾಜ್ಯ", "राज्य")),
    Rule("postal_code", 8, (r"pin\s*code", r"\bpin\b", r"postal\s*code", r"\bzip\b",
                            "ಪಿನ್", "पिन", "डाक\s*कोड")),
    Rule("phone", 8, (r"mobile\s*(no|number)?", r"phone\s*(no|number)?", r"contact\s*(no|number)",
                      r"telephone", r"\btel\b", r"cell", r"whatsapp",
                      "ಮೊಬೈಲ್", "ದೂರವಾಣಿ", "फ़ोन", "फोन", "मोबाइल")),
    Rule("email", 8, (r"\be-?mail\b", "ಇಮೇಲ್", "ईमेल")),

    # --- financial / eligibility -------------------------------------
    Rule("annual_income", 9, (r"annual\s*income", r"yearly\s*income", r"total\s*income",
                              r"income\s*(per\s*annum|p\.a\.)", r"^income$",
                              "ವಾರ್ಷಿಕ\s*ಆದಾಯ", "ಆದಾಯ", "वार्षिक\s*आय", "आय")),
    Rule("occupation", 8, (r"occupation", r"profession", r"\bjob\b", r"employment",
                          "ಉದ್ಯೋಗ", "ವೃತ್ತಿ", "व्यवसाय", "पेशा")),
    Rule("aadhaar_last4", 9, (r"aadhaar.{0,20}last\s*(4|four)", r"last\s*(4|four).{0,20}aadhaar",
                              "ಆಧಾರ್.{0,10}(ಕೊನೆಯ|ಕಡೆಯ)", "आधार.{0,10}(अंतिम|आखिरी)")),
    Rule("aadhaar_number", 8, (r"aadhaar", r"aadhar", r"\buid\b", "ಆಧಾರ್", "आधार")),
    Rule("ration_card_number", 9, (r"ration\s*card", "ಪಡಿತರ", "पडितर", "राशन")),
    Rule("bank_account_number", 9, (r"account\s*(no|number)", r"bank\s*account",
                                    r"khata\s*(no|number)", r"ಖಾತೆ\s*ಸಂಖ್ಯೆ", r"खाता\s*संख्या")),
    Rule("ifsc_code", 9, (r"\bifsc\b", "ಐಎಫ್ಎಸ್ಸಿ", "आईएफएससी")),
    Rule("disability", 8, (r"disab", r"divyang", r"handicap", "ಅಂಗವೈಕಲ್ಯ", "विकलांग")),
    Rule("pension_type", 8, (r"pension\s*type", r"scheme", r"ಯೋಜನೆ", "योजना")),
)

DATE_FORMATS = ("%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y", "%d.%m.%Y", "%d/%m/%y", "%d-%m-%y", "%Y/%m/%d")


def normalize_text(text: str) -> str:
    lowered = (text or "").lower()
    lowered = lowered.replace("\u0964", " ").replace("\u0965", " ")
    lowered = re.sub(r"[^\w\s\u0C80-\u0CFF\u0900-\u097F]", " ", lowered)
    return re.sub(r"\s+", " ", lowered).strip()


def match_rules(text: str, rules: tuple[Rule, ...], *, exclude: set[str] | None = None) -> list[tuple[str, int, str]]:
    """Return [(key, weight, pattern)] for the strongest match per key."""
    normalized = normalize_text(text)
    if not normalized:
        return []
    results: dict[str, tuple[str, int, str]] = {}
    for rule in rules:
        if exclude and rule.key in exclude:
            continue
        for pattern in rule.patterns:
            if re.search(pattern, normalized, re.IGNORECASE):
                current = results.get(rule.key)
                if current is None or rule.weight > current[1]:
                    results[rule.key] = (rule.key, rule.weight, pattern)
                break
    return sorted(results.values(), key=lambda item: item[1], reverse=True)


def match_field(text: str) -> tuple[list[tuple[str, int, str]], list[tuple[str, int, str]]]:
    blocked = match_rules(text, BLOCK_RULES)
    if blocked:
        return [], blocked
    return match_rules(text, FIELD_RULES), []


def parse_date(value: str) -> str | None:
    cleaned = (value or "").strip().replace(",", "")
    cleaned = re.sub(r"\s+", " ", cleaned)
    for fmt in DATE_FORMATS:
        try:
            parsed = date.fromisoformat(cleaned) if fmt == "%Y-%m-%d" else None
            if parsed is None:
                from datetime import datetime

                parsed = datetime.strptime(cleaned, fmt).date()
            return parsed.isoformat()
        except ValueError:
            continue
    # e.g. "12 April 1958"
    try:
        from datetime import datetime

        parsed = datetime.strptime(cleaned, "%d %B %Y").date()
        return parsed.isoformat()
    except ValueError:
        return None


def digits_only(value: str) -> str:
    return re.sub(r"\D", "", value or "")


def normalize_phone(value: str) -> str | None:
    digits = digits_only(value)
    if digits.startswith("0091"):
        digits = digits[4:]
    elif digits.startswith("91") and len(digits) == 12:
        digits = digits[2:]
    if digits.startswith("0") and len(digits) == 11:
        digits = digits[1:]
    if len(digits) == 10 and digits[0] in "6789":
        return digits
    return None


OPTION_SYNONYMS: dict[str, dict[str, set[str]]] = {
    "gender": {
        "female": {"female", "f", "woman", "girl", "ಸ್ತ್ರೀ", "ಮಹಿಳೆ", "ಹೆಂಗಸು", "महिला", "स्त्री", "औरत"},
        "male": {"male", "m", "man", "boy", "ಪುರುಷ", "गಂಡು", "पुरुष", "आदमी", "लड़का"},
        "other": {"other", "transgender", "third gender", "ಇತರೆ", "अन्य", "तृतीय लिंग"},
    },
    "marital_status": {
        "married": {"married", "ವಿವಾಹಿತ", "विवाहित", "शादीशुदा"},
        "unmarried": {"unmarried", "single", "never married", "ಅವಿವಾಹಿತ", "अविवाहित", "कुंवारा", "कुँवारी"},
        "widowed": {"widowed", "widow", "widower", "ವಿಧವೆ", "ವಿಧುರ", "विधवा", "विधुर"},
        "divorced": {"divorced", "separated", "ವಿಚ್ಛೇದಿತ", "तलाकशुदा", "विच्छेदित"},
    },
    "disability": {
        "yes": {"yes", "y", "true", "haan", "ಹೌದು", "हाँ", "हां"},
        "no": {"no", "n", "false", "ಇಲ್ಲ", "नहीं"},
    },
}


def match_option(value: str, options: list[str], field_key: str | None) -> str | None:
    """Map a saved value onto an actual <select>/radio option label."""
    if not value or not options:
        return None
    normalized_value = normalize_text(value)
    normalized_options = [(option, normalize_text(option)) for option in options if option]

    for option, normalized_option in normalized_options:
        if normalized_option == normalized_value:
            return option

    synonyms = OPTION_SYNONYMS.get(field_key or "", {})
    value_group = None
    for group, words in synonyms.items():
        if normalized_value in words or any(word == normalized_value for word in words):
            value_group = group
            break
    if value_group:
        words = synonyms[value_group]
        for option, normalized_option in normalized_options:
            if normalized_option in words:
                return option

    # tolerant contains-match for longer labels ("Bengaluru Urban" vs "Bengaluru")
    for option, normalized_option in normalized_options:
        if len(normalized_value) >= 4 and normalized_value in normalized_option:
            return option
        if len(normalized_option) >= 4 and normalized_option in normalized_value:
            return option
    return None


def validate_value(
    field_key: str | None,
    field_type: str,
    value: str,
    options: list[str] | None = None,
) -> tuple[bool, str, str]:
    """Return (is_valid, transformed_value, reason). Never guesses a value."""
    options = options or []
    raw = (value or "").strip()
    if not raw:
        return False, "", "The saved value is empty."

    if field_type in ("select", "radio"):
        match = match_option(raw, options, field_key)
        if match is None:
            return False, raw, "The saved value does not match any option on the form."
        return True, match, ""

    if field_type == "date" or field_key == "date_of_birth":
        parsed = parse_date(raw)
        if not parsed:
            return False, raw, "The saved value is not a clear date."
        return True, parsed, ""

    if field_key in ("phone",) or field_type == "tel":
        phone = normalize_phone(raw)
        if not phone:
            return False, raw, "The saved phone number does not look like a 10-digit Indian mobile number."
        return True, phone, ""

    if field_key == "annual_income" or field_type == "number":
        digits = digits_only(raw)
        if not digits:
            return False, raw, "The saved value is not a number."
        return True, digits, ""

    if field_key == "aadhaar_last4":
        digits = digits_only(raw)
        if len(digits) < 4:
            return False, raw, "Expected the last four digits of the Aadhaar number."
        return True, digits[-4:], ""

    if field_key in ("postal_code",):
        digits = digits_only(raw)
        if len(digits) != 6:
            return False, raw, "An Indian PIN code has six digits."
        return True, digits, ""

    if field_type == "email" or field_key == "email":
        if not re.match(r"^[^@\s]+@[^@\s]+\.[A-Za-z]{2,}$", raw):
            return False, raw, "The saved value does not look like an email address."
        return True, raw, ""

    if field_key == "ifsc_code":
        cleaned = re.sub(r"\s", "", raw).upper()
        if not re.match(r"^[A-Z]{4}0[A-Z0-9]{6}$", cleaned):
            return False, raw, "The saved value is not a valid IFSC code."
        return True, cleaned, ""

    if field_key == "aadhaar_number":
        digits = digits_only(raw)
        if len(digits) == 12:
            return True, digits, ""
        return False, raw, "An Aadhaar number has twelve digits."

    if field_key == "bank_account_number":
        digits = digits_only(raw)
        if 6 <= len(digits) <= 20:
            return True, digits, ""
        return False, raw, "The saved bank account number has an unexpected length."

    if field_type == "checkbox":
        return False, raw, "Tick boxes are left for you to decide."

    return True, raw, ""
