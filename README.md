# ElderEase AI

**Voice-first intelligent digital assistance for senior citizens.**
Speak in Kannada, English or Hindi. ElderEase explains the form, prepares a review list from the
details you confirmed, fills only what you approve — and you press submit yourself.

> Status: working demonstration build (December 2026). Honest limitations are listed in
> [docs/TEST-REPORT.md](docs/TEST-REPORT.md). Nothing is claimed as measured accuracy unless a
> measurement is documented there.

---

## The problem and the solution

Government and public-service forms assume small text, precise typing, stable eyesight and
confidence with English. Many senior citizens have none of those advantages on a given day.

ElderEase adds three things to one account:

1. **A calm website** to store the details you use on forms (only after you confirm each value),
   keep private documents, choose your language and text size, and see what happened.
2. **A Chrome extension** — the part that actually meets the person: a large floating microphone on
   an authorised website. One sentence starts the whole workflow: transcribe → understand →
   inspect fields → map approved details → explain → review → fill → spoken summary.
3. **A FastAPI backend** with a provider abstraction (Groq, OpenAI or Google speech, Groq conversation, Google TTS or a
   detected browser voice, Google Vision or Tesseract OCR), a deterministic form-mapping engine,
   authentication, validation and rate limiting.

The final submit, signature, payment or declaration is **always** the person's own action.

---

## Components

| Folder | What it is | Stack |
| --- | --- | --- |
| `apps/web` | Website: landing, auth, onboarding, dashboard, details manager, documents, settings, activity, extension guide, help, account | React 19, TypeScript, Vite 8, Tailwind CSS 3 + shared design tokens |
| `apps/extension` | MV3 Chrome extension: floating Shadow-DOM assistant, service worker, popup, options | TypeScript, esbuild |
| `apps/demo-site` | Realistic pension-application practice form | HTML, CSS, vanilla TypeScript |
| `services/backend` | REST API + provider orchestration | FastAPI, Pydantic v2, SQLite/Supabase |
| `shared` | Design tokens and the TypeScript API contract used by web + extension | CSS, TypeScript |
| `database/migrations` | PostgreSQL/Supabase schema, RLS and private storage policies | SQL |
| `docs` | Architecture, setup, API, extension, voice accuracy, security, deployment, test report, team split | Markdown |

---

## Quick start (Linux / macOS)

```bash
# 1. Python environment
python3 -m venv .venv
.venv/bin/pip install -r services/backend/requirements.txt -r services/backend/requirements-dev.txt

# 2. Node dependencies (workspaces)
npm install

# 3. Backend  → http://localhost:8000  (OpenAPI at /docs)
cd services/backend && ../../.venv/bin/python -m uvicorn app.main:app --reload --port 8000

# 4. Website  → http://localhost:5173   (new terminal, repository root)
npm run dev:web

# 5. Practice form → http://localhost:5174   (new terminal)
npm run dev:demo

# 6. Extension (see docs/EXTENSION.md)
npm run build:extension
# chrome://extensions → Developer mode → Load unpacked → apps/extension/dist

# 7. Tests
cd services/backend && ../../.venv/bin/python -m pytest -q
```

Windows **CMD** and **PowerShell** commands are written out in [docs/SETUP.md](docs/SETUP.md).

With no credentials the backend can run in **demo mode**: legacy demo speech and OCR use pre-written,
labelled samples; mapping, review, approval and filling are real. The floating microphone requires
a configured live speech provider and never uses the demo speech transcript. For Groq setup, privacy,
and demonstration steps see [docs/EXTENSION-VOICE-DEMO.md](docs/EXTENSION-VOICE-DEMO.md).

---

## The voice → form workflow

```
idle → listening → transcribing → understanding → inspecting_page → mapping
     → awaiting_confirmation → filling → completed
       ↘ needs_clarification     ↘ cancelled
       ↘ error
```

1. The user taps the microphone (nothing records before that).
2. Audio goes to the backend, which calls the configured speech provider with a language hint.
3. The configured conversation provider or local rules classify the request and propose details.
4. The content script sends only field metadata: label, aria-label, placeholder, name, id, type,
   options, required flag, help text.
5. Confirmed saved facts and unverified details from the current request are matched. Every proposal carries its source and status.
6. Sensitive values (name, date of birth, address, phone, income, ID and bank numbers) are always
   shown for explicit confirmation.
7. The user edits values if needed, then presses **Approve and fill**.
8. The content script fills the visible fields with native setters + `input`/`change` events, and
   reports filled / skipped / failed back to the backend for a spoken summary.
