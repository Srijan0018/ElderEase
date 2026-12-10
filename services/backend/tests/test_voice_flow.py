"""End-to-end voice → mapping → confirmation → fill workflow."""

from __future__ import annotations

import json

from tests.conftest import sample_page

AUDIO = ("speech.webm", b"\x1aE\xdf\xa3fake-webm-bytes", "audio/webm")


def _turn(client, headers, *, language="kn", page=None, scenario="fill_form", transcript=None):
    files = {"audio": AUDIO} if transcript is None else None
    data = {"language": language, "demo_scenario": scenario}
    if page is not None:
        data["page_context"] = json.dumps(page)
    if transcript is not None:
        data["transcript"] = transcript
    return client.post("/v1/voice/turn", headers=headers, files=files, data=data)


def test_voice_turn_starts_form_workflow(client, auth_headers):
    response = _turn(client, auth_headers, page=sample_page())
    assert response.status_code == 200, response.text
    payload = response.json()
    assert payload["intent"]["name"] == "fill_form"
    assert payload["state"] == "awaiting_confirmation"
    assert payload["transcript"]["simulated"] is True
    assert payload["language"] == "kn"
    assert payload["counts"]["proposed"] >= 8
    proposed = {item["field_id"]: item for item in payload["proposals"]}
    assert proposed["f1"]["proposed_value"] == "Manjula S. Rao"
    assert proposed["f1"]["source"] == "confirmed_profile"
    assert proposed["f2"]["proposed_value"] == "1958-04-12"
    assert proposed["f7"]["proposed_value"] == "Female"
    assert proposed["f13"]["status"] == "blocked"
    assert proposed["f12"]["status"] == "unsupported"
    assert payload["simulated"] is True
    assert any("simulated" in warning.lower() for warning in payload["warnings"])


def test_unverified_fact_is_not_proposed(client, auth_headers):
    page = {
        "title": "Test form",
        "fields": [
            {"field_id": "x1", "label": "Ration card number", "type": "text"},
            {"field_id": "x2", "label": "Purpose of application", "type": "text"},
        ],
    }
    payload = _turn(client, auth_headers, language="en", page=page).json()
    ration = next(item for item in payload["proposals"] if item["field_id"] == "x1")
    assert ration["status"] == "uncertain"
    assert ration["proposed_value"] is None
    assert "not confirmed" in (ration["explanation"] or "").lower()


def test_missing_value_never_invented(client, auth_headers):
    page = {
        "title": "Test form",
        "fields": [{"field_id": "m1", "label": "Aadhaar number", "type": "text"}],
    }
    payload = _turn(client, auth_headers, language="hi", page=page).json()
    item = payload["proposals"][0]
    assert item["status"] == "missing"
    assert item["proposed_value"] is None
    assert payload["missing"]
    assert payload["missing"][0]["question"]


def test_form_not_found_is_honest(client, auth_headers):
    payload = _turn(client, auth_headers, language="kn", page={"url": "https://example.com", "title": "Article", "fields": []}).json()
    assert payload["state"] == "needs_clarification"
    assert payload["proposals"] == []
    assert payload["page"]["form_found"] is False


def test_typed_transcript_supports_english_and_hindi(client, auth_headers):
    for language, text in (
        ("en", "Help me fill this form."),
        ("hi", "मुझे यह फॉर्म भरने में मदद करें।"),
    ):
        payload = _turn(client, auth_headers, language=language, page=sample_page(), transcript=text).json()
        assert payload["intent"]["name"] == "fill_form"
        assert payload["transcript"]["provider"] == "typed"
        assert payload["transcript"]["simulated"] is False
        assert payload["counts"]["proposed"] >= 8


def test_auto_language_detection_from_script(client, auth_headers):
    payload = _turn(
        client, auth_headers, language="auto", page=sample_page(), transcript="ನನಗೆ ಈ ಅರ್ಜಿ ತುಂಬಲು ಸಹಾಯ ಮಾಡಿ."
    ).json()
    assert payload["language"] == "kn"
    assert payload["language_detection"]["method"] == "script"


def test_explain_field_intent(client, auth_headers):
    page = sample_page()
    payload = _turn(
        client,
        auth_headers,
        language="hi",
        page=page,
        transcript="इस सवाल का मतलब क्या है?",
    ).json()
    assert payload["intent"]["name"] == "explain_field"
    assert payload["state"] == "explained"
    assert len(payload["assistant_message"]["text"]) > 20


def test_approval_fill_and_completion(client, auth_headers):
    turn = _turn(client, auth_headers, page=sample_page()).json()
    task_id = turn["task_id"]
    approved = [
        {"field_id": item["field_id"], "value": item["proposed_value"]}
        for item in turn["proposals"]
        if item["status"] == "proposed"
    ]
    assert approved

    approve = client.post(
        f"/v1/tasks/{task_id}/approve", headers=auth_headers, json={"approved": approved, "declined": []}
    )
    assert approve.status_code == 200
    plan = approve.json()["fill_plan"]
    assert approve.json()["state"] == "filling"
    assert {item["field_id"] for item in plan} == {item["field_id"] for item in approved}

    result = client.post(
        f"/v1/tasks/{task_id}/fill-result",
        headers=auth_headers,
        json={"filled": [item["field_id"] for item in plan], "skipped": [], "failed": []},
    )
    assert result.status_code == 200
    assert result.json()["state"] == "completed"
    assert result.json()["summary"]["filled"] == len(plan)
    assert "ಸಲ್ಲಿಸಿ" in result.json()["assistant_message"]["text"]

    task = client.get(f"/v1/tasks/{task_id}", headers=auth_headers).json()
    assert task["state"] == "completed"


