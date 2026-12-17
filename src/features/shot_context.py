"""How was the shot hit, and how did the chance come about?"""

import numpy as np
import pandas as pd

CONTEXT_CATEGORIES = ["body", "technique", "situation", "assist"]
CONTEXT_FLAGS = ["first_time", "under_pressure"]


def add_context_features(shots: pd.DataFrame) -> pd.DataFrame:
    """In np.select the first condition that is true wins."""
    body = shots["body_part"].replace({"Right Foot": "Foot", "Left Foot": "Foot"})
    situation = np.select(
        [
            shots["shot_type"] == "Free Kick",
            shots["play_pattern"] == "From Counter",
            shots["play_pattern"] == "From Corner",
            shots["play_pattern"] == "From Free Kick",
        ],
        ["direct free kick", "counter", "after corner", "after free kick"],
        default="open play",
    )
    assist = np.select(
        [
            ~shots["has_assist"],
            shots["assist_through_ball"],
            shots["assist_cut_back"],
            shots["assist_cross"],
            shots["assist_height"] == "High Pass",
        ],
        ["none", "through ball", "cut-back", "cross", "high pass"],
        default="low pass",
    )
    return shots.assign(body=body, situation=situation, assist=assist)
