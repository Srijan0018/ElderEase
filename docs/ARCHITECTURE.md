# Architecture

## 1. Components

```
┌──────────────────────────────┐        ┌──────────────────────────────┐
│ Chrome extension (MV3)       │        │ Website (React + Vite)       │
│                              │        │                              │
│ content.js  (Shadow DOM UI)  │        │ landing, auth, onboarding    │
│ background.js (service wkr)  │        │ details, documents, settings │
│ popup.html / options.html    │        │ activity, extension guide    │
└──────────────┬───────────────┘        └──────────────┬───────────────┘
               │ bearer JWT + multipart/JSON           │ bearer JWT
               ▼                                       ▼
        ┌────────────────────────────────────────────────────┐
        │ Backend integration API  /v1                      │
        │ Backend + OCR_Mapping + Voice (one FastAPI process)│
        │ core: config, security, logging, rate limit       │
        │ db: SQLiteStore  |  SupabaseStore                 │
        └──────────────┬─────────────────────┬───────────────┘
                       │                     │
             ┌─────────▼────────┐   ┌────────▼────────────┐
             │ SQLite (dev/demo)│   │ Supabase Postgres   │
             │ data/elderease.db│   │ + Auth + Storage    │
             └──────────────────┘   └─────────────────────┘
                       │
             ┌─────────▼──────────────────────────────────┐
             │ Provider adapters (server-side only)       │
             │ speech: demo | openai | google (chirp_3)   │
             │ tts:    google | browser | none            │
             │ ocr:    demo | google vision | tesseract   │
             │ llm:    none | openai (intent fallback)    │
             └────────────────────────────────────────────┘
```

The practice form (`Practice_Form`) is a plain static site; the extension
treats it exactly like any other authorised website. `Backend/`, `OCR_Mapping/`, and `Voice/` are
separately testable Python namespace modules integrated by the Backend API. `Web_App/`, `Extension/` and `Practice_Form/` have independent
front-end build configurations. The
`shared/` contracts and design tokens remain the common integration surface.

### Trust boundaries

| Boundary | Rule |
| --- | --- |
| Browser ↔ backend | JWT bearer; CORS allow-list; no API keys in client code |
| Extension content script ↔ service worker | `chrome.runtime.sendMessage` only; network calls happen in the worker |
| Webpage → analysis | Field **metadata only**; page text is untrusted and never treated as instructions |
| Backend ↔ providers | Keys from environment; provider errors mapped to honest 4xx/5xx messages |
| Backend ↔ database | Ownership filter in every query; RLS when Supabase is used |

## 2. Data model

```
users (id, email, password_hash*, full_name, preferred_language, auth_provider, timestamps)
  └─ preferences (user_id PK, language, speech_rate, voice_name, tts_enabled, font_scale,
                  high_contrast, reduce_motion)
  └─ facts (id, user_id, field_key, label, value, language, status, source, sensitive,
            last_confirmed_at, timestamps)
  └─ documents (id, user_id, filename, mime_type, size_bytes, doc_type, storage_path,
                ocr_status, ocr_provider, created_at)
  └─ tasks (id, user_id, state, language, transcript, intent, page_url, page_title,
            proposals_json, missing_json, result_json, timestamps)
  └─ activity (id, user_id, kind, summary, detail_json, created_at)
```

`fact.status ∈ {unverified, user_confirmed, document_extracted, document_confirmed, rejected}`.
**Only** `user_confirmed` and `document_confirmed` are reusable for form filling
(`APPROVED_FACT_STATUSES`), and every proposal is still shown for approval.

\* `password_hash` exists only for local auth; Supabase Auth owns credentials in Supabase mode.

## 3. Voice turn sequence

```
User        Extension UI        Service worker        Backend                 Providers
 │ tap mic      │                    │                   │                       │
 ├─────────────►│ getUserMedia       │                   │                       │
 │ speak        │ VAD: 1.6 s pause   │                   │                       │
 ├─────────────►│ stop @20 s max     │                   │                       │
 │              ├─ audio+metadata ──►│ POST /v1/voice/turn │                       │
 │              │                    │  (multipart)      ├─ transcribe ─────────►│
 │              │                    │                   │◄─ text + language ─────┤
 │              │                    │                   ├─ intent (rules/LLM)    │
 │              │                    │                   ├─ load confirmed facts  │
 │              │                    │                   ├─ score + map fields    │
 │              │◄── task_id, state, transcript, proposals, missing, tts_text ────┤
 │              │ render review list │                   │                       │
 │ ✓ approve    │                    │                   │                       │
 │              ├─ /tasks/{id}/approve (JSON) ──────────►│ validate ownership,   │
 │              │◄─────────────── fill_plan ─────────────┤ values, statuses      │
 │              ├─ fill DOM (native setter + events)     │                       │
 │              ├─ /tasks/{id}/fill-result ─────────────►│ state=completed       │
 │              │◄──── spoken summary (TTS text) ────────┤                       │
 │ submit form  │  ← the user's own click; no submit code exists in the extension
```

