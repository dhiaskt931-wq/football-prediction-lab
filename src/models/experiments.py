"""Milestone 5 experiments: which features and which shots help Model A?"""

import numpy as np
import pandas as pd

from src.features.freeze_frame import FREEZE_FRAME_FEATURES
from src.models.baseline import FEATURES as LOCATION
from src.models.evaluation import log_loss_gain
from src.models.model_a import FEATURES, XGBoostA

FEATURE_GROUPS = {
    "Location": LOCATION,
    "Shot type": ["body", "technique", "first_time"],
    "Build-up": ["situation", "assist"],
    "Pressure": ["under_pressure"],
    "Freeze frame": FREEZE_FRAME_FEATURES,
}
SEEDS = range(5)


def average_xg(train, test, features=FEATURES) -> np.ndarray:
    """Average of 5 models that differ only in their random seed.

    XGBoost picks shots and columns at random. Averaging makes sure we compare
    features, not lucky seeds.
    """
    return np.mean(
        [XGBoostA(features=features, seed=s).fit(train).predict(test) for s in SEEDS],
        axis=0,
    )


def add_groups(train, test) -> pd.DataFrame:
    """Start with the location and add one group after the other."""
    rows, features, previous = [], [], None
    for name, group in FEATURE_GROUPS.items():
        features = features + group
        xg = average_xg(train, test, features)
        loss = -np.log(np.where(test["is_goal"], xg, 1 - xg)).mean()
        gain = {} if previous is None else log_loss_gain(test, previous, xg)
        rows.append({"step": name, "log_loss": loss, **gain})
        previous = xg
    return pd.DataFrame(rows).set_index("step")


def remove_groups(train, test) -> pd.DataFrame:
    """Take one group away from the full model: how much worse does it get?"""
    full = average_xg(train, test)
    rows = []
    for name, group in FEATURE_GROUPS.items():
        rest = [f for f in FEATURES if f not in group]
        worse = log_loss_gain(test, average_xg(train, test, rest), full)
        rows.append({"without": name, **worse})
    return pd.DataFrame(rows).set_index("without")


def compare_training_data(men_train, women, men_test) -> pd.DataFrame:
    """Men only vs men + women, always tested on men's matches.

    Only women's matches before the first test match may be used. The "ALL"
    row breaks that rule on purpose and is for information only.
    """
    earlier = women[women["match_date"] < men_test["match_date"].min()]

    def flagged(*parts):
        both = pd.concat(parts, ignore_index=True)
        return both.assign(is_female=both["gender"] == "female")

    test = flagged(men_test)
    versions = {
        "Men only": (flagged(men_train), FEATURES),
        "Men + women": (flagged(men_train, earlier), FEATURES),
        "Men + women, gender as feature": (
            flagged(men_train, earlier),
            [*FEATURES, "is_female"],
        ),
        "Extra: men + ALL women (breaks the time rule)": (
            flagged(men_train, women),
            FEATURES,
        ),
    }
    rows, men_only = [], None
    for name, (train, features) in versions.items():
        xg = average_xg(train, test, features)
        men_only = xg if men_only is None else men_only
        loss = -np.log(np.where(test["is_goal"], xg, 1 - xg)).mean()
        rows.append({"trained on": name, "training shots": len(train),
                     "log_loss": loss, **log_loss_gain(test, men_only, xg)})  # fmt: skip
    return pd.DataFrame(rows).set_index("trained on")
