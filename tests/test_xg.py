import json

import numpy as np
import pytest

from src.models.explain import shap_pushes
from src.models.export import export_models
from src.models.model_a import XGBoostA, prepare_model_a_shots
from src.models.xg import xg
from tests.test_model_a import make_raw_shots

KEEPER = {"x": 119, "y": 40, "keeper": True}


@pytest.fixture(scope="module")
def exported(tmp_path_factory):
    raw = make_raw_shots()
    raw.loc[:3, "shot_type"] = "Penalty"
    raw.loc[:3, "is_goal"] = [True, True, True, False]
    raw.loc[4:200, "assist_cross"] = True
    shots = prepare_model_a_shots(raw)
    folder = tmp_path_factory.mktemp("export")
    return shots, export_models(shots, folder), folder


def as_input(row, with_players):
    shot = {k: row[k] for k in ["x", "y", "body", "technique", "situation", "assist",
                                "first_time", "under_pressure"]}  # fmt: skip
    if with_players:
        shot["players"] = [
            {"x": p["location"][0], "y": p["location"][1], "teammate": p["teammate"],
             "keeper": p["position"]["name"] == "Goalkeeper"}
            for p in json.loads(row["freeze_frame"])
        ]  # fmt: skip
    return shot


@pytest.mark.parametrize("name", ["full", "simple"])
def test_export_gives_the_same_numbers_as_the_original(exported, name):
    shots, models, folder = exported
    some = shots.iloc[[10, 50, 250, 400, 599]]
    expected = models[name].predict(some)
    results = [xg(as_input(r, name == "full"), folder) for _, r in some.iterrows()]
    assert [r["model"] for r in results] == [name] * 5
    assert [r["xg"] for r in results] == pytest.approx(expected, abs=1e-6)


def test_penalty_is_the_fixed_value(exported):
    *_, folder = exported
    assert xg({"x": 108, "y": 40, "penalty": True}, folder)["xg"] == 0.75


@pytest.mark.parametrize(
    "shot",
    [
        {"x": 130, "y": 40},
        {"x": 108, "y": 40, "body": "Knee"},
        {"x": 108, "y": 40, "bodypart": "Head"},  # typo in the name
        {"x": 108, "y": 40, "players": [{"x": 112, "y": 40}]},  # no keeper
    ],
)
def test_wrong_input_gives_an_error_instead_of_a_wrong_number(exported, shot):
    *_, folder = exported
    with pytest.raises(ValueError):
        xg(shot, folder)


def test_shap_start_plus_pushes_is_the_xg():
    shots = prepare_model_a_shots(make_raw_shots())
    model = XGBoostA(n_trees=20).fit(shots)
    pushes, start = shap_pushes(model, shots)
    log_odds = start + pushes.sum(axis=1)
    from_shap = (1 / (1 + np.exp(-log_odds))).to_numpy()
    assert from_shap == pytest.approx(model.predict(shots), abs=1e-4)
