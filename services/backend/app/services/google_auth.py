"""Google Cloud OAuth token helper (service account or Application Default Credentials).

We intentionally use the lightweight `google-auth` library instead of the large
per-product Google Cloud SDKs: all Google REST calls in this project are plain
HTTPS + bearer token, which keeps the backend deployable in a small container.
"""

from __future__ import annotations

import logging
import time
from pathlib import Path

from app.core.config import settings

logger = logging.getLogger(__name__)

_SCOPES = [
    "https://www.googleapis.com/auth/cloud-platform",
    "https://www.googleapis.com/auth/cloud-vision",
]

_token_cache: dict[str, float | str] = {"token": "", "expires_at": 0.0}


class GoogleAuthUnavailable(Exception):
    pass


def get_google_access_token(force_refresh: bool = False) -> str | None:
    """Return a cached OAuth access token, or None when no credentials exist."""
    if settings.google_access_token:
        return settings.google_access_token

    now = time.time()
    cached = str(_token_cache.get("token") or "")
    if cached and not force_refresh and float(_token_cache.get("expires_at") or 0) > now + 30:
        return cached

    credentials_path = settings.google_application_credentials
    if not credentials_path:
        return None

    path = Path(credentials_path)
    if not path.is_absolute():
        path = Path.cwd() / path
    if not path.exists():
        logger.error("GOOGLE_APPLICATION_CREDENTIALS points to a missing file.")
        return None

    try:
        import google.auth
        from google.auth.transport.requests import Request
        from google.oauth2 import service_account
    except ImportError as exc:  # pragma: no cover - dependency is in requirements
        logger.error("google-auth is not installed: %s", exc)
        return None

    try:
        if path.suffix == ".json":
            credentials = service_account.Credentials.from_service_account_file(str(path), scopes=_SCOPES)
        else:  # pragma: no cover - gcloud ADC file format without type field
            credentials, _ = google.auth.default(scopes=_SCOPES)
        credentials.refresh(Request())
        token = credentials.token or ""
        expiry = credentials.expiry.timestamp() if getattr(credentials, "expiry", None) else now + 3000
        _token_cache["token"] = token
        _token_cache["expires_at"] = expiry
        return token
    except Exception as exc:  # noqa: BLE001 - surface as configuration problem
        logger.error("Could not obtain a Google access token: %s", type(exc).__name__)
        return None


def reset_google_token_cache() -> None:
    _token_cache["token"] = ""
    _token_cache["expires_at"] = 0.0