9. **The user submits.** The extension has no code path that clicks submit, pays or accepts terms.

Full sequence diagrams: [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

---

## Provider configuration (actual identifiers used)

| Capability | Default provider | Model / voice | Notes |
| --- | --- | --- | --- |
| Speech-to-text (Groq configuration) | Groq | `whisper-large-v3` | selected with `SPEECH_PROVIDER=groq`; language accuracy unverified |
| Conversation (Groq configuration) | Groq | `openai/gpt-oss-20b` | structured output, evidence checks, manual approval |
| Speech-to-text | OpenAI | `gpt-transcribe` | per-request `languages` hint for gpt-transcribe only |
| Speech-to-text (alt.) | Google Cloud STT v2 | `chirp_3`, regional endpoint (`asia-southeast1`) | `auto` language mode available, denoiser enabled |
| Text-to-speech | Google Cloud TTS | `kn-IN-Chirp3-HD-Aoede`, `hi-IN-Chirp3-HD-Aoede`, `en-IN-Chirp3-HD-Aoede` | `speaking_rate` 0.5–1.5 |
| Text-to-speech (fallback) | Browser `speechSynthesis` | detected at runtime | if no matching voice exists, UI says so instead of pretending |
| OCR | Google Vision | `DOCUMENT_TEXT_DETECTION` | language hints kn/en/hi |
| OCR (alt.) | Tesseract | `kan+eng` / `hin+eng` / `eng` | raises a clear error if language packs are absent |
| Intent fallback | OpenAI (optional) | `OPENAI_CHAT_MODEL` | off by default; rules engine is the default |

No confidence score is fabricated: speech and OCR responses report `confidence: null`, and
`/v1/providers/status` explicitly states `wer_measured: false`.

---

## Privacy and safety decisions (summary)

- Session tokens are short-lived JWTs; the extension stores them in `chrome.storage.local`, never in
  page-accessible storage. The backend verifies every token.
- Page content and OCR text are treated as untrusted input. They cannot change instructions, and the
  model never emits JavaScript that the extension executes.
- Least privilege: the extension declares **no** host permissions; site access is requested after a
  click, for the current site by default, with an explicit opt-in for all HTTP/HTTPS sites.
- Uploads are limited by type and size, stored under the user's own prefix, and served only through
  authenticated backend routes.
- Logs include request IDs and durations, never API keys, full identity numbers or document text.
- The demo account contains fictional data only. Simulated speech/OCR is labelled in the API, the
  website and the floating panel.

Details: [docs/SECURITY.md](docs/SECURITY.md).

---

## Documentation

- [docs/SETUP.md](docs/SETUP.md) — Windows CMD + PowerShell, Linux/macOS, environment, first run
- [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) — components, data flow, state machine, data model
- [docs/API.md](docs/API.md) — every endpoint, schema, error and rate-limit behaviour
- [docs/EXTENSION.md](docs/EXTENSION.md) — install, permissions, supported pages, troubleshooting
- [docs/VOICE-ACCURACY.md](docs/VOICE-ACCURACY.md) — evaluation protocol, utterances, honest results
- [docs/SECURITY.md](docs/SECURITY.md) — threat model, RLS, secrets, prompt-injection handling
- [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md) — Docker, Render/Railway, Vercel, Supabase, Web Store
- [docs/TEST-REPORT.md](docs/TEST-REPORT.md) — commands actually run and their real outcomes
- [docs/TEAM-MODULES.md](docs/TEAM-MODULES.md) — five-member ownership split

---

## Accessibility

Large tap targets (≥44–50 px), 18 px base text with Large/Extra-large options, high-contrast mode,
reduced motion, visible focus rings, semantic headings, labelled inputs, live regions for assistant
messages, and a skip link. The floating panel mirrors the same settings via `data-font` /
`data-contrast` attributes.

---

## Limits we state plainly

- Speech accuracy is **not** measured in this repository; see the protocol and empty results table.
- Kannada/Hindi browser voices are often absent; the UI detects and reports this instead of failing
  silently.
- The extension cannot run on `chrome://` pages, the Chrome Web Store, other extensions' pages, the
  built-in PDF viewer or inside iframes.
- Live Supabase storage/auth and paid provider calls require credentials and have not been exercised
  in this build; demo mode and the local SQLite path are.
- ElderEase is not an official government service and gives no legal advice.

---

## License

Demonstration/educational project. Add a licence before commercial distribution.
