# Deployment

Three deployable pieces: **backend API** (container or platform), **website** (static build or served
by the API), **extension** (Chrome Web Store or unpacked). Supabase supplies Postgres, Auth, private
storage.

Nothing in this document was executed against a live cloud account during this build. Commands are the
ones the repository is structured for.

## 1. Environment variables

Copy `.env.example`; set at minimum:

| Variable | Production guidance |
| --- | --- |
| `ENVIRONMENT=production` | enables stricter messages |
| `AUTH_JWT_SECRET` | long random value (32+ bytes), stored in the platform's secret manager |
| `CORS_ORIGINS` | exact website origin(s), comma separated |
| `CORS_ORIGIN_REGEX` | narrow to the published extension ID, e.g. `^chrome-extension://abcdef…$` |
| `BACKEND_BASE_URL` / `FRONTEND_URL` | public HTTPS URLs |
| `DEMO_MODE` | `auto` (demo only when unconfigured) or `off` for real providers only |
| `SPEECH_PROVIDER`, `OPENAI_API_KEY` / Google credentials | real transcription |
| `TTS_PROVIDER=google`, Google credentials | real spoken replies |
| `OCR_PROVIDER`, Vision/Tesseract settings | document scanning |
| `DATA_BACKEND=supabase`, `SUPABASE_*` | shared storage/auth |
| `SUPABASE_SERVICE_ROLE_KEY` | **server only** |
| `MAX_UPLOAD_MB`, `RATE_LIMIT_PER_MINUTE` | tune to capacity |

Never set secrets in `VITE_*` variables; they are compiled into the browser bundle.

## 2. Container (API + website)

```bash
docker build -t elderease .
docker run --rm -p 8000:8000 --env-file .env \
  -v elderease-data:/data \
  elderease
```

- Website: `http://localhost:8000/`
- API: `http://localhost:8000/v1/...`
- OpenAPI: `/docs`
- Health: `/v1/health` (used by `HEALTHCHECK`)

The image builds the web app in a Node stage, installs Python dependencies, runs as UID 10001, and
stores SQLite/uploads in `/data`. `WEB_DIST_DIR` is preset to `/app/web-dist`. Tesseract language
packs (`eng`, `hin`, `kan`) are installed; remove that block to slim the image.

For a Postgres deployment, remove the volume and set `DATA_BACKEND=supabase` — the container then keeps
no state.

## 3. Render / Railway (backend)

1. New **Web Service** from the GitHub repository.
2. Runtime: Docker (uses the provided `Dockerfile`) or Python.
3. If Python: build `pip install -r services/backend/requirements.txt`; start
   `uvicorn app.main:app --host 0.0.0.0 --port $PORT` with working directory `services/backend`.
4. Add environment variables from the table; add a persistent disk mounted at `/data` if SQLite is
   used in production (not recommended for multiple instances).
5. Health check path: `/v1/health`.
6. Note the public URL (e.g. `https://elderease-api.onrender.com`).

## 4. Vercel (website)

Option A — separate static site:

1. Import the repository; set **Root Directory** to `apps/web`.
2. Framework preset: Vite. Build `npm run build`. Output `dist`.
3. Environment: `VITE_BACKEND_URL=https://elderease-api.onrender.com`.
4. Add a rewrite so client routes hit `index.html` (Vercel does this for Vite SPAs automatically;
   otherwise add `{"rewrites":[{"source":"/(.*)","destination":"/index.html"}]}`).

Option B — single container: skip Vercel and let FastAPI serve `WEB_DIST_DIR`.

For the demo form, deploy `apps/demo-site` separately (same steps, root `apps/demo-site`, output `dist`)
and set the backend `DEMO_SITE_URL` accordingly.

## 5. Supabase

1. Create a project; copy the URL, anon key, JWT secret and service-role key into the backend env.
2. Apply migrations:

```bash
supabase link --project-ref <ref>
supabase db push          # applies database/migrations/*.sql in order
# or: psql "$DATABASE_URL" -f database/migrations/0001_init.sql
#     psql "$DATABASE_URL" -f database/migrations/0002_documents_storage.sql
#     psql "$DATABASE_URL" -f database/migrations/0003_hardening.sql
```

3. Verify in the SQL editor:

```sql
select tablename, rowsecurity from pg_tables where schemaname = 'public';
select id, name, public from storage.buckets where id = 'documents';  -- public must be false
```

4. Auth → URL configuration: add the website origin; enable email confirmation for production.
5. Set `AUTH_MODE=supabase`, `DATA_BACKEND=supabase`, `SUPABASE_*`; restart the backend.
6. The web app reads `VITE_SUPABASE_URL` / `VITE_SUPABASE_ANON_KEY` at build time to use Supabase Auth
   in the browser. Only the **anon** key belongs there.

If you prefer server-only auth, leave the VITE variables unset: the website then uses the backend's
`/v1/auth/*` routes.

## 6. Extension

1. Build: `npm run build:extension`; package: `npm run package:extension`.
2. Unpacked install for demos is described in [EXTENSION.md](EXTENSION.md).
3. For the Web Store: upload the zip, complete the privacy tab, justify `storage`, `scripting`,
   `activeTab`, `tabs` and the optional host permissions, and explain per-site consent.
4. After publishing, set the extension's server address to the public HTTPS API (Options → Server
   address) and restrict the backend CORS regex to the published ID.
5. Versioning: bump `apps/extension/manifest.json` and `package.json` together; the zip name uses the
   manifest version.

## 7. HTTPS, CORS and cookies

- Terminate TLS at the platform. Microphone access requires a secure context (`https://` or
  `localhost`).
- Set `CORS_ORIGINS` to exactly the deployed website(s). `chrome-extension://` origins are matched by
  regex because the ID is generated at install time.
- The API uses bearer tokens, not cookies, so no CSRF token is needed; keep it that way.
- Add HSTS at the proxy if the platform does not.

## 8. Verification after deployment

```bash
curl -s https://<api-host>/v1/health
curl -s https://<api-host>/v1/providers/status | jq '.demo_mode, .speech'
curl -s -o /dev/null -w "%{http_code}\n" https://<web-host>/
```

Then, in Chrome: sign in on the website, sign in in the extension with the public API URL, allow the
demo site, run one voice turn (or typed transcript), approve, verify fields fill, and confirm no
submission occurs.

## 9. Rollback

- Container: redeploy the previous image tag; data lives in `/data` (SQLite) or Supabase (no state).
- Website: Vercel keeps immutable deployments — promote the previous one.
- Database: `supabase db push` is forward-only; write a compensating migration rather than editing
  history.
- Extension: republish the previous version; Chrome auto-updates, and unpacked installs are replaced
  by rebuilding from the previous commit.

## 10. Production checklist

- [ ] `AUTH_JWT_SECRET` rotated, not the placeholder
- [ ] Provider keys set and `/v1/providers/status` shows `configured: true`
- [ ] `CORS_ORIGINS` and extension regex tightened
- [ ] `DEMO_MODE=off` if the public instance must never simulate
- [ ] Supabase migrations applied; RLS verified with two test users
- [ ] `documents` bucket private; service-role key server-only
- [ ] HTTPS enabled; microphone works on the site
- [ ] Rate limit and upload cap tuned
- [ ] Backups/monitoring configured for the database and `/data`
- [ ] Extension published with per-site consent explanation
- [ ] Accuracy evaluation completed and recorded in `docs/VOICE-ACCURACY.md` (currently not run)
