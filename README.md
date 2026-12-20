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
                       api/  FastAPI, reads ONLY exports/   (port 8001)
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
# window 1: the API on http://localhost:8001 (try http://localhost:8001/docs)
.venv\Scripts\python -m uvicorn main:app --reload --port 8001

# window 2: the web app on http://localhost:5173
cd web
npm run dev
```

The web app calls the API at `VITE_API_URL` (default `http://localhost:8001`).
After a matchday, run the pipeline: the API picks up the new JSON files without a restart.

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

### Hosting

API on Render, web app on Vercel: see [DEPLOY.md](DEPLOY.md).
