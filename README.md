# football-prediction-lab

A learning project: train my own xG model, rate teams with it, and forecast
Bundesliga matches. It explains and forecasts football and gives NO betting
advice. Bookmaker odds are used only as an accuracy benchmark.

## Setup (Windows PowerShell)

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
pytest
```

`requirements.txt` lists the packages I chose. `requirements.lock.txt` has the
exact versions that worked, so the setup can be reproduced.

The full plan is in [CLAUDE.md](CLAUDE.md), progress in [PROGRESS.md](PROGRESS.md).

## Web app (api/ + web/)

A separate web app shows the forecasts, team ratings, accuracy and an xG calculator.

```
pipeline (python -m src.pipeline.run)
  data/ (private)  ->  exports/dashboard/D1/*.json + exports/xg_model_a/   (committed)
                                         |
                       api/  FastAPI, reads ONLY exports/   (port 8000)
                                         |  JSON over HTTP
                       web/  React + Vite + Recharts        (port 5173)
```

### First time

```powershell
.venv\Scripts\Activate.ps1
pip install -r requirements.txt      # includes fastapi, uvicorn, httpx
cd web
npm install                          # needs Node.js 20 or newer
cd ..
```

### Run it (two PowerShell windows, both in the project folder)

```powershell
# window 1: the API on http://localhost:8000 (try http://localhost:8000/docs)
.venv\Scripts\python -m uvicorn api.main:app --reload

# window 2: the web app on http://localhost:5173
cd web
npm run dev
```

In development, Vite forwards `/api` and `/health` to port 8000, so the browser
only talks to port 5173. After a matchday, run the pipeline: the API picks up the
new JSON files without a restart.

### Endpoints

| Endpoint | What |
|---|---|
| `GET /health` | status, season, data until, schema and model version |
| `GET /api/forecasts` | next matchday's forecasts |
| `GET /api/teams` | all teams with current ratings |
| `GET /api/teams/{slug}/ratings` | one team's Elo and attack/defence over time (slugs in `/api/teams`) |
| `GET /api/luck` | points vs expected points table |
| `GET /api/accuracy` | accuracy tracker data |
| `GET /api/xg/options` | allowed body parts, situations, ... for the calculator |
| `POST /api/xg` | shot in (`x`, `y`, `body`, `situation`, ...), xG and SHAP breakdown out |

Tests: `.venv\Scripts\python -m pytest tests/test_api.py`

### Hosting later (not done yet)

- **API (e.g. Render):** start command `uvicorn api.main:app --host 0.0.0.0 --port $PORT`,
  packages from `api/requirements.txt`. It needs `api/`, `src/` and `exports/` from the
  repo, never `data/` or `.env`. Set `FPL_CORS_ORIGINS` to the web app's address.
- **Web (e.g. Vercel / Netlify):** root folder `web`, build `npm run build`, output `dist`,
  and set `VITE_API_URL` to the API's address. `web/vercel.json` and
  `web/public/_redirects` make page links like `/teams` work after a reload.
- Settings for the API: `FPL_EXPORT_DIR` (default `exports/`), `FPL_LEAGUE` (default `D1`),
  `FPL_CORS_ORIGINS` (default `http://localhost:5173`).
