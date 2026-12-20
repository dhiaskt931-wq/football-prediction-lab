import numpy as np
import pandas as pd
import pytest

from src.features.league import newcomer_level, newcomers, relegated
from src.models.elo import elo_ratings, expected_home_score, goal_factor
from src.models.xg_ratings import fit, xg_ratings


def season_of(season, teams, start="2020-08-01", rng=None):
    """Every team plays every other once at home, one match per day."""
    rows, day = [], pd.Timestamp(start.replace("2020", str(season)))
    for home in teams:
        for away in teams:
            if home != away:
                hg, ag = (rng.integers(0, 4, 2) if rng is not None else (1, 0))
                rows.append({"season": season, "match_date": day, "home_team": home,
                             "away_team": away, "home_goals": hg, "away_goals": ag})  # fmt: skip
                day += pd.Timedelta(days=1)
    return rows


def league(rng=None):
    rows = season_of(2017, ["A", "B", "C", "D"], rng=rng)
    rows += season_of(2018, ["A", "B", "C", "E"], rng=rng)  # D down, E up
    return pd.DataFrame(rows)


def test_who_is_new_and_who_went_down():
    m = league()
    assert newcomers(m, 2017) == set() and newcomers(m, 2018) == {"E"}
    assert relegated(m, 2018) == {"D"}


def test_first_newcomer_starts_at_the_relegated_level():
    m = league()
    end = pd.DataFrame({"season": 2017, "team": list("ABCD"), "elo": [1600, 1500, 1450, 1400]})
    level = newcomer_level(end.set_index(["season", "team"]), m, 2018)
    assert level["elo"] == 1400


def test_elo_basics():
    assert expected_home_score(1500, 1500, 0) == 0.5
    assert expected_home_score(1500, 1500, 90) > 0.5
    assert goal_factor(1) == 1 and goal_factor(-2) == 1.5 and goal_factor(4) == 15 / 8


def test_elo_points_only_move_between_the_two_teams():
    m = league(np.random.default_rng(0))
    _, end = elo_ratings(m[m["season"] == 2017])
    assert end["elo"].sum() == pytest.approx(4 * 1500)


def test_same_day_matches_dont_see_each_other():
    m = pd.DataFrame({
        "season": 2017, "match_date": pd.Timestamp("2017-08-18"),
        "home_team": ["A", "C"], "away_team": ["B", "A"],
        "home_goals": [0, 1], "away_goals": [5, 1],
    })  # fmt: skip
    pre, _ = elo_ratings(m)
    assert (pre.to_numpy() == 1500).all()


def team_rows(matches, xg_of):
    rows = []
    for _, m in matches.iterrows():
        for team, opp, home in [(m.home_team, m.away_team, True), (m.away_team, m.home_team, False)]:
            rows.append({"source": "test", "league": "D1", "season": m.season,
                         "match_date": m.match_date, "team": team,
                         "opponent": opp, "is_home": home, "xg": xg_of(team, opp)})  # fmt: skip
    return pd.DataFrame(rows)


def test_fit_finds_the_strong_attack():
    m = pd.DataFrame(season_of(2017, list("ABCD")) * 3)
    rows = team_rows(m, lambda team, opp: 2.0 if team == "A" else 1.0)
    ratings, _, _ = fit(rows, pd.Timestamp("2030-01-01"), 10_000, {}, 0.01)
    # Only differences are fixed by the data: A creates twice as much as B
    difference = ratings.loc["A", "attack"] - ratings.loc["B", "attack"]
    assert difference == pytest.approx(np.log(2), abs=0.05)


def test_ratings_never_use_the_future():
    m = league(np.random.default_rng(1)).assign(home_xg=1.0, away_xg=1.0)
    rows = team_rows(m, lambda team, opp: 1.0)
    rows["source"] = "understat_archive"
    first, _ = xg_ratings(m, rows)
    later = m["match_date"] > m["match_date"].iloc[8]
    changed = rows.copy()
    changed.loc[changed["match_date"].isin(m.loc[later, "match_date"]), "xg"] = 5.0
    second, _ = xg_ratings(m, changed)
    known = ~later & m.index.isin(first.dropna().index)
    pd.testing.assert_frame_equal(first[known], second[known])


def test_ratings_on_a_future_day_match_the_ratings_for_that_day():
    from src.models.xg_ratings import ratings_on

    m = league(np.random.default_rng(2))
    rows = team_rows(m, lambda team, opp: 2.0 if team == "A" else 1.0)
    rows["source"] = "understat_archive"
    per_match, end = xg_ratings(m, rows)
    last = m.index[-1]
    ratings, base, bonus = ratings_on(m, rows, m.loc[last, "match_date"], end)
    home, away = m.loc[last, "home_team"], m.loc[last, "away_team"]
    expected = np.exp(base + bonus + ratings.loc[home, "attack"] - ratings.loc[away, "defence"])
    assert expected == pytest.approx(per_match.loc[last, "pred_home_xg"])


def test_elo_timeline_and_elo_on_a_day():
    from src.models.elo import elo_on, elo_timeline

    m = league(np.random.default_rng(3))
    timeline = elo_timeline(m)
    pre, _ = elo_ratings(m)
    first = m.index[0]
    assert timeline[(timeline.team == m.loc[first, "home_team"])]["elo_before"].iloc[0] == pre.loc[first, "home_elo"]
    # before any match: the start rating; after the first match: its result
    day0 = m.loc[first, "match_date"]
    team = m.loc[first, "home_team"]
    assert elo_on(timeline, team, 2017, day0) == 1500
    after = timeline[(timeline.team == team)]["elo_after"].iloc[0]
    assert elo_on(timeline, team, 2017, day0 + pd.Timedelta(days=1)) == after
