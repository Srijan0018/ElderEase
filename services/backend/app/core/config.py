"""Application configuration (environment-driven, no secrets in code)."""

from __future__ import annotations

import re
from functools import lru_cache
from pathlib import Path

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

REPO_ROOT = Path(__file__).resolve().parents[4]
BACKEND_ROOT = Path(__file__).resolve().parents[2]

LANGUAGE_CODES = ("kn", "en", "hi")

DEFAULT_TTS_VOICES: dict[str, str] = {
    # Google Cloud TTS Chirp 3: HD voices verified as GA for these locales.
    "kn": "kn-IN-Chirp3-HD-Aoede",
    "hi": "hi-IN-Chirp3-HD-Aoede",
    "en": "en-IN-Chirp3-HD-Aoede",
}


class Settings(BaseSettings):
    """Runtime settings loaded from environment variables / .env."""

    model_config = SettingsConfigDict(
        env_file=(str(REPO_ROOT / ".env"), ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    # --- Service ---------------------------------------------------------
    app_name: str = "ElderEase AI API"
    app_version: str = "0.1.0"
    environment: str = "development"
    log_level: str = "INFO"
    backend_base_url: str = "http://localhost:8000"
    frontend_url: str = "http://localhost:5173"
    demo_site_url: str = "http://localhost:5174"
    cors_origins: str = (
        "http://localhost:5173,http://localhost:5174,http://127.0.0.1:5173,"
        "http://127.0.0.1:5174"
    )
    cors_origin_regex: str = r"^(chrome-extension://[a-z]{32}|https://[a-z0-9-]+\.e2b\.app)$"
    rate_limit_per_minute: int = Field(default=120, ge=0)

    # --- Demo / providers ------------------------------------------------
    demo_mode: str = "auto"  # auto | on | off
    llm_provider: str = "none"  # none | openai | groq

    speech_provider: str = "auto"  # auto | openai | google | groq | demo
    groq_api_key: str = ""
    groq_stt_model: str = "whisper-large-v3"
    groq_chat_model: str = "openai/gpt-oss-20b"
    openai_api_key: str = ""
    openai_base_url: str = "https://api.openai.com/v1"
    openai_transcription_model: str = "gpt-transcribe"
    openai_chat_model: str = ""

    google_cloud_project_id: str = ""
    google_application_credentials: str = ""
    google_access_token: str = ""
    google_speech_location: str = "asia-southeast1"
    google_speech_model: str = "chirp_3"

    tts_provider: str = "auto"  # auto | google | browser | none
    google_tts_location: str = "global"
    tts_voices_json: str = ""

    ocr_provider: str = "auto"  # auto | google | tesseract | demo
    google_vision_api_key: str = ""
    tesseract_command: str = "tesseract"

    # --- Storage / auth --------------------------------------------------
    data_backend: str = "sqlite"  # sqlite | supabase
    data_dir: str = "data"
    database_path: str = "data/elderease.db"
    max_upload_mb: int = Field(default=10, ge=1, le=50)
    # Optional: path to a built web app (apps/web/dist). When set, FastAPI also
    # serves the SPA so a single container can host API + website.
    web_dist_dir: str = ""

    auth_mode: str = "local"  # local | supabase
    auth_jwt_secret: str = "dev-only-change-me-elderease-local-secret"
    auth_jwt_algorithm: str = "HS256"
    auth_token_ttl_minutes: int = 720

    supabase_url: str = ""
    supabase_anon_key: str = ""
    supabase_service_role_key: str = ""
    supabase_jwt_secret: str = ""
    supabase_document_bucket: str = "documents"

    @field_validator("demo_mode", "speech_provider", "tts_provider", "ocr_provider", "auth_mode", "data_backend", "llm_provider")
    @classmethod
    def _known_modes(cls, value: str) -> str:
        return value.strip().lower()

    # --- Derived helpers -------------------------------------------------
    @property
    def data_path(self) -> Path:
        path = Path(self.data_dir)
        if not path.is_absolute():
            path = REPO_ROOT / path
        return path

    @property
    def database_file(self) -> Path:
        path = Path(self.database_path)
        if not path.is_absolute():
            path = REPO_ROOT / path
        return path

    @property
    def upload_dir(self) -> Path:
        return self.data_path / "uploads"

    @property
    def web_dist_path(self) -> Path | None:
        if not self.web_dist_dir.strip():
            return None
        path = Path(self.web_dist_dir.strip())
        if not path.is_absolute():
            path = REPO_ROOT / path
        return path

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    @property
    def tts_voice_map(self) -> dict[str, str]:
        import json

        voices = dict(DEFAULT_TTS_VOICES)
        if self.tts_voices_json:
            try:
                override = json.loads(self.tts_voices_json)
                if isinstance(override, dict):
                    for key, value in override.items():
                        if key in LANGUAGE_CODES and isinstance(value, str) and value.strip():
                            voices[key] = value.strip()
            except (ValueError, TypeError):
                pass
        return voices

    @property
    def google_credentials_configured(self) -> bool:
        return bool(self.google_access_token or self.google_application_credentials)

    @property
    def google_ready(self) -> bool:
        return bool(self.google_cloud_project_id) and self.google_credentials_configured

    @property
    def openai_ready(self) -> bool:
        return bool(self.openai_api_key.strip())

    @property
    def groq_ready(self) -> bool:
        return bool(self.groq_api_key.strip())

    def resolve_speech_provider(self) -> str:
        if self.speech_provider != "auto":
            return self.speech_provider
        if self.openai_ready:
            return "openai"
        if self.google_ready:
            return "google"
        return "demo"

    def resolve_tts_provider(self) -> str:
        if self.tts_provider != "auto":
            return self.tts_provider
        if self.google_ready:
            return "google"
        return "browser"

    def resolve_ocr_provider(self) -> str:
        if self.ocr_provider != "auto":
            return self.ocr_provider
        if self.google_ready or self.google_vision_api_key:
            return "google"
        return "demo"

    @property
    def is_demo(self) -> bool:
        if self.demo_mode == "on":
            return True
        if self.demo_mode == "off":
            return False
        return self.resolve_speech_provider() == "demo"

    @property
    def supabase_ready(self) -> bool:
        return bool(self.supabase_url and self.supabase_service_role_key)

    @property
    def auth_mode_resolved(self) -> str:
        if self.auth_mode == "supabase" and self.supabase_url:
            return "supabase"
        return "local"

    def has_preview_origin(self, origin: str) -> bool:
        """Allow Arena preview hosts without hard-coding a sandbox id."""
        if re.match(self.cors_origin_regex, origin):
            return True
        return origin in self.cors_origin_list


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
