from datetime import date

import pandas as pd
import pytest

from src.config import PROCESSED_DIR
from src.data import football_data
from src.data.matches import attach_xg, find_problems, known_before
from src.data.xg_sources import COLUMNS, check, two_rows_per_match


def one_match(**changes):
    match = {
        "source_match_id": "1", "league": "D1", "season": 2025,
        "match_date": pd.Timestamp("2025-08-22"), "home_team": "Bayern Munich",
        "away_team": "RB Leipzig", "home_goals": 6, "away_goals": 0,
        "home_xg": 4.1, "away_xg": 0.8,
    }  # fmt: skip
    return pd.DataFrame([match | changes])


def test_two_rows_per_match_mirror_each_other():
    rows = two_rows_per_match(one_match(), "test")
    assert list(rows.columns) == COLUMNS
    home, away = rows.iloc[0], rows.iloc[1]
    assert (home["team"], home["opponent"], home["goals"]) == ("Bayern Munich", "RB Leipzig", 6)
    assert (away["team"], away["xg"], away["is_home"]) == ("RB Leipzig", 0.8, False)


@pytest.mark.parametrize("broken", [{"home_xg": None}, {"away_xg": -1.0}])
def test_check_refuses_broken_rows(broken):
    with pytest.raises(ValueError):
        check(two_rows_per_match(one_match(**broken), "test"))


def test_check_refuses_a_team_playing_twice_a_day():
    twice = pd.concat([one_match(), one_match(source_match_id="2")])
    with pytest.raises(ValueError):
        check(two_rows_per_match(twice, "test"))


def results(**changes):
    columns = ["league", "season", "match_date", "home_team", "away_team",
               "home_goals", "away_goals"]  # fmt: skip
    return one_match(**changes)[columns]


def test_xg_is_found_even_if_the_dates_differ_by_one_day():
    xg = two_rows_per_match(one_match(match_date=pd.Timestamp("2025-08-23")), "test")
    joined = attach_xg(results(), xg, "test")
    assert joined.loc[0, "home_xg"] == 4.1 and joined.loc[0, "xg_source"] == "test"


def test_dates_far_apart_are_an_error():
    xg = two_rows_per_match(one_match(match_date=pd.Timestamp("2025-08-26")), "test")
    with pytest.raises(ValueError):
        attach_xg(results(), xg, "test")


def test_only_the_asked_source_is_used():
    xg = pd.concat([two_rows_per_match(one_match(), "a"),
                    two_rows_per_match(one_match(home_xg=9.9), "b")])  # fmt: skip
    assert attach_xg(results(), xg, "a").loc[0, "home_xg"] == 4.1


def test_problems_missing_xg_and_other_score_but_not_the_known_case():
    xg = pd.concat([
        two_rows_per_match(one_match(home_goals=5), "test"),
        two_rows_per_match(one_match(source_match_id="2", season=2024,
            home_team="Union Berlin", away_team="Bochum", home_goals=1, away_goals=1), "test"),
    ])  # fmt: skip
    matches = pd.concat([
        results(),
        results(season=2024, home_team="Union Berlin", away_team="Bochum",
                home_goals=0, away_goals=2),
        results(home_team="Mainz", away_team="Hamburg"),
    ], ignore_index=True)  # fmt: skip
    problems, short = find_problems(attach_xg(matches, xg, "test"))
    assert set(problems["home_team"]) == {"Bayern Munich", "Mainz"}
    assert set(short.index) == {2024, 2025}


def test_time_rule_excludes_the_same_day():
    played = pd.DataFrame({"match_date": pd.to_datetime(["2025-08-22", "2025-08-23"])})
    assert len(known_before(played, "2025-08-23")) == 1


def test_season_helpers():
    assert football_data.season_code(2026) == "2627"
    assert football_data.season_code(1999) == "9900"
    assert football_data.current_season(date(2026, 6, 30)) == 2025
    assert football_data.current_season(date(2026, 7, 1)) == 2026


def test_parse_renames_old_odds_columns():
    raw = pd.DataFrame({"Div": ["D1"], "Date": ["18/08/17"], "HomeTeam": ["Bayern Munich"],
        "AwayTeam": ["Leverkusen"], "FTHG": [3], "FTAG": [1], "BbAvH": [1.3],
        "PSCH": [1.29], "BbAv>2.5": [1.4]})  # fmt: skip
    m = football_data.parse(raw, 2017).iloc[0]
    assert m["match_date"] == pd.Timestamp("2017-08-18")
    assert (m["avg_open_h"], m["pin_close_h"], m["avg_open_over"]) == (1.3, 1.29, 1.4)
    assert pd.isna(m["avg_close_h"]) and pd.isna(m["fd_home_xg"])


@pytest.mark.skipif(not (PROCESSED_DIR / "matches_D1.parquet").exists(), reason="no data")
def test_real_tables_are_complete_and_in_order():
    from src.data.matches import load

    matches, team_xg = load("D1")
    finished = matches[matches["season"] < 2026]
    problems, short = find_problems(finished)
    assert problems.empty and short.empty
    assert matches["match_date"].is_monotonic_increasing
    check(team_xg)
    teams = set(matches["home_team"])
    assert set(team_xg["team"]) <= teams  # every xG team has our name


def test_both_date_formats_of_football_data():
    from src.data.football_data import parse_dates

    dates = parse_dates(pd.Series(["01/09/17", "28/08/2026"]))
    assert list(dates) == [pd.Timestamp("2017-09-01"), pd.Timestamp("2026-08-28")]
