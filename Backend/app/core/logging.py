"""Structured, privacy-aware logging.

Rules (see docs/SECURITY.md):
- never log API keys, full ID numbers, addresses or document contents;
- transcripts are logged only as a character count unless DEBUG logging is on;
- every request gets an id so support can correlate without seeing data.
"""

from __future__ import annotations

import logging
import re
import sys
import uuid
from contextvars import ContextVar

from app.core.config import settings

request_id_var: ContextVar[str] = ContextVar("request_id", default="-")

_SENSITIVE_PATTERNS = [
    re.compile(r"(sk-[A-Za-z0-9_\-]{10,})"),
    re.compile(r"(AIza[0-9A-Za-z_\-]{20,})"),
    re.compile(r"(eyJ[A-Za-z0-9_\-]{10,}\.[A-Za-z0-9_\-]{5,}\.[A-Za-z0-9_\-]{5,})"),
    re.compile(r"\b(\d{12})\b"),  # Aadhaar-like numbers
]


def redact(message: str) -> str:
    for pattern in _SENSITIVE_PATTERNS:
        message = pattern.sub("[redacted]", message)
    return message


class RequestIdFilter(logging.Filter):
    def filter(self, record: logging.LogRecord) -> bool:  # noqa: A003
        record.request_id = request_id_var.get()
        record.msg = redact(str(record.msg))
        return True


def configure_logging() -> None:
    level = getattr(logging, settings.log_level.upper(), logging.INFO)
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(
        logging.Formatter("%(asctime)s %(levelname)s [%(request_id)s] %(name)s: %(message)s")
    )
    handler.addFilter(RequestIdFilter())
    root = logging.getLogger()
    root.handlers = [handler]
    root.setLevel(level)
    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.getLogger("uvicorn.access").setLevel(logging.WARNING)


def new_request_id() -> str:
    return uuid.uuid4().hex[:12]
