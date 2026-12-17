import json

import numpy as np
import pandas as pd
import pytest

from src.features.freeze_frame import describe_frame, in_shooting_cone
from src.features.shot_context import add_context_features
from src.models.evaluation import log_loss_gain, practice_exams
from src.models.model_a import FEATURES, LogisticA, XGBoostA, prepare_model_a_shots


def player(x, y, position="Center Back", teammate=False):
    return {"location": [x, y], "teammate": teammate, "position": {"name": position}}


def test_cone_from_the_penalty_spot():
    spot = (108, 40)
    assert in_shooting_cone(spot, (114, 41))
    assert not in_shooting_cone(spot, (114, 45))  # beside the cone
    assert not in_shooting_cone(spot, (104, 40))  # behind the ball


def test_cone_works_from_both_wings():
    assert in_shooting_cone((110, 20), (115, 29))
    assert in_shooting_cone((110, 60), (115, 51))


def test_frame_counts_only_opponents_and_not_the_keeper():
    f = describe_frame(108, 40, [
        player(112, 40), player(114, 40, teammate=True), player(118, 41, "Goalkeeper"),
    ])  # fmt: skip
    assert f["defenders_in_cone"] == 1
    assert f["closest_defender"] == pytest.approx(4)
    assert f["keeper_distance"] == pytest.approx(np.hypot(10, 1))
    assert f["keeper_off_goal"] == pytest.approx(np.hypot(2, 1))
    assert f["keeper_off_centre"] == pytest.approx(1)


def test_frame_without_keeper_or_defenders():
    f = describe_frame(108, 40, [])
    assert f["defenders_in_cone"] == 0 and f["closest_defender"] == 10
    assert np.isnan(f["keeper_distance"])


def make_raw_shots(n_matches=30, per_match=20):
    rng = np.random.default_rng(0)
    n = n_matches * per_match
    x = rng.uniform(95, 119, n)
    frame = json.dumps([player(119, 40, "Goalkeeper"), player(112, 38)])
    dates = pd.date_range("2020-01-01", periods=n_matches)
    return pd.DataFrame({
        "match_id": np.repeat(np.arange(n_matches), per_match),
        "match_date": np.repeat(dates, per_match),
        "gender": "male", "period": 1, "shot_type": "Open Play",
        "play_pattern": "Regular Play", "x": x, "y": rng.uniform(25, 55, n),
        "body_part": rng.choice(["Right Foot", "Left Foot", "Head"], n),
        "technique": "Normal", "first_time": rng.random(n) < 0.3,
        "under_pressure": rng.random(n) < 0.3, "has_assist": True,
        "assist_through_ball": False, "assist_cut_back": False,
        "assist_cross": False, "assist_height": "Ground Pass",
        "freeze_frame": frame, "is_goal": rng.random(n) < (x - 94) / 30,
    })  # fmt: skip


def test_context_names():
    shots = make_raw_shots().head(3)
    shots.loc[0, "shot_type"] = "Free Kick"
    shots.loc[1, "play_pattern"] = "From Counter"
    shots.loc[1, "assist_through_ball"] = True
    shots.loc[2, "has_assist"] = False
    out = add_context_features(shots)
    assert list(out["situation"]) == ["direct free kick", "counter", "open play"]
    assert list(out["assist"]) == ["low pass", "through ball", "none"]
    assert set(out["body"]) <= {"Foot", "Head"}


def test_no_feature_knows_the_result():
    leaks = ("post_", "statsbomb_xg", "is_goal")
    assert not [f for f in FEATURES if f.startswith(leaks)]


def test_practice_exams_always_check_on_newer_matches():
    shots = make_raw_shots()
    exams = list(practice_exams(shots))
    assert len(exams) == 4
    for learn, check in exams:
        assert shots[learn]["match_date"].max() < shots[check]["match_date"].min()
    assert sum(check.sum() for _, check in exams) == len(shots) - exams[0][0].sum()


@pytest.mark.parametrize("model", [LogisticA(), XGBoostA(n_trees=20)])
def test_models_give_probabilities_and_survive_new_values(model):
    raw = make_raw_shots()
    raw.loc[0, "shot_type"] = "Corner"
    raw.loc[1, "shot_type"] = "Penalty"
    raw.loc[1, "is_goal"] = True
    shots = prepare_model_a_shots(raw)
    assert len(shots) == len(raw) - 1  # the corner is gone
    model.fit(shots)
    new = shots.head(5).assign(technique="Backheel", keeper_distance=np.nan)
    xg = model.predict(new)
    assert ((xg > 0) & (xg <= 1)).all()
    assert xg[0] == 1  # the one training penalty went in


def test_gain_is_positive_for_the_better_model():
    shots = make_raw_shots()
    better = np.where(shots["is_goal"], 0.7, 0.2)
    gain = log_loss_gain(shots, np.full(len(shots), 0.4), better)
    assert 0 < gain["low"] < gain["gain"] < gain["high"]
