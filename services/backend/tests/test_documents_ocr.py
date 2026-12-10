"""Document upload, ownership and OCR extraction."""

from __future__ import annotations

PNG_BYTES = b"\x89PNG\r\n\x1a\n" + b"0" * 256


def test_upload_list_view_delete(client, auth_headers):
    upload = client.post(
        "/v1/documents",
        headers=auth_headers,
        files={"file": ("pension-scan.png", PNG_BYTES, "image/png")},
        data={"doc_type": "aadhaar"},
    )
    assert upload.status_code == 201, upload.text
    document = upload.json()
    assert document["filename"] == "pension-scan.png"
    assert document["ocr_status"] == "not_run"

    listing = client.get("/v1/documents", headers=auth_headers)
    assert listing.status_code == 200
    assert any(item["id"] == document["id"] for item in listing.json()["documents"])

    view = client.get(f"/v1/documents/{document['id']}/file", headers=auth_headers)
    assert view.status_code == 200
    assert view.headers["content-type"] == "image/png"
    assert view.content.startswith(b"\x89PNG")

    delete = client.delete(f"/v1/documents/{document['id']}", headers=auth_headers)
    assert delete.status_code == 204
    assert client.get(f"/v1/documents/{document['id']}/file", headers=auth_headers).status_code == 404


def test_rejects_unsupported_file_types(client, auth_headers):
    response = client.post(
        "/v1/documents",
        headers=auth_headers,
        files={"file": ("malware.exe", b"MZ", "application/x-msdownload")},
    )
    assert response.status_code == 415


def test_documents_are_private(client, new_user, auth_headers):
    _payload, other_headers = new_user
    upload = client.post(
        "/v1/documents",
        headers=auth_headers,
        files={"file": ("private.png", PNG_BYTES, "image/png")},
    )
    document_id = upload.json()["id"]
    assert client.get(f"/v1/documents/{document_id}/file", headers=other_headers).status_code == 404
    assert client.delete(f"/v1/documents/{document_id}", headers=other_headers).status_code == 404
    client.delete(f"/v1/documents/{document_id}", headers=auth_headers)


def test_demo_ocr_is_labelled_simulated(client, auth_headers):
    response = client.post(
        "/v1/ocr/extract",
        headers=auth_headers,
        files={"file": ("scan.png", PNG_BYTES, "image/png")},
        data={"language": "en"},
    )
    assert response.status_code == 200
    payload = response.json()
    assert payload["simulated"] is True
    assert payload["provider"] == "demo"
    keys = {field["field_key"] for field in payload["fields"]}
    assert "full_name" in keys and "date_of_birth" in keys
    assert all(field["needs_confirmation"] is True for field in payload["fields"])
    assert all(field["confidence"] is None for field in payload["fields"])
    assert any("not official verification" in warning for warning in payload["warnings"])

    stored = client.post(
        "/v1/documents",
        headers=auth_headers,
        files={"file": ("scan2.png", PNG_BYTES, "image/png")},
    )
    doc_id = stored.json()["id"]
    scanned = client.post(f"/v1/documents/{doc_id}/ocr?language=kn", headers=auth_headers)
    assert scanned.status_code == 200
    listing = client.get("/v1/documents", headers=auth_headers).json()["documents"]
    record = next(item for item in listing if item["id"] == doc_id)
    assert record["ocr_status"] == "completed"
    assert record["ocr_provider"] == "demo"
    client.delete(f"/v1/documents/{doc_id}", headers=auth_headers)


def test_hindi_demo_document(client, auth_headers):
    response = client.post(
        "/v1/ocr/extract",
        headers=auth_headers,
        files={"file": ("scan.png", PNG_BYTES, "image/png")},
        data={"language": "hi"},
    )
    assert response.status_code == 200
    payload = response.json()
    values = {field["field_key"]: field["value"] for field in payload["fields"]}
    assert values["date_of_birth"] == "1958-04-12"
    assert values["phone"] == "9876543210"


def test_phone_is_extracted_from_kannada_document(client, auth_headers):
    response = client.post(
        "/v1/ocr/extract",
        headers=auth_headers,
        files={"file": ("scan.png", PNG_BYTES, "image/png")},
        data={"language": "kn"},
    )
    values = {field["field_key"]: field["value"] for field in response.json()["fields"]}
    assert values["phone"] == "9876543210"
    assert values["full_name"]


def test_empty_upload_rejected(client, auth_headers):
    response = client.post(
        "/v1/ocr/extract",
        headers=auth_headers,
        files={"file": ("empty.png", b"", "image/png")},
        data={"language": "en"},
    )
    assert response.status_code == 422


def test_pdf_upload_allowed(client, auth_headers):
    response = client.post(
        "/v1/documents",
        headers=auth_headers,
        files={"file": ("form.pdf", b"%PDF-1.4 fake", "application/pdf")},
    )
    assert response.status_code == 201
    client.delete(f"/v1/documents/{response.json()['id']}", headers=auth_headers)
