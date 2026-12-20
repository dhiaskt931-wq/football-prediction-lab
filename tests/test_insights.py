import numpy as np
import pandas as pd
import pytest

from src.data.coaches import in_season_events
from src.models.insights import coach_effect, expected_points, matched_controls, windows


def test_expected_points_basics():
    same = expected_points(1.3, 1.3)[0]
    assert 1.0 < same < 1.5  # equal teams: about 1.3 points each
    assert expected_points(3.0, 0.3)[0] > 2.4
    # both teams together: 3 points for a win, 2 for a draw
    a, b = expected_points(1.8, 0.9)[0], expected_points(0.9, 1.8)[0]
    p_draw = 3 - (a + b)
    assert 0.15 < p_draw < 0.3


def test_interim_spell_is_not_a_second_change():
    changes = pd.DataFrame({
        "season": 2023, "team": "Union Berlin", "in_season": True,
        "outgoing": ["Urs Fischer", "Marco Grote (interim)", "Nenad Bjelica"],
        "interim": [False, True, False],
        "left_on": pd.to_datetime(["2023-11-15", "2023-11-26", "2024-05-06"]),
    })  # fmt: skip
    events = in_season_events(changes)
    assert list(events["outgoing"]) == ["Urs Fischer", "Nenad Bjelica"]


def toy_league(seed=0):
    """12 teams, 20 matches each. T0-T5 are weak (-0.5 xG difference per match),
    the others average. T0 changes coach before match 11 and gets 1 xG better
    per match afterwards. Everyone else stays the same."""
    rng = np.random.default_rng(seed)
    rows = []
    for t in range(12):
        for i in range(20):
            level = -0.5 if t < 6 else 0.0
            diff = level + rng.normal(0, 0.3) + (1.0 if t == 0 and i >= 10 else 0.0)
            rows.append({"season": 2020, "team": f"T{t}", "match_date": pd.Timestamp("2020-08-01") + pd.Timedelta(days=7 * i),
                         "xg_diff": diff, "points": 3 if diff > 0 else 0})  # fmt: skip
    return pd.DataFrame(rows)


def test_coach_effect_finds_a_real_jump():
    long = toy_league()
    events = pd.DataFrame({"season": [2020], "team": ["T0"], "left_on": [pd.Timestamp("2020-10-05")]})
    changed, controls = windows(long, window=8, min_matches=5, events=events)
    assert len(changed) == 1 and changed.iloc[0]["position"] == 10
    assert not ((controls.team == "T0") & (controls.position.between(3, 17))).any()
    effect = coach_effect(matched_controls(changed, controls, k=5), repeats=50)
    assert effect.loc[("xg_diff", "difference (coach effect)"), "improvement"] == pytest.approx(1.0, abs=0.35)
