# football-prediction-lab

## About me
I'm a 2nd-semester Technische Informatik student at BHT Berlin. I already
built a Football Analytics Dashboard (FastAPI + React, StatsBomb data) and
JobRadar (AI job search agent). This project is about machine learning
and statistics. I want to UNDERSTAND what I build, not just have it work.

## What the project is
A Bundesliga xG and match forecast tool. It explains and forecasts football and
gives NO betting advice. The project history (why it is not a betting system) is
in PROGRESS.md.
1. My own xG model (Model A), trained once on StatsBomb open data shots, with a
   SHAP explanation per shot.
2. Match xG per team (archived Understat, then football-data's xG scaled to
   Understat's level) -> team ratings (Elo + recency-weighted xG attack/defence).
3. Dixon-Coles match model: expected goals, home/draw/away, over/under 2.5,
   both teams to score, likely scores, a plain-language "why".
4. Honest checking: walk-forward evaluation and an accuracy tracker, with
   bookmaker odds as an accuracy benchmark only.
5. An automatic pipeline after each matchday, JSON exports, and a web app
   (FastAPI in api/, React in web/), deployable to Render + Vercel.
6. Later: the top 5 leagues.

## Rules for the whole project
- NO data leakage: every feature and prediction may only use information
  known BEFORE that match. Always use time-based / walk-forward
  evaluation, never random splits across time.
- League-independent: the league list is a config value (`LEAGUES = ["D1"]`).
- Forecasts only, NO betting advice, no betting language in code, UI or docs.
  Odds are only an accuracy benchmark ("how close are we to the bookmakers?").
- Clean structure: data/ (gitignored), src/ (data, features, models,
  pipeline), notebooks/ for exploration, reports/ for charts and results,
  tests/ for the important logic, exports/ for what the web app reads,
  api/ + web/ for the web app.
- The API reads only `exports/` (never data/ or .env), so it can be hosted.
- Keys only in .env, never committed.
- Python, pandas, numpy, scikit-learn, xgboost, shap, scipy, matplotlib.

## Data sources (cache everything locally, be gentle with requests)
- StatsBomb open data (statsbombpy): detailed shots incl. freeze frames. Training
  data for Model A. Credit StatsBomb when showing results.
- Understat: offline since 2 November 2026. Archived match xG 2017/18-2025/26
  (+ the first weeks of 2026/27) in `data/raw/understat_archive/` (private use only).
  The live downloader (`src/data/understat.py`) is the backup source and is OFF:
  `UNDERSTAT_DOWNLOAD = False` in `src/config.py`. Only when it is True does the
  pipeline call it; then at most once or twice a day, only new matches.
- football-data.co.uk CSVs: https://football-data.co.uk/mmz4281/YYMM/D1.csv
  (YYMM e.g. 2627 = 2026/27; E0, SP1, I1, F1 for the other top leagues). Results,
  odds incl. closing odds, and (2026/27) its own match xG. 2017/18 to now.
- openfootball (CC0): the Bundesliga schedule (planned dates).
- Wikipedia season pages (CC BY-SA 4.0): coach changes.
- Archive downloads or anything large: show me the findings first and wait for my OK.
- Later, maybe: API-Football (injuries, lineups).

## xG sources: one common table
Every source is converted into ONE table, one row per team per match. Ratings and
match models only ever read this table:
`source, source_match_id, league, season, match_date, team, opponent,
is_home, goals, xg`
- `source` is stored with every row (`understat_archive`, `football_data`,
  `football_data_scaled`). Never mix sources silently.
- Team names are translated to the project's own names while loading.
- Adding a source = writing one loader. Nothing else changes.
- Matches are paired across sources by season + home team + away team, never
  by date alone (dates can differ by a day).
- Ratings use `understat_archive` xG, then football-data's xG scaled to Understat's
  level (`XG_SOURCES`, `XG_CALIBRATION` in `src/config.py`). The factor combines two
  estimates, weighted by precision: the 35 shared matches of 2026/27, and Understat's
  usual xG per goal divided by football-data's xG per goal so far. Recalculated for
  every match day from earlier matches only; logged in
  `reports/15b_calibration_factor_D1.csv`. The goals factor (1.035) stays as it is.
- Raise `MODEL_VERSION` in `src/config.py` after any model change, so the pipeline rebuilds.

## Odds rules (accuracy benchmark only)
- Pinnacle closing odds where they exist, otherwise market average closing odds.
  Pinnacle stops on 14.01.2026 and is missing in 2026/27.
  Over/under closing odds only exist from 2019/20.
- No odds for both teams to score: BTTS forecasts are never compared with bookmakers.

## Data decisions (xG model)
- Never train on penalty shoot-outs (period 5): use `drop_shootouts()`.
- Train the baseline and Model A on MEN'S matches only (the predictions are
  for the men's Bundesliga). Women's shots stay in the dataset (`gender`).
- Direct corners are left out of Model A (logged mostly when they went in).
- Penalties get one fixed xG: the in-match goal rate of men's TRAINING
  matches. They are not part of the distance + angle model.
- Test on the newest 20% of matches, whole matches only (`split_by_time()`).
- Shot totals: always show men and women separately.
- Columns starting with `post_` are only known after the shot: never features.

## Milestones
Done: 1-3, 5, 7 (xG model, evaluation, SHAP + export), 8-17 (match data, ratings,
Dixon-Coles, walk-forward evaluation, sharper-model test, forecasts, team insights,
accuracy tracker, automatic pipeline, export), the web app and deployment setup.
Open:
- 4. Model B (Understat shots, simpler features): optional, archived shots exist.
- 6. Drift check: needs Model B.
- 18. Scale to the top 5 leagues (E0, SP1, I1, F1).
Details and results per milestone: PROGRESS.md.

## How to work with me
- One milestone at a time. Each ends with something I can see (a chart,
  a table, a number).
- Before coding a milestone, explain the idea simply with a football
  example, and wait for my OK.
- After each milestone: max 5 bullet points on how it works, 2–3 check
  questions for me, and one small task I do myself (hints, not the
  solution). Review my code afterwards.
- Use notebooks for exploration, and move reusable logic into src/ with
  tests.
- Track progress in PROGRESS.md. One git commit per milestone.
- Ask before big decisions or anything that downloads a lot of data.

## At the start of each session
- Read PROGRESS.md.
- If it still lists Understat as down: check https://understat.com once
  ("We will come back soon" = still down), tell me the result and update the
  "Last check" line. The page has status 200 even when the site is down.

## Commands (Windows PowerShell)
- Activate the environment: `.venv\Scripts\Activate.ps1`
- Run tests: `.venv\Scripts\python -m pytest`
- Settings (league list, xG sources, flags): `src/config.py`
- Everything after a matchday: `.\scripts\run_pipeline.ps1` = pipeline (`python -m src.pipeline.run`)
  + `scripts\publish.ps1` (commits ONLY exports/ and reports/, pushes to GitHub -> Render redeploys).
  Runs daily as a scheduled task (`.\scripts\register_task.ps1`). Logs in `logs/`.
- Report files are written rounded (`src/pipeline/rounding.py`), so they only change on real changes.
- The single steps, in this order: `build_matches`, `build_ratings`, `build_predictions`,
  `forecast`, `accuracy`, `export` (each as `python -m src.pipeline.<name>`).
- Web app: API `.venv\Scripts\python -m uvicorn main:app --reload --port 8001`, then
  `cd web; npm run dev` (port 5173). Hosting: DEPLOY.md.
