"""Honest splitting and scoring, shared by all xG models."""

import pandas as pd
from sklearn.metrics import brier_score_loss, log_loss, roc_auc_score


def split_by_time(shots: pd.DataFrame, test_fraction: float = 0.2):
    """Oldest matches for training, newest for testing.

    We cut at a DATE, so a match is never split, and every training match was
    played before every test match.
    """
    match_dates = shots.groupby("match_id")["match_date"].first().sort_values()
    cutoff = match_dates.iloc[int(len(match_dates) * (1 - test_fraction))]
    train = shots[shots["match_date"] < cutoff].reset_index(drop=True)
    test = shots[shots["match_date"] >= cutoff].reset_index(drop=True)
    return train, test


def score(is_goal, xg) -> dict:
    """Log loss and Brier: lower is better. AUC: higher is better."""
    return {
        "log_loss": log_loss(is_goal, xg, labels=[False, True]),
        "brier": brier_score_loss(is_goal, xg),
        "auc": roc_auc_score(is_goal, xg),
        "goals": int(sum(is_goal)),
        "sum_xg": float(sum(xg)),
    }
