import numpy as np
import pandas as pd
import pytest

from src.models.evaluation import calibration_table, goals_vs_xg
from src.models.experiments import FEATURE_GROUPS, compare_training_data
from src.models.model_a import FEATURES, XGBoostA, prepare_model_a_shots
from tests.test_model_a import make_raw_shots


def test_calibration_table_by_hand():
    # 10 shots at 0.25 with 3 goals, 4 shots at 0.6 with 2 goals
    xg = [0.25] * 10 + [0.6] * 4
    goals = [True] * 3 + [False] * 7 + [True, True, False, False]
    table = calibration_table(goals, xg)
    assert list(table["shots"]) == [10, 4]
    assert list(table["actual"]) == [0.3, 0.5]
    assert list(table["predicted"]) == pytest.approx([0.25, 0.6])
    assert (table["low"] < table["actual"]).all()
    assert (table["actual"] < table["high"]).all()


def test_goals_vs_xg_flags_only_big_differences():
    shots = pd.DataFrame({"body": ["Foot"] * 100 + ["Head"] * 100, "is_goal": False})
    shots.loc[:9, "is_goal"] = True  # 10 foot goals, 0 headed goals
    table = goals_vs_xg(shots, np.full(200, 0.1), "body")
    assert not table.loc["Foot", "too_far_off"]
    assert table.loc["Head", "too_far_off"]


def test_every_feature_is_in_exactly_one_group():
    grouped = [f for group in FEATURE_GROUPS.values() for f in group]
    assert sorted(grouped) == sorted(FEATURES)


def test_model_works_without_any_categories():
    shots = prepare_model_a_shots(make_raw_shots())
    xg = XGBoostA(n_trees=5, features=["distance", "angle"]).fit(shots).predict(shots)
    assert len(xg) == len(shots)


def test_women_after_the_test_start_are_not_used():
    men = prepare_model_a_shots(make_raw_shots())
    train, test = men[men["match_id"] < 20], men[men["match_id"] >= 20]
    women = men.assign(gender="female")  # same dates: 20 matches before the test
    used = compare_training_data(train, women, test)["training shots"]
    assert used["Men only"] == 400
    assert used["Men + women"] == 800
    assert used.iloc[-1] == 1000
