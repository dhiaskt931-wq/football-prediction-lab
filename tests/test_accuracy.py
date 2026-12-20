import numpy as np
import pandas as pd
import pytest

from src.models.accuracy import goals_bias, graded_matches, per_matchday

TEAMS = [("A", "B"), ("C", "D"), ("E", "F")]
DATES = pd.to_datetime(["2026-09-05", "2026-09-06", "2026-09-12"])


def matches():
    rows = []
    for season in [2023, 2024, 2025]:  # history for "always the average"
        rows.append({"league": "D1", "season": season, "home_team": "X", "away_team": "Y",
                     "match_date": pd.Timestamp(f"{season}-09-01"), "home_goals": 1, "away_goals": 1})  # fmt: skip
    for (h, a), d, (hg, ag) in zip(TEAMS, DATES, [(2, 0), (1, 1), (0, 3)]):
        rows.append({"league": "D1", "season": 2026, "home_team": h, "away_team": a,
                     "match_date": d, "home_goals": hg, "away_goals": ag})  # fmt: skip
    m = pd.DataFrame(rows)
    for side, odds in [("h", 2.0), ("d", 3.4), ("a", 3.8), ("over", 1.8), ("under", 2.0)]:
        m[f"avg_close_{side}"] = odds
        m[f"pin_close_{side}"] = np.nan
    return m


def schedule():
    return pd.DataFrame({"league": "D1", "season": 2026, "matchday": [1, 1, 2],
                         "home_team": [h for h, _ in TEAMS], "away_team": [a for _, a in TEAMS]})  # fmt: skip


def forecasts(made_on, data_until):
    return pd.DataFrame({"league": "D1", "season": 2026, "home_team": [h for h, _ in TEAMS],
                         "away_team": [a for _, a in TEAMS], "p_home": 0.5, "p_draw": 0.3, "p_away": 0.2,
                         "p_over": 0.6, "p_btts": 0.5, "predicted_goals": 3.0,
                         "made_on": made_on, "data_until": data_until})  # fmt: skip


def test_live_late_and_leaking_forecasts():
    rebuilt = forecasts(None, None).drop(columns=["data_until"]).assign(kind="reconstructed", p_home=0.4)
    live = forecasts(["2026-09-04", "2026-09-07", "2026-09-10"], ["2026-09-01", "2026-09-01", "2026-09-12"])
    g = graded_matches(matches(), schedule(), live, rebuilt)
    # A-B saved before its day: live. C-D saved a day after, old data: saved late.
    # E-F used data from its own match day: rejected, the reconstructed one is used.
    assert list(g["kind"]) == ["live", "saved late", "reconstructed"]
    assert list(g["p_home"]) == [0.5, 0.5, 0.4]


def test_matchday_table_and_bookmakers():
    rebuilt = forecasts(None, None).drop(columns=["data_until"]).assign(kind="reconstructed")
    no_live = forecasts("2026-09-01", "2026-09-01").iloc[:0]
    g = graded_matches(matches(), schedule(), no_live, rebuilt)
    assert g["book_source"].eq("market average").all()
    raw = 1 / np.array([2.0, 3.4, 3.8])
    assert g["book_home"].iloc[0] == pytest.approx(raw[0] / raw.sum())
    assert g["avg_draw"].iloc[0] == 1.0  # history: only draws
    days = per_matchday(g)
    assert list(days["matches"]) == [2, 1]
    assert days.loc[1, "model_hits"] == 1  # home win predicted, A-B ended 2-0, C-D a draw


def test_goals_bias():
    g = pd.DataFrame({"matchday": [1, 1, 2], "predicted_goals": [3.0, 3.0, 3.0], "real_goals": [2, 4, 3]})
    assert goals_bias(g)["ratio"] == pytest.approx(1.0)
