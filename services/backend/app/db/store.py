"""Persistence layer.

The default local backend is SQLite (zero external services, used for the demo
and for tests). `SupabaseStore` talks to Supabase/PostgREST when configured for
deployment. Both implement the same small interface used by the API layer.
"""

from __future__ import annotations

import json
import logging
import sqlite3
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Protocol

from app.core.config import settings
from app.models.enums import SENSITIVE_FACT_KEYS

logger = logging.getLogger(__name__)


def utcnow() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def new_id(prefix: str) -> str:
    return f"{prefix}_{uuid.uuid4().hex[:16]}"


def label_for_key(field_key: str) -> str:
    return field_key.replace("_", " ").strip().capitalize()


def fact_is_sensitive(field_key: str) -> bool:
    return field_key in SENSITIVE_FACT_KEYS


class Store(Protocol):
    def initialize(self) -> None: ...

    def get_user_by_email(self, email: str) -> dict[str, Any] | None: ...

    def get_user(self, user_id: str) -> dict[str, Any] | None: ...

    def create_user(
        self, *, email: str, password_hash: str | None, full_name: str,
        preferred_language: str, auth_provider: str, user_id: str | None = None,
    ) -> dict[str, Any]: ...

    def ensure_user(
        self, *, user_id: str, email: str, full_name: str, preferred_language: str, auth_provider: str
    ) -> dict[str, Any]: ...

    def delete_user(self, user_id: str) -> None: ...

    def get_preferences(self, user_id: str) -> dict[str, Any]: ...

    def update_preferences(self, user_id: str, values: dict[str, Any]) -> dict[str, Any]: ...

    def list_facts(self, user_id: str) -> list[dict[str, Any]]: ...

    def get_fact(self, user_id: str, fact_id: str) -> dict[str, Any] | None: ...

    def create_fact(self, user_id: str, data: dict[str, Any]) -> dict[str, Any]: ...

    def update_fact(self, user_id: str, fact_id: str, values: dict[str, Any]) -> dict[str, Any] | None: ...

    def delete_fact(self, user_id: str, fact_id: str) -> bool: ...

    def list_documents(self, user_id: str) -> list[dict[str, Any]]: ...

    def get_document(self, user_id: str, document_id: str) -> dict[str, Any] | None: ...

    def create_document(self, user_id: str, data: dict[str, Any]) -> dict[str, Any]: ...

    def update_document(self, user_id: str, document_id: str, values: dict[str, Any]) -> None: ...

    def delete_document(self, user_id: str, document_id: str) -> bool: ...

    def create_task(self, user_id: str, data: dict[str, Any]) -> dict[str, Any]: ...

    def get_task(self, user_id: str, task_id: str) -> dict[str, Any] | None: ...

    def update_task(self, user_id: str, task_id: str, values: dict[str, Any]) -> dict[str, Any] | None: ...

    def add_activity(self, user_id: str, kind: str, summary: str, detail: dict[str, Any] | None = None) -> dict[str, Any]: ...

    def list_activity(self, user_id: str, limit: int = 50) -> list[dict[str, Any]]: ...

    def clear_activity(self, user_id: str) -> int: ...


