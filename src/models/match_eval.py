"""Scores for match probabilities, and could a difference be luck?"""

import numpy as np
import pandas as pd


def outcome_1x2(matches: pd.DataFrame) -> np.ndarray:
    """0 = home win, 1 = draw, 2 = away win."""
    return np.select(
        [matches["home_goals"] > matches["away_goals"],
         matches["home_goals"] == matches["away_goals"]], [0, 1], 2,
    )  # fmt: skip


def losses(probabilities: np.ndarray, outcome: np.ndarray) -> np.ndarray:
    """-log(chance given to what happened), one number per match."""
    probabilities = np.asarray(probabilities, float)
    picked = probabilities[np.arange(len(outcome)), outcome]
    return -np.log(np.clip(picked, 1e-12, 1))


def brier(probabilities: np.ndarray, outcome: np.ndarray) -> np.ndarray:
    """Squared distance to the truth, summed over the outcomes, per match."""
    probabilities = np.asarray(probabilities, float)
    truth = np.zeros_like(probabilities)
    truth[np.arange(len(outcome)), outcome] = 1
    return ((probabilities - truth) ** 2).sum(axis=1)


def compare(loss_a, loss_b, groups, repeats=2000, seed=0) -> dict:
    """How much lower is B's average loss than A's? With a 95% luck range.

    groups: matches in the same group (e.g. one matchday) are drawn together.
    """
    gain = pd.Series(np.asarray(loss_a) - np.asarray(loss_b))
    per_group = gain.groupby(np.asarray(groups)).agg(["sum", "size"])
    rng = np.random.default_rng(seed)
    picks = rng.integers(0, len(per_group), (repeats, len(per_group)))
    sums, sizes = per_group["sum"].to_numpy(), per_group["size"].to_numpy()
    repeated = sums[picks].sum(axis=1) / sizes[picks].sum(axis=1)
    low, high = np.percentile(repeated, [2.5, 97.5])
    return {"gain": gain.mean(), "low": low, "high": high}