def test_declaration_cannot_be_approved(client, auth_headers):
    turn = _turn(client, auth_headers, page=sample_page()).json()
    response = client.post(
        f"/v1/tasks/{turn['task_id']}/approve",
        headers=auth_headers,
        json={"approved": [{"field_id": "f13", "value": "yes"}], "declined": []},
    )
    assert response.status_code == 400
    assert "by you" in response.json()["detail"].lower()


def test_approve_unknown_field_is_rejected(client, auth_headers):
    turn = _turn(client, auth_headers, page=sample_page()).json()
    response = client.post(
        f"/v1/tasks/{turn['task_id']}/approve",
        headers=auth_headers,
        json={"approved": [{"field_id": "nope", "value": "x"}], "declined": []},
    )
    assert response.status_code == 400


def test_approve_before_analysis_conflicts(client, auth_headers):
    turn = _turn(client, auth_headers, language="en", page=None, transcript="Hello").json()
    response = client.post(
        f"/v1/tasks/{turn['task_id']}/approve",
        headers=auth_headers,
        json={"approved": [{"field_id": "f1", "value": "x"}], "declined": []},
    )
    assert response.status_code == 409


def test_tasks_are_private(client, new_user, auth_headers):
    _payload, other_headers = new_user
    turn = _turn(client, auth_headers, page=sample_page()).json()
    assert client.get(f"/v1/tasks/{turn['task_id']}", headers=other_headers).status_code == 404


def test_declining_fills_nothing(client, auth_headers):
    turn = _turn(client, auth_headers, page=sample_page()).json()
    response = client.post(
        f"/v1/tasks/{turn['task_id']}/approve",
        headers=auth_headers,
        json={"approved": [], "declined": []},
    )
    assert response.status_code == 200
    assert response.json()["state"] == "cancelled"
    assert response.json()["fill_plan"] == []


def test_stop_intent_cancels(client, auth_headers):
    payload = _turn(client, auth_headers, language="en", page=sample_page(), transcript="Stop listening.").json()
    assert payload["intent"]["name"] == "stop"
    assert payload["state"] == "cancelled"


def test_requires_audio_or_text(client, auth_headers):
    response = client.post(
        "/v1/voice/turn", headers=auth_headers, data={"language": "en"}
    )
    assert response.status_code == 422


def test_invalid_page_context_rejected(client, auth_headers):
    response = client.post(
        "/v1/voice/turn",
        headers=auth_headers,
        files={"audio": AUDIO},
        data={"language": "en", "page_context": "{not json"},
    )
    assert response.status_code == 422


def test_request_details_override_demo_profile_and_require_approval(client, auth_headers):
    payload = _turn(client, auth_headers, language="en", page=sample_page(), transcript=(
        "My name is Ramesh Kumar. My date of birth is 12 May 1950. Please fill these details."
    )).json()
    proposed = {p["field_id"]: p for p in payload["proposals"]}
    assert proposed["f1"]["proposed_value"] == "Ramesh Kumar"
    assert proposed["f2"]["proposed_value"] == "1950-05-12"
    assert proposed["f1"]["source"] == "user_input"
    assert payload["state"] == "awaiting_confirmation"
    assert proposed["f1"]["requires_confirmation"]
    response = client.post(f"/v1/tasks/{payload['task_id']}/approve", headers=auth_headers, json={
        "approved": [{"field_id": "f1", "value": "Ramesh Kumar"}, {"field_id": "f2", "value": "1950-05-12"}], "declined": []})
    assert response.status_code == 200, response.text
    assert {p["field_id"]: p["value"] for p in response.json()["fill_plan"]} == {"f1": "Ramesh Kumar", "f2": "1950-05-12"}
    result = client.post(f"/v1/tasks/{payload['task_id']}/fill-result", headers=auth_headers, json={"filled": ["f1", "f2"], "skipped": [], "failed": []})
    assert result.json()["summary"]["filled"] == 2


def test_details_are_conservative_and_missing_is_asked(client, new_user):
    from app.services.request_details import extract_request_details
    assert extract_request_details("My name is Alice. My name is Bob.") == {}
    assert extract_request_details("Please fill the form") == {}
    _, headers = new_user
    payload = _turn(client, headers, language="en", page=sample_page(), transcript="My name is Ramesh Kumar. Please fill the form.").json()
    proposals = {p["field_id"]: p for p in payload["proposals"]}
    assert proposals["f1"]["proposed_value"] == "Ramesh Kumar"
    assert proposals["f2"]["proposed_value"] is None
    assert any(m["field_id"] == "f2" for m in payload["missing"])
    followup = client.post('/v1/voice/turn', headers=headers, data={"language": "en", "page_context": json.dumps(sample_page()), "task_id": payload["task_id"], "transcript": "My date of birth is 12 May 1950."}).json()
    proposals = {p["field_id"]: p for p in followup["proposals"]}
    assert proposals["f1"]["proposed_value"] == "Ramesh Kumar"
    assert proposals["f2"]["proposed_value"] == "1950-05-12"
