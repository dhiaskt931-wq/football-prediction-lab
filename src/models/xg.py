"""xg(shot): the finished Model A as one function, e.g. for the dashboard.

    from src.models.xg import xg
    xg({"x": 108, "y": 40, "body": "Head", "assist": "cross"})

This file only needs numpy + xgboost and the files in exports/xg_model_a/.
"""

import json
from functools import lru_cache
from pathlib import Path

import numpy as np
import xgboost

from src.features.freeze_frame import describe_frame
from src.features.geometry import shot_angle, shot_distance

EXPORT_DIR = Path(__file__).resolve().parents[2] / "exports" / "xg_model_a"
DEFAULTS = {
    "body": "Foot",
    "technique": "Normal",
    "situation": "open play",
    "assist": "none",
    "first_time": False,
    "under_pressure": False,
}


@lru_cache
def load_export(folder: Path = EXPORT_DIR):
    info = json.loads((folder / "info.json").read_text(encoding="utf8"))
    models = {}
    for name in ("full", "simple"):
        models[name] = xgboost.Booster(model_file=folder / f"{name}.json")
    return info, models


def _check(shot: dict, info: dict) -> None:
    known = {"x", "y", "players", "penalty", *DEFAULTS}
    if unknown := set(shot) - known:
        raise ValueError(f"Unknown input: {sorted(unknown)}. Known: {sorted(known)}")
    if not (0 <= shot["x"] <= 120 and 0 <= shot["y"] <= 80):
        raise ValueError("x must be 0 to 120 and y 0 to 80 (the goal is at 120, 40)")
    for name, allowed in info["categories"].items():
        if name in shot and shot[name] not in allowed:
            raise ValueError(f"{name} must be one of {allowed}")


def _to_statsbomb(player: dict) -> dict:
    """{"x", "y", "teammate", "keeper"} -> the format of the freeze frames."""
    position = "Goalkeeper" if player.get("keeper") else "Outfield"
    return {
        "location": [player["x"], player["y"]],
        "teammate": player.get("teammate", False),
        "position": {"name": position},
    }


def to_row(features: dict, columns: list[str]) -> np.ndarray:
    """Feature values in the column order of the model (categories as 0/1)."""
    row = []
    for column in columns:
        if column in features:
            row.append(float(features[column]))
        else:  # e.g. "assist_through ball"
            row.append(float(any(column == f"{k}_{v}" for k, v in features.items())))
    return np.array([row], dtype=np.float32)


def xg(shot: dict, folder: Path = EXPORT_DIR) -> dict:
    """xG of one shot, with the reasons sorted by size.

    Needed: x, y on StatsBomb's 120 x 80 pitch, attacking towards x = 120.
    Optional: body, technique, situation, assist, first_time, under_pressure,
    penalty, and players = [{"x", "y", "teammate", "keeper"}, ...].
    With players (incl. the opposing keeper) the full model is used, without
    them the simple one.

    "push" is on the log-odds scale: above 0 raises the xG, below 0 lowers it.
    "start" is the model's starting point on the same scale: start + all pushes
    = log-odds of the xG, so xg = 1 / (1 + exp(-(start + sum of pushes))).
    """
    info, models = load_export(folder)
    _check(shot, info)
    if shot.get("penalty"):
        return {"xg": info["penalty_xg"], "model": "penalty", "reasons": [], "start": None}

    features = {name: shot.get(name, default) for name, default in DEFAULTS.items()}
    features["distance"] = float(shot_distance(shot["x"], shot["y"]))
    features["angle"] = float(shot_angle(shot["x"], shot["y"]))
    name = "simple"
    if players := shot.get("players"):
        if not any(p.get("keeper") and not p.get("teammate") for p in players):
            raise ValueError("players must include the opposing keeper (keeper=True)")
        frame = [_to_statsbomb(p) for p in players]
        features |= describe_frame(shot["x"], shot["y"], frame)
        name = "full"

    columns = info["columns"][name]
    data = xgboost.DMatrix(to_row(features, columns), feature_names=columns)
    contributions = models[name].predict(data, pred_contribs=True)[0]
    pushes, start = contributions[:-1], float(contributions[-1])  # last = start
    reasons = []
    for feature, value in features.items():
        owned = [c == feature or c.startswith(feature + "_") for c in columns]
        if any(owned):
            push = float(pushes[owned].sum())
            reasons.append({"feature": feature, "value": value, "push": push})
    reasons.sort(key=lambda r: -abs(r["push"]))
    return {
        "xg": float(models[name].predict(data)[0]),
        "model": name,
        "reasons": reasons,
        "start": start,
    }
