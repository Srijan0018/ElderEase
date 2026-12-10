# Test report

**Date:** 2026-12-08 · **Branch:** `arena/250b8730-elderease` (base `3b173e0`) · **Author:** build session
**Environment:** Linux sandbox, Python 3.11.2, Node 22.22.3, npm 10.9.8, no Chrome binary, no ffmpeg,
no API provider credentials.

> Only checks listed here were actually run. Nothing in this file is projected or copied from another
> environment. Items that need Chrome, credentials or Windows are listed as **Not run**.
>
> The recorded results below predate the five-folder module split. Commands in the reproduction
> section use the current module paths; rerun them after the reorganization to refresh the results.

## 1. Summary

| Check | Command | Result |
| --- | --- | --- |
| Backend test suite | `cd Backend && ../.venv/bin/python -m pytest -q` | **119 passed**, 2 warnings, 2.55 s |
| Python compile | `../.venv/bin/python -m compileall -q app` | clean (exit 0) |
| Web typecheck | `npm run typecheck -w @elderease/web` | pass |
| Extension typecheck | `npm run typecheck -w @elderease/extension` | pass |
| Web production build | `npm run build -w @elderease/web` | pass — JS 338.98 kB (gzip 102.24), CSS 16.63 kB (gzip 4.28), Tailwind compiled |
| Demo site build | `npm run build -w @elderease/demo-site` | pass — HTML 17.05 kB, JS 4.13 kB, CSS 8.05 kB |
| Extension build | `npm run build -w @elderease/extension` | pass — content.js 67.9 kB, background.js 7.8 kB, popup.js 9.4 kB, options.js 14.4 kB |
| Extension manifest validation | build-time assertions in `scripts/build.mjs` | pass (MV3, worker, icons, 4 bundles) |
| Live API + Vite proxy E2E | custom `httpx` script via `http://localhost:5173/api` | pass (details §4) |
| Landing render smoke (jsdom) | bundled app evaluated in JSDOM | pass, no runtime errors |
| Sign-in → demo dashboard smoke (jsdom) | bundled app + mocked API | pass, no runtime errors |
| Extension content script integration | JSDOM + built `content.js` + built practice form | pass — mounts, toggles, 2 proposals, fills full name + DOB, reports fill-result, no submit call |
| Preview host acceptance | `curl -H "Host: <preview>"` | `200` for web (5173) and practice form (5174) |
| Single-container SPA serving | `WEB_DIST_DIR=Web_App/dist uvicorn … --port 8010` | `/`, `/app/profile`, hashed asset and `/v1/health` all `200`; `/docs` `200` |
| Chrome manual UI test | — | **Not run** (no Chrome in sandbox) |
| Real speech/OCR/TTS providers | — | **Not run** (no credentials) |
| Supabase auth/storage/RLS | — | **Not run** (no project) |
| Docker build/run | — | **Not run** (no Docker daemon) |
| Windows CMD/PowerShell commands | — | **Not run** (Linux only) |
| Screen reader / real device | — | **Not run** |

## 2. Backend suite composition

| File | Tests | Covers |
| --- | --- | --- |
| `test_auth.py` | 9 | register/login/demo, token expiry and wrong signature, `me`, duplicate email, auth mode |
| `test_profile.py` | 9 | CRUD facts, confirm/reject, preferences, activity, ownership, account deletion |
| `OCR_Mapping/tests/test_mapping.py` | 33 | label aliases (kn/en/hi), select options, dates, numbers, sensitive flags, missing/uncertain, blocked types |
| `Backend/tests/test_voice_flow.py` | 16 | turn → proposals → approve → fill-result, 409/400 paths, demo scenarios, language preservation |
| `Backend/tests/test_documents_ocr.py` | 8 | upload validation (type/size), OCR response shape, deletion, ownership |
| `Voice/tests/test_intent_language.py` | 27 | intent phrases in three languages, danda/edge punctuation, language detection, code-mixed text |
| `test_security_providers.py` | 10 | security headers, rate limit 429 + Retry-After, provider status never leaks keys, CORS |
| `test_pdf_and_demo_data.py` | 7 | PDF generation, demo seed has no real identifiers, demo scenarios labelled |

Warnings (verbatim causes):
1. `StarletteDeprecationWarning: Using httpx with starlette.testclient is deprecated; install httpx2 instead.` — library-level, `fastapi/testclient.py`.
2. `InsecureKeyLengthWarning: The HMAC key is 17 bytes long…` — raised by the intentional “token signed with the wrong secret” test in `test_auth.py`.

## 3. API end-to-end script (through the Vite proxy)

Base `http://localhost:5173/api`; demo account; SQLite store. Observed output:

```
demo session: True local True
profile: demo@elderease.example facts: 17 lang: en
new fact status: user_confirmed label: Phone
after edit: unverified (re-read by id)          # edit path resets status deliberately
after confirm: user_confirmed
documents: 0 maxMB: 10
upload: 201
ocr: 200 demo True 5 fields
voices: {"provider":"browser","configured":false,...}
tts: browser audio=None warning="Server-side text-to-speech is not config…"
turn: 200 state=awaiting_confirmation intent=fill_form simulated=True
transcript: "Help me fill this form."
proposals: Full name=proposed, Date of birth=proposed, Bank account number=proposed,
           Reason for application=unsupported
approve: 200 state=filling plan=3
fill: 200 state=completed summary={'filled': 3, 'skipped': 0, 'failed': 0}
activity: 8 entries; fact deleted afterwards
```

