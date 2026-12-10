"""Shared API dependencies."""

from __future__ import annotations

from typing import Any

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.core.security import AuthError, decode_token
from app.db.store import Store, get_store
from app.services.auth_service import user_from_claims

bearer_scheme = HTTPBearer(auto_error=False)


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    store: Store = Depends(get_store),
) -> dict[str, Any]:
    if credentials is None or not credentials.credentials:
        raise AuthError("Please sign in to use ElderEase.")
    claims = decode_token(credentials.credentials)
    return user_from_claims(claims, store)


def get_db() -> Store:
    return get_store()
