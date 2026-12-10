"""Test configuration: isolated SQLite database, demo providers, no network."""

from __future__ import annotations

import os
import shutil
import sys
import tempfile
import uuid
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
BACKEND_ROOT = REPO_ROOT / "Backend"
for module_root in (
    BACKEND_ROOT,
    REPO_ROOT / "OCR_Mapping",
    REPO_ROOT / "Voice",
):
    sys.path.insert(0, str(module_root))

TEST_DATA_DIR = tempfile.mkdtemp(prefix="elderease-tests-")
os.environ.update(
    {
        "DATA_DIR": TEST_DATA_DIR,
        "DATABASE_PATH": os.path.join(TEST_DATA_DIR, "test.db"),
        "DEMO_MODE": "on",
        "SPEECH_PROVIDER": "demo",
        "TTS_PROVIDER": "browser",
        "OCR_PROVIDER": "demo",
        "AUTH_MODE": "local",
        "DATA_BACKEND": "sqlite",
        "RATE_LIMIT_PER_MINUTE": "0",
        "LOG_LEVEL": "WARNING",
        "ENVIRONMENT": "test",
    }
)

from fastapi.testclient import TestClient  # noqa: E402


@pytest.fixture(scope="session")
def client() -> TestClient:
    from app.main import app

    with TestClient(app) as test_client:
        yield test_client
    shutil.rmtree(TEST_DATA_DIR, ignore_errors=True)


@pytest.fixture()
def demo_token(client: TestClient) -> str:
    response = client.post("/v1/auth/demo", json={"language": "en"})
    assert response.status_code == 200, response.text
    return response.json()["access_token"]


@pytest.fixture()
def auth_headers(demo_token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {demo_token}"}


@pytest.fixture()
def new_user(client: TestClient) -> tuple[dict, dict[str, str]]:
    email = f"user-{uuid.uuid4().hex[:8]}@example.com"
    response = client.post(
        "/v1/auth/register",
        json={
            "email": email,
            "password": "StrongPass#1",
            "full_name": "Test Person",
            "preferred_language": "en",
        },
    )
    assert response.status_code == 201, response.text
    payload = response.json()
    return payload, {"Authorization": f"Bearer {payload['access_token']}"}


def sample_page() -> dict:
    """A realistic pension-form page context, mirroring the practice-form module."""
    return {
        "url": "http://localhost:5174/",
        "title": "Karnataka Senior Citizen Pension Application",
        "headings": ["Applicant details"],
        "fields": [
            {"field_id": "f1", "label": "Applicant full name", "type": "text", "required": True},
            {"field_id": "f2", "label": "Date of birth", "type": "date", "required": True},
            {"field_id": "f3", "label": "Residential address", "type": "textarea", "required": True},
            {"field_id": "f4", "label": "PIN code", "type": "text", "required": True},
            {"field_id": "f5", "label": "Mobile number", "type": "tel", "required": True},
            {"field_id": "f6", "label": "Annual income", "type": "number", "required": True},
            {
                "field_id": "f7",
                "label": "Gender",
                "type": "select",
                "options": ["Male", "Female", "Other"],
                "required": True,
            },
            {
                "field_id": "f8",
                "label": "Marital status",
                "type": "select",
                "options": ["Married", "Unmarried", "Widowed", "Divorced"],
                "required": True,
            },
            {"field_id": "f9", "label": "Aadhaar (last 4 digits)", "type": "text", "required": True},
            {"field_id": "f10", "label": "Ration card number", "type": "text", "required": False},
            {"field_id": "f11", "label": "Bank account number", "type": "text", "required": False},
            {"field_id": "f12", "label": "Purpose of application", "type": "text", "required": False},
            {
                "field_id": "f13",
                "label": "Declaration: I declare that the information given is true",
                "type": "checkbox",
                "required": True,
            },
        ],
    }
