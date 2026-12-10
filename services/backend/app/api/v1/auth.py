"""Authentication routes.

Local mode: email/password with PBKDF2 hashes and backend-issued JWTs, plus a
clearly-labelled demo session. Supabase mode: the frontend signs in with
Supabase and the backend verifies the Supabase JWT (see /v1/auth/me).
"""

from __future__ import annotations

from fastapi import APIRouter, Depends

from app.api.deps import get_current_user
from app.core.config import settings
from app.db.store import Store, get_store
from app.schemas.auth import (
    DemoSessionRequest,
    LoginRequest,
    RegisterRequest,
    Session,
    UserAccount,
)
from app.services.auth_service import demo_session, login, register

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register", response_model=Session, status_code=201)
def register_account(request: RegisterRequest, store: Store = Depends(get_store)) -> Session:
    return register(request, store)


@router.post("/login", response_model=Session)
def login_account(request: LoginRequest, store: Store = Depends(get_store)) -> Session:
    return login(request, store)


@router.post("/demo", response_model=Session)
def create_demo_session(
    request: DemoSessionRequest | None = None, store: Store = Depends(get_store)
) -> Session:
    language = request.language if request else "en"
    return demo_session(language, store)


@router.get("/me", response_model=UserAccount)
def current_account(user: dict = Depends(get_current_user)) -> UserAccount:
    return UserAccount(
        id=user["id"],
        email=user["email"],
        full_name=user.get("full_name") or "",
        preferred_language=user.get("preferred_language") or "en",
        auth_provider=user.get("auth_provider") or "local",
        created_at=user["created_at"],
    )


@router.get("/mode")
def auth_mode() -> dict[str, object]:
    return {
        "mode": settings.auth_mode_resolved,
        "supabase_url": settings.supabase_url or None,
        "notes": (
            "Backend-issued local sessions. Supabase is optional."
            if settings.auth_mode_resolved == "local"
            else "Supabase Auth is used; the backend verifies Supabase JWTs."
        ),
    }
