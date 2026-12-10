"""Auth, session and ownership tests."""

from __future__ import annotations

import jwt

from app.core.config import settings
from app.core.security import create_access_token


def test_health_is_public(client):
    response = client.get("/v1/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_demo_session_returns_fictional_user(client):
    response = client.post("/v1/auth/demo", json={"language": "kn"})
    assert response.status_code == 200
    payload = response.json()
    assert payload["demo_user"] is True
    assert payload["user"]["email"].endswith(".example")
    assert payload["auth_mode"] == "local"
    assert payload["token_type"] == "bearer"


def test_register_login_and_duplicate(client):
    first = client.post(
        "/v1/auth/register",
        json={
            "email": "asha.demo@example.com",
            "password": "StrongPass#1",
            "full_name": "Asha Demo",
            "preferred_language": "kn",
        },
    )
    assert first.status_code == 201, first.text
    assert first.json()["user"]["preferred_language"] == "kn"

    duplicate = client.post(
        "/v1/auth/register",
        json={
            "email": "asha.demo@example.com",
            "password": "StrongPass#1",
            "full_name": "Asha Demo",
            "preferred_language": "kn",
        },
    )
    assert duplicate.status_code == 409

    login = client.post(
        "/v1/auth/login", json={"email": "asha.demo@example.com", "password": "StrongPass#1"}
    )
    assert login.status_code == 200
    token = login.json()["access_token"]
    me = client.get("/v1/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me.status_code == 200
    assert me.json()["email"] == "asha.demo@example.com"


def test_wrong_password_rejected(client, new_user):
    payload, _headers = new_user
    response = client.post(
        "/v1/auth/login", json={"email": payload["user"]["email"], "password": "not-the-password"}
    )
    assert response.status_code == 401


def test_missing_token_is_401(client):
    assert client.get("/v1/profile").status_code == 401


def test_tampered_token_is_401(client, demo_token):
    tampered = demo_token[:-3] + "abc"
    response = client.get("/v1/profile", headers={"Authorization": f"Bearer {tampered}"})
    assert response.status_code == 401


def test_expired_token_is_401(client, monkeypatch, demo_token):
    claims_response = client.get("/v1/auth/me", headers={"Authorization": f"Bearer {demo_token}"})
    user_id = claims_response.json()["id"]
    monkeypatch.setattr(settings, "auth_token_ttl_minutes", -5)
    expired, _ = create_access_token(subject=user_id, email="demo@elderease.example")
    response = client.get("/v1/profile", headers={"Authorization": f"Bearer {expired}"})
    assert response.status_code == 401
    assert "expired" in response.json()["detail"].lower()


def test_validation_error_is_generic(client):
    response = client.post("/v1/auth/register", json={"email": "not-an-email", "password": "x"})
    assert response.status_code == 422
    body = response.json()
    assert body["detail"] == "Some of the information sent was not in the expected format."
    assert "email" not in str(body).lower()


def test_token_signed_with_wrong_secret_is_401(client, demo_token):
    user = client.get("/v1/auth/me", headers={"Authorization": f"Bearer {demo_token}"}).json()
    forged = jwt.encode(
        {
            "sub": user["id"],
            "email": user["email"],
            "aud": "elderease",
            "iss": "elderease-backend",
            "exp": 9999999999,
        },
        "some-other-secret",
        algorithm="HS256",
    )
    response = client.get("/v1/profile", headers={"Authorization": f"Bearer {forged}"})
    assert response.status_code == 401
