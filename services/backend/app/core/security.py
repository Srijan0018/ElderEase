"""Authentication primitives: password hashing, JWTs, Supabase verification."""

from __future__ import annotations

import base64
import hashlib
import hmac
import logging
import secrets
from datetime import datetime, timedelta, timezone
from functools import lru_cache
from typing import Any

import jwt
from fastapi import HTTPException, status

from app.core.config import settings

logger = logging.getLogger(__name__)

PBKDF2_ITERATIONS = 240_000
_DUMMY_SALT = "elderease-dummy-salt"


class AuthError(HTTPException):
    def __init__(self, detail: str = "Not authenticated", code: str = "not_authenticated") -> None:
        super().__init__(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=detail,
            headers={"WWW-Authenticate": "Bearer", "X-EE-Error-Code": code},
        )


def hash_password(password: str) -> str:
    if len(password) < 8:
        raise ValueError("Password must be at least 8 characters long.")
    salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, PBKDF2_ITERATIONS)
    return "pbkdf2_sha256${}${}${}".format(
        PBKDF2_ITERATIONS,
        base64.b64encode(salt).decode(),
        base64.b64encode(digest).decode(),
    )


def verify_password(password: str, stored: str | None) -> bool:
    if not stored:
        # Constant-time-ish work to avoid trivial user enumeration by timing.
        hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), _DUMMY_SALT.encode(), PBKDF2_ITERATIONS)
        return False
    try:
        algorithm, iterations, salt_b64, digest_b64 = stored.split("$")
        if algorithm != "pbkdf2_sha256":
            return False
        salt = base64.b64decode(salt_b64)
        expected = base64.b64decode(digest_b64)
        actual = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, int(iterations))
        return hmac.compare_digest(actual, expected)
    except (ValueError, TypeError):
        return False


def create_access_token(*, subject: str, email: str, name: str = "", demo: bool = False) -> tuple[str, int]:
    expires_in = settings.auth_token_ttl_minutes * 60
    now = datetime.now(timezone.utc)
    payload: dict[str, Any] = {
        "sub": subject,
        "email": email,
        "name": name,
        "aud": "elderease",
        "iss": "elderease-backend",
        "iat": int(now.timestamp()),
        "exp": int((now + timedelta(seconds=expires_in)).timestamp()),
        "demo": demo,
    }
    token = jwt.encode(payload, settings.auth_jwt_secret, algorithm=settings.auth_jwt_algorithm)
    return token, expires_in


@lru_cache(maxsize=4)
def _jwks_client(supabase_url: str) -> jwt.PyJWKClient:
    return jwt.PyJWKClient(f"{supabase_url.rstrip('/')}/auth/v1/.well-known/jwks.json", cache_keys=True)


def decode_token(token: str) -> dict[str, Any]:
    """Verify a JWT issued either by this backend (local mode) or Supabase."""
    if settings.auth_mode_resolved == "supabase" and settings.supabase_url:
        try:
            if settings.supabase_jwt_secret:
                return jwt.decode(
                    token,
                    settings.supabase_jwt_secret,
                    algorithms=["HS256"],
                    options={"verify_aud": False},
                )
            signing_key = _jwks_client(settings.supabase_url.rstrip("/")).get_signing_key_from_jwt(token)
            return jwt.decode(
                token,
                signing_key.key,
                algorithms=["RS256", "ES256"],
                options={"verify_aud": False},
            )
        except jwt.PyJWTError as exc:  # pragma: no cover - depends on live Supabase
            logger.warning("Supabase token verification failed: %s", type(exc).__name__)
            raise AuthError("Your sign-in session is invalid or expired.", "invalid_token") from exc

    try:
        payload = jwt.decode(
            token,
            settings.auth_jwt_secret,
            algorithms=[settings.auth_jwt_algorithm],
            audience="elderease",
            issuer="elderease-backend",
        )
    except jwt.ExpiredSignatureError as exc:
        raise AuthError("Your sign-in session has expired. Please sign in again.", "expired_token") from exc
    except jwt.PyJWTError as exc:
        raise AuthError("Your sign-in session is invalid.", "invalid_token") from exc
    return payload


def reset_jwks_cache() -> None:
    """Used by tests when configuration changes."""
    _jwks_client.cache_clear()
