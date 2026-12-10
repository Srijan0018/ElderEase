# API reference

Base URL: `http://localhost:8000` (dev) · all routes under `/v1` · OpenAPI UI at `/docs`.
Content type is JSON unless stated otherwise. Field names are `snake_case`.

## Authentication

`Authorization: Bearer <JWT>` on every route except `/v1/health`, `/v1/providers/*`, `/v1/tts/*`,
`/v1/forms/pdf`, `/v1/ocr/extract` and the auth routes.

Tokens are issued by `/auth/register`, `/auth/login` and `/auth/demo`. Locally they are HS256 JWTs
signed with `AUTH_JWT_SECRET`; in Supabase mode the access token from Supabase Auth is verified
against `SUPABASE_JWT_SECRET` (or the project's JWKS). Default lifetime: 720 minutes.

Common error shape:

```json
{ "detail": "Human readable message", "code": "validation_error" }
```

`code` appears for validation and selected failures; `detail` is always safe to show (no PII, no
secrets).

## Rate limiting

Sliding window per client, default 120 requests/minute (`RATE_LIMIT_PER_MINUTE`). Exceeding it returns
`429` with `Retry-After`.

## Health and status

### `GET /v1/health`

```json
{ "status": "ok", "version": "0.1.0", "environment": "development",
  "demo_mode": true, "time": "2026-12-08T17:38:43Z" }
```

### `GET /v1/providers/status`

No auth. Never echoes keys. Example:

```json
{
  "demo_mode": true,
  "environment": "development",
  "languages": ["kn", "en", "hi"],
  "speech": { "provider": "demo", "configured": false, "simulated": true,
              "model": "demo-scenario-v1", "notes": "Set OPENAI_API_KEY or GOOGLE_CLOUD_PROJECT_ID…" },
  "tts":    { "provider": "browser", "configured": false, "simulated": true,
              "model": null, "notes": "No server voice configured…" },
  "ocr":    { "provider": "demo", "configured": false, "simulated": true,
              "model": "demo-ocr-v1", "notes": "…" },
  "llm":    { "provider": "rules", "configured": false, "simulated": true, "model": null, "notes": "…" },
  "auth":   { "mode": "local", "configured": true, "notes": "…" },
  "data":   { "backend": "sqlite", "notes": "…" },
  "accuracy": { "wer_measured": false, "notes": "No word-error-rate measurement has been run…" }
}
```

### `GET /v1/providers/languages`

Supported language codes plus per-language provider notes.

## Auth

### `POST /v1/auth/register`

```json
{ "email": "name@example.com", "password": "at-least-8-chars",
  "full_name": "Lakshmi Narayan Rao", "preferred_language": "kn" }
```

`201` → `Session` (same shape as below). `400` duplicate email; `422` invalid input.

### `POST /v1/auth/login`

```json
{ "email": "name@example.com", "password": "…" }
```

`200` → `Session`; `401` wrong credentials (generic message).

### `POST /v1/auth/demo`

```json
{ "language": "en" }
```

`200` → `Session` for the shared fictional demo account (`demo_user: true`). Rejects when the
operator disables demo mode (`DEMO_MODE=off`).

`Session`:

```json
{ "access_token": "…", "token_type": "bearer", "expires_in": 43200,
  "auth_mode": "local", "demo_user": false,
  "user": { "id": "…", "email": "…", "full_name": "…", "preferred_language": "en",
            "auth_provider": "local", "created_at": "…" } }
```

### `GET /v1/auth/me` — current user
### `GET /v1/auth/mode` — `{ "auth_mode": "local" | "supabase", "demo_mode": bool }`

## Profile

### `GET /v1/profile` → `{ user, preferences, facts }`

### `PUT /v1/profile/preferences`

Any subset of: `language` (`kn|en|hi`), `speech_rate` (0.5–1.5), `voice_name`, `tts_enabled`,
`font_scale` (`normal|large|xlarge`), `high_contrast`, `reduce_motion`. Returns the full preferences
object. Changing `language` also updates the user's `preferred_language`.

### Facts

| Method | Path | Body | Notes |
| --- | --- | --- | --- |
| `GET` | `/v1/profile/facts` | — | all saved facts |
| `POST` | `/v1/profile/facts` | `FactCreate` | `201`; `confirm_now: true` sets status to confirmed |
| `PATCH` | `/v1/profile/facts/{id}` | `value`, `label`, `language`, `status` | `404` if not yours |
| `POST` | `/v1/profile/facts/{id}/confirm` | — | sets `user_confirmed` (or `document_confirmed` if OCR-sourced) |
| `POST` | `/v1/profile/facts/{id}/reject` | — | status `rejected`; never reused |
| `DELETE` | `/v1/profile/facts/{id}` | — | `204` |

`FactCreate`:

```json
{ "field_key": "phone", "value": "9012345678", "label": "Phone number",
  "language": "en", "status": "unverified", "source": "user_input", "confirm_now": false }
```

`field_key` must match `^[a-z0-9_]+$`; catalogue in `shared/contracts/index.ts` (`FACT_KEYS`).
`source ∈ {user_input, user_speech, document_ocr}`.

### Activity

| Method | Path | Result |
| --- | --- | --- |
| `GET` | `/v1/profile/activity` | `{ "activity": [ {id,kind,summary,created_at} ] }` |
| `DELETE` | `/v1/profile/activity` | `204` |

### `POST /v1/profile/account/delete`

```json
{ "confirm": "DELETE" }
```

`204`. Deletes facts, documents (metadata + stored bytes when local), tasks, activity and the user.
The shared demo account is refused with `400`.

### `GET /v1/profile/fact-statuses`

`{ "approved_for_reuse": ["document_confirmed","user_confirmed"], "all": [...] }` — the reuse rule,
exposed for auditing.

## Documents

### `GET /v1/documents`

```json
{ "documents": [ { "id": "…", "filename": "ration.jpg", "mime_type": "image/jpeg",
                   "size_bytes": 81234, "doc_type": "ration_card",
                   "ocr_status": "not_run", "ocr_provider": null,
                   "created_at": "…" } ],
  "max_upload_mb": 10 }
```

### `POST /v1/documents` (multipart)

Fields: `file` (JPG/PNG/PDF, ≤ `MAX_UPLOAD_MB`), `doc_type` (free text, default `other`).
`201` → `DocumentRecord`. `413` too large, `415` wrong type.

### `GET /v1/documents/{id}/file`

Authenticated stream of the bytes (`Content-Disposition: attachment`). The file is looked up by
`(id, user_id)`; another user gets `404`.

### `POST /v1/documents/{id}/ocr?language=auto|kn|en|hi`

`200` → `OcrResponse` (below) and updates `ocr_status`/`ocr_provider`.

### `DELETE /v1/documents/{id}` → `204`

### `POST /v1/ocr/extract` (multipart)

One-off scan without storing the document: `file` + `language`. Same response shape:

```json
{ "provider": "google", "simulated": false, "language": "kn",
  "text": "…", "fields": [ { "field_key": "full_name", "label": "Full name",
  "value": "…", "confidence": null, "needs_confirmation": true } ],
  "warnings": ["Check every value before saving."] }
```

`confidence` is `null` unless a provider supplies a trustworthy number; providers currently do not.

## Voice workflow

### `POST /v1/voice/turn` (multipart/form-data)

| Field | Type | Notes |
| --- | --- | --- |
| `audio` | file | recorded clip (webm/ogg/wav/mp3/m4a); ≤ 20 MB; optional if `transcript` is sent |
| `transcript` | text | typed fallback (accessibility, no microphone) |
| `language` | text | `auto` (default), `kn`, `en`, `hi` |
| `page_context` | JSON string | `PageContext` (≤ 200 000 chars) |
| `task_id` | text | continue an existing task |
| `demo_scenario` | text | demo provider only: `fill_form`, `explain_fields`, `missing_info`, … |

`PageContext`:

```json
{ "url": "https://example.gov.in/apply", "title": "Pension application",
  "headings": ["Applicant details"],
  "fields": [ { "field_id": "ee-f1", "label": "Full name", "type": "text",
                "name": "applicant_name", "id": "name", "placeholder": "As per Aadhaar",
                "aria_label": "Full name", "required": true, "help_text": "…",
                "options": [], "visible": true } ] }
```

Response `VoiceTurnResponse` (key fields):

```json
{ "task_id": "…", "state": "awaiting_confirmation",
  "language": "kn", "language_detection": { "requested": "auto", "resolved": "kn", "method": "script" },
  "transcript": { "original": "…", "corrected": "…", "provider": "openai",
                  "model": "gpt-transcribe", "simulated": false,
                  "language": "kn", "confidence": null },
  "intent": { "name": "fill_form", "matched_phrase": "…", "method": "rules" },
  "assistant_message": { "text": "…", "language": "kn" },
  "tts_text": "…",
  "page": { "url": "…", "title": "…", "field_count": 12, "form_found": true },
  "proposals": [ { "field_id": "ee-f1", "label": "Full name", "field_type": "text",
                   "proposed_value": "…", "source": "confirmed_profile",
                   "status": "proposed", "requires_confirmation": true,
                   "explanation": "…", "matched_key": "full_name" } ],
  "missing": [ { "field_id": "ee-f5", "label": "Bank account number",
                 "question": "…" } ],
  "needs_confirmation": true, "clarification": null,
  "counts": { "proposed": 5, "missing": 2, "uncertain": 0, "unsupported": 1, "existing": 0 },
  "simulated": false, "warnings": [] }
```

`state` is one of `awaiting_confirmation`, `needs_clarification`, `explained`, `cancelled`, `error`.

### `GET /v1/voice/demo-scenarios`

Lists the pre-written demo transcripts (fictional), explicitly labelled `simulated: true`.

### `GET /v1/tasks/{id}`

Task record (ownership enforced): `task_id, state, language, proposals, missing, created_at,
updated_at`.

### `POST /v1/tasks/{id}/approve`

```json
{ "approved": [ { "field_id": "ee-f1", "value": "Lakshmi Narayan Rao" } ],
  "declined": ["ee-f5"] }
```

`200` →

```json
{ "task_id": "…", "state": "filling",
  "fill_plan": [ { "field_id": "ee-f1", "label": "Full name", "field_type": "text",
                   "value": "…", "requires_confirmation": true } ],
  "assistant_message": { "text": "…", "language": "kn" }, "tts_text": "…" }
```

`409` when there are no proposals to approve; `400` when a field is unknown, empty, blocked, or the
value does not fit a select's options.

### `POST /v1/tasks/{id}/fill-result`

```json
{ "filled": ["ee-f1"], "skipped": ["ee-f5"],
  "failed": [ { "field_id": "ee-f2", "error": "Not visible" } ] }
```

`200` →

```json
{ "task_id": "…", "state": "completed",
  "assistant_message": { "text": "Done. I filled 1 field. Please check the form yourself.",
                         "language": "en" },
  "tts_text": "…",
  "summary": { "filled": 1, "skipped": 1, "failed": 1 } }
```

## Forms helper

| Method | Path | Purpose |
| --- | --- | --- |
| `POST` | `/v1/forms/analyze` | mapping-only analysis (no audio) for a supplied `PageContext` |
| `POST` | `/v1/forms/explain` | plain-language explanation of fields/questions |
| `POST` | `/v1/forms/pdf` | downloadable summary PDF (`application/pdf`, fictional demo content when no task) |

## Text to speech

### `POST /v1/tts/synthesize`

```json
{ "text": "…", "language": "kn", "speaking_rate": 0.95, "voice_name": null }
```

Response:

```json
{ "provider": "google", "audio_base64": "…", "mime_type": "audio/mpeg",
  "language": "kn", "voice_name": "kn-IN-Chirp3-HD-Aoede",
  "simulated": false, "warning": null }
```

When no server voice is configured: `provider: "browser"`, `audio_base64: null`, an honest
`warning` telling the client to detect a browser voice. The extension and website both do that, and
report when the language is unavailable.

### `GET /v1/tts/voices`

```json
{ "provider": "google", "configured": true,
  "languages": [ { "language": "kn", "bcp47": "kn-IN",
                   "google_voice": "kn-IN-Chirp3-HD-Aoede",
                   "browser_detection_required": false } ],
  "notes": "…" }
```

## Status codes used

| Code | Meaning in this API |
| --- | --- |
| `200/201/204` | success |
| `400` | business rule violation (e.g. demo account deletion, unsupported approved value) |
| `401` | missing/expired/invalid token |
| `403` | demo mode disabled for that action |
| `404` | not found **or not yours** (ownership is never revealed) |
| `409` | approve without proposals |
| `413` | upload/audio too large |
| `415` | unsupported file type |
| `422` | validation or provider could not process the input |
| `429` | rate limited (`Retry-After`) |
| `503` | provider unavailable |

Security headers on every response: `X-Request-Id`, `X-Content-Type-Options`, `Referrer-Policy`,
`X-Frame-Options: DENY`, `Cache-Control: no-store` for `/v1/*`.
