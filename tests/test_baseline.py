import numpy as np
import pandas as pd
import pytest

from src.features.geometry import shot_angle, shot_distance
from src.models.baseline import BaselineXG, prepare_shots
from src.models.evaluation import split_by_time


def test_penalty_spot_geometry():
    assert shot_distance(108, 40) == pytest.approx(12)
    # half the goal is 4 yards at 12 yards: 2 * atan(4 / 12)
    assert shot_angle(108, 40) == pytest.approx(36.87, abs=0.01)


def test_central_shot_sees_more_goal_than_wide_shot_from_same_distance():
    assert shot_angle(100, 40) > 3 * shot_angle(115, 40 + np.sqrt(20**2 - 5**2))


def test_left_and_right_are_mirror_images():
    assert shot_angle(110, 30) == pytest.approx(shot_angle(110, 50))


def test_shot_behind_the_line_still_gives_a_valid_angle():
    assert shot_angle(120.2, 40) == pytest.approx(180)
    assert shot_angle(120.2, 60) == pytest.approx(0)


def make_shots(n_matches=10, per_match=20):
    rng = np.random.default_rng(0)
    n = n_matches * per_match
    x = rng.uniform(95, 119, n)
    return pd.DataFrame(
        {
            "match_id": np.repeat(np.arange(n_matches), per_match),
            "match_date": np.repeat(
                pd.date_range("2020-01-01", periods=n_matches), per_match
            ),
            "gender": "male",
            "period": 1,
            "shot_type": "Open Play",
            "x": x,
            "y": 40.0,
            "is_goal": rng.random(n) < (x - 94) / 30,
        }
    )


def test_split_keeps_matches_whole_and_time_in_order():
    train, test = split_by_time(make_shots())
    assert set(train["match_id"]).isdisjoint(test["match_id"])
    assert train["match_date"].max() < test["match_date"].min()
    assert test["match_id"].nunique() == 2


def test_matches_on_the_cutoff_day_all_go_to_test():
    shots = make_shots()
    shots.loc[shots["match_id"] == 7, "match_date"] = pd.Timestamp("2020-01-09")
    train, test = split_by_time(shots)
    assert {7, 8, 9} == set(test["match_id"])


def test_prepare_drops_women_and_shootouts_but_can_keep_women():
    shots = make_shots()
    shots.loc[0, "period"] = 5
    shots.loc[1, "gender"] = "female"
    assert len(prepare_shots(shots)) == len(shots) - 2
    assert len(prepare_shots(shots, gender=None)) == len(shots) - 1


def test_closer_is_better_and_penalties_get_their_fixed_value():
    shots = make_shots()
    shots.loc[:3, "shot_type"] = "Penalty"
    shots.loc[:3, "is_goal"] = [True, True, True, False]
    shots = prepare_shots(shots)
    xg = BaselineXG().fit(shots).predict(shots)
    assert (xg[:4] == 0.75).all()
    others = shots.iloc[4:].assign(xg=xg[4:]).sort_values("distance")
    assert others["xg"].is_monotonic_decreasing
