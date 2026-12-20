# Progress

Status: **forecast tool complete (milestones 1-17, web app, deploy-ready). Next: deploy;
later milestone 18 (top 5 leagues).**

## Waiting for
- **Understat: offline since 2 November 2026**, first noticed on 17.12.2026.
  Check it again at the start of each session.
  Last check: 20.12.2026 14:54, still down.
- **If Understat comes back online:** turn on `UNDERSTAT_DOWNLOAD` in `src/config.py` and
  re-check the football-data vs Understat xG relationship on many more 2026/27 matches
  (so far only 35 shared matches, all from August/September). The two kinds of evidence
  for the calibration factor disagree (shared matches 1.10, goals-based 0.96).
- Decision: build Model B from the archived shots?

## Checklist
Part A: my xG model
- [x] 1. Shot data: StatsBomb, 3,961 matches, 100,864 shots without shoot-outs
  (Understat shots: loader written, Understat offline, see above)
- [x] 2. Baseline: distance + angle
- [x] 3. Model A: XGBoost with freeze-frame features
- [ ] 4. Model B (Understat shots): optional
- [x] 5. Evaluation of Model A
- [ ] 6. Drift check: needs Model B
- [x] 7. SHAP + export: `xg(shot)` in `src/models/xg.py`, files in `exports/xg_model_a/`

Part B: Bundesliga match forecasts
- [x] 8. Match data: 2,871 matches (2017/18 to 13.12.2026), `build_matches`
- [x] 9. Team ratings: Elo + xG attack/defence, `build_ratings`
- [x] 10. Match model: Poisson + Dixon-Coles, `build_predictions`
- [x] 11. Walk-forward evaluation against the bookmakers (benchmark)
- [x] 12. Sharper model: 5 variants tested, none kept (record: `notebooks/12_sharper_model.ipynb`)
- [x] 13. Matchday forecasts, `forecast` -> `reports/forecasts/`
- [x] 14. Team insights: luck table, ratings over time, form, coach changes
- [x] 15. Accuracy tracker, `accuracy` -> `reports/accuracy/`
- [x] 15b. Cause of the goals bias + precision-weighted xG calibration
- [x] 16. Automatic pipeline: `python -m src.pipeline.run`
- [x] 17. Export: `exports/dashboard/<league>/*.json`, contract in `exports/dashboard/README.md`
- [ ] 18. Later: top 5 leagues

Web app
- [x] API (api/, FastAPI, reads only exports/) and web app (web/, React + Vite + Recharts):
  matchday forecasts, team ratings, accuracy, xG calculator, dark mode
- [x] Deploy-ready: Render + Vercel settings in DEPLOY.md
- [x] Deployed: https://football-prediction-lab-46sg.vercel.app (API on Render)
- [x] Automatic updates: daily scheduled task runs the pipeline and publishes exports/ + reports/

## Key results
xG model (StatsBomb, test = newest 20% of men's matches)
- Baseline (distance + angle) log loss 0.2987; Model A (XGBoost) 0.2697, logistic 0.2733,
  StatsBomb's own xG 0.2693. Well calibrated (1,332 xG vs 1,327 goals).
- Freeze frame and location matter most; "under pressure" adds nothing measurable;
  men + women data changes nothing (we stay with men only). Through balls are underrated.
- Exported: full model and a simple one for shots without player positions (0.2766).

Match forecasts (walk-forward, 2021/22-2025/26, 1,530 matches)
- Home/draw/away log loss: bookmakers (closing) 0.9719, Dixon-Coles with xG ratings 0.9863,
  Poisson 0.9901, Dixon-Coles with Elo 0.9926. Bookmakers better in every season.
- Over/under: bookmakers 0.6462, model 0.6596, constant 0.6691. Both teams to score: the
  model barely beats a constant.
- Milestone 12: congestion, European/cup games, rest days, late-season motivation: none
  beats the luck range. Hint for later: "nothing left to play for" -> more goals.

Team insights (2026/27 after 13 matchdays)
- Luck: Dortmund +9.0 points above expected points, Gladbach -7.4.
- First half -> second half: expected points predict better (0.76) than real points (0.70).
- New coach: +0.07 points per match vs similar teams that kept their coach (range -0.04
  to +0.18), +0.15 xG difference (+0.01 to +0.30). Most of the "bounce" is regression to
  the mean; a small real improvement in chances is likely.

This season (2026/27, 117 matches graded, all reconstructed walk-forward)
- Home/draw/away: model 1.0009, bookmakers 0.9815, always-the-average 1.0506.
- Over/under: model 0.6290, bookmakers 0.6032, always-the-average 0.6204.
- Goals predicted / real: x1.09 overall; Understat part x1.00, football-data part x1.13.
  Cause: football-data's xG, scaled x1.10 on 35 shared matches, runs high later. Fix:
  precision-weighted factor per matchday (1.102 -> 1.076 by matchday 13).

## Known limits
- No both-teams-to-score odds at football-data.co.uk: no bookmaker benchmark for it.
- Pinnacle closing odds end on 14.01.2026; 2026/27 uses market average closing odds.
  Closing odds (market average, over/under) only from 2019/20.
- football-data's xG (2026/27) has an unknown origin: correlation 0.92 with Understat on
  35 shared matches, 9% lower, used scaled (see `src/data/xg_calibration.py`).
- The model expected too many goals since 2023/24 (1.05, 1.08, 1.04, 1.09 in 2026/27).
- The schedule (openfootball) only has planned dates for unplayed matchdays.
- Archived Understat data (`data/raw/understat_archive/`, gitignored, private use only):
  match xG 2017/18-2025/26 complete (306 per season, Kaggle and Wayback identical),
  88,214 shots 2014/15-2024/25 with `lastAction`.

## Open ideas
- Injuries, suspensions and confirmed lineups (needs API-Football). Test them the same
  way as milestone 12.

## Project history
- **The start (17.12.2026): xG + a value system.** The first plan was to forecast
  matches and look for games where my probabilities were higher than the bookmakers'.
- **The honest test said no.** In a walk-forward test over five seasons (1,530 matches,
  milestone 11), the bookmakers' closing odds were more accurate than my model in every
  single season (log loss 0.972 vs 0.986). A follow-up check of the "value" idea found
  nothing reliable: the results were inside the luck range and got worse every season.
  A model that is less accurate than the market can't find real value.
- **The pivot (20.12.2026): a forecast tool, no betting.** I kept everything that explains
  football (xG model, ratings, Dixon-Coles, walk-forward checks) and removed all betting
  features. Odds stay only as an accuracy benchmark: "how close am I to the bookmakers?"
  (The old value test is in commit `9d7a847`; it was removed in `bcc62c8`.)
- **Understat went offline (2.11.2026).** I switched to archived Understat match xG and
  football-data's own xG for the new season, scaled to Understat's level. Finding the cause
  of a goals bias led to a better, walk-forward calibration (milestone 15b).
- **Then:** an automatic pipeline, a FastAPI + React web app, a cleanup (20.12.2026: betting
  leftovers, dead code and the milestone 12 feature code removed), and deployment.
- **What I learned:** test against a strong benchmark before believing a model; walk-forward
  only, no leakage; a result inside the luck range is not a result.
