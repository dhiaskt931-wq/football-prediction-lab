# Progress

Status: **milestone 3 done, milestone 4 waits for Understat. Understat part of milestone 1 still open**

- [x] Project setup (folders, venv, git, CLAUDE.md)

## Waiting for
- **Understat was down on 17.12.2026** (maintenance page). Check it again at
  the start of each session. Milestone 4 and the Understat part of
  milestone 1 wait for it. Last check: 17.12.2026, still down.

## Part A: my xG model
- [ ] 1. Setup + shot data
  - [x] StatsBomb shots (3,961 matches, 100,864 shots without shoot-outs)
  - [ ] Understat shots (loader written, NOT yet tested on real data)
- [x] 2. Exploration + baseline (test log loss 0.2987; average 0.3290, StatsBomb 0.2704)
- [x] 3. Model A (StatsBomb, detailed): XGBoost test log loss 0.2697, logistic 0.2733, StatsBomb 0.2693
- [ ] 4. Model B (Understat, simpler)
- [ ] 5. Evaluation (incl. experiment: men-only vs men+women)
- [ ] 6. Drift check
- [ ] 7. Explainability + export

## Part B: Bundesliga prediction + paper betting
- [ ] 8. Match data pipeline
- [ ] 9. Team ratings
- [ ] 10. Match model
- [ ] 11. Model evaluation
- [ ] 12. Value + backtest
- [ ] 13. Experiment: coach changes
- [ ] 14. Daily pipeline + paper betting
- [ ] 15. Dashboard export
- [ ] 16. Top 5 leagues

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
