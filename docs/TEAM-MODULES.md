# Five contribution modules

The project is split into five physical source roots. The original interface, app behavior, shared
contracts, and API routes are preserved. Python module folders share the `app` namespace; run the
integrated API with `Backend/run.py`, which adds `OCR_Mapping` and `Voice` to the Python path.

## Member 1 — Backend

**Folder:** `Backend/`

Owns FastAPI startup and integration, authentication, user/profile endpoints, storage, security,
shared backend schemas, migrations, deployment, and integration tests.

Key paths:

- `Backend/app/main.py`
- `Backend/app/api/` and `Backend/app/api/v1/`
- `Backend/app/core/`, `Backend/app/db/`, `Backend/app/models/`
- `Backend/app/providers/base.py`
- `Backend/app/schemas/`
- `Backend/app/services/auth_service.py`, `conversation_service.py`, `demo_data.py`,
  `google_auth.py`
- `Backend/tests/`, `Backend/requirements.txt`, `Backend/requirements-dev.txt`, `Backend/run.py`
- `database/migrations/`, `Dockerfile`, `.github/workflows/ci.yml`

**Standalone check:** install `Backend/requirements-dev.txt`; from `Backend/`, run
`python -m pytest -q tests/test_core_standalone.py`. The full API integration suite requires all
three Python roots.

## Member 2 — OCR and Mapping

**Folder:** `OCR_Mapping/`

Owns OCR providers and extraction, document services, deterministic field mapping, proposal
validation, PDF review output, and independent mapping tests.

Key paths:

- `OCR_Mapping/app/providers/ocr_demo.py`
- `OCR_Mapping/app/providers/ocr_google.py`
- `OCR_Mapping/app/providers/ocr_tesseract.py`
- `OCR_Mapping/app/services/document_service.py`
- `OCR_Mapping/app/services/mapping_rules.py`
- `OCR_Mapping/app/services/mapping_service.py`
- `OCR_Mapping/app/services/ocr_service.py`
- `OCR_Mapping/app/services/pdf_service.py`
- `OCR_Mapping/tests/test_mapping.py`
- `OCR_Mapping/requirements.txt`, `OCR_Mapping/requirements-dev.txt`

The backend owns the HTTP routes and shared storage/auth primitives. OCR/document API integration
tests stay in `Backend/tests/`; they exercise the combined application.

**Standalone check:** install `OCR_Mapping/requirements-dev.txt`; from `OCR_Mapping/`, run
`python -m pytest -q` and `python -m compileall -q app`.

## Member 3 — Voice

**Folder:** `Voice/`

Owns speech and TTS providers, language and intent classification, voice service implementations,
and isolated language/intent tests.

Key paths:

- `Voice/app/providers/speech_demo.py`
- `Voice/app/providers/speech_google.py`
- `Voice/app/providers/speech_openai.py`
- `Voice/app/providers/tts_google.py`
- `Voice/app/services/i18n.py`
- `Voice/app/services/intent_service.py`
- `Voice/app/services/speech_service.py`
- `Voice/app/services/tts_service.py`
- `Voice/tests/test_intent_language.py`
- `Voice/requirements.txt`, `Voice/requirements-dev.txt`
- `docs/VOICE-ACCURACY.md`

Conversation orchestration and HTTP routes remain in `Backend/`; full voice-flow integration tests
stay in `Backend/tests/`.

**Standalone check:** install `Voice/requirements-dev.txt`; from `Voice/`, run
`python -m pytest -q` and `python -m compileall -q app`.

## Member 4 — Extension and Practice Form

**Folders:** `Extension/` and `Practice_Form/`

Owns both independently buildable front-end packages:

- `Extension/`: `manifest.json`, `package.json`, `package-lock.json`,
  `tsconfig.json`, `scripts/`, `public/icons/`, and all `src/` files.
- `Practice_Form/`: `package.json`, `package-lock.json`, `vite.config.ts`,
  `index.html`, `app.js`, and `styles.css`.
- `docs/EXTENSION.md`

Install and build each package from its own directory with `npm ci --workspaces=false` followed by
`npm run build`. The extension also has `npm run typecheck`. Both consume the shared contracts/design
files from the repository's `shared/` folder.

## Member 5 — Web App

**Folder:** `Web_App/`

Owns the React website, its pages, styling, API client, authentication context, and Vite/Tailwind/
TypeScript configuration. All web source, static entry files, and `package.json` /
`package-lock.json` are in this folder.

Install from `Web_App/` with `npm ci --workspaces=false`; run `npm run typecheck` and `npm run build`.
The website consumes shared API types/design tokens from `shared/` and calls the Backend API at
runtime.

## Shared files and integration boundaries

These remain in their current shared locations; do not copy them into the five modules:

- `shared/contracts/index.ts` — API TypeScript contract used by Web and Extension.
- `shared/design/tokens.css` — shared visual tokens used by Web, Extension, and Practice Form.
- `package.json`, `package-lock.json` — root workspace integration and aggregate scripts.
- `.env.example`, `.gitignore`, `.dockerignore`, `README.md`.
- `docs/API.md`, `docs/ARCHITECTURE.md`, `docs/DEPLOYMENT.md`, `docs/SECURITY.md`,
  `docs/SETUP.md`, and `docs/TEST-REPORT.md`.

Coordinate shared-contract changes across Backend, OCR/Mapping, Voice, Web, and Extension as
applicable. The Backend API integration tests and complete production builds should run after
module-level checks.

## GitHub contribution order

The folder moves and root integration changes are a cross-module foundation. Submit and merge that
verified reorganization as one baseline pull request; do not split the bulk moves into artificial
authorship commits. After it is merged, each member works from the latest `main`, creates a branch,
changes only their module (and explicitly coordinated shared files), runs that module's checks,
then pushes the branch and opens a pull request from their own GitHub account. Merge one reviewed
PR before the next member branches from updated `main`.

Recommended order: **Backend → OCR_Mapping → Voice → Extension → Practice_Form → Web_App**.
Never commit `.env`, generated data, `node_modules/`, `.venv/`, or build output. Do not re-commit
existing files to imply historical authorship; contributions must be work the member actually
performed.
