# Chrome extension (MV3)

The floating assistant is the core product experience. It is a Manifest V3 extension written in
TypeScript and bundled with esbuild into `apps/extension/dist`.

## 1. Build

```bash
npm install
npm run build:extension        # or: npm run dev:extension (watch mode)
npm run typecheck -w @elderease/extension
npm run package:extension      # zip in apps/extension/release (uses `zip`)
```

`scripts/build.mjs` bundles four entries and copies static files:

```
dist/
  manifest.json
  background.js   (service worker, type: module)
  content.js      (floating assistant, IIFE)
  popup.html/js/css
  options.html/js/css
  icons/icon{16,32,48,128}.png
```

A pre-build validation fails the build if the manifest is not MV3, has no service worker, or icons
are missing.

## 2. Load in Chrome

1. `chrome://extensions` → **Developer mode** on.
2. **Load unpacked** → choose `apps/extension/dist`.
3. Pin the icon (puzzle piece → pin).
4. Click the icon → **Sign in with ElderEase** (same account as the website) → **Save**.
5. Visit an ordinary HTTP/HTTPS page, click the icon, choose access, accept Chrome's prompt.

After rebuilding: press the reload arrow on the extension card, then refresh the page.

## 3. Permissions — what and why

Manifest:

```json
"permissions": ["storage", "scripting", "activeTab", "tabs"],
"optional_host_permissions": ["https://*/*", "http://*/*"],
"host_permissions": []
```

| Permission | Why it is needed | What it does **not** allow |
| --- | --- | --- |
| `storage` | remember settings, session token, panel position, dismissed sites | reading other extensions' data |
| `scripting` | register/inject `content.js` on allowed sites | injecting into sites you did not allow |
| `activeTab` | act on the tab you are looking at when you click the icon | silent access to other tabs |
| `tabs` | read the active tab's URL to tell you whether a page is supported | reading page content |

Site access is **optional** and requested only from a click:

- **Only this site** (default): `https://example.com/*`
- **All HTTP/HTTPS sites** (explicit consent, for people who want the assistant everywhere)
- **Remove access**: per-site “Remove” or **Remove all** in the extension Settings

There is **no** `<all_urls>` in `host_permissions`, and no access is requested at install time.

## 4. Site access flow

1. Toolbar popup shows the current tab's URL and whether access is granted.
2. User clicks **Allow this site** → `chrome.permissions.request({ origins: [origin + "/*"] })` from
   the click handler (Chrome requires a user gesture).
3. The service worker re-registers content scripts with `chrome.scripting.registerContentScripts`
   using exactly the granted origins (`id: "elderease-assistant"`, `allFrames: false`,
   `persistAcrossSessions: true`).
4. Reload the page → the assistant mounts itself. No toolbar click is needed afterwards.

Revoking permission triggers `chrome.permissions.onRemoved` → scripts are unregistered, so the
assistant disappears on the next page load.

## 5. What the user sees

- **Launcher**: round teal button bottom-right, large hit area, position remembered per browser.
- **Panel** (Shadow DOM, `#elderease-root`):
  - state chip (idle, listening, transcribing, understanding, inspecting_page, mapping,
    awaiting_confirmation, filling, completed, cancelled, error) localised in kn/en/hi
  - language selector (`auto`, ಕನ್ನಡ, English, हिन्दी)
  - big microphone button (start/stop), visible recording state
  - live transcript (editable before sending), typed fallback for no-microphone situations
  - review list: checkbox + editable value per proposal, source/status badge, explanation
  - questions for missing fields, “Approve and fill”, “Repeat”, “Stop speaking”, “Undo”, “Close”
  - drag handle on the title bar; minimise; per-site dismissal stored in `dismissedSites`
- **Popup**: sign-in, connection test, site permission, open assistant, language, text size,
  troubleshooting notes. Popup is not the assistant.
- **Options page**: server address, account, provider status, permission management, defaults,
  accessibility, diagnostics.

## 6. Message API (content/popup/options → service worker)

