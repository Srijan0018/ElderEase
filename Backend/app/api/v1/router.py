"""Versioned API v1 router."""

from fastapi import APIRouter

from app.api.v1 import auth, documents, forms, health, ocr, profile, providers, tasks, tts, voice

api_router = APIRouter()
api_router.include_router(health.router)
api_router.include_router(auth.router)
api_router.include_router(profile.router)
api_router.include_router(documents.router)
api_router.include_router(ocr.router)
api_router.include_router(voice.router)
api_router.include_router(tasks.router)
api_router.include_router(forms.router)
api_router.include_router(tts.router)
api_router.include_router(providers.router)
