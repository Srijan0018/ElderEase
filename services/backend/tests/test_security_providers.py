"""Provider status honesty, CORS and rate limiting."""

from __future__ import annotations

from app.main import app


def test_provider_status_is_truthful(client):
    payload = client.get("/v1/providers/status").json()
    assert payload["speech"]["provider"] == "demo"
    assert payload["speech"]["simulated"] is True
    assert payload["speech"]["configured"] is False
    assert payload["accuracy"]["wer_measured"] is False
    assert "has been run" in payload["accuracy"]["notes"]
    serialized = str(payload).lower()
    assert "100% accurate" not in serialized
    assert "guaranteed" not in serialized


def test_provider_status_never_leaks_keys(client, monkeypatch):
    from app.core.config import settings

    monkeypatch.setattr(settings, "openai_api_key", "sk-super-secret-value-123456")
    payload = client.get("/v1/providers/status").text
    assert "sk-super-secret-value-123456" not in payload


def test_cors_allows_configured_origin(client):
    response = client.options(
        "/v1/health",
        headers={
            "Origin": "http://localhost:5173",
            "Access-Control-Request-Method": "GET",
        },
    )
    assert response.status_code in {200, 204}
    assert response.headers.get("access-control-allow-origin") == "http://localhost:5173"


def test_cors_allows_chrome_extension_origin(client):
    response = client.options(
        "/v1/health",
        headers={
            "Origin": "chrome-extension://abcdefghijklmnopabcdefghijklmnop",
            "Access-Control-Request-Method": "POST",
        },
    )
    assert response.headers.get("access-control-allow-origin") in {
        "*",
        "chrome-extension://abcdefghijklmnopabcdefghijklmnop",
    }


def test_cors_blocks_unknown_origin(client):
    response = client.get("/v1/health", headers={"Origin": "https://evil.example"})
    assert "access-control-allow-origin" not in response.headers


def test_rate_limit_returns_429(client):
    limiter = app.state.limiter
    original = limiter.limit
    limiter.limit = 2
    try:
        for _ in range(2):
            client.get("/v1/providers/languages")
        response = client.get("/v1/providers/languages")
        assert response.status_code == 429
        assert response.json()["code"] == "rate_limited"
        assert int(response.headers["Retry-After"]) >= 1
    finally:
        limiter.limit = original


def test_security_headers_present(client):
    response = client.get("/v1/health")
    assert response.headers["X-Content-Type-Options"] == "nosniff"
    assert response.headers["Referrer-Policy"] == "no-referrer"
    assert response.headers["X-Frame-Options"] == "DENY"
    assert response.headers["Cache-Control"] == "no-store"
    assert response.headers["X-Request-Id"]


def test_openapi_documents_versioned_api(client):
    schema = client.get("/openapi.json").json()
    assert schema["info"]["title"].startswith("ElderEase")
    assert "/v1/voice/turn" in schema["paths"]
    assert "/v1/tasks/{task_id}/approve" in schema["paths"]
    assert "/v1/documents/{document_id}/ocr" in schema["paths"]


def test_tts_without_google_falls_back_to_browser_honestly(client):
    response = client.post(
        "/v1/tts/synthesize", json={"text": "ನಮಸ್ಕಾರ", "language": "kn"}
    )
    payload = response.json()
    assert payload["provider"] == "browser"
    assert payload["audio_base64"] is None
    assert "browser" in (payload["warning"] or "").lower()


def test_demo_scenarios_are_labelled_simulated(client):
    payload = client.get("/v1/voice/demo-scenarios").json()
    assert payload["simulated"] is True
    assert len(payload["scenarios"]) >= 9
    assert any(item["language"] == "kn" for item in payload["scenarios"])