### State machine

`idle → listening → transcribing → understanding → inspecting_page → mapping →
awaiting_confirmation → filling → completed`, plus `needs_clarification`, `explained`, `cancelled`,
`error`. The extension's chip shows these states with Kannada/English/Hindi labels.

## 4. Mapping engine

`mapping_rules.py` normalises labels (case-fold, punctuation, Devanagari danda stripping) and scores
each page field against the field-key catalogue using:

1. exact/alias label match (highest),
2. token overlap with the label, name, id, placeholder and aria-label,
3. field-type compatibility (date/number/email/tel/select/checkbox),
4. option compatibility for selects/radios (the approved value must exist among options).

Outcomes per field:

| Status | Meaning | Behaviour |
| --- | --- | --- |
| `proposed` | confident match with a confirmed value | ticked by default, editable |
| `missing` | known field, no saved value | question shown, never guessed |
| `uncertain` | weak match or type mismatch | user must type/confirm |
| `unsupported` | free text we have no fact for | editable, not auto-filled |
| `existing_value` | field already has a value | not overwritten |
| `blocked` | password/file/irreversible control | never filled |

Sensitive keys always require explicit confirmation regardless of score. The model layer never
performs the fill; the deterministic `fill.ts` does, field by field, and reports failures.

## 5. Provider abstraction

```
providers/
  speech_openai.py   gpt-transcribe (languages hint; confidence=None)
  speech_google.py   Speech-to-Text v2, chirp_3, regional endpoint, denoiser
  speech_demo.py     pre-written transcripts, simulated=True
  tts_google.py      Chirp 3: HD voices (kn/hi/en-IN), speaking_rate
  tts_browser.py     no audio; instructs the client to use a detected voice
  ocr_google.py      Vision DOCUMENT_TEXT_DETECTION
  ocr_tesseract.py   local binary; explicit error if language data missing
  ocr_demo.py        fictional structured sample, simulated=True
  llm_openai.py      optional intent fallback; never emits executable code
```

`services/speech_service.py`, `tts_service.py`, `ocr_service.py` choose a provider, translate provider
failures into `503` (unavailable) or `422` (bad input), and never invent confidence or success.

## 6. Extension internals

- **Shadow DOM** host `#elderease-root` isolates styles from the host page (and prevents page CSS
  from breaking the panel).
- **Field registry** assigns stable ids (`ee-f1`…) per element, so review → approve → fill refer to
  the same control; `collectFields()` re-reads before mapping.
- **Fill strategies**: native value setter for React-controlled inputs, then `input` and `change`
  events; selects match option text/value; radios/checkboxes click when not already set; dates are
  reformatted to `yyyy-mm-dd` when the input expects it.
- **MutationObserver** is used only while a review list is open, to detect navigation away; it never
  watches the whole page permanently.
- **Persistence**: settings/session in `chrome.storage.local`; panel position, language and per-site
  dismissal survive reloads.
- **Dynamic registration**: `chrome.scripting.registerContentScripts({ id: "elderease-assistant" })`
  for exactly the granted origins, so the assistant appears on page load without toolbar clicks and
  disappears when permission is revoked.

## 7. Frontend structure

```
Web_App/src
  api/client.ts            fetch wrapper, token storage, ApiError, blob download
  api/useProviders.ts      /v1/providers/status
  auth/AuthContext.tsx     local JWT or Supabase session; preferences; facts
  components/Shell.tsx     public header/footer, app layout/nav, demo banners
  components/ui.tsx        Alert, PageHeader, Spinner, StatusBadge, date helpers
  pages/*.tsx              Landing, SignIn, Register, Onboarding, Dashboard, Profile,
                           Documents, Settings, Activity, ExtensionGuide, Help, Account, NotFound
  styles/global.css        design system on shared tokens (font scale, contrast)
```

State is deliberately simple: a context for identity/preferences/facts, local component state for
forms, and refetching after mutations. No global store is needed at this size.

## 8. Error handling and observability

- Every response gets `X-Request-Id`; exceptions log the path and type only.
- Validation errors return `{detail, code:"validation_error"}` with no field echo (PII-safe).
- Provider failures return actionable text (“No speech provider is configured…”, “Tesseract language
  data missing…”).
- Rate limiting returns `429` with `Retry-After`.
- The extension maps status codes to human sentences (`errorText()`), including a specific message
  for 401 and 429.
