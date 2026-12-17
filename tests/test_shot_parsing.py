import pandas as pd
import pytest

from src.data import statsbomb, understat

SB_MATCH = {
    "match_id": 1,
    "match_date": "2024-04-06",
    "competition": {"competition_name": "1. Bundesliga"},
    "season": {"season_name": "2023/2024"},
    "home_team": {"home_team_gender": "male"},
}


def sb_shot(outcome, **shot_extra):
    return {
        "id": f"shot-{outcome}",
        "type": {"name": "Shot"},
        "period": 1,
        "minute": 2,
        "second": 13,
        "team": {"name": "Bayer Leverkusen"},
        "player": {"name": "Borja Iglesias"},
        "play_pattern": {"name": "Regular Play"},
        "location": [107.0, 53.4],
        "shot": {
            "type": {"name": "Open Play"},
            "outcome": {"name": outcome},
            "technique": {"name": "Half Volley"},
            "body_part": {"name": "Right Foot"},
            "statsbomb_xg": 0.08,
            **shot_extra,
        },
    }


def test_statsbomb_keeps_only_shots_and_joins_the_assist():
    cross = {"id": "p1", "type": {"name": "Pass"}, "pass": {"cross": True}}
    events = [cross, sb_shot("Goal", key_pass_id="p1"), sb_shot("Off T")]

    goal, miss = statsbomb.parse_shots(events, SB_MATCH)

    assert goal["is_goal"] and goal["has_assist"] and goal["assist_cross"]
    assert not miss["is_goal"] and not miss["has_assist"]
    assert miss["under_pressure"] is False  # missing key means "no"
    assert miss["freeze_frame"] is None


def test_shootouts_are_dropped_but_match_penalties_stay():
    shots = pd.DataFrame({"shot_id": ["open", "pen", "shootout"], "period": [1, 2, 5]})
    assert list(statsbomb.drop_shootouts(shots)["shot_id"]) == ["open", "pen"]


def us_shot(**extra):
    return {
        "id": "7", "minute": "12", "h_team": "Bayern Munich", "a_team": "Mainz 05",
        "player": "Harry Kane", "X": "0.885", "Y": "0.5", "xG": "0.76",
        "shotType": "RightFoot", "situation": "Penalty", "lastAction": "Standard",
        "result": "Goal", **extra,
    }  # fmt: skip


def test_understat_keeps_penalties_and_last_action():
    data = {"h": [us_shot()], "a": [us_shot(result="OwnGoal")]}

    home, away = understat.parse_shots(data, {"match_id": 1})

    assert home["situation"] == "Penalty" and home["last_action"] == "Standard"
    assert home["team"] == "Bayern Munich" and home["is_goal"]
    assert away["team"] == "Mainz 05" and not away["is_goal"]


def test_maintenance_page_is_rejected():
    with pytest.raises(understat.UnderstatUnavailable):
        understat.check_is_json(b"<html>We will come back soon</html>", "url")
    understat.check_is_json(b'{"shots": {}}', "url")  # real data passes
