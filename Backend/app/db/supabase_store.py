"""Supabase (PostgREST) implementation of the store interface.

Used when DATA_BACKEND=supabase. The backend authenticates to Supabase with the
service-role key (server-side only) and applies explicit `user_id` filters on
every query — Row Level Security in database/migrations adds defence in depth.

Honesty note: this adapter is implemented against the Supabase REST contract but
has NOT been exercised against a live Supabase project in this build
environment. It is marked "Requires credentials" in docs/TEST-REPORT.md.
"""

from __future__ import annotations

import json
import logging
from typing import Any

import httpx
from fastapi import HTTPException

from app.core.config import settings
from app.db.store import fact_is_sensitive, label_for_key, new_id, utcnow

logger = logging.getLogger(__name__)


class SupabaseStore:
    def __init__(self) -> None:
        if not settings.supabase_ready:
            raise RuntimeError(
                "DATA_BACKEND=supabase requires SUPABASE_URL and SUPABASE_SERVICE_ROLE_KEY."
            )
        self.base = f"{settings.supabase_url.rstrip('/')}/rest/v1"
        self.headers = {
            "apikey": settings.supabase_service_role_key,
            "Authorization": f"Bearer {settings.supabase_service_role_key}",
            "Content-Type": "application/json",
            "Accept": "application/json",
        }

    # -- HTTP helpers ----------------------------------------------------
    def _request(
        self,
        method: str,
        table: str,
        *,
        params: dict[str, str] | None = None,
        payload: Any = None,
        prefer: str | None = None,
    ) -> Any:
        headers = dict(self.headers)
        if prefer:
            headers["Prefer"] = prefer
        try:
            with httpx.Client(timeout=20) as client:
                response = client.request(
                    method, f"{self.base}/{table}", params=params, headers=headers, json=payload
                )
        except httpx.HTTPError as exc:
            logger.error("Supabase request failed: %s", type(exc).__name__)
            raise HTTPException(status_code=503, detail="The database could not be reached.") from exc
        if response.status_code >= 400:
            logger.error("Supabase %s %s failed with %s", method, table, response.status_code)
            raise HTTPException(status_code=503, detail="The database request failed.")
        if not response.content:
            return None
        try:
            return response.json()
        except ValueError:
            return None

    @staticmethod
    def _one(rows: Any) -> dict[str, Any] | None:
        if isinstance(rows, list) and rows:
            return rows[0]
        return None

    def initialize(self) -> None:
        logger.info("Supabase store configured (PostgREST + service role)")

    # -- users -----------------------------------------------------------
    def get_user_by_email(self, email: str) -> dict[str, Any] | None:
        rows = self._request("GET", "users", params={"email": f"eq.{email.lower()}", "select": "*"})
        return self._one(rows)

    def get_user(self, user_id: str) -> dict[str, Any] | None:
        rows = self._request("GET", "users", params={"id": f"eq.{user_id}", "select": "*"})
        return self._one(rows)

    def create_user(
        self, *, email: str, password_hash: str | None, full_name: str,
        preferred_language: str = "en", auth_provider: str = "local",
        user_id: str | None = None,
    ) -> dict[str, Any]:
        now = utcnow()
        uid = user_id or new_id("usr")
        rows = self._request(
            "POST",
            "users",
            payload={
                "id": uid,
                "email": email.lower(),
                "full_name": full_name,
                "preferred_language": preferred_language,
                "auth_provider": auth_provider,
                "created_at": now,
                "updated_at": now,
            },
            prefer="return=representation",
        )
        self._request(
            "POST",
            "preferences",
            payload={"user_id": uid, "language": preferred_language, "updated_at": now},
            prefer="return=representation,resolution=ignore-duplicates",
        )
        return self._one(rows) or {
            "id": uid, "email": email.lower(), "full_name": full_name,
            "preferred_language": preferred_language, "auth_provider": auth_provider,
            "created_at": now,
        }

    def ensure_user(
        self, *, user_id: str, email: str, full_name: str,
        preferred_language: str = "en", auth_provider: str = "supabase",
    ) -> dict[str, Any]:
        existing = self.get_user(user_id)
        if existing:
            return existing
        return self.create_user(
            email=email,
            password_hash=None,
            full_name=full_name,
            preferred_language=preferred_language,
            auth_provider=auth_provider,
            user_id=user_id,
        )

    def delete_user(self, user_id: str) -> None:
        self._request("DELETE", "users", params={"id": f"eq.{user_id}"})

    # -- preferences -----------------------------------------------------
    def get_preferences(self, user_id: str) -> dict[str, Any]:
        rows = self._request("GET", "preferences", params={"user_id": f"eq.{user_id}", "select": "*"})
        data = self._one(rows)
        if not data:
            now = utcnow()
            self._request(
                "POST",
                "preferences",
                payload={"user_id": user_id, "updated_at": now},
                prefer="return=minimal,resolution=ignore-duplicates",
            )
            data = {"user_id": user_id, "language": "en", "speech_rate": 0.95, "tts_enabled": True,
                    "font_scale": "normal", "high_contrast": False, "reduce_motion": False,
                    "voice_name": None, "updated_at": now}
        for key in ("tts_enabled", "high_contrast", "reduce_motion"):
            data[key] = bool(data.get(key))
        data.pop("user_id", None)
        return data

    def update_preferences(self, user_id: str, values: dict[str, Any]) -> dict[str, Any]:
        self.get_preferences(user_id)
        allowed = {"language", "speech_rate", "voice_name", "tts_enabled", "font_scale",
                   "high_contrast", "reduce_motion"}
        updates = {key: value for key, value in values.items() if key in allowed and value is not None}
        if updates:
            updates["updated_at"] = utcnow()
            self._request(
                "PATCH", "preferences", params={"user_id": f"eq.{user_id}"}, payload=updates
            )
        return self.get_preferences(user_id)

    # -- facts -----------------------------------------------------------
    def list_facts(self, user_id: str) -> list[dict[str, Any]]:
        rows = self._request(
            "GET", "facts",
            params={"user_id": f"eq.{user_id}", "select": "*", "order": "field_key.asc"},
        )
        return [dict(row, sensitive=bool(row.get("sensitive"))) for row in (rows or [])]

    def get_fact(self, user_id: str, fact_id: str) -> dict[str, Any] | None:
        rows = self._request(
            "GET", "facts", params={"id": f"eq.{fact_id}", "user_id": f"eq.{user_id}", "select": "*"}
        )
        fact = self._one(rows)
        if fact:
            fact["sensitive"] = bool(fact.get("sensitive"))
        return fact

    def create_fact(self, user_id: str, data: dict[str, Any]) -> dict[str, Any]:
        now = utcnow()
        status = data.get("status", "unverified")
        payload = {
            "id": new_id("fact"),
            "user_id": user_id,
            "field_key": data["field_key"],
            "label": data.get("label") or label_for_key(data["field_key"]),
            "value": data["value"],
            "language": data.get("language"),
            "status": status,
            "source": data.get("source", "user_input"),
            "sensitive": fact_is_sensitive(data["field_key"]),
            "last_confirmed_at": now if status in ("user_confirmed", "document_confirmed") else None,
            "created_at": now,
            "updated_at": now,
        }
        rows = self._request("POST", "facts", payload=payload, prefer="return=representation")
        fact = self._one(rows) or payload
        fact["sensitive"] = bool(fact.get("sensitive"))
        return fact

    def update_fact(self, user_id: str, fact_id: str, values: dict[str, Any]) -> dict[str, Any] | None:
        allowed = {"value", "label", "language", "status"}
        updates = {key: value for key, value in values.items() if key in allowed and value is not None}
        if not updates:
            return self.get_fact(user_id, fact_id)
        updates["updated_at"] = utcnow()
        if updates.get("status") in ("user_confirmed", "document_confirmed"):
            updates["last_confirmed_at"] = utcnow()
        self._request(
            "PATCH", "facts", params={"id": f"eq.{fact_id}", "user_id": f"eq.{user_id}"}, payload=updates
        )
        return self.get_fact(user_id, fact_id)

    def delete_fact(self, user_id: str, fact_id: str) -> bool:
        result = self._request(
            "DELETE", "facts",
            params={"id": f"eq.{fact_id}", "user_id": f"eq.{user_id}"},
            prefer="return=representation",
        )
        return bool(result)

    # -- documents -------------------------------------------------------
    def list_documents(self, user_id: str) -> list[dict[str, Any]]:
        rows = self._request(
            "GET", "documents",
            params={"user_id": f"eq.{user_id}", "select": "*", "order": "created_at.desc"},
        )
        return list(rows or [])

    def get_document(self, user_id: str, document_id: str) -> dict[str, Any] | None:
        rows = self._request(
            "GET", "documents",
            params={"id": f"eq.{document_id}", "user_id": f"eq.{user_id}", "select": "*"},
        )
        return self._one(rows)

    def create_document(self, user_id: str, data: dict[str, Any]) -> dict[str, Any]:
        now = utcnow()
        payload = {
            "id": data.get("id") or new_id("doc"),
            "user_id": user_id,
            "filename": data["filename"],
            "mime_type": data["mime_type"],
            "size_bytes": data["size_bytes"],
            "doc_type": data.get("doc_type", "other"),
            "storage_path": data["storage_path"],
            "ocr_status": data.get("ocr_status", "not_run"),
            "ocr_provider": data.get("ocr_provider"),
            "created_at": now,
        }
        rows = self._request("POST", "documents", payload=payload, prefer="return=representation")
        return self._one(rows) or payload

    def update_document(self, user_id: str, document_id: str, values: dict[str, Any]) -> None:
        allowed = {"ocr_status", "ocr_provider", "doc_type"}
        updates = {key: value for key, value in values.items() if key in allowed}
        if updates:
            self._request(
                "PATCH", "documents",
                params={"id": f"eq.{document_id}", "user_id": f"eq.{user_id}"}, payload=updates,
            )

    def delete_document(self, user_id: str, document_id: str) -> bool:
        result = self._request(
            "DELETE", "documents",
            params={"id": f"eq.{document_id}", "user_id": f"eq.{user_id}"},
            prefer="return=representation",
        )
        return bool(result)

    # -- tasks -----------------------------------------------------------
    def _task_out(self, row: dict[str, Any] | None) -> dict[str, Any] | None:
        if not row:
            return None
        data = dict(row)
        data["proposals"] = data.pop("proposals", []) or []
        data["missing"] = data.pop("missing", []) or []
        data["result"] = data.pop("result", {}) or {}
        return data

    def create_task(self, user_id: str, data: dict[str, Any]) -> dict[str, Any]:
        now = utcnow()
        payload = {
            "id": new_id("task"),
            "user_id": user_id,
            "state": data.get("state", "idle"),
            "language": data.get("language", "en"),
            "transcript": data.get("transcript"),
            "intent": data.get("intent"),
            "page_url": data.get("page_url"),
            "page_title": data.get("page_title"),
            "proposals": data.get("proposals", []),
            "missing": data.get("missing", []),
            "result": data.get("result", {}),
            "created_at": now,
            "updated_at": now,
        }
        rows = self._request("POST", "tasks", payload=payload, prefer="return=representation")
        return self._task_out(self._one(rows)) or payload

    def get_task(self, user_id: str, task_id: str) -> dict[str, Any] | None:
        rows = self._request(
            "GET", "tasks", params={"id": f"eq.{task_id}", "user_id": f"eq.{user_id}", "select": "*"}
        )
        return self._task_out(self._one(rows))

    def update_task(self, user_id: str, task_id: str, values: dict[str, Any]) -> dict[str, Any] | None:
        mapping = {
            "state": "state", "language": "language", "transcript": "transcript", "intent": "intent",
            "page_url": "page_url", "page_title": "page_title", "proposals": "proposals",
            "missing": "missing", "result": "result",
        }
        updates = {mapping[key]: value for key, value in values.items() if key in mapping and value is not None}
        if not updates:
            return self.get_task(user_id, task_id)
        updates["updated_at"] = utcnow()
        self._request(
            "PATCH", "tasks", params={"id": f"eq.{task_id}", "user_id": f"eq.{user_id}"},
            payload={key: (json.dumps(value) if key in {"proposals", "missing", "result"} else value)
                     for key, value in updates.items()},
        )
        return self.get_task(user_id, task_id)

    # -- activity --------------------------------------------------------
    def add_activity(self, user_id: str, kind: str, summary: str, detail: dict[str, Any] | None = None) -> dict[str, Any]:
        now = utcnow()
        payload = {
            "id": new_id("act"), "user_id": user_id, "kind": kind,
            "summary": summary[:300], "detail": detail or {}, "created_at": now,
        }
        self._request("POST", "activity", payload=payload, prefer="return=minimal")
        return {"id": payload["id"], "kind": kind, "summary": summary[:300], "created_at": now}

    def list_activity(self, user_id: str, limit: int = 50) -> list[dict[str, Any]]:
        rows = self._request(
            "GET", "activity",
            params={"user_id": f"eq.{user_id}", "select": "id,kind,summary,created_at",
                    "order": "created_at.desc", "limit": str(min(limit, 200))},
        )
        return list(rows or [])

    def clear_activity(self, user_id: str) -> int:
        result = self._request(
            "DELETE", "activity", params={"user_id": f"eq.{user_id}"}, prefer="return=representation"
        )
        return len(result) if isinstance(result, list) else 0
