"""Saved facts, confirmation status, preferences and privacy controls."""

from __future__ import annotations


def test_profile_contains_demo_facts(client, auth_headers):
    response = client.get("/v1/profile", headers=auth_headers)
    assert response.status_code == 200
    payload = response.json()
    assert payload["user"]["email"] == "demo@elderease.example"
    keys = {fact["field_key"] for fact in payload["facts"]}
    assert {"full_name", "date_of_birth", "phone", "annual_income"} <= keys
    assert payload["preferences"]["language"] in {"kn", "en", "hi"}


def test_fact_lifecycle(client, auth_headers):
    created = client.post(
        "/v1/profile/facts",
        headers=auth_headers,
        json={"field_key": "occupation", "value": "Retired clerk"},
    )
    assert created.status_code == 201
    fact = created.json()
    assert fact["status"] == "unverified"

    confirmed = client.post(f"/v1/profile/facts/{fact['id']}/confirm", headers=auth_headers)
    assert confirmed.status_code == 200
    assert confirmed.json()["status"] == "user_confirmed"
    assert confirmed.json()["last_confirmed_at"]

    updated = client.patch(
        f"/v1/profile/facts/{fact['id']}", headers=auth_headers, json={"value": "Retired head clerk"}
    )
    assert updated.status_code == 200
    assert updated.json()["value"] == "Retired head clerk"

    rejected = client.post(f"/v1/profile/facts/{fact['id']}/reject", headers=auth_headers)
    assert rejected.json()["status"] == "rejected"

    deleted = client.delete(f"/v1/profile/facts/{fact['id']}", headers=auth_headers)
    assert deleted.status_code == 204


def test_sensitive_facts_are_flagged(client, auth_headers):
    response = client.post(
        "/v1/profile/facts",
        headers=auth_headers,
        json={"field_key": "annual_income", "value": "150000"},
    )
    assert response.status_code == 201
    assert response.json()["sensitive"] is True


def test_preferences_update_validates_speech_rate(client, auth_headers):
    ok = client.put(
        "/v1/profile/preferences",
        headers=auth_headers,
        json={"language": "hi", "speech_rate": 0.8, "font_scale": "xlarge", "high_contrast": True},
    )
    assert ok.status_code == 200
    assert ok.json()["language"] == "hi"
    assert ok.json()["font_scale"] == "xlarge"
    assert ok.json()["high_contrast"] is True

    rejected = client.put(
        "/v1/profile/preferences", headers=auth_headers, json={"speech_rate": 9}
    )
    assert rejected.status_code == 422


def test_users_cannot_access_each_others_facts(client, new_user, auth_headers):
    _payload, headers = new_user
    created = client.post(
        "/v1/profile/facts", headers=headers, json={"field_key": "city", "value": "Mysuru"}
    )
    assert created.status_code == 201
    fact_id = created.json()["id"]

    other = client.get("/v1/profile/facts", headers=auth_headers).json()
    assert all(item["id"] != fact_id for item in other)

    response = client.patch(
        f"/v1/profile/facts/{fact_id}", headers=auth_headers, json={"value": "Hacked"}
    )
    assert response.status_code == 404
    assert client.post(f"/v1/profile/facts/{fact_id}/confirm", headers=auth_headers).status_code == 404
    assert client.delete(f"/v1/profile/facts/{fact_id}", headers=auth_headers).status_code == 404


def test_activity_history_and_clear(client, auth_headers):
    activity = client.get("/v1/profile/activity", headers=auth_headers)
    assert activity.status_code == 200
    assert isinstance(activity.json()["activity"], list)
    assert client.delete("/v1/profile/activity", headers=auth_headers).status_code == 204
    assert client.get("/v1/profile/activity", headers=auth_headers).json()["activity"] == []


def test_demo_account_cannot_be_deleted(client, auth_headers):
    response = client.post(
        "/v1/profile/account/delete", headers=auth_headers, json={"confirm": "DELETE"}
    )
    assert response.status_code == 400


def test_account_deletion_requires_confirmation_word(client, new_user):
    _payload, headers = new_user
    response = client.post(
        "/v1/profile/account/delete", headers=headers, json={"confirm": "yes"}
    )
    assert response.status_code == 422


def test_account_deletion_removes_data(client, new_user):
    _payload, headers = new_user
    client.post("/v1/profile/facts", headers=headers, json={"field_key": "city", "value": "Mysuru"})
    deleted = client.post(
        "/v1/profile/account/delete", headers=headers, json={"confirm": "DELETE"}
    )
    assert deleted.status_code == 204
    assert client.get("/v1/profile", headers=headers).status_code == 401
