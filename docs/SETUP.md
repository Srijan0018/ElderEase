# Setup

Everything below was written for this repository's actual layout. Commands are given for
**Windows CMD**, **Windows PowerShell** and **Linux/macOS**.

## 1. What you need

| Tool | Version used here | Check |
| --- | --- | --- |
| Python | 3.11.2 | `python --version` |
| Node.js | 22.22.3 | `node --version` |
| npm | 10.9.8 | `npm --version` |
| Chrome | 116 or newer | address bar: `chrome://version` |
| Git | any recent | `git --version` |

Optional: `tesseract` with `kan`, `hin`, `eng` language data (only if `OCR_PROVIDER=tesseract`), and
Docker (only for container deployment).

The project runs fully in **demo mode** without API keys. Real speech/OCR needs credentials;
see [VOICE-ACCURACY.md](VOICE-ACCURACY.md) and `../.env.example`.

---

## 2. Clone

Windows CMD:

```bat
git clone https://github.com/thanushshetty25/Elderease.git
cd Elderease
```

Windows PowerShell:

```powershell
git clone https://github.com/thanushshetty25/Elderease.git
Set-Location Elderease
```

Linux/macOS:

```bash
git clone https://github.com/thanushshetty25/Elderease.git
cd Elderease
```

---

## 3. Python + backend dependencies

### Windows CMD

```bat
py -3.11 -m venv .venv
.venv\Scripts\activate.bat
python -m pip install --upgrade pip
pip install -r Backend\requirements.txt -r Backend\requirements-dev.txt -r OCR_Mapping\requirements-dev.txt -r Voice\requirements-dev.txt
```

### Windows PowerShell

```powershell
py -3.11 -m venv .venv
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r Backend\requirements.txt -r Backend\requirements-dev.txt -r OCR_Mapping\requirements-dev.txt -r Voice\requirements-dev.txt
```

`Set-ExecutionPolicy -Scope Process` affects only the current PowerShell window.

### Linux/macOS

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r Backend/requirements.txt -r Backend/requirements-dev.txt -r OCR_Mapping/requirements-dev.txt -r Voice/requirements-dev.txt
```

---

## 4. Node dependencies (workspaces)

Run once from the repository root, with or without the Python venv active:

```bash
npm install --no-audit --no-fund
```

This installs the web app, the extension tooling and the demo site (npm workspaces).

---

## 5. Environment file

```bat
copy .env.example .env
```

```powershell
Copy-Item .env.example .env
```

```bash
cp .env.example .env
```

The defaults are safe for local use:

- `DEMO_MODE=auto` → demo speech/OCR when no keys exist
- `DATA_BACKEND=sqlite`, `AUTH_MODE=local`
- `AUTH_JWT_SECRET` is a development placeholder — change it before sharing the machine

Never commit `.env`. The repository already ignores it.

---

## 6. Run the three servers

Open three terminals in the repository root.

### Backend + integrated OCR/Mapping and Voice APIs → http://localhost:8000

Windows CMD:

```bat
.venv\Scripts\activate.bat
python Backend\run.py --reload --port 8000
```

Windows PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
python Backend\run.py --reload --port 8000
```

Linux/macOS:

```bash
source .venv/bin/activate
python Backend/run.py --reload --port 8000
```

Check:

- http://localhost:8000/v1/health → `{"status":"ok",...}`
- http://localhost:8000/docs → OpenAPI UI

### Website → http://localhost:5173

```bash
npm run dev:web
```

The web app calls `/api/v1/...`; Vite proxies that to `http://localhost:8000`, so the browser only
talks to its own origin. Change the target with `BACKEND_API_URL` if your API is elsewhere.

### Practice form → http://localhost:5174

```bash
npm run dev:demo
```

### One-command alternative

Root scripts:

```bash
npm run dev:web      # website
npm run dev:demo     # practice form
```

There is deliberately no combined "dev" script: the backend needs its Python environment and the
logs are easier to read separately.

---

## 7. Build and load the extension

```bash
npm run build:extension
```

Output: `Extension/dist` (manifest, background.js, content.js, popup.*, options.*, icons).

