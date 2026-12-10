# ElderEase AI — 5-person GitHub split

Based on `docs/TEAM-MODULES.md`. Each member gets one zip with their files at the correct paths.
`.env` (real API keys), `data/` (local database) and `.venv/` are NOT in any zip — never push them.

| # | Zip | Area | Files |
|---|-----|------|-------|
| 1 | member1-web-app.zip | Web app (React + Tailwind), design tokens, root package.json/README, setup & architecture docs | 34 |
| 2 | member2-extension.zip | Chrome extension (MV3: background, content script, fill engine, popup, options) + demo practice form | 34 |
| 3 | member3-voice-ai.zip | Speech-to-text / TTS providers, Groq chat, intent + conversation, Kannada/Hindi/English i18n, voice tests | 21 |
| 4 | member4-ocr-mapping.zip | OCR providers, documents upload, form-field mapping rules, PDF summary, Documents page, mapping tests | 18 |
| 5 | member5-backend-security.zip | FastAPI core, auth, database/store, migrations, security, Docker, CI, API/security/test docs | 39 |

Each `memberN-...-files.txt` lists exactly which files are in that member's zip.

## Push order (so the repo builds up sensibly)
1. **Member 5** — backend core + `.gitignore` (push first so `.env` is ignored for everyone)
2. **Member 1** — root `package.json`, README, web app
3. **Member 3** — voice / AI
4. **Member 4** — OCR / mapping
5. **Member 2** — extension + demo site

## One-time setup (repo owner)
1. Create a new empty GitHub repo (or use the existing one).
2. Settings → Collaborators → add the other 4 members' GitHub usernames. They accept the invite.

## What each member does (on their own laptop, logged into their own GitHub)
```bash
# 1. Make sure commits are credited to YOU (use the email on your GitHub account)
git config --global user.name  "Your Name"
git config --global user.email "you@example.com"

# 2. Get the repo (after the previous member has pushed)
git clone https://github.com/<owner>/<repo>.git
cd <repo>
git pull

# 3. Unzip your file into the repo root (keeps the folder paths)
#    Windows PowerShell:  Expand-Archive ..\memberN-xxx.zip -DestinationPath . -Force
#    Mac/Linux:           unzip -o ../memberN-xxx.zip -d .

# 4. Commit and push
git add .
git commit -m "Add <your area>"
git push origin main
```

**Tip:** Contributions look more natural if each person splits their part into 2–4 commits
(e.g. member 2: "manifest + background", then "content script + fill engine", then "popup/options",
then "demo site") — `git add apps/extension/src/content` etc. before each commit.

Alternatively push to a branch (`git checkout -b feature/extension`) and open a Pull Request
for the owner to merge — that also shows up as a contribution.

## Checks
- GitHub only credits a commit if `user.email` matches an email on that person's account.
- After everyone has pushed: `Insights → Contributors` should list all 5.
- Run `git status` before committing — `.env` must never appear.
