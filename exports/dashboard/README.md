# Dashboard export

JSON files for the Football Analytics Dashboard (FastAPI + React), one folder per
league, e.g. `exports/dashboard/D1/`. Rebuilt by the pipeline after every matchday
(`python -m src.pipeline.run`, or only this step: `python -m src.pipeline.export`).
The JSON files are committed after each matchday (small, about 100 KB), so the web
app's API can be hosted without the private data/ folder. This README is the contract.

**Forecasts and analysis only. No betting advice.** Every file has a `notice` field:
show it on every page that uses the data.

## Every file starts with

| Field | Meaning |
|---|---|
| `schema_version` | Raised when a field is renamed or removed. Check it in the dashboard. |
| `model_version` | The model behind the numbers (`MODEL_VERSION` in `src/config.py`). |
| `notice` | The "no betting advice" text. |
| `league`, `season` | e.g. `"D1"`, `"2026/27"` |
| `data_until` | Newest result the numbers know. |
| `generated_on` | When the file was written. |

Numbers are rounded to 4 decimals, chances are 0-1 (not %), missing values are `null`.

## Files

- **`index.json`**: list of files, data sources (name them on the page), and where the
  xG calculator lives: `exports/xg_model_a/` (milestone 7, see its README).
- **`forecasts.json`**: the next matchday. `matches[]` with `expected_goals.home/away`,
  `chances.home_win/draw/away_win/over_2_5/under_2_5/both_teams_score`,
  `likely_scores[]` (`score`, `chance`), `score_grid` (chances of every score 0-0 to 5-5,
  `score_grid[home goals][away goals]`), `why[]` (plain sentences), `planned_date`
  (the matchday's planned date, not the exact kick-off).
- **`teams.json`**: `teams[]` with
  - `rating`: `attack_pct` (% more xG created than the league average), `defence_pct`
    (% less xG allowed), and the ranks. Up is good for both.
  - `season`: points, expected points (`xpoints`), goals, xG, `points_minus_xpoints`
    (above 0 = more points than the chances were worth), table and xG-table rank.
  - `form`: xG difference per match, season vs last 5 (5 matches are noisy).
  - `slug`: URL-safe team name (`"M'gladbach"` -> `"mgladbach"`).
  - `rating.elo`, `rating.elo_rank`: Elo from results only.
  - `history[]`: `date`, `elo`, `attack_pct`, `defence_pct` (start, every Monday, today).
- **`accuracy.json`**: `season.markets[]` (my log loss vs bookmakers and "always the
  average", with luck range `low`/`high`), `season.goals` (predicted vs real goals,
  also per xG source part), `matchdays[]` (good weeks and bad weeks), `matches[]`
  (every graded match: forecast, bookmakers' chances as benchmark, result),
  `xg_calibration_factor[]` (how the football-data xG factor moved).

## Example: serve them with FastAPI

```python
import json
from pathlib import Path
from fastapi import FastAPI, HTTPException

EXPORT = Path("path/to/football-prediction-lab/exports/dashboard")
app = FastAPI()

@app.get("/api/forecast/{league}/{name}")
def forecast_data(league: str, name: str):
    if name not in {"index", "forecasts", "teams", "accuracy"}:
        raise HTTPException(404)
    return json.loads((EXPORT / league / f"{name}.json").read_text(encoding="utf8"))
```
