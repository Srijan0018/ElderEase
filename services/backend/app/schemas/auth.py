"""Auth + profile schemas."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, EmailStr, Field, field_validator

from app.schemas.common import LanguageCode


class RegisterRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    full_name: str = Field(min_length=2, max_length=120)
    preferred_language: LanguageCode = "en"


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class DemoSessionRequest(BaseModel):
    language: LanguageCode = "en"


class UserAccount(BaseModel):
    id: str
    email: str
    full_name: str
    preferred_language: LanguageCode
    auth_provider: str
    created_at: str


class Session(BaseModel):
    access_token: str
    token_type: Literal["bearer"] = "bearer"
    expires_in: int
    auth_mode: Literal["local", "supabase"]
    demo_user: bool
    user: UserAccount


class Preferences(BaseModel):
    language: LanguageCode = "en"
    speech_rate: float = Field(default=0.95, ge=0.5, le=1.5)
    voice_name: str | None = Field(default=None, max_length=120)
    tts_enabled: bool = True
    font_scale: Literal["normal", "large", "xlarge"] = "normal"
    high_contrast: bool = False
    reduce_motion: bool = False
    updated_at: str = ""


class PreferencesUpdate(BaseModel):
    language: LanguageCode | None = None
    speech_rate: float | None = Field(default=None, ge=0.5, le=1.5)
    voice_name: str | None = Field(default=None, max_length=120)
    tts_enabled: bool | None = None
    font_scale: Literal["normal", "large", "xlarge"] | None = None
    high_contrast: bool | None = None
    reduce_motion: bool | None = None


class SavedFact(BaseModel):
    id: str
    field_key: str
    label: str
    value: str
    language: LanguageCode | None = None
    status: Literal[
        "unverified", "user_confirmed", "document_extracted", "document_confirmed", "rejected"
    ]
    source: Literal["user_input", "user_speech", "document_ocr", "demo_seed"]
    sensitive: bool
    last_confirmed_at: str | None = None
    created_at: str
    updated_at: str


class FactCreate(BaseModel):
    field_key: str = Field(min_length=1, max_length=64, pattern=r"^[a-z0-9_]+$")
    value: str = Field(min_length=1, max_length=500)
    label: str | None = Field(default=None, max_length=120)
    language: LanguageCode | None = None
    status: Literal[
        "unverified", "user_confirmed", "document_extracted", "document_confirmed"
    ] = "unverified"
    source: Literal["user_input", "user_speech", "document_ocr"] = "user_input"
    confirm_now: bool = False


class FactUpdate(BaseModel):
    value: str | None = Field(default=None, min_length=1, max_length=500)
    label: str | None = Field(default=None, max_length=120)
    language: LanguageCode | None = None
    status: Literal[
        "unverified", "user_confirmed", "document_extracted", "document_confirmed", "rejected"
    ] | None = None


class ProfileResponse(BaseModel):
    user: UserAccount
    preferences: Preferences
    facts: list[SavedFact]


class ActivityRecord(BaseModel):
    id: str
    kind: str
    summary: str
    created_at: str


class ActivityList(BaseModel):
    activity: list[ActivityRecord]


class AccountDeleteRequest(BaseModel):
    confirm: str

    @field_validator("confirm")
    @classmethod
    def _must_confirm(cls, value: str) -> str:
        if value.strip().upper() != "DELETE":
            raise ValueError("Type DELETE to confirm account deletion.")
        return value
