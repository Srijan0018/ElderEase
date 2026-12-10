"""Account provisioning for local (SQLite) and Supabase-authenticated users."""

from __future__ import annotations

import logging
from typing import Any

from fastapi import HTTPException, status

from app.core.security import create_access_token, hash_password, verify_password
from app.db.store import Store, get_store
from app.schemas.auth import LoginRequest, RegisterRequest, Session, UserAccount
from app.services.demo_data import (
    DEMO_EMAIL,
    DEMO_FACTS,
    DEMO_FULL_NAME,
    DEMO_USER_ID,
)

logger = logging.getLogger(__name__)


def _user_account(user: dict[str, Any]) -> UserAccount:
    return UserAccount(
        id=user["id"],
        email=user["email"],
        full_name=user.get("full_name") or "",
        preferred_language=user.get("preferred_language") or "en",
        auth_provider=user.get("auth_provider") or "local",
        created_at=user["created_at"],
    )


def _session_for(user: dict[str, Any], demo_user: bool) -> Session:
    token, expires_in = create_access_token(
        subject=user["id"], email=user["email"], name=user.get("full_name") or "", demo=demo_user
    )
    from app.core.config import settings

    return Session(
        access_token=token,
        expires_in=expires_in,
        auth_mode=settings.auth_mode_resolved,  # type: ignore[arg-type]
        demo_user=demo_user,
        user=_user_account(user),
    )


def seed_demo_user(store: Store | None = None) -> dict[str, Any]:
    store = store or get_store()
    existing = store.get_user(DEMO_USER_ID)
    if existing:
        return existing
    user = store.create_user(
        user_id=DEMO_USER_ID,
        email=DEMO_EMAIL,
        password_hash=None,
        full_name=DEMO_FULL_NAME,
        preferred_language="en",
        auth_provider="demo",
    )
    for fact in DEMO_FACTS:
        store.create_fact(
            DEMO_USER_ID,
            {
                "field_key": fact["field_key"],
                "label": fact["label"],
                "value": fact["value"],
                "status": fact["status"],
                "source": "demo_seed",
                "language": "en",
            },
        )
    store.add_activity(DEMO_USER_ID, "account", "Demo account created with fictional sample information.")
    logger.info("Seeded fictional demo account %s", DEMO_EMAIL)
    return user


def register(request: RegisterRequest, store: Store | None = None) -> Session:
    store = store or get_store()
    if store.get_user_by_email(request.email):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists. Please sign in instead.",
        )
    user = store.create_user(
        email=request.email,
        password_hash=hash_password(request.password),
        full_name=request.full_name,
        preferred_language=request.preferred_language,
        auth_provider="local",
    )
    store.add_activity(user["id"], "account", "Account created.")
    return _session_for(user, demo_user=False)


def login(request: LoginRequest, store: Store | None = None) -> Session:
    store = store or get_store()
    user = store.get_user_by_email(request.email)
    if not user or not verify_password(request.password, user.get("password_hash")):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Email or password is incorrect.",
        )
    return _session_for(user, demo_user=user.get("auth_provider") == "demo")


def demo_session(language: str = "en", store: Store | None = None) -> Session:
    store = store or get_store()
    seed_demo_user(store)
    store.update_preferences(DEMO_USER_ID, {"language": language})
    with_language = store.get_user(DEMO_USER_ID)
    user = with_language or seed_demo_user(store)
    return _session_for(user, demo_user=True)


def user_from_claims(claims: dict[str, Any], store: Store | None = None) -> dict[str, Any]:
    """Resolve the authenticated user, provisioning Supabase users on first sight."""
    store = store or get_store()
    subject = str(claims.get("sub") or "").strip()
    if not subject:
        raise HTTPException(status_code=401, detail="Sign-in token is missing a subject.")
    if subject == DEMO_USER_ID:
        return seed_demo_user(store)

    user = store.get_user(subject)
    if user:
        return user

    from app.core.config import settings

    if settings.auth_mode_resolved != "supabase":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="This account is no longer available. Please sign in again or create a new account.",
        )

    email = str(claims.get("email") or "").strip().lower()
    metadata = claims.get("user_metadata") or {}
    full_name = ""
    if isinstance(metadata, dict):
        full_name = str(metadata.get("full_name") or metadata.get("name") or "").strip()
    if not full_name:
        full_name = str(claims.get("name") or "").strip()
    if not email:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Sign-in token is missing an email address.",
        )
    user = store.ensure_user(
        user_id=subject,
        email=email,
        full_name=full_name or email.split("@")[0],
        preferred_language="en",
        auth_provider="supabase",
    )
    store.add_activity(user["id"], "account", "Account created through Supabase sign-in.")
    return user