class SQLiteStore:
    """Small, dependency-free SQLite store (local development + demos)."""

    def __init__(self, database_file: Path) -> None:
        self.path = database_file

    # -- infrastructure --------------------------------------------------
    def _connect(self) -> sqlite3.Connection:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(self.path, timeout=10)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        conn.execute("PRAGMA journal_mode = WAL")
        return conn

    def initialize(self) -> None:
        schema = Path(__file__).with_name("schema.sql").read_text(encoding="utf-8")
        with self._connect() as conn:
            conn.executescript(schema)
        logger.info("SQLite store ready at %s", self.path)

    # -- users -----------------------------------------------------------
    def _user_dict(self, row: sqlite3.Row | None) -> dict[str, Any] | None:
        if row is None:
            return None
        data = dict(row)
        data.pop("password_hash", None)
        return data

    def get_user_by_email(self, email: str) -> dict[str, Any] | None:
        with self._connect() as conn:
            row = conn.execute("SELECT * FROM users WHERE email = ?", (email.lower(),)).fetchone()
        return dict(row) if row else None

    def get_user(self, user_id: str) -> dict[str, Any] | None:
        with self._connect() as conn:
            row = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
        return self._user_dict(row)

    def create_user(
        self, *, email: str, password_hash: str | None, full_name: str,
        preferred_language: str = "en", auth_provider: str = "local",
        user_id: str | None = None,
    ) -> dict[str, Any]:
        now = utcnow()
        uid = user_id or new_id("usr")
        with self._connect() as conn:
            conn.execute(
                "INSERT INTO users (id, email, password_hash, full_name, preferred_language,"
                " auth_provider, created_at, updated_at) VALUES (?,?,?,?,?,?,?,?)",
                (uid, email.lower(), password_hash, full_name, preferred_language, auth_provider, now, now),
            )
            conn.execute(
                "INSERT INTO preferences (user_id, language, updated_at) VALUES (?,?,?)",
                (uid, preferred_language, now),
            )
        user = self.get_user(uid)
        assert user is not None
        return user

    def ensure_user(
        self, *, user_id: str, email: str, full_name: str,
        preferred_language: str = "en", auth_provider: str = "supabase",
    ) -> dict[str, Any]:
        existing = self.get_user(user_id)
        if existing:
            return existing
        now = utcnow()
        with self._connect() as conn:
            conn.execute(
                "INSERT INTO users (id, email, password_hash, full_name, preferred_language,"
                " auth_provider, created_at, updated_at) VALUES (?,?,?,?,?,?,?,?)"
                " ON CONFLICT(email) DO UPDATE SET id = excluded.id",
                (user_id, email.lower(), None, full_name, preferred_language, auth_provider, now, now),
            )
            conn.execute(
                "INSERT OR IGNORE INTO preferences (user_id, language, updated_at) VALUES (?,?,?)",
                (user_id, preferred_language, now),
            )
        user = self.get_user(user_id)
        assert user is not None
        return user

    def delete_user(self, user_id: str) -> None:
        with self._connect() as conn:
            conn.execute("DELETE FROM users WHERE id = ?", (user_id,))

    def count_users(self) -> int:
        with self._connect() as conn:
            return int(conn.execute("SELECT COUNT(*) FROM users").fetchone()[0])

    # -- preferences -----------------------------------------------------
    def get_preferences(self, user_id: str) -> dict[str, Any]:
        with self._connect() as conn:
            row = conn.execute("SELECT * FROM preferences WHERE user_id = ?", (user_id,)).fetchone()
        if row is None:
            now = utcnow()
            with self._connect() as conn:
                conn.execute(
                    "INSERT OR IGNORE INTO preferences (user_id, updated_at) VALUES (?,?)", (user_id, now)
                )
                row = conn.execute("SELECT * FROM preferences WHERE user_id = ?", (user_id,)).fetchone()
        data = dict(row) if row else {}
        data["tts_enabled"] = bool(data.get("tts_enabled", 1))
        data["high_contrast"] = bool(data.get("high_contrast", 0))
        data["reduce_motion"] = bool(data.get("reduce_motion", 0))
        return data

    def update_preferences(self, user_id: str, values: dict[str, Any]) -> dict[str, Any]:
        self.get_preferences(user_id)  # ensure row
        allowed = {
            "language", "speech_rate", "voice_name", "tts_enabled",
            "font_scale", "high_contrast", "reduce_motion",
        }
        updates = {k: v for k, v in values.items() if k in allowed and v is not None}
        if updates:
            updates["updated_at"] = utcnow()
            for bool_key in ("tts_enabled", "high_contrast", "reduce_motion"):
                if bool_key in updates:
                    updates[bool_key] = int(bool(updates[bool_key]))
            assignments = ", ".join(f"{key} = ?" for key in updates)
            with self._connect() as conn:
                conn.execute(
                    f"UPDATE preferences SET {assignments} WHERE user_id = ?",  # noqa: S608 - fixed keys
                    (*updates.values(), user_id),
                )
        return self.get_preferences(user_id)

    # -- facts -----------------------------------------------------------
    def list_facts(self, user_id: str) -> list[dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT * FROM facts WHERE user_id = ? ORDER BY field_key, updated_at DESC", (user_id,)
            ).fetchall()
        facts = []
        for row in rows:
            data = dict(row)
            data["sensitive"] = bool(data["sensitive"])
            facts.append(data)
        return facts

    def get_fact(self, user_id: str, fact_id: str) -> dict[str, Any] | None:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM facts WHERE id = ? AND user_id = ?", (fact_id, user_id)
            ).fetchone()
        if not row:
            return None
        data = dict(row)
        data["sensitive"] = bool(data["sensitive"])
        return data

    def create_fact(self, user_id: str, data: dict[str, Any]) -> dict[str, Any]:
        now = utcnow()
        fact_id = new_id("fact")
        status = data.get("status", "unverified")
        last_confirmed = now if status in ("user_confirmed", "document_confirmed") else None
        with self._connect() as conn:
            conn.execute(
                "INSERT INTO facts (id, user_id, field_key, label, value, language, status, source,"
                " sensitive, last_confirmed_at, created_at, updated_at) VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
                (
                    fact_id, user_id, data["field_key"], data.get("label") or label_for_key(data["field_key"]),
                    data["value"], data.get("language"), status, data.get("source", "user_input"),
                    int(fact_is_sensitive(data["field_key"])), last_confirmed, now, now,
                ),
            )
        fact = self.get_fact(user_id, fact_id)
        assert fact is not None
        return fact

    def update_fact(self, user_id: str, fact_id: str, values: dict[str, Any]) -> dict[str, Any] | None:
        existing = self.get_fact(user_id, fact_id)
        if not existing:
            return None
        updates = {k: v for k, v in values.items() if v is not None and k in {"value", "label", "language", "status"}}
        if not updates:
            return existing
        updates["updated_at"] = utcnow()
        if updates.get("status") in ("user_confirmed", "document_confirmed"):
            updates["last_confirmed_at"] = utcnow()
        assignments = ", ".join(f"{key} = ?" for key in updates)
        with self._connect() as conn:
            conn.execute(
                f"UPDATE facts SET {assignments} WHERE id = ? AND user_id = ?",  # noqa: S608
                (*updates.values(), fact_id, user_id),
            )
        return self.get_fact(user_id, fact_id)

    def delete_fact(self, user_id: str, fact_id: str) -> bool:
        with self._connect() as conn:
            cursor = conn.execute("DELETE FROM facts WHERE id = ? AND user_id = ?", (fact_id, user_id))
        return cursor.rowcount > 0

    # -- documents -------------------------------------------------------
    def list_documents(self, user_id: str) -> list[dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT * FROM documents WHERE user_id = ? ORDER BY created_at DESC", (user_id,)
            ).fetchall()
        return [dict(row) for row in rows]

    def get_document(self, user_id: str, document_id: str) -> dict[str, Any] | None:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM documents WHERE id = ? AND user_id = ?", (document_id, user_id)
            ).fetchone()
        return dict(row) if row else None

    def create_document(self, user_id: str, data: dict[str, Any]) -> dict[str, Any]:
        doc_id = new_id("doc")
        now = utcnow()
        with self._connect() as conn:
            conn.execute(
                "INSERT INTO documents (id, user_id, filename, mime_type, size_bytes, doc_type,"
                " storage_path, ocr_status, ocr_provider, created_at) VALUES (?,?,?,?,?,?,?,?,?,?)",
                (
                    doc_id, user_id, data["filename"], data["mime_type"], data["size_bytes"],
                    data.get("doc_type", "other"), data["storage_path"], data.get("ocr_status", "not_run"),
                    data.get("ocr_provider"), now,
                ),
            )
        document = self.get_document(user_id, doc_id)
        assert document is not None
        return document

    def update_document(self, user_id: str, document_id: str, values: dict[str, Any]) -> None:
        allowed = {"ocr_status", "ocr_provider", "doc_type"}
        updates = {k: v for k, v in values.items() if k in allowed}
        if not updates:
            return
        assignments = ", ".join(f"{key} = ?" for key in updates)
        with self._connect() as conn:
            conn.execute(
                f"UPDATE documents SET {assignments} WHERE id = ? AND user_id = ?",  # noqa: S608
                (*updates.values(), document_id, user_id),
            )

    def delete_document(self, user_id: str, document_id: str) -> bool:
        with self._connect() as conn:
            cursor = conn.execute(
                "DELETE FROM documents WHERE id = ? AND user_id = ?", (document_id, user_id)
            )
        return cursor.rowcount > 0

    # -- tasks -----------------------------------------------------------
    def _task_dict(self, row: sqlite3.Row) -> dict[str, Any]:
        data = dict(row)
        data["proposals"] = json.loads(data.pop("proposals_json") or "[]")
        data["missing"] = json.loads(data.pop("missing_json") or "[]")
        data["result"] = json.loads(data.pop("result_json") or "{}")
        return data

    def create_task(self, user_id: str, data: dict[str, Any]) -> dict[str, Any]:
        task_id = new_id("task")
        now = utcnow()
        with self._connect() as conn:
            conn.execute(
                "INSERT INTO tasks (id, user_id, state, language, transcript, intent, page_url,"
                " page_title, proposals_json, missing_json, result_json, created_at, updated_at)"
                " VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
                (
                    task_id, user_id, data.get("state", "idle"), data.get("language", "en"),
                    data.get("transcript"), data.get("intent"), data.get("page_url"),
                    data.get("page_title"), json.dumps(data.get("proposals", [])),
                    json.dumps(data.get("missing", [])), json.dumps(data.get("result", {})), now, now,
                ),
            )
        task = self.get_task(user_id, task_id)
        assert task is not None
        return task

    def get_task(self, user_id: str, task_id: str) -> dict[str, Any] | None:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM tasks WHERE id = ? AND user_id = ?", (task_id, user_id)
            ).fetchone()
        return self._task_dict(row) if row else None

    def update_task(self, user_id: str, task_id: str, values: dict[str, Any]) -> dict[str, Any] | None:
        existing = self.get_task(user_id, task_id)
        if not existing:
            return None
        mapping = {
            "state": "state", "language": "language", "transcript": "transcript",
            "intent": "intent", "page_url": "page_url", "page_title": "page_title",
        }
        columns: dict[str, Any] = {mapping[k]: v for k, v in values.items() if k in mapping and v is not None}
        if "proposals" in values:
            columns["proposals_json"] = json.dumps(values["proposals"])
        if "missing" in values:
            columns["missing_json"] = json.dumps(values["missing"])
        if "result" in values:
            columns["result_json"] = json.dumps(values["result"])
        if not columns:
            return existing
        columns["updated_at"] = utcnow()
        assignments = ", ".join(f"{key} = ?" for key in columns)
        with self._connect() as conn:
            conn.execute(
                f"UPDATE tasks SET {assignments} WHERE id = ? AND user_id = ?",  # noqa: S608
                (*columns.values(), task_id, user_id),
            )
        return self.get_task(user_id, task_id)

    # -- activity --------------------------------------------------------
    def add_activity(self, user_id: str, kind: str, summary: str, detail: dict[str, Any] | None = None) -> dict[str, Any]:
        activity_id = new_id("act")
        now = utcnow()
        with self._connect() as conn:
            conn.execute(
                "INSERT INTO activity (id, user_id, kind, summary, detail_json, created_at)"
                " VALUES (?,?,?,?,?,?)",
                (activity_id, user_id, kind, summary[:300], json.dumps(detail or {}), now),
            )
        return {"id": activity_id, "kind": kind, "summary": summary[:300], "created_at": now}

    def list_activity(self, user_id: str, limit: int = 50) -> list[dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT id, kind, summary, created_at FROM activity WHERE user_id = ?"
                " ORDER BY created_at DESC LIMIT ?",
                (user_id, min(limit, 200)),
            ).fetchall()
        return [dict(row) for row in rows]

    def clear_activity(self, user_id: str) -> int:
        with self._connect() as conn:
            cursor = conn.execute("DELETE FROM activity WHERE user_id = ?", (user_id,))
        return cursor.rowcount


_store: Store | None = None


def get_store() -> Store:
    """FastAPI dependency-friendly store factory (single instance per process)."""
    global _store
    if _store is None:
        if settings.data_backend == "supabase":
            from app.db.supabase_store import SupabaseStore

            _store = SupabaseStore()
        else:
            _store = SQLiteStore(settings.database_file)
        _store.initialize()
    return _store


def reset_store() -> None:
    """Test helper."""
    global _store
    _store = None