1. Open `chrome://extensions`
2. Turn on **Developer mode**
3. **Load unpacked** → select `Extension/dist`
4. Click the ElderEase toolbar icon → sign in with your web account → **Save**
5. Open a normal website (e.g. http://localhost:5174), click the toolbar icon, choose **Only this
   site** (or explicitly allow all HTTP/HTTPS sites), accept Chrome's prompt
6. Reload the page. The floating microphone appears bottom-right (or wherever you last dragged it).

Full detail, permission explanations and troubleshooting: [EXTENSION.md](EXTENSION.md).

For a distributable zip:

```bash
npm run package:extension
```

(Uses `zip` when present; on Windows use the printed `Compress-Archive` command.)

---

## 8. Tests and checks

Backend:

Windows CMD:

```bat
cd Backend
..\.venv\Scripts\python -m pytest -q
```

PowerShell / Linux:

```bash
cd Backend
../.venv/bin/python -m pytest -q
```

For a Backend-only check without OCR/Mapping or Voice present, run
`python -m pytest -q tests/test_core_standalone.py` from `Backend`.

Standalone Python unit checks (each module's dependencies are listed in that module):

```powershell
Set-Location OCR_Mapping
python -m pip install -r requirements-dev.txt
python -m pytest -q

Set-Location ..\Voice
python -m pip install -r requirements-dev.txt
python -m pytest -q
```

Web and extension packages can also be installed and built separately from their folders:

```powershell
Set-Location Web_App
npm ci --workspaces=false
npm run typecheck
npm run build

Set-Location ..\Extension
npm ci --workspaces=false
npm run typecheck
npm run build
```

Build the practice form by itself from `Practice_Form` with
`npm ci --workspaces=false` and `npm run build`.

Integrated workspace checks from the repository root:

```bash
npm run typecheck
npm run build:web
npm run build:demo
npm run build:extension
```

---

## 9. First demo walk-through (no credentials)

1. Open http://localhost:5173 → **Try the demo account** → choose a language.
2. Dashboard shows fictional details already saved; open **My information** to see statuses.
3. Open **Documents** → upload a photo/PDF → **Scan**. With no OCR key the result is labelled
   *Simulated scan*.
4. Open the practice form at http://localhost:5174 in another tab.
5. With the extension loaded and the site allowed, press the floating microphone and say
   “Help me fill this form” (or type it in the fallback box).
6. Review the ticked values, correct anything, press **Approve and fill**.
7. Confirm fields are filled, then press the **form's own submit button** — ElderEase will not.

In demo mode the transcript is a pre-written sample; the panel says so.

---

## 10. Resetting local data

```bash
rm -rf data            # Linux/macOS
```

```powershell
Remove-Item -Recurse -Force data    # PowerShell
```

```bat
rmdir /s /q data                    :: CMD
```

The SQLite database and uploads are recreated on the next backend start. The demo account is seeded
automatically.

---

## 11. Common problems

| Symptom | Cause / fix |
| --- | --- |
| `ModuleNotFoundError: fastapi` | You ran the wrong Python. Use `.venv/Scripts/python` (CMD) or `../../.venv/bin/python`. |
| Web page says “The ElderEase server could not be reached.” | Backend not running, or not on port 8000. Check `/v1/health`. |
| `EADDRINUSE` on 5173/5174 | Another dev server is running. Stop it; the ports are strict on purpose (the backend CORS list and docs assume them). |
| Extension “Cannot run on this page” | Protected page (`chrome://`, Web Store, PDF viewer) or the site is not allowed. Allow it in the extension's Settings. |
| No voice heard | Settings → Spoken replies → **Test the voice**. Without a Google TTS key the browser's own voices are used; many have no Kannada/Hindi voice — the app tells you. |
| Microphone prompt never appears | Chrome blocks microphone on non-HTTPS origins except `localhost`. Use `localhost`, not a LAN IP, or terminate HTTPS. |
| `pytest` fails to import `email_validator` | `pip install -r Backend/requirements.txt` (it is pinned now). |

---

## 12. Production build

```bash
npm run build:web
npm run build:demo
npm run build:extension
cd Backend && ../../.venv/bin/python -m uvicorn app.main:app --port 8000
```

Set `WEB_DIST_DIR=Web_App/dist` to let FastAPI serve the built website at `/` (single container).

More: [DEPLOYMENT.md](DEPLOYMENT.md).
