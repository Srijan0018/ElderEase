"""PDF generation and fictional demo-data checks."""

from __future__ import annotations

import re

from app.services.demo_data import DEMO_FACTS, DEMO_OCR_TEXT, DEMO_TRANSCRIPTS
from app.services.pdf_service import build_pdf


def test_pdf_review_sheet_basics(client, auth_headers):
    response = client.post(
        "/v1/forms/pdf",
        headers=auth_headers,
        json={
            "language": "en",
            "fields": [
                {"field_id": "Applicant full name", "value": "Manjula S. Rao"},
                {"field_id": "Date of birth", "value": "1958-04-12"},
            ],
        },
    )
    assert response.status_code == 200
    assert response.headers["content-type"] == "application/pdf"
    assert response.headers["content-disposition"].startswith("attachment;")
    assert response.content.startswith(b"%PDF-1.4")
    assert response.content.rstrip().endswith(b"%%EOF")


def test_pdf_requires_approved_values(client, auth_headers):
    response = client.post("/v1/forms/pdf", headers=auth_headers, json={"language": "en"})
    assert response.status_code == 400


def test_pdf_task_without_plan_conflicts(client, auth_headers):
    turn = client.post(
        "/v1/voice/turn",
        headers=auth_headers,
        files={"audio": ("s.webm", b"fake", "audio/webm")},
        data={"language": "en", "transcript": "Hello"},
    ).json()
    response = client.post(
        "/v1/forms/pdf", headers=auth_headers, json={"task_id": turn["task_id"], "language": "en"}
    )
    assert response.status_code == 409


def test_pdf_handles_kannada_values_without_crashing():
    pdf = build_pdf("ElderEase", "Review", [("ಹೆಸರು", "ಮಂಜುಳಾ")], "note")
    assert pdf.startswith(b"%PDF")
    assert b"?" in pdf


def test_demo_emails_are_reserved_examples():
    emails = re.findall(r"[\w.+-]+@[\w.-]+", " ".join(str(part) for part in DEMO_FACTS))
    for email in emails:
        assert email.endswith("@example.com")


def test_demo_transcripts_cover_three_languages():
    for scenario in ("fill_form", "explain_field", "use_saved"):
        assert set(DEMO_TRANSCRIPTS[scenario]) == {"kn", "en", "hi"}
        for language, text in DEMO_TRANSCRIPTS[scenario].items():
            assert text.strip()


def test_demo_documents_say_fictional():
    for language, text in DEMO_OCR_TEXT.items():
        lowered = text.lower()
        assert "sample" in lowered or "ಮಾದರಿ" in text or "नमूना" in text
        assert "9876543210" in text
