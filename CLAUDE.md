# football-prediction-lab

## About me
I'm a 2nd-semester Technische Informatik student at BHT Berlin. I already
built a Football Analytics Dashboard (FastAPI + React, StatsBomb data) and
JobRadar (AI job search agent). This project is about machine learning
and statistics. I want to UNDERSTAND what I build, not just have it work.

## The big picture (in simple words)
1. Train my own xG model ONCE on many past shots (old data is fine,
   because what makes a good chance doesn't change over the years).
2. Use the model on RECENT shots (after every matchday) to get each
   team's xG for and against.
3. Rate teams with their recent xG (attack + defence, recent matches
   weighted more), so changes like a new coach show up quickly.
4. Predict upcoming Bundesliga matches with a Poisson / Dixon-Coles model
   (home/draw/away, over/under 2.5, both teams to score).
5. Check the forecasts honestly (walk-forward), with bookmaker odds as an
   accuracy benchmark only. No betting advice, no betting features.
6. Later: scale from the Bundesliga to the top 5 leagues.

## Data sources (cache everything locally, be gentle with requests)
- StatsBomb open data (via statsbombpy or kloppy): detailed shots incl.
  body part, technique, assist type, under pressure, freeze frames
  (positions of keeper and defenders). Mostly up to 2024.
- Understat (via the soccerdata library): every shot in the top 5
  leagues from 2014/15 to today, incl. the full current Bundesliga,
  updated after every match. No official API: only download new matches,
  cache everything, max once or twice a day.
- football-data.co.uk CSVs: https://football-data.co.uk/mmz4281/YYMM/D1.csv
  (YYMM e.g. 2627 = 2026/27; E0, SP1, I1, F1 for the other top leagues).
  Results, match stats, odds from several bookmakers, closing odds ("C"
  columns) and Pinnacle closing odds. Use 2017/18 to now.
- Later: API-Football (free: upcoming fixtures, injuries, lineups) and
  maybe The Odds API (current odds, as a benchmark only). Keys only in .env,
  never committed.

## Rules for the whole project
- NO data leakage: every feature and prediction may only use information
  known BEFORE that match. Always use time-based / walk-forward
  evaluation, never random splits across time.
- League-independent: the league list is a config value (start ["D1"]).
- Forecasts only, NO betting advice: no value bets, stakes, profit or ROI.
  Odds are only an accuracy benchmark ("how close are we to the bookmakers?").
- Clean structure: data/ (gitignored), src/ (data, features, models,
  pipeline), notebooks/ for exploration, reports/ for charts and
  results, tests/ for the important logic.
- Python, pandas, numpy, scikit-learn, xgboost, shap, scipy, matplotlib.

## Direction change (20.12.2026): a forecast tool, no betting
This section wins over anything older in this file.
- Milestone 11 showed the bookmakers are clearly sharper, so the project is
  now a Bundesliga xG + match forecast tool. It explains and forecasts
  football and gives NO betting advice.
- Dropped: value rules, the profit/ROI backtest and the paper-betting log
  (the old milestone 12 is only in git history, commit 328a64c).
- Kept: xG model (Part A), match data pipeline, team ratings, Dixon-Coles,
  walk-forward evaluation. Odds stay only as an accuracy benchmark.
- The new Part B milestones are below (12-18).

## Plan change (17.12.2026): Understat is offline
This section wins over anything older in this file.
- Understat has been offline since 2 November 2026 (no announcement, cause
  unconfirmed, no return date). Model A does not depend on it.
- Order now: milestone 5 (Model A only), then milestone 7. No Understat
  comparison until archived shots are approved and loaded.
- Model B (milestone 4) is OPTIONAL: only if the archive has shot-level
  Understat data. Otherwise Part B uses match xG directly.
- Milestone 6 (drift check) needs Understat shots, so it waits for Model B.
- Archive downloads: show me the findings first and wait for my OK.
- The live Understat downloader (`src/data/understat.py`) is the backup source and is OFF:
  `UNDERSTAT_DOWNLOAD = False` in `src/config.py`. Only when it is True does the pipeline call it.
- Current season (needed at milestone 16): decide later. Understat if it is
  back, otherwise a paid API (e.g. Sportmonks).

### Part B must not depend on one xG source
Every source is converted into ONE common table, one row per team per match.
Ratings and match models only ever read this table:
`source, source_match_id, league, season, match_date, team, opponent,
is_home, goals, xg`
- `source` is stored with every row, e.g. `model_b`, `understat_archive`,
  `sportmonks`. Never mix sources silently.
- Team names are translated to the project's own names while loading.
- Adding a source = writing one loader. Nothing else changes.

### Odds and xG rules (decided at milestone 8)
- Bookmaker benchmark: Pinnacle closing odds where they exist, otherwise market
  average closing odds. Pinnacle stops on 14.01.2026 and is missing in 2026/27.
  Over/under closing odds only exist from 2019/20.
- No odds for both teams to score: BTTS forecasts are never compared
  with bookmakers.
- Ratings use `understat_archive` xG, then football-data's own xG (2026/27)
  scaled to Understat's level (decided at milestone 13, pulled forward from 16):
  factor 1.10 (range 1.045-1.16), learned on the 35 shared matches of 2026/27 and
  used only for later matches. Config: `XG_SOURCES`, `XG_CALIBRATION` in
  `src/config.py`. The scaled rows are a separate source, `football_data_scaled`.
- Since 20.12.2026 (milestone 15b) the factor combines two estimates, weighted by
  precision: the shared matches, and Understat's usual xG per goal divided by
  football-data's xG per goal so far. Recalculated for every match day from earlier
  matches only. Logged per matchday in `reports/15b_calibration_factor_D1.csv`.
  The goals factor (1.035) stays as it is.
- Raise `MODEL_VERSION` in `src/config.py` after any model change, so the pipeline rebuilds.
- Matches are paired across sources by season + home team + away team, never
  by date alone (dates can differ by a day).

### Planned, don't build yet: calibration between xG sources
If we ever switch source, compare old and new on overlapping seasons (e.g.
2024/25 and 2025/26), match by match. Check the average level, the spread and
single teams, then adjust the new source so team ratings don't jump.
Fit the adjustment only on matches before the ones it is used for (no leakage).

## Milestones

### PART A: my xG model
1. Setup + shot data: load StatsBomb shots (all open competitions) and
   Understat shots (Bundesliga, several seasons incl. the current one).
   Cache them, show me how many shots we have and a sample row of each.
2. Exploration + baseline: charts of goal rate by distance and angle;
   first model with only distance + angle (logistic regression).
3. Model A (StatsBomb, detailed): features like body part, technique,
   first time, assist type, situation (open play / corner / free kick /
   penalty / counter), under pressure, plus freeze-frame features
   (defenders in the shooting cone, keeper distance and position).
   Compare logistic regression vs XGBoost. Split by match, not by shot.
4. Model B (Understat, simpler): only the features Understat has
   (location, body part, situation, last action). Train on many seasons.
5. Evaluation: log loss, Brier score, ROC AUC, calibration charts.
   Compare Model A and B with each other, with StatsBomb's xG and with
   Understat's xG. Show how much each feature group adds.
   Extra experiment: men-only vs men+women (or gender as a feature). Does
   it help or hurt on men's test matches?
6. Drift check: train on older seasons, test calibration on the newest
   Understat seasons (2025/26 + current). Does the model still hold up?
7. Explainability: SHAP charts + a reusable xg(shot) function. Export
   Model A for my dashboard's xG calculator (dashboard integration later).

### PART B: Bundesliga match forecasts
8. Match data pipeline: football-data.co.uk results + odds (incl.
   closing and Pinnacle) + match xG from my Model B applied to Understat
   shots. Match team names across sources. Strict date ordering.
9. Team ratings: Elo + recency-weighted xG attack/defence ratings, using
   only past matches. Charts of ratings over time per team.
10. Match model: Poisson first, then Dixon-Coles. Probabilities for
    home/draw/away, over/under 2.5 and both teams to score.
11. Model evaluation: walk-forward over past seasons. Compare my
    probabilities with bookmaker probabilities (margin removed): log
    loss, Brier, calibration.
12. Sharper model (optional, keep only what beats the luck range):
    fixture congestion / European midweek games, rest days, late-season
    motivation (table position). Same walk-forward test as milestone 11.
13. Matchday forecasts: for every upcoming Bundesliga match: expected
    goals for both teams, home/draw/away %, most likely scorelines,
    over/under 2.5 and both-teams-to-score %, plus a short plain-language
    "why" (e.g. "Leverkusen's attack rating is 2nd in the league").
14. Team insights: ratings over time, goals vs xG ("lucky / unlucky"
    table), form trends, and the coach-change analysis.
15. Accuracy tracker: after each matchday, compare my forecasts with the
    results (log loss, calibration) and with the bookmakers as a
    benchmark. Show it honestly, good weeks and bad weeks.
16. Automatic pipeline: after each matchday, download new results and
    xG (football-data xG for 2026/27 after the calibration check vs the
    archived Understat matches), update ratings, create the next
    forecasts. One command, schedulable with Windows Task Scheduler.
17. Export for my Football Analytics Dashboard: an API or JSON files for
    new pages (xG calculator, matchday forecasts, team ratings, accuracy).
18. Later: scale to the top 5 leagues (E0, SP1, I1, F1).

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

## Data decisions
- Never train on penalty shoot-outs (period 5): use `drop_shootouts()`.
- Train the baseline and Model A on MEN'S matches only (the predictions are
  for the men's Bundesliga). Women's shots stay in the dataset (`gender`).
- Direct corners are left out of Model A (logged mostly when they went in).
- Penalties get one fixed xG: the in-match goal rate of men's TRAINING
  matches. They are not part of the distance + angle model.
- Test on the newest 20% of matches, whole matches only (`split_by_time()`).
- Shot totals: always show men and women separately.
- Columns starting with `post_` are only known after the shot: never features.

## Commands (Windows PowerShell)
- Activate the environment: `.venv\Scripts\Activate.ps1`
- Run tests: `.venv\Scripts\python -m pytest`
- Settings (league list, folders): `src/config.py`
- Everything after a matchday: `python -m src.pipeline.run` (or `.\scripts\run_pipeline.ps1`).
  Schedule it daily: `.\scripts\register_task.ps1`. Logs in `logs/`.
- Web app: API `.venv\Scripts\python -m uvicorn main:app --reload --port 8001` (port 8001), then
  `cd web; npm run dev` (port 5173). The API reads only `exports/`; details in README.md.
- The single steps, in this order: `python -m src.pipeline.build_matches`, `build_ratings`,
  `build_predictions`, `forecast`, `accuracy` (each as `python -m src.pipeline.<name>`)
