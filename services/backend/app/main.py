"""ElderEase AI backend — FastAPI application entry point."""

from __future__ import annotations

import logging
import time
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.api.v1.router import api_router
from app.core.config import settings
from app.core.logging import configure_logging, new_request_id, request_id_var
from app.core.rate_limit import SlidingWindowLimiter, rate_limit_middleware
from app.db.store import get_store

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    configure_logging()
    settings.data_path.mkdir(parents=True, exist_ok=True)
    settings.upload_dir.mkdir(parents=True, exist_ok=True)
    store = get_store()
    from app.services.auth_service import seed_demo_user

    seed_demo_user(store)
    logger.info(
        "ElderEase backend ready | env=%s speech=%s tts=%s ocr=%s auth=%s data=%s demo_mode=%s",
        settings.environment,
        settings.resolve_speech_provider(),
        settings.resolve_tts_provider(),
        settings.resolve_ocr_provider(),
        settings.auth_mode_resolved,
        settings.data_backend,
        settings.is_demo,
    )
    yield


app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description=(
        "Voice-first assistance API for ElderEase AI. Kannada, English and Hindi form help "
        "with user-approved profile data, structured field mapping and controlled autofill. "
        "Forms are never submitted automatically."
    ),
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json",
)

app.state.limiter = SlidingWindowLimiter(settings.rate_limit_per_minute)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_origin_regex=settings.cors_origin_regex,
    allow_credentials=False,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type", "X-Requested-With"],
    expose_headers=["X-Request-Id", "Retry-After"],
    max_age=600,
)

app.middleware("http")(rate_limit_middleware)


@app.middleware("http")
async def observability_middleware(request: Request, call_next):
    request_id = new_request_id()
    token = request_id_var.set(request_id)
    started = time.perf_counter()
    try:
        response = await call_next(request)
    finally:
        request_id_var.reset(token)
    duration_ms = (time.perf_counter() - started) * 1000
    response.headers["X-Request-Id"] = request_id
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Referrer-Policy"] = "no-referrer"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Permissions-Policy"] = "camera=(self), microphone=(self), geolocation=()"
    if request.url.path.startswith("/v1/"):
        response.headers.setdefault("Cache-Control", "no-store")
    logger.info("%s %s -> %s (%.0f ms)", request.method, request.url.path, response.status_code, duration_ms)
    return response


@app.exception_handler(StarletteHTTPException)
async def http_exception_handler(request: Request, exc: StarletteHTTPException):
    payload = {"detail": exc.detail}
    error_code = exc.headers.get("X-EE-Error-Code") if exc.headers else None
    if error_code:
        payload["code"] = error_code
    headers = {
        key: value for key, value in (exc.headers or {}).items() if key != "X-EE-Error-Code"
    }
    return JSONResponse(status_code=exc.status_code, content=payload, headers=headers)


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    logger.info("Validation error on %s", request.url.path)
    return JSONResponse(
        status_code=422,
        content={
            "detail": "Some of the information sent was not in the expected format.",
            "code": "validation_error",
        },
    )


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception):
    logger.exception("Unhandled error on %s: %s", request.url.path, type(exc).__name__)
    return JSONResponse(
        status_code=500,
        content={
            "detail": "Something went wrong on our side. Please try again in a moment.",
            "code": "internal_error",
        },
    )


@app.get("/health", include_in_schema=False)
def root_health() -> dict[str, str]:
    return {"status": "ok"}


app.include_router(api_router, prefix="/v1")


class _SpaStaticFiles(StaticFiles):
    """Serve the built React app and fall back to index.html for client routes."""

    async def get_response(self, path: str, scope):  # type: ignore[override]
        try:
            return await super().get_response(path, scope)
        except StarletteHTTPException as exc:
            if exc.status_code == 404:
                return await super().get_response("index.html", scope)
            raise


_web_dist = settings.web_dist_path
if _web_dist and (_web_dist / "index.html").is_file():
    # Single-container deployment: website at "/", API under "/v1", docs at "/docs".
    app.mount("/", _SpaStaticFiles(directory=str(_web_dist), html=True), name="web")
    logger.info("Serving the built web app from %s", _web_dist)
else:
    @app.get("/", include_in_schema=False)
    def root() -> dict[str, str]:
        return {
            "service": settings.app_name,
            "version": settings.app_version,
            "docs": "/docs",
            "health": "/v1/health",
        }
