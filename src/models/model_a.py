"""Model A: detailed xG from StatsBomb shots, in two versions to compare."""

from itertools import product

import numpy as np
import pandas as pd
from sklearn.compose import make_column_transformer
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import log_loss
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from xgboost import XGBClassifier

from src.features.freeze_frame import FREEZE_FRAME_FEATURES, add_freeze_frame_features
from src.features.shot_context import (
    CONTEXT_CATEGORIES,
    CONTEXT_FLAGS,
    add_context_features,
)
from src.models import baseline
from src.models.baseline import BaselineXG, is_penalty, prepare_shots
from src.models.evaluation import practice_exams

NUMBERS = baseline.FEATURES + FREEZE_FRAME_FEATURES
FEATURES = NUMBERS + CONTEXT_FLAGS + CONTEXT_CATEGORIES
LEARNING_RATE = 0.05


def prepare_model_a_shots(shots: pd.DataFrame, gender="male") -> pd.DataFrame:
    """Like the baseline, minus direct corners, plus all Model A features."""
    shots = prepare_shots(shots, gender)
    shots = shots[shots["shot_type"] != "Corner"].reset_index(drop=True)
    return add_freeze_frame_features(add_context_features(shots))


def _one_column_per_category():
    # "situation" becomes situation_counter = 0/1, situation_open play = 0/1, ...
    return OneHotEncoder(handle_unknown="ignore", sparse_output=False)


class LogisticA(BaselineXG):
    features = FEATURES

    def make_estimator(self):
        # A missing keeper gets the middle value + an extra "was missing" column
        numbers = make_pipeline(
            SimpleImputer(strategy="median", add_indicator=True), StandardScaler()
        )
        columns = make_column_transformer(
            (numbers, NUMBERS),
            ("passthrough", CONTEXT_FLAGS),
            (_one_column_per_category(), CONTEXT_CATEGORIES),
            verbose_feature_names_out=False,
        )
        return make_pipeline(columns, LogisticRegression(max_iter=2000))


class XGBoostA(BaselineXG):
    # Defaults = the winner of the practice exams in milestone 3
    def __init__(
        self, n_trees=200, max_depth=3, min_child_weight=5, features=FEATURES, seed=0
    ):
        self.features = list(features)
        self.seed = seed
        self.n_trees = n_trees
        self.max_depth = max_depth
        self.min_child_weight = min_child_weight

    def make_estimator(self):
        categories = [f for f in self.features if f in CONTEXT_CATEGORIES]
        columns = make_column_transformer(
            (_one_column_per_category(), categories),
            remainder="passthrough",
            verbose_feature_names_out=False,
        )
        trees = XGBClassifier(
            n_estimators=self.n_trees,
            max_depth=self.max_depth,
            min_child_weight=self.min_child_weight,
            learning_rate=LEARNING_RATE,
            subsample=0.8,  # each tree sees 80% of the shots ...
            colsample_bytree=0.8,  # ... and 80% of the columns: less memorising
            random_state=self.seed,
        )
        return make_pipeline(columns, trees)


def tune_xgboost(
    train: pd.DataFrame,
    depths=(2, 3, 4, 5),
    min_child_weights=(5, 20, 60),
    tree_counts=(100, 200, 300, 400, 600, 800),
) -> pd.DataFrame:
    """Try settings on the practice exams (training matches only).

    Returns the average practice log loss per setting, best first.
    """
    shots = train[~is_penalty(train)]
    rows = []
    for depth, weight in product(depths, min_child_weights):
        for learn, check in practice_exams(shots):
            model = XGBoostA(max(tree_counts), depth, weight).make_estimator()
            model.fit(shots.loc[learn, FEATURES], shots.loc[learn, "is_goal"])
            columns, trees = model[0], model[-1]
            exam = columns.transform(shots.loc[check, FEATURES])
            for n in tree_counts:  # score after the first n trees, no refit
                xg = trees.predict_proba(exam, iteration_range=(0, n))[:, 1]
                loss = log_loss(shots.loc[check, "is_goal"], xg)
                rows.append((depth, weight, n, loss))
    names = ["max_depth", "min_child_weight", "n_trees"]
    results = pd.DataFrame(rows, columns=[*names, "log_loss"])
    return results.groupby(names, as_index=False)["log_loss"].mean().sort_values(
        "log_loss", ignore_index=True
    )  # fmt: skip


def practice_log_loss(model: BaselineXG, train: pd.DataFrame) -> float:
    """Average practice-exam log loss of any of our models, without penalties."""
    losses = []
    for learn, check in practice_exams(train):
        exam = train[check & ~is_penalty(train)]
        xg = model.fit(train[learn]).predict(exam)
        losses.append(log_loss(exam["is_goal"], xg))
    return float(np.mean(losses))
