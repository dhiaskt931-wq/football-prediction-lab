import numpy as np
import pandas as pd
import pytest

from src.features.congestion import add_congestion, parse
from src.features.motivation import distance_to_race, something_to_play_for, table_before
from src.models.adjustments import adjusted_rates, fit_weights, stack

EUROPE = """= UEFA Champions League 2023/24
# Date       Tue Sep 19 2023 - Sat Jun 1 2024 (256d)
▪ Group, Matchday 1
  Tue Sep 19 2023
    21:00  Paris Saint-Germain FC (FRA) v Borussia Dortmund (GER)  2-0 (0-0)
  Wed Sep 20
    18:45  Real Madrid CF (ESP)    v 1. FC Union Berlin (GER)  1-0 (0-0)
  Tue Feb 13
    21:00  FC København (DEN)      v Manchester City FC (ENG)  1-3
"""
POKAL = """▪ Round 1
Sat Aug 12
  15:30  TSV Schott Mainz         1-6 (1-3)  Borussia Dortmund
         Viktoria Köln            3-2 (0-1)  Werder Bremen
"""


def test_parse_finds_dates_teams_and_years():
    rows = pd.DataFrame(parse(EUROPE, 2023, "cl"))
    assert list(rows["team"]) == ["Dortmund", "Union Berlin"]
    assert list(rows["date"]) == [pd.Timestamp("2023-09-19"), pd.Timestamp("2023-09-20")]
    pokal = pd.DataFrame(parse(POKAL, 2023, "pokal"))
    assert list(pokal["team"]) == ["Dortmund", "Werder Bremen"]  # not "Mainz", not "Köln"


def test_congestion_before_and_after():
    matches = pd.DataFrame({"match_date": pd.to_datetime(["2023-09-16", "2023-09-23"]),
                            "home_team": ["Dortmund", "Dortmund"], "away_team": ["Mainz", "Mainz"]})  # fmt: skip
    other = pd.DataFrame(parse(EUROPE, 2023, "cl"))
    out = add_congestion(matches, other)
    assert list(out["home_cup_after"]) == [True, False]
    assert list(out["home_cup_before"]) == [False, True]
    assert list(out["home_rest_days"]) == [14, 4]  # 4 days after the PSG game
    assert list(out["away_rest_days"]) == [14, 7]


def season(points: dict, played: int):
    """A fake table: team -> points, everyone with `played` games."""
    t = pd.DataFrame({"points": points, "goal_diff": 0, "played": played})
    t = t.sort_values("points", ascending=False)
    t["position"] = np.arange(1, len(t) + 1)
    return t


def test_mid_table_team_with_two_games_left_has_nothing_to_play_for():
    points = {f"T{i}": 80 - 4 * i for i in range(18)}  # 4 points between places
    table = season(points, played=32)
    assert not something_to_play_for(table, "T9")  # 10th: 6th and 16th out of reach
    assert something_to_play_for(table, "T5")  # 6th: 7th can still catch up
    assert something_to_play_for(season(points, played=20), "T9")


def test_table_counts_points_from_earlier_days_only():
    m = pd.DataFrame({"match_date": pd.to_datetime(["2023-08-18", "2023-08-25"]),
                      "home_team": ["A", "B"], "away_team": ["B", "A"],
                      "home_goals": [2, 1], "away_goals": [0, 1]})  # fmt: skip
    t = table_before(m, pd.Timestamp("2023-08-25"))
    assert t.loc["A", "points"] == 3 and t.loc["B", "points"] == 0
    assert t.loc["A", "position"] == 1


def test_weights_find_a_real_effect():
    rng = np.random.default_rng(0)
    n = 4000
    matches = pd.DataFrame({"home_tired": rng.random(n) < 0.3, "away_tired": rng.random(n) < 0.3})
    rate = pd.DataFrame({"rate_home": np.full(n, 1.5), "rate_away": np.full(n, 1.2)})
    # a tired team scores 20% fewer goals
    matches["home_goals"] = rng.poisson(1.5 * np.where(matches.home_tired, 0.8, 1.0))
    matches["away_goals"] = rng.poisson(1.2 * np.where(matches.away_tired, 0.8, 1.0))
    s = stack(matches, rate, ["tired"])
    w = fit_weights(s, ["own_tired", "opp_tired"])
    assert np.exp(w[1]) == pytest.approx(0.8, abs=0.04)
    assert np.exp(w[2]) == pytest.approx(1.0, abs=0.04)
    rates = adjusted_rates(s, ["own_tired", "opp_tired"], w)
    assert list(rates.columns) == ["away", "home"] and len(rates) == n


def test_europe_and_pokal_flags_are_separate():
    matches = pd.DataFrame({"match_date": pd.to_datetime(["2023-08-15", "2023-09-16"]),
                            "home_team": ["Dortmund", "Dortmund"], "away_team": ["Mainz", "Mainz"]})  # fmt: skip
    other = pd.concat([pd.DataFrame(parse(EUROPE, 2023, "cl")), pd.DataFrame(parse(POKAL, 2023, "pokal"))])
    out = add_congestion(matches, other)
    assert list(out["home_pokal_before"]) == [True, False]  # Pokal on 12 Aug
    assert list(out["home_europe_after"]) == [False, True]  # PSG on 19 Sep
    assert list(out["home_cup_before"]) == [True, False]


def test_distance_to_race():
    points = {f"T{i}": 80 - 4 * i for i in range(18)}  # 4 points between places
    table = season(points, played=32)  # 2 games left
    # T9 (10th, 44 points): 16 behind 6th place (60), 24 ahead of 16th (20)
    assert distance_to_race(table, "T9") == 1.0  # 16 / 2 games / 3 > 1, capped
    assert distance_to_race(table, "T5") == pytest.approx(4 / 2 / 3)  # 4 ahead of 7th
