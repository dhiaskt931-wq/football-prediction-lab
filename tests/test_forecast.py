import numpy as np
import pandas as pd
import pytest

from src.data.fixtures import next_matchday, parse
from src.models.forecast import forecast, likely_scores, rank_text, why
from src.models.match_model import score_table

SCHEDULE = """= Deutsche Bundesliga 2026/27

▪ Matchday 1
  Fri Aug 28 2026
    20:30  FC Bayern München       v VfB Stuttgart            5-1 (1-0)
  Sat Aug 29
           SV 07 Elversberg        v Bayer 04 Leverkusen      3-2 (2-0)


▪ Matchday 2
  Sat Jan 9 2027
           VfB Stuttgart           v FC Bayern München
           Bayer 04 Leverkusen     v SV 07 Elversberg
"""


def test_schedule_parse_with_matchdays_and_years():
    s = parse(SCHEDULE, "D1", 2026)
    assert list(s["matchday"]) == [1, 1, 2, 2]
    assert s.loc[0, "home_team"] == "Bayern Munich" and s.loc[1, "away_team"] == "Leverkusen"
    assert s.loc[2, "planned_date"] == pd.Timestamp("2027-01-09")


def test_next_matchday_skips_matches_we_have():
    s = parse(SCHEDULE, "D1", 2026)
    played = s.iloc[:1][["season", "home_team", "away_team"]]
    coming = next_matchday(s, played)  # matchday 1 is not complete yet
    assert list(coming["home_team"]) == ["Elversberg"]
    coming = next_matchday(s, s.iloc[:2][["season", "home_team", "away_team"]])
    assert list(coming["matchday"]) == [2, 2]


def test_likely_scores_are_the_biggest_cells():
    table = score_table(1.0, 1.0)
    scores = likely_scores(table)
    assert scores[0][0] in {"0-0", "1-0", "0-1", "1-1"}
    assert scores[0][1] >= scores[1][1] >= scores[2][1]


def test_rank_words():
    assert rank_text(1, 18, "attack", "attack") == "the best attack"
    assert rank_text(17, 18, "attack", "attack") == "the 2nd weakest attack"
    assert rank_text(9, 18, "attack", "attack") is None


def ratings():
    teams = [f"T{i}" for i in range(18)]
    attack = np.linspace(0.5, -0.5, 18)  # T0 best attack
    return pd.DataFrame({"attack": attack, "defence": 0.0}, index=teams)


def test_why_names_the_best_attack():
    texts = why("T0", "T9", ratings())
    assert texts[0].startswith("T0 have the best attack in the league")
    assert "more xG" in texts[0]


def test_forecast_chances_add_up():
    fixtures = pd.DataFrame({"home_team": ["T0"], "away_team": ["T17"]})
    f = forecast(fixtures, ratings(), base=0.3, bonus=0.1).iloc[0]
    assert f.p_home + f.p_draw + f.p_away == pytest.approx(1)
    assert f.p_over_2_5 + f.p_under_2_5 == pytest.approx(1)
    assert f.home_xg > f.away_xg and f.p_home > f.p_away