| Message | Response | Purpose |
| --- | --- | --- |
| `EE_PING` | `{ok, version}` | liveness |
| `EE_GET_SETTINGS` | `{ok, settings, origins}` | read settings + granted origins |
| `EE_SET_SETTINGS` | `{ok, settings}` | persist (validated, token optional) |
| `EE_API_REQUEST` | `{ok, status, data, error?}` | proxy JSON or multipart API calls |
| `EE_REFRESH_SCRIPTS` | `{ok, origins}` | re-register dynamic content scripts |
| `EE_SITE_STATE` | `{ok, granted, origins}` | permission state for a URL |
| `EE_GRANT_SITE` / `EE_REVOKE_SITE` | `{ok, origins}` | after a permission change |
| `EE_TOGGLE_TAB` | `{ok, error?}` | show/hide assistant on the active tab |
| `EE_OPEN_OPTIONS` | `{ok}` | open options page |

Content script receives `EE_TOGGLE` from the worker (also bound to **Alt+Shift+E** via
`chrome.commands`).

All network traffic happens in the service worker: page CORS never sees the token or audio, and page
scripts cannot read the token (`chrome.storage.local` is extension-only).

## 7. Recording behaviour

- `getUserMedia({ audio: true })` is called **only** after the user presses the microphone.
- Visible pulsing indicator + “Listening…” text; a level meter shows input.
- Automatic stop after 1.6 s of silence (voice activity detection) or 20 s maximum.
- Audio is converted to base64 and sent via the worker as multipart; nothing is written to disk.
- Pressing the mic again cancels and discards.
- The browser's own microphone indicator also stays on while recording.

## 8. Filling behaviour

- Values are set with the native setter for the element type (`HTMLInputElement.prototype.value`,
  `HTMLTextAreaElement`, `HTMLSelectElement`), followed by `input` and `change` events so
  React/Vue-controlled forms notice the change.
- Date inputs receive `yyyy-mm-dd`; other visible date formats are converted.
- Selects match option value/text (case-insensitive); if the value is absent, the field is reported as
  failed instead of choosing something else.
- Radios/checkboxes click only when they are not already in the requested state.
- The extension **never** clicks submit, pay, sign, “I agree” or navigation controls. There is no code
  path for it.
- After filling, each field is verified by reading back its value; mismatches go into `failed`.
- **Undo** restores the previous value and dispatches the same events.

## 9. Supported and unsupported pages

| Page | Behaviour |
| --- | --- |
| `http(s)://` pages you allowed | assistant available |
| `chrome://…`, `edge://…`, Web Store, `devtools://`, extension pages | Chrome blocks injection; the popup explains this |
| Chrome PDF viewer, `view-source:` | not supported; popup explains |
| Pages inside iframes | content script only runs in the top frame (`allFrames: false`); a form inside a frame may belong to another site, so it is deliberately not touched |
| `file://` | not allowed (no optional permission for it) |
| New Tab / internal search pages | not supported |

## 10. Troubleshooting

| Symptom | Check |
| --- | --- |
| Nothing appears after allowing a site | reload the page; re-save settings in the popup; check `chrome://extensions` errors |
| “ElderEase does not have permission for this site yet” | popup → allow this site (or options → permissions) |
| “Cannot run on this page” | protected browser page or iframe |
| Sign-in fails | backend URL must be reachable from the browser (default `http://localhost:8000`); the extension shows the exact error |
| 401 after a while | sessions expire (`AUTH_TOKEN_TTL_MINUTES`); sign in again |
| No audio captured | microphone blocked for the site; use `localhost` or HTTPS |
| No spoken reply | Settings → Spoken replies test; browser may lack a Kannada/Hindi voice — panel will say so |
| Panel misplaced | drag by the title bar; or reset position in Options |
| After rebuild, old UI persists | reload button on the extension card + hard page refresh |

## 11. Packaging for the Web Store (not done)

1. `npm run package:extension` → zip.
2. Chrome Web Store developer account, new item, upload zip.
3. Provide: description, screenshots (1280×800), small tile (440×280), privacy justification for
   `storage`, `scripting`, `activeTab`, `tabs`, and **optional host permissions**.
4. Explain in the listing that site access is optional and granted per site.
5. A published listing needs a stable extension ID; the backend CORS regex currently allows any
   `chrome-extension://<32 chars>` origin, which is convenient for unpacked builds. For a public
   listing, restrict it to the published ID.

The build is not signed or uploaded; no store credentials are used in this repository.
