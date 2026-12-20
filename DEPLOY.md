# Deploy: API on Render, web app on Vercel

Both deploy from the GitHub repo. Order: **API first** (you need its address for the
web app), then the **web app**, then tell the API the web app's address (CORS).

The API only uses `main.py`, `api/`, `src/` and `exports/`. Nothing private is in
the repo: `data/` and `.env` are gitignored.

## 1. API on Render (Web Service)

New → Web Service → connect the GitHub repo `football-prediction-lab`.

| Setting | Value |
|---|---|
| Branch | `main` |
| Root Directory | *(empty: the repo root)* |
| Runtime / Language | Python 3 (version from `.python-version`: 3.14) |
| Build Command | `pip install -r api/requirements.txt` |
| Start Command | `uvicorn main:app --host 0.0.0.0 --port $PORT` |
| Instance Type | Free |
| Health Check Path | `/health` (under Advanced) |

Environment variables:

| Key | Value |
|---|---|
| `FPL_CORS_ORIGINS` | `https://<your-app>.vercel.app` (add it after step 2; several: comma-separated, no spaces needed, no trailing `/`) |

Check: `https://<your-api>.onrender.com/health` shows `"status": "ok"`, and
`/docs` shows all endpoints.

Free plan: the API sleeps after about 15 minutes without requests. The first request
after that takes up to a minute; the web app shows "Loading…" meanwhile.

## 2. Web app on Vercel

Add New → Project → import the GitHub repo `football-prediction-lab`.

| Setting | Value |
|---|---|
| Root Directory | `web` |
| Framework Preset | Vite |
| Install Command | `npm install` (default) |
| Build Command | `npm run build` (default) |
| Output Directory | `dist` (default) |
| Node.js Version | 22.x or newer (Project Settings → General) |

Environment variable:

| Key | Value |
|---|---|
| `VITE_API_URL` | `https://<your-api>.onrender.com` (no trailing `/`) |

`VITE_API_URL` is built into the JavaScript at build time: after changing it,
**redeploy** (Deployments → ⋯ → Redeploy). `web/vercel.json` makes links like
`/teams` work after a page reload.

## 3. Connect them (CORS)

On Render, set `FPL_CORS_ORIGINS` to the Vercel address from step 2, e.g.
`https://football-prediction-lab.vercel.app`. Render redeploys by itself. Without it
the browser blocks the calls ("The API is not reachable").

Vercel preview deployments have other addresses; add one to `FPL_CORS_ORIGINS` if
you want to test it against the API.

## After each matchday (automatic)

The daily scheduled task runs the pipeline and `scripts/publish.ps1` pushes the new
`exports/` and `reports/` to GitHub; Render then redeploys the API with the new files.
See "Keeping the website up to date" in README.md. By hand: `.\scripts\run_pipeline.ps1`.

The web app does not need a new deploy: it reads everything from the API.
