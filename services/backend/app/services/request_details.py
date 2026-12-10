"""Conservative, local English conversation extraction; values remain unverified.

Only explicit first-person statements and clearly marked corrections are accepted.
This is not a general-purpose language understanding system.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import datetime

MONTH = r"(?:January|February|March|April|May|June|July|August|September|October|November|December|Jan|Feb|Mar|Apr|Jun|Jul|Aug|Sep|Sept|Oct|Nov|Dec)"
DATE = rf"(?:\d{{1,2}}(?:st|nd|rd|th)?\s+(?:of\s+)?{MONTH}[, ]+\d{{4}}|{MONTH}\s+\d{{1,2}}(?:st|nd|rd|th)?[,]?\s+\d{{4}}|\d{{4}}-\d{{1,2}}-\d{{1,2}}|\d{{1,2}}[/-]\d{{1,2}}[/-]\d{{4}})"
END = r"(?=\s+(?:and\s+)?(?:i\s|i'm\s|my\s|please\s|but\s|not\s|can\s|who\s)|[,.!?;]|$)"
WORDS = r"[A-Za-z][A-Za-z'’\-]*(?:\s+[A-Za-z][A-Za-z'’\-]*){0,5}?"
NUMBER = r"(?:[\d,]+(?:\.\d+)?|(?:[a-z]+(?:[ -][a-z]+){0,5}))"

@dataclass
class Extracted:
    values: dict[str, str] = field(default_factory=dict)
    uncertain: set[str] = field(default_factory=set)


def _number(text: str) -> int | None:
    text = text.lower().strip().replace(',', '')
    if text.isdigit():
        return int(text)
    small = dict(zip(('zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen twenty thirty forty fifty sixty seventy eighty ninety').split(), list(range(20)) + list(range(20, 100, 10))))
    total = current = 0
    for word in text.replace('-', ' ').split():
        if word == 'and': continue
        if word in small: current += small[word]
        elif word == 'hundred' and current: current *= 100
        elif word in {'thousand', 'lakh', 'lakhs', 'crore', 'crores'} and current:
            total += current * {'thousand': 1000, 'lakh': 100000, 'lakhs': 100000, 'crore': 10000000, 'crores': 10000000}[word]; current = 0
        else: return None
    return total + current


def _date(value: str) -> str | None:
    value = re.sub(r'(?<=\d)(?:st|nd|rd|th)\b', '', value, flags=re.I)
    value = re.sub(r'\s+of\s+', ' ', value, flags=re.I).replace(',', '')
    value = re.sub(r'\bSept\b', 'Sep', value, flags=re.I)
    # A numeric date with two plausible month/day orders must be clarified.
    numeric = re.fullmatch(r'(\d{1,2})[/-](\d{1,2})[/-](\d{4})', value)
    if numeric and int(numeric[1]) <= 12 and int(numeric[2]) <= 12:
        return None
    for fmt in ('%Y-%m-%d', '%d/%m/%Y', '%d-%m-%Y', '%d %B %Y', '%d %b %Y', '%B %d %Y', '%b %d %Y'):
        try: return datetime.strptime(value, fmt).date().isoformat()
        except ValueError: pass
    return None


def extract_conversation(text: str) -> Extracted:
    result = Extracted()
    candidates: dict[str, list[str]] = {}
    def add(key: str, value: str) -> None:
        value = value.strip(' ,.;!?')[:200].strip()
        if value: candidates.setdefault(key, []).append(value)
    # Questions are explanations, not declarations of personal information.
    if re.search(r'\b(?:what (?:does|is|are)|can you explain|explain|what do you mean)\b', text, re.I):
        return result
    patterns = {
        'full_name': [rf"\b(?:my\s+(?:full\s+)?name\s+is|people\s+call\s+me|i(?:'m| am)\s+called|i(?:'m| am))\s+({WORDS}){END}"],
        'city': [rf"\b(?:i\s+live\s+in|i\s+reside\s+in|my\s+(?:city|town|village)\s+is)\s+({WORDS}){END}"],
        'address': [r"\b(?:my\s+(?:residential\s+)?address\s+is|i\s+live\s+at|i\s+reside\s+at)\s+(.+?)(?=,?\s+not\b|\s+and\s+my\b|[.!?;]|$)"],
        'phone': [r"\b(?:my\s+)?(?:phone|mobile|telephone)(?:\s+number)?\s+is\s+([+\w][\w\s+-]{3,100}?)(?=[,.!?;]|\s+and\s+my\b|$)"],
        'email': [r"\b(?:my\s+)?e-?mail(?:\s+address)?\s+is\s+([\w.+-]+@[\w.-]+\.[A-Za-z]{2,})", r"\b(?:my\s+)?e-?mail(?:\s+address)?\s+is\s+([\w.+-]+\s+at\s+[\w-]+(?:\s+dot\s+[\w-]+)+)"],
        'postal_code': [r"\b(?:my\s+)?(?:pin|postal|zip)(?:\s+code)?\s+is\s+(\d{6})\b"],
        'occupation': [rf"\bmy\s+(?:occupation|profession)\s+is\s+({WORDS}){END}"],
        'nationality': [rf"\bmy\s+nationality\s+is\s+({WORDS}){END}"],
        'gender': [rf"\bmy\s+gender\s+is\s+({WORDS}){END}"],
        'marital_status': [rf"\bmy\s+marital\s+status\s+is\s+({WORDS}){END}"],
        'age': [rf"\b(?:i(?:'m| am)\s+|my\s+age\s+is\s+)({NUMBER}?)\s+years?\s+old\b", rf"\bmy\s+age\s+is\s+({NUMBER}?)(?=[,.!?]|$)"],
        'annual_income': [rf"\b(?:my\s+)?(?:annual|yearly)\s+income\s+is\s+(?:rupees?\s+|rs\.?\s*)?({NUMBER}?)(?:\s+rupees?)?{END}", rf"\b(?:i\s+earn)\s+(?:rupees?\s+|rs\.?\s*)?({NUMBER}?)\s+(?:rupees?\s+)?(?:a|per)\s+year\b"],
        'date_of_birth': [rf"\b(?:my\s+)?(?:date\s+of\s+birth|birth\s*date|birthday|dob)\s+(?:is\s+)?(?:on\s+)?({DATE})", rf"\b(?:i\s+was\s+born\s+on|born\s+on)\s+(?:the\s+)?({DATE})", rf"\b({DATE})\s+is\s+my\s+birthday\b"],
    }
    # For explicit "X is Y, not Z" and "X is not Y. It is Z" corrections,
    # extract only the affirmative part, never the negated value.
    address_correction = re.search(r"\bmy\s+address\s+is\s+not\s+[^.!?]+[.!?]\s*it\s+is\s+(.+?)" + END, text, re.I)
    for key, regexes in patterns.items():
        if key == 'address' and address_correction:
            add(key, address_correction[1]); continue
        for pattern in regexes:
            for match in re.finditer(pattern, text, re.I):
                value = match[1].strip()
                if re.match(r'(?:not|no|unknown)\b', value, re.I):
                    result.uncertain.add(key); continue
                if key == 'full_name' and (re.match(r'(?:\d|\w+\s+years?\s+old\b|looking\b|trying\b|applying\b|from\b|in\b|here\b|happy\b|not\b|a\b|an\b)', value, re.I) or re.search(r'\b(?:years? old|need|want|help|born|filling|retired)\b', value, re.I)):
                    continue
                if key == 'date_of_birth':
                    parsed = _date(value)
                    if not parsed: result.uncertain.add(key); continue
                    value = parsed
                elif key == 'email':
                    value = re.sub(r'\s+at\s+', '@', value, flags=re.I)
                    value = re.sub(r'\s+dot\s+', '.', value, flags=re.I)
                elif key == 'phone':
                    digit_words = dict(zip('zero one two three four five six seven eight nine'.split(), '0123456789'))
                    tokens = value.lower().replace('-', ' ').split()
                    if all(token in digit_words for token in tokens):
                        value = ''.join(digit_words[token] for token in tokens)
                    elif not re.fullmatch(r'[+\d\s-]+', value):
                        result.uncertain.add(key); continue
                elif key in {'age', 'annual_income'}:
                    if key == 'annual_income': value = re.sub(r'\s+rupees?$', '', value, flags=re.I)
                    number = _number(value)
                    if number is None or (key == 'age' and not 0 <= number <= 125):
                        result.uncertain.add(key); continue
                    value = str(number)
                add(key, value)
    if (re.search(r"\b(?:my\s+)?(?:birthday|date\s+of\s+birth|dob)\s+is\b|\bi\s+was\s+born\s+on\b", text, re.I) and "date_of_birth" not in candidates) or re.search(r"\b(?:don't|do not|cannot|can't)\s+remember\b[^.!?]{0,50}\b(?:birthday|birth\s*date|date\s+of\s+birth|dob)\b", text, re.I):
        result.uncertain.add("date_of_birth")
    for key, values in candidates.items():
        unique = list(dict.fromkeys(v.casefold() for v in values))
        if len(unique) == 1 and key not in result.uncertain: result.values[key] = values[-1]
        else: result.uncertain.add(key)
    return result


def extract_request_details(text: str) -> dict[str, str]:
    """Compatibility wrapper for callers that only need unambiguous values."""
    return extract_conversation(text).values


def extract_answer(text: str, key: str | None) -> Extracted:
    """Interpret a short answer only in the context of the question just asked."""
    text = re.sub(r"^(?:it is|it's|that is)\s+", "", text.strip(), flags=re.I).strip(' .!?')
    if not text or len(text) > 120 or re.search(r"[?!;]|\b(?:yes|no|please|help|tell|explain|fill|use|not|don't|do not|maybe|unknown|remember|change)\b", text, re.I):
        return Extracted()
    prefixes = {
        'full_name': 'My name is ', 'date_of_birth': 'My birthday is ',
        'age': 'My age is ', 'city': 'My city is ', 'address': 'My address is ',
        'phone': 'My phone number is ', 'email': 'My email is ',
        'annual_income': 'My annual income is ', 'postal_code': 'My pin code is ',
        'occupation': 'My occupation is ', 'gender': 'My gender is ',
        'nationality': 'My nationality is ', 'marital_status': 'My marital status is ',
    }
    prefix = prefixes.get(key or '')
    return extract_conversation(prefix + text + '.') if prefix else Extracted()


def extract_page_details(text: str, page: object) -> Extracted:
    """Accept explicit values for recognised field labels on the inspected page.

    Do not infer unknown, ambiguous, blocked or sensitive controls. Values still
    go through the mapper and require user approval.
    """
    from app.services.mapping_rules import match_field
    from app.services.mapping_service import field_text

    result = Extracted()
    if re.search(r'\b(?:what (?:does|is|are)|can you explain|explain|what do you mean)\b', text, re.I):
        return result
    safe_keys = {'first_name', 'last_name', 'occupation', 'gender', 'marital_status', 'nationality', 'pension_type', 'disability'}
    found: dict[str, set[str]] = {}
    for item in getattr(page, 'fields', []):
        if not item.visible or item.type in {'checkbox', 'file', 'password', 'radio'}:
            continue
        matches, blocked = match_field(field_text(item))
        if blocked or not matches or matches[0][0] not in safe_keys:
            continue
        if len(matches) > 1 and matches[0][1] == matches[1][1]:
            continue
        label = item.display_label.strip().strip('*: ')
        if not 2 <= len(label) <= 80:
            continue
        pattern = r'\b(?:my|the)\s+' + re.escape(label) + r'\s+is\s+(.+?)(?=\s+and\s+my\b|,?\s+not\b|[,.!?;]|$)'
        for match in re.finditer(pattern, text, re.I):
            value = match[1].strip()[:200]
            if value and not re.match(r'(?:not|no|unknown)\b', value, re.I):
                found.setdefault(matches[0][0], set()).add(value)
            else:
                result.uncertain.add(matches[0][0])
    for key, values in found.items():
        if len(values) == 1 and key not in result.uncertain:
            result.values[key] = next(iter(values))
        else:
            result.uncertain.add(key)
    return result
