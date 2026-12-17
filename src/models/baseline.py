"""Baseline xG: logistic regression on distance + angle only."""

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from src.data.statsbomb import drop_shootouts
from src.features.geometry import add_geometry

FEATURES = ["distance", "angle"]


def prepare_shots(shots: pd.DataFrame, gender: str | None = "male") -> pd.DataFrame:
    """Shots for training/testing: no shoot-outs, men only, distance + angle.

    gender=None keeps everyone (for the men vs men+women test in milestone 5).
    """
    shots = drop_shootouts(shots)
    if gender is not None:
        shots = shots[shots["gender"] == gender].reset_index(drop=True)
    return add_geometry(shots)


def is_penalty(shots: pd.DataFrame) -> pd.Series:
    return shots["shot_type"] == "Penalty"


class BaselineXG:
    """Penalties get one fixed value, all other shots go through the model."""

    features = FEATURES

    def make_estimator(self):
        # Scaling puts both features on the same scale, so their weights compare
        return make_pipeline(StandardScaler(), LogisticRegression())

    def fit(self, train: pd.DataFrame) -> "BaselineXG":
        penalty = is_penalty(train)
        self.penalty_xg_ = train.loc[penalty, "is_goal"].mean()
        self.model_ = self.make_estimator()
        self.model_.fit(
            train.loc[~penalty, self.features], train.loc[~penalty, "is_goal"]
        )
        return self

    def predict(self, shots: pd.DataFrame) -> np.ndarray:
        xg = self.model_.predict_proba(shots[self.features])[:, 1]
        return np.where(is_penalty(shots), self.penalty_xg_, xg)
