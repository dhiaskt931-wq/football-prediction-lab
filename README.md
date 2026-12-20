# football-prediction-lab

**Live app: [football-prediction-lab-46sg.vercel.app](https://football-prediction-lab-46sg.vercel.app)**
· API docs: [football-prediction-lab-cych.onrender.com/docs](https://football-prediction-lab-cych.onrender.com/docs)

*Free hosting: if nobody visited for a while, the first page load takes up to a minute
while the server wakes up.*

A Bundesliga xG and match forecast tool, built as a learning project in machine
learning and statistics. It trains its own xG model, rates teams by the chances they
create and allow, forecasts every match of the next matchday, and checks those
forecasts honestly after each matchday.

**Forecasts and analysis only. No betting advice.** Bookmaker odds are used only as an
accuracy benchmark: how close does the model get to the market?

## What it does

- **xG model:** XGBoost on StatsBomb open data shots (location, body part, pass before
  the shot, positions of keeper and defenders). Test log loss 0.2697, on par with
  StatsBomb's own xG (0.2693). Every shot gets a SHAP breakdown ("why this number?").
- **Team ratings:** Elo from results, plus attack and defence ratings from recent xG
  (recent matches count more).
- **Match forecasts:** a Dixon-Coles model gives expected goals, home/draw/away chances,
  3+ goals, both teams to score, the most likely scores and a plain-language "why".
- **Honest evaluation:** walk-forward only (every forecast uses only data from before
  the match). Over five seasons the bookmakers were more accurate (log loss 0.972 vs
  0.986); the accuracy tracker shows good and bad weeks of the current season.
- **Automatic pipeline:** one command after each matchday downloads new results,
  updates ratings and forecasts, grades the last matchday and writes the JSON files
  for the web app.
- **Web app:** FastAPI + React (Vite, Recharts) with four pages: matchday forecasts,
  team ratings, accuracy and an xG calculator. Dark mode included.

How it got here (including why it is not a betting system): see "Project history"
in [PROGRESS.md](PROGRESS.md).

## How it fits together

```
StatsBomb shots ──> xG model (Model A) ──────────────────────────> exports/xg_model_a/
football-data results + odds + xG ┐
archived Understat match xG       ├─> common xG table ─> ratings ─> Dixon-Coles forecasts
openfootball schedule             ┘                                     │
                                          walk-forward accuracy <───────┘
pipeline: python -m src.pipeline.run   ─> exports/dashboard/D1/*.json (committed)
                                                    │
                 api/  FastAPI, reads ONLY exports/ (port 8001)
                                                    │  JSON over HTTP
                 web/  React + Vite + Recharts      (port 5173)
```

## Project structure

| Folder | What |
|---|---|
| `src/data/` | loaders: StatsBomb, football-data, archived Understat, schedule, coach changes; the common xG table and the xG calibration |
| `src/features/` | shot geometry and freeze-frame features |
| `src/models/` | xG model, Elo and xG ratings, Dixon-Coles, forecasts, insights, accuracy |
| `src/pipeline/` | the matchday pipeline steps and `run.py` |
| `api/`, `main.py` | the FastAPI app |
| `web/` | the React app |
| `notebooks/` | one notebook per milestone: how each model was built and chosen |
| `reports/` | charts and result tables |
| `exports/` | what the web app reads: the xG model and the dashboard JSON files |
| `tests/` | pytest tests for the important logic and the API |
| `data/` | downloaded data, gitignored |

## Setup (Windows PowerShell)

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
pytest
cd web
npm install                          # needs Node.js 22 or newer
cd ..
```

`requirements.txt` lists the packages I chose, `requirements.lock.txt` the exact
versions that worked. Settings (league list, xG sources, flags) are in `src/config.py`.

## Keeping the website up to date (automatic)

A Windows scheduled task runs `scripts\run_pipeline.ps1` every day at 08:00 (or as soon
as the PC is on): it downloads new results, updates ratings and forecasts, and then
`scripts\publish.ps1` commits **only** `exports/` and `reports/` and pushes them to
GitHub. Render redeploys the API by itself, so the website shows the new matchday.
Nothing is published when nothing really changed. Logs: `logs/pipeline_<date>.log`
and `logs/publish.log`.

```powershell
.\scripts\register_task.ps1                 # once: register the daily task
.\scripts\run_pipeline.ps1                  # run it now by hand (-NoPublish: no push)
Get-ScheduledTaskInfo football-prediction-lab   # last run and result (0 = OK)
```

The PC has to be on at some point each day: the pipeline needs the private data in `data/`.

## Run the web app (two PowerShell windows, both in the project folder)

```powershell
# window 1: the API on http://localhost:8001 (try http://localhost:8001/docs)
.venv\Scripts\python -m uvicorn main:app --reload --port 8001

# window 2: the web app on http://localhost:5173
cd web
npm run dev
```

The web app calls the API at `VITE_API_URL` (default `http://localhost:8001`). After a
matchday, run the pipeline: the API picks up the new JSON files without a restart.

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

Hosting: API on Render, web app on Vercel, see [DEPLOY.md](DEPLOY.md).

## Data sources

- [StatsBomb open data](https://github.com/statsbomb/open-data): shots for the xG model.
- [football-data.co.uk](https://www.football-data.co.uk/): results, odds (benchmark only)
  and match xG for 2026/27.
- Understat: archived match xG up to 2025/26 (not redistributed here). Understat has been
  offline since November 2026; a downloader is kept as a backup source, switched off.
- [openfootball](https://github.com/openfootball) (CC0): the Bundesliga schedule.
- Wikipedia (CC BY-SA 4.0): coach changes.

The working rules and plan are in [CLAUDE.md](CLAUDE.md), progress and results in
[PROGRESS.md](PROGRESS.md).
