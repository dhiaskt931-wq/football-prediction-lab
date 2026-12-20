# Progress

Status: **milestone 17 done. Next: milestone 18 (top 5 leagues, later)**

- [x] Project setup (folders, venv, git, CLAUDE.md)

## Waiting for
- **Understat: offline since 2 November 2026**, first noticed on 17.12.2026.
  Check it again at the start of each session.
  Last check: 20.12.2026 14:54, still down.
- Decision: build Model B from the archived shots?
- **If Understat comes back online:** re-check the football-data vs Understat xG
  relationship on many more 2026/27 matches (so far only 35 shared matches, all from
  August/September). The two kinds of evidence for the factor disagree (shared matches
  1.10, goals-based 0.96), see the log of 20.12.2026.

## Archived Understat data for the Bundesliga (downloaded and checked 17.12.2026)
In `data/raw/understat_archive/` (gitignored, private use only, don't republish).
- `kaggle/`: match xG 2020/21 to 2025/26, 306 matches per season, complete.
- `wayback/`: match xG 2017/18 to 2024/25, 306 matches per season, complete.
  All 1,530 matches that are in both files have identical xG, goals and teams.
- `worldfootballr/`: 88,214 shots. 2014/15 to 2024/25 nearly complete (305 or 306
  matches per season), plus 27 matches of 2025/26. Has `lastAction`.
  Goals match the final score in all 2,472 matches compared.
  Shot xG adds up to match xG (typical difference 0, correlation 0.996).
- Together: match xG for 2017/18 to 2025/26. No full shot data for 2025/26,
  almost nothing for 2026/27.
- Own goals are listed as shots of the player's own team (`OwnGoal`).

## Known limits for Part B
- **No BTTS odds** at football-data.co.uk: BTTS forecasts can't be
  compared with bookmakers.
- Pinnacle closing odds end on 14.01.2026, none in 2026/27. Where missing, the
  benchmark uses market average closing odds.
- Closing odds (market average, over/under) only from 2019/20. 2017/18 and
  2018/19 only have Pinnacle closing odds for 1X2.
- football-data's xG (2026/27) has an unknown origin. Checked at milestone 13: correlation
  0.92 with Understat on 35 shared matches, but 9% lower. It is used scaled x 1.10.
- The model expects too many goals since 2023/24 (predicted / real: 1.05, 1.08, 1.04,
  and 1.09 in 2026/27). The goals factor 1.035 is from 2018/19-2020/21. Watch it in
  milestone 15.
- The schedule (openfootball) only has planned dates for unplayed matchdays.
- Coach changes: Wikipedia season pages (CC BY-SA 4.0), cached in data/raw/wikipedia/.

## Open idea (needs API-Football)
- Injuries, suspensions and confirmed lineups. Test them the same way as milestone 12 (`notebooks/12_sharper_model.ipynb`).

## Part A: my xG model
- [ ] 1. Setup + shot data
  - [x] StatsBomb shots (3,961 matches, 100,864 shots without shoot-outs)
  - [ ] Understat shots (loader written, NOT yet tested on real data)
- [x] 2. Exploration + baseline (test log loss 0.2987; average 0.3290, StatsBomb 0.2704)
- [x] 3. Model A (StatsBomb, detailed): XGBoost test log loss 0.2697, logistic 0.2733, StatsBomb 0.2693
- [x] 5. Evaluation of Model A (comparison with Model B and Understat still open)
- [x] 7. Explainability + export (Model A): `xg(shot)` in `src/models/xg.py`, files in `exports/xg_model_a/`
- [ ] 4. Model B (Understat, simpler): OPTIONAL, archived shots are there
- [ ] 6. Drift check: waits for Model B

## Part B: Bundesliga match forecasts (no betting advice)
- [x] 8. Match data pipeline: 2,871 matches (2017/18 to 13.12.2026), `python -m src.pipeline.build_matches`
- [x] 9. Team ratings: Elo (k 20, home bonus 90) + xG attack/defence (half-life 120 days, strength 1), `python -m src.pipeline.build_ratings`
- [x] 10. Match model: Poisson + Dixon-Coles (factor 1.035, rho -0.141), `python -m src.pipeline.build_predictions`
- [x] 11. Model evaluation: walk-forward on 2021/22-2025/26, bookmakers clearly better
- [x] 12. Sharper model: 5 variants tested walk-forward, none kept (`reports/12_feature_tests.png`)
- [x] 13. Matchday forecasts: `python -m src.pipeline.forecast` -> `reports/forecasts/`
- [x] 14. Team insights: luck table, ratings over time, form, coach changes (`notebooks/14_team_insights.ipynb`)
- [x] 15. Accuracy tracker: `python -m src.pipeline.accuracy` -> `reports/accuracy/`
- [x] 16. Automatic pipeline: `python -m src.pipeline.run` or `scripts\run_pipeline.ps1`; scheduling: `scripts\register_task.ps1` (run it yourself)
- [x] 15b. Cause of the goals bias + precision-weighted xG calibration
- [x] 17. Dashboard export: `exports/dashboard/<league>/*.json`, contract in `exports/dashboard/README.md`
- [ ] 18. Later: top 5 leagues

## Log
- 2026-12-17: project set up.
- 2026-12-17: StatsBomb open data checked: 3,961 matches (2,651 men, 1,310 women),
  roughly 1.2 GB to download (estimated from 12 random matches).
- 2026-12-17: Understat was offline ("We will come back soon"). It sends that page
  with status 200, and soccerdata caches it as if it were data. Our loader
  must check that a response is real JSON before keeping it.
- 2026-12-17: Decision: do milestones 2 and 3 with StatsBomb only (Model A).
- 2026-12-17: Decision: no shoot-out penalties (period 5) in any training data.
  Use `drop_shootouts()` from `src/data/statsbomb.py`.
- 2026-12-17: Decision: train on men's matches only; penalties get the men's in-match goal rate.
- 2026-12-17: Milestone 2 done. Men only: 2,120 training matches (until 01.06.2019),
  531 test matches (from 21.09.2019). Penalty value 0.770 (451 of 586).
- Known data quirks: the La Liga data is mostly Barcelona matches (525 of 867).
  Corners are mostly logged as shots when they went in, so their goal rate is not real.
- 2026-12-17: Decision: direct corners are left out of training and testing.
- 2026-12-17: Milestone 3 done. XGBoost (200 trees, depth 3, min_child_weight 5),
  settings chosen on training matches only. Leak checks passed: no shared
  matches, shuffled goals give AUC 0.50.
- 2026-12-17: Plan change because of the Understat outage (see CLAUDE.md).
- 2026-12-17: Milestone 5 done. Model A is well calibrated (1,332 xG, 1,327 goals).
  Freeze frame and location matter most, "under pressure" adds nothing measurable.
  Men + women changes nothing measurable (0.2698 vs 0.2696): we stay with men only.
  Known weakness: through balls are underrated (159 goals, 140 xG).
- 2026-12-17: Milestone 7 done. Two exported models (trained on all men's matches):
  full, and simple for shots without player positions (honest test log loss 0.2766).
  The simple one expects about 5% too many goals on the test matches (1,391 vs 1,327).
- 2026-12-17: Milestone 8 done. All 2,754 matches 2017/18-2025/26 have xG and the same
  score in both sources, except Union Berlin - Bochum 2024/25 (played 1-1,
  awarded 0-2). St Pauli - Kiel 2024/25 is one day apart between the sources.
- 2026-12-17: Milestone 9 done. Settings chosen on 2018/19-2020/21 only. Error of the
  next match's xG difference there: xG ratings 1.196, Elo 1.219, season average 1.268,
  home advantage only 1.453. 2021/22+ not looked at yet.
  Known weaknesses: promoted teams swing a lot in their first weeks (Union 0-4 vs
  Leipzig, Aug 2019). After Xabi Alonso arrived (Oct 2022), both ratings needed
  until spring 2023 to show the change. No xG ratings in 2026/27 until milestone 14.
- 2026-12-17: Milestone 10 done. Settings chosen on 2018/19-2020/21. There, Dixon-Coles
  fits draws (24.7% vs real 24.2%) much better than Poisson (21.9%). Over/under and
  BTTS are the same for both. 1X2 log loss 0.9873 vs 0.9891 (in-sample).
- 2026-12-17: Milestone 11 done. First look at 2021/22-2025/26 (1,530 matches).
  1X2 log loss: bookmakers (closing) 0.9719, Dixon-Coles xG 0.9863, Poisson 0.9901,
  Dixon-Coles Elo 0.9926. Bookmakers better in every season, gap 0.014 (range 0.007-0.022).
  Over/under: bookmakers 0.6462, model 0.6596, constant 0.6691.
  BTTS: model barely beats a constant (gain 0.005, range -0.001 to 0.011).
  xG ratings vs Elo: 0.006 better, but could be luck (range -0.003 to 0.016).
  Biggest gaps to the bookmakers are often late-season games (rotation, motivation).
- 2026-12-17: Milestone 11b. Extra features, weights refitted walk-forward, kept only if the
  log loss gain is beyond the luck range. Congestion (openfootball, CC0; complete only
  2020/21-2024/25): 1X2 -0.0004, O/U -0.0041 -> dropped. Motivation ("nothing left to
  play for" in the last 8 games): 1X2 -0.0004, O/U +0.0018 (range -0.0010 to 0.0048)
  -> dropped. It learned that such games have more goals (+10-12% per side), worth
  re-testing with more seasons. Note: 2021/22+ was used to judge these features.
- 2026-12-17: Milestone 12 done. EV >= 5% at best pre-closing odds, 1 unit, 2021/22-2025/26.
  1X2: 1,137 bets, ROI +0.6% (range -10.4% to +11.4%), CLV +1.3%, falling every season.
  O/U: 892 bets, ROI -5.0% (range -12.1% to +2.0%), CLV -1.1%. Against Pinnacle pre-closing
  odds CLV is -2%: "best odds" contain stale prices. Cheat-model check: +199% ROI (counting works).
- 2026-12-20: Direction change: the project is a forecast tool and gives no betting advice.
  The value/ROI backtest (old milestone 12, commit 328a64c) was removed. Its finding that
  led here: no edge over the bookmakers. Odds stay only as an accuracy benchmark.
  New milestones 12-18 in CLAUDE.md.
- 2026-12-20: Milestone 12 done. 5 variants fixed before looking, each judged once
  (1X2, over/under, BTTS). None beats the luck range, so the model stays as it is.
  Europe and Pokal separately is clearly WORSE for over/under (-0.0058, range -0.0104 to
  -0.0016): 10 weights from few cases (about 30 Pokal games a season) learn noise.
  Best hint: "nothing left to play for" -> more goals (over/under +0.0018, BTTS +0.0014,
  both could be luck). The 11b notebook was merged into notebooks/12_sharper_model.ipynb.
- 2026-12-20: Milestone 13 done. xG calibration pulled forward from milestone 16:
  football-data vs archived Understat on 35 shared matches (28.08.-20.09.2026): same goals,
  correlation 0.92, football-data 9% lower -> scaled by 1.102 (range 1.045-1.159), only for
  later matches. Ratings now cover 2026/27 (xG ratings for 2,869 of 2,871 matches).
  Forecasts for matchday 14 (data until 13.12.2026; football-data had no matchday 14
  results yet). Order of commands: build_matches, build_ratings, build_predictions, forecast.
- 2026-12-20: Milestone 14 done. Paderborn - Hoffenheim (20.09.2026) was missing: the Understat
  archive lacks it and it was on the last shared day. Now football-data (scaled) fills it.
  Luck 2026/27 after 13 matches: Dortmund +9.0 points above expected points (1st in the
  table, 5th on xG), Gladbach -7.4. First half -> second half (162 team-seasons): expected
  points correlate 0.76, real points 0.70 (difference +0.06, range +0.002 to +0.128).
  Coach changes (Wikipedia): 75 in-season changes 2017/18-2026/27, 62 with 5+ matches on both
  sides. Window 10 (fixed before): new coach +0.46 points/match, similar teams that kept their
  coach +0.39 -> coach effect +0.07 (range -0.04 to +0.18). xG difference: +0.33 vs +0.18 ->
  +0.15 (range +0.01 to +0.30). Window 8 (check): +0.12 points, +0.25 xG difference.
  Most of the "new coach bounce" in points is regression to the mean; a small real
  improvement in chances is likely.
- 2026-12-20: Milestone 15 done. 117 matches of 2026/27 graded (all reconstructed: no forecast
  was saved before its match day yet; matchday 14 counts as "saved late" once graded).
  1X2 log loss: model 1.0009, bookmakers (market average closing) 0.9815, gap 0.019
  (range -0.023 to 0.062), always-the-average 1.0506. Over/under: model 0.6290, bookmakers
  0.6032, always-the-average 0.6204 (model not better than a constant this season).
  Goals: predicted 3.80 vs real 3.50 per match (x1.09, range 1.00-1.19).
  Saved forecasts are now kept when a matchday is only partly played.
- 2026-12-20: Milestone 16 done. One command runs: download (at most every 12 h), ratings and
  predictions (skipped without new results, about 30 s otherwise), forecast, accuracy.
  Health warnings in the log (matches without xG, duplicate pairings, no new results for
  14 days, calibration factor). Log: logs/pipeline_<date>.log, lock against two runs.
  football-data dates now parsed with both formats explicitly (01/09/17 and 01/09/2017).
  The scheduled task is NOT registered yet: that is the user's decision.
- 2026-12-20: Milestone 15b: cause of the goals bias. Real goals per match: 2026/27 3.50,
  2025/26 3.24, 2021/22-2025/26 3.18. Predicted/real: Understat part of 2026/27 (35 matches)
  1.00, football-data part (82) 1.13. football-data's xG is 9% LOWER than Understat on the
  shared matches, so it is scaled UP; after scaling it gives 1.19 xG per goal (Understat:
  0.95-1.05 per season). Fix (option A, user's decision): the factor combines the shared
  matches (1.102, se 0.030) and a goals-based estimate (Understat's xG per goal 1.017 /
  football-data's so far), weighted by precision, per match day from earlier matches only.
  Factor moved from 1.102 (matchday 4) to 1.076 (matchday 13, goals-based 0.96, weight of
  the shared matches 82%). Football-data part still x1.13 (range 1.00-1.26): each match
  keeps the factor known before its day, so the change shows up only slowly. Goals factor
  1.035 unchanged. Accuracy tracker now shows predicted/real per xG source part.
  New: MODEL_VERSION in config, part of the pipeline's change detection.
- 2026-12-20: Milestone 17 done. JSON files for the dashboard (index, forecasts, teams,
  accuracy), rebuilt by the pipeline as its last step. Every file has schema_version,
  model_version and the "no betting advice" notice. xG calculator: exports/xg_model_a/.
  The JSON files are gitignored (they change every matchday); the README is the contract.
- 2026-12-20: Web app, step 1: export schema 2 (team slug, Elo over time, score grid 0-5,
  graded matches), xg() also returns the SHAP start value. The dashboard JSON files are now
  committed (the web app's API reads only committed files).
- 2026-12-20: Web app, step 2: FastAPI in api/ (health, forecasts, teams, team ratings,
  luck, accuracy, xG options, POST xG with SHAP breakdown). Reads only exports/; tests prove
  it works with nothing but a copy of exports/ (116 tests).
- 2026-12-20: Web app, step 3: web/ (React 19 + Vite + Recharts + React Router), app shell
  with nav, schema check and notice footer; xG calculator page (clickable pitch, SHAP chart).
- 2026-12-20: Web app, step 4: matchday forecasts page (chance bar, score grid, 3+ goals and
  both-teams-score chances, likely scores, why).
- 2026-12-20: Web app, step 5: team ratings page (Elo and attack/defence over time per team,
  all-teams table, points vs expected points table).
- 2026-12-20: Web app, step 6: accuracy page (log loss vs bookmakers as benchmark and vs the
  average with luck-range verdicts, per matchday, goals ratio per xG source, calibration factor,
  match by match).
- 2026-12-20: Web app, step 7: README (run both parts on Windows, endpoints, hosting notes).
  Web app done: forecasts, team ratings, accuracy and xG calculator pages.
- 2026-12-20: Web app: dark mode (toggle in the top bar, follows the system until you choose,
  choice saved in the browser). Dark chart colours checked for colour-blind separation.
- 2026-12-20: Deploy-ready. History checked (no data/, .env, keys; one notebook output with
  a local Windows path removed from all commits). API: root main.py (uvicorn main:app),
  api/requirements.txt without pandas (xgboost-cpu), CORS from FPL_CORS_ORIGINS, port 8001
  locally. Web: VITE_API_URL (fallback http://localhost:8001). Settings in DEPLOY.md.
- 2026-12-20: Cleanup branch: Understat downloader kept as backup source, off by default
  (UNDERSTAT_DOWNLOAD = False); the pipeline calls it only when the flag is on.
