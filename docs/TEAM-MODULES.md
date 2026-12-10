# Team modules — five ownership areas

The project is split so five people can work in parallel with few merge conflicts. Each area owns
folders; everything shared goes through the contracts and tokens below.

## Shared foundations (nobody owns alone)

| Artifact | Rule |
| --- | --- |
| `shared/contracts/index.ts` | API/TS types. Change requires approval from areas 2 + 5; backend Pydantic models must change in the same PR. |
| `shared/design/tokens.css` | Colours, spacing, typography, targets. Areas 1 + 2 consume; changes need area 1 review. |
| `services/backend/requirements*.txt`, `package.json` | Dependency changes need area 5 review (security) and a lockfile update. |
| `database/migrations/` | Area 5 owns; area 1 reviews RLS; nobody edits an applied migration. |
| `docs/TEST-REPORT.md` | Every area appends its own executed checks; never rewrite someone else's results. |

---

## 1. Web app, profile and accessibility

**Folders:** `apps/web/`, `shared/design/`

**Owns**
- Landing, sign-in, registration, onboarding, dashboard, saved-details manager, documents UI,
  settings, activity, extension guide, help, account deletion.
- Accessibility: text scale, high contrast, reduced motion, keyboard order, labels, live regions.
- Client API layer (`api/client.ts`) and the auth context (local JWT or Supabase session).
- Visual language: calm public-service look, large targets, no dark/neon styling.

**Depends on**
- Area 5 for endpoint shapes and error semantics.
- Area 2 for the extension install instructions and the popup/website parity of settings.
- Area 3 for the voice preview/test button behaviour.

**Definition of done**
- Every button and link performs a real action or is visibly disabled with an explanation.
- `npm run typecheck -w @elderease/web` and `npm run build -w @elderease/web` pass.
- Keyboard-only walkthrough of sign-in → add detail → confirm → delete.
- No secret or token in `localStorage` other than the session token; no `VITE_*` secret.
- Empty/error/loading states exist for every fetch.

---

## 2. Extension and site integration

**Folders:** `apps/extension/`, `apps/demo-site/`

**Owns**
- MV3 manifest, service worker, dynamic content-script registration, optional permissions.
- Shadow-DOM floating assistant: states, mic, transcript, review list, approve/fill, undo, repeat,
  stop speaking, minimise/close, drag position, language selector, per-site dismissal.
- Popup (settings/permissions/troubleshooting only) and options page.
- Fill engine (`content/fill.ts`), page inspection (`content/inspect.ts`).
- Practice form: sections, validation, dropdowns, radios, checkboxes, help text, document checklist,
  review summary, print. Never submits to a server.

**Depends on**
- Area 5 for `/v1/voice/turn`, `/v1/tasks/*`, `/v1/documents`, `/v1/ocr/extract` and auth.
- Area 3 for transcript/proposal/TTS payload semantics.
- Area 4 for what a proposal status means when rendering review items.

**Definition of done**
- `npm run build:extension` emits all four bundles + manifest + icons; loading unpacked has no errors.
- No `host_permissions`; site access only after a click; revocation removes the assistant.
- Protected pages and iframes explain themselves instead of failing silently.
- `grep` proves there is no submit/pay/sign call in extension code.
- Demo form passes its own validation and prints a review summary.

---

## 3. Voice, conversation and TTS

**Folders:** `services/backend/app/providers/speech_*`, `tts_*`,
`app/services/{speech_service,tts_service,intent_service,conversation_service}.py`,
`app/services/i18n.py`

**Owns**
- Provider abstraction and selection logic (`auto` resolution, demo fallback).
- Language hints, auto-detection, code-switching caveats, original vs corrected transcript.
- Intent recognition (rules first, optional LLM fallback) and assistant wording in kn/en/hi.
- Spoken summaries, speaking rate, voice selection and honest fallbacks.
- `/v1/voice/turn`, `/v1/tts/*`, `/v1/voice/demo-scenarios`.

**Depends on**
- Area 4 for mapping results used in the explanation and summary.
- Area 5 for config/secret loading, auth and rate limits.

**Definition of done**
- Provider errors become `503`/`422` with actionable text; no fabricated confidence.
- Demo transcripts are labelled `simulated` in API and UI.
- Language is preserved; answers are not force-translated.
- Unit tests cover intent phrases (including Devanagari danda, code-mixed text) and TTS fallback.
- `docs/VOICE-ACCURACY.md` updated if any real measurement is performed.

---

## 4. OCR, documents and field mapping

**Folders:** `app/providers/ocr_*`, `app/services/{ocr_service,document_service,mapping_service,mapping_rules,pdf_service}.py`,
`apps/web/src/pages/Documents.tsx` (shared with area 1)

**Owns**
- Document upload validation, private storage and deletion.
- OCR providers (Vision, Tesseract, demo), language limits and warnings.
- Structured extraction → reviewable fields with provenance; never auto-saves.
- Field catalogue (`FACT_KEYS`), label normalisation, scoring, proposal statuses, missing/uncertain
  detection, select-option compatibility.
- PDF summary generation.

**Depends on**
- Area 5 for storage, ownership and validation.
- Area 2 for the `PageContext` shape and the review UI.

**Definition of done**
- Only approved fact statuses are reused; sensitive keys always require confirmation.
- `blocked`/`existing_value` never overwritten; free text never guessed.
- OCR result shows provider, `simulated` flag, warnings, and requires confirmation before saving.
- Mapping tests cover Kannada/English/Hindi labels, options, dates, numbers and adversarial labels.

---

## 5. Backend, database, security and testing

**Folders:** `services/backend/app/{core,db,api,schemas,models}`, `services/backend/tests/`,
`database/migrations/`, `Dockerfile`, `.github/workflows/`, `.env.example`

**Owns**
- FastAPI wiring, routers, Pydantic schemas, versioned endpoints, OpenAPI.
- Auth (local + Supabase), ownership checks, rate limiting, CORS, security headers.
- SQLite store and Supabase store parity; migrations, RLS, private bucket policies.
- Logging/redaction, health checks, Docker image, CI.
- Test suite, test report, security documentation.

**Depends on**
- Areas 3 + 4 for service interfaces; area 1/2 for contract changes.

**Definition of done**
- `pytest -q` green; new endpoints have at least one happy path, one auth failure and one validation
  failure test.
- No secret in code; no full identifier in logs; ownership tested with two users.
- Migrations are additive and documented; RLS verified in SQL editor before release.
- CI runs backend tests + web/extension typecheck and builds.
- `docs/API.md`, `SECURITY.md`, `TEST-REPORT.md` updated in the same PR.

---

## Contract change checklist

1. Change Pydantic schema and `shared/contracts/index.ts` in one PR.
2. Update affected UI (area 1/2) and docs/API.md.
3. Add a migration only if storage changes; never break an existing field name.
4. Add tests; run backend tests and frontend typecheck.
5. Note the change in `docs/TEST-REPORT.md` if behaviour is user-visible.

## Suggested sequencing

| Week | Area 1 | Area 2 | Area 3 | Area 4 | Area 5 |
| --- | --- | --- | --- | --- | --- |
| 1 | landing + auth UI | manifest + worker + permissions | provider interfaces | field catalogue + mapping rules | auth, schemas, store |
| 2 | dashboard/profile/settings | floating panel + fill engine | intent + conversation | OCR + document storage | endpoints + tests |
| 3 | documents/activity/help | demo site + popup/options | TTS + summaries | proposals + PDF | RLS + Docker + CI |
| 4 | accessibility audit | end-to-end Chrome test | accuracy evaluation | OCR limits doc | security review + release |