`GET /v1/health` returned `{"status":"ok","version":"0.1.0","environment":"development","demo_mode":true,…}`.
The Vite dev server also accepted the platform preview host with `200` on ports 5173 and 5174 after
`server.allowedHosts` was set.

## 4. Front-end runtime smoke tests (JSDOM)

Built bundle, no browser available, API mocked:

- **Landing page:** hero heading found, 13 links, 6 buttons, **0 runtime errors**.
- **Sign-in → demo:** clicked “Continue with the demo account”; calls made were
  `POST /v1/auth/demo → GET /v1/profile → GET /v1/providers/status → GET /v1/profile/activity →
  GET /v1/documents`; dashboard rendered “Namaskara”, demo banner appeared, nav showed
  Home / My information / Documents / Settings / Activity / Extension / Help; **0 runtime errors**.

These tests prove rendering and wiring of the mocked happy path. They do **not** replace a real
Chrome run, real network calls, real microphone access or real document upload.

## 4b. Extension content-script integration (JSDOM, real built bundle)

The production `Extension/dist/content.js` was evaluated against the built practice form in
JSDOM, with a stubbed `chrome.runtime`/`chrome.storage` that returned a realistic
`VoiceTurnResponse`, `ApproveResponse` and `FillResultResponse`. Observed output:

```
mounted: true | launcher: true
panel open after EE_TOGGLE: true
proposals: 2 | review: true | state: Check values
fullName: "Manjula S. Rao" | dob: "1958-04-12"
state after fill: Done — check the form | reply: Done. I filled 2 fields.
fill-result sent: true | submit/pay/sign call: false
errors: none
```

This exercises the real Shadow-DOM UI, field inspection (80-field cap, skip rules), review rendering,
approve → fill → report sequence and the absence of any submit path. It does **not** test Chrome's
permission prompts, service-worker lifecycle, microphone capture or visual layout.

## 5. Not run — and what would be needed

| Area | Why not run | What to do |
| --- | --- | --- |
| Chrome extension load, panel, mic, fill, undo | no Chrome binary in sandbox | Load `Extension/dist` unpacked (EXTENSION.md §2), run the demo-form walkthrough, record states/screenshots |
| OpenAI `gpt-transcribe`, Google `chirp_3` | no keys | set `OPENAI_API_KEY` / Google credentials, run VOICE-ACCURACY protocol |
| Google TTS / browser voices | no keys, no audio device | set Google credentials; test each language; note browser voice availability |
| Google Vision / Tesseract | no keys; Tesseract packs absent | configure provider; upload printed and handwritten samples |
| Word Error Rate / intent accuracy | no audio, no provider | follow `VOICE-ACCURACY.md`; results table is empty on purpose |
| Supabase Auth + RLS + storage | no project | apply migrations, test two users, verify cross-user `404` |
| Docker image | no daemon | `docker build` + healthcheck |
| Windows CMD/PowerShell | Linux only | follow `SETUP.md`; commands are copied from the project's own paths |
| Screen reader / keyboard on real hardware | no browser | NVDA/VoiceOver pass over sign-in, review list, mic button |
| PDF with Kannada text | no Unicode font in sandbox | embed a Kannada font in `pdf_service` and verify rendering |

## 6. Known defects and caveats

1. **Kannada/Hindi in generated PDFs** degrade to `?` because the sandbox has no suitable embedded
   font. PDFs with Latin text render correctly. Documented, not hidden.
2. **No audio transcoding** (no ffmpeg): the browser's `webm/opus` is sent as-is. Providers accept it;
   test files in other containers may need conversion.
3. **Tailwind CSS** is installed and compiled (v3.4, PostCSS, preflight disabled so the project's
   calm base styles stay authoritative). Components use the shared token CSS plus a few Tailwind
   utilities (`mt-4`, `mt-5`, …); it is not a utility-only codebase.
4. **Demo mode transcripts are pre-written.** They are labelled `simulated: true` in API responses and
   in the panel. Mapping/review/fill are real.
5. **Extension not exercised in Chrome**, therefore permission prompts, microphone capture,
   service-worker suspension and visual layout on real pages are unverified. The content-script
   logic itself was exercised in JSDOM (§4b).
6. **Supabase SQL not executed** in this build; treat migrations as reviewed-but-untested SQL.
7. **The PDF endpoint** produces a summary document, not an official form submission.

## 7. Checklist evidence map

See the final report in the conversation/PR for the acceptance checklist. In short:

- Backed by executed tests: web build/typecheck, backend (auth, profile, mapping, voice flow, OCR,
  documents, security headers, rate limit, providers status), API E2E, demo form build.
- Backed by code + build only (needs real Chrome): extension loads, appears automatically, fills
  fields, no auto-submit.
- Backed by code + docs only (needs credentials): real STT/TTS/OCR, accuracy measurements, Supabase.

## 8. Commands to reproduce

```bash
# integrated backend API
cd Backend
../.venv/bin/python -m pytest -q
../.venv/bin/python -m compileall -q app
cd ../OCR_Mapping
../.venv/bin/python -m pytest -q
../.venv/bin/python -m compileall -q app
cd ../Voice
../.venv/bin/python -m pytest -q
../.venv/bin/python -m compileall -q app

# frontend
cd ..
npm run typecheck -w @elderease/web
npm run typecheck -w @elderease/extension
npm run build:web && npm run build:demo && npm run build:extension

# live servers (from repository root)
python Backend/run.py --port 8000
npm run dev:web
npm run dev:demo
```
