"""Who was in the way? Features from the player positions at the shot."""

from __future__ import annotations

import json
from typing import TYPE_CHECKING

import numpy as np

if TYPE_CHECKING:  # pandas only for the training data, so the API does not need it
    import pandas as pd

from src.features.geometry import GOAL_X, GOAL_Y, HALF_GOAL

FREEZE_FRAME_FEATURES = [
    "defenders_in_cone",
    "closest_defender",
    "keeper_distance",
    "keeper_off_goal",
    "keeper_off_centre",
]
FAR_AWAY = 10  # a defender 10+ yards away doesn't disturb the shot any more


def in_shooting_cone(ball, player) -> bool:
    """Is the player inside the triangle ball - left post - right post?

    Walk around the triangle. If the player is on the same side of all three
    edges, they are inside.
    """
    corners = [ball, (GOAL_X, GOAL_Y - HALF_GOAL), (GOAL_X, GOAL_Y + HALF_GOAL)]
    sides = []
    for (x1, y1), (x2, y2) in zip(corners, corners[1:] + corners[:1]):
        sides.append((x2 - x1) * (player[1] - y1) - (y2 - y1) * (player[0] - x1))
    return all(s >= 0 for s in sides) or all(s <= 0 for s in sides)


def describe_frame(x: float, y: float, players: list[dict]) -> dict:
    ball = (x, y)
    opponents = [p for p in players if not p["teammate"]]
    keepers = [p for p in opponents if p["position"]["name"] == "Goalkeeper"]
    defenders = [p["location"] for p in opponents if p not in keepers]

    features = {
        "defenders_in_cone": sum(in_shooting_cone(ball, d) for d in defenders),
        "closest_defender": min([FAR_AWAY] + [np.hypot(x - d[0], y - d[1]) for d in defenders]),
        # Stay missing if no keeper is visible: the models handle that
        "keeper_distance": np.nan,
        "keeper_off_goal": np.nan,
        "keeper_off_centre": np.nan,
    }  # fmt: skip
    if keepers:
        kx, ky = keepers[0]["location"]
        to_goal = np.array([GOAL_X - x, GOAL_Y - y])
        to_keeper = np.array([kx - x, ky - y])
        length = np.hypot(*to_goal)
        features["keeper_distance"] = np.hypot(*to_keeper)
        features["keeper_off_goal"] = np.hypot(GOAL_X - kx, GOAL_Y - ky)
        # How far the keeper is from the line ball -> goal centre
        if length > 0:
            cross = to_goal[0] * to_keeper[1] - to_goal[1] * to_keeper[0]
            features["keeper_off_centre"] = abs(cross) / length
    return features


def add_freeze_frame_features(shots: pd.DataFrame) -> pd.DataFrame:
    import pandas as pd

    rows = [
        describe_frame(x, y, json.loads(frame)) if isinstance(frame, str) else {}
        for x, y, frame in zip(shots["x"], shots["y"], shots["freeze_frame"])
    ]
    frame = pd.DataFrame(rows, index=shots.index, columns=FREEZE_FRAME_FEATURES)
    return shots.join(frame.astype(float))
