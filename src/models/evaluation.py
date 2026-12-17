"""Honest splitting and scoring, shared by all xG models."""

import numpy as np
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


def practice_exams(train: pd.DataFrame, n_exams: int = 4):
    """Split the TRAINING matches into several "learn on old, check on new" rounds.

    Round 1 learns on the oldest part and checks on the next one, round 2 learns
    on both and checks on the third one, and so on. Yields two row masks.
    """
    match_dates = train.groupby("match_id")["match_date"].first().sort_values()
    position = np.linspace(0, len(match_dates), n_exams + 2).astype(int)[1:-1]
    starts = [*match_dates.iloc[position], pd.Timestamp.max]
    for start, end in zip(starts, starts[1:]):
        learn = train["match_date"] < start
        check = (train["match_date"] >= start) & (train["match_date"] < end)
        yield learn, check


def log_loss_gain(shots, old_xg, new_xg, repeats: int = 1000, seed: int = 0):
    """How much lower is the log loss of new_xg, and could it be luck?

    Draws whole matches again and again (bootstrap) and returns the gain with
    the range that contains 95% of the repeats. If the range doesn't include 0,
    luck in the choice of matches is an unlikely explanation.
    """
    goal = shots["is_goal"].to_numpy()

    def loss(xg):
        return -np.log(np.where(goal, xg, 1 - np.asarray(xg)))

    gain = pd.Series(loss(old_xg) - loss(new_xg))
    per_match = gain.groupby(shots["match_id"].to_numpy()).agg(["sum", "size"])
    rng = np.random.default_rng(seed)
    picks = rng.integers(0, len(per_match), (repeats, len(per_match)))
    sums, sizes = per_match["sum"].to_numpy(), per_match["size"].to_numpy()
    repeated = sums[picks].sum(axis=1) / sizes[picks].sum(axis=1)
    low, high = np.percentile(repeated, [2.5, 97.5])
    return {"gain": gain.mean(), "low": low, "high": high}


XG_STEPS = (0, 0.02, 0.04, 0.07, 0.1, 0.15, 0.2, 0.3, 0.4, 0.5, 0.7, 1)


def calibration_table(is_goal, xg, steps=XG_STEPS) -> pd.DataFrame:
    """Group shots by predicted xG and compare with what really happened.

    low/high: where the true goal rate plausibly is (95% Wilson interval).
    """
    shots = pd.DataFrame({"goal": np.asarray(is_goal, float), "xg": np.asarray(xg)})
    groups = shots.groupby(pd.cut(shots["xg"], steps), observed=True)
    table = groups.agg(
        shots=("goal", "size"), predicted=("xg", "mean"), actual=("goal", "mean")
    )
    n, p, z = table["shots"], table["actual"], 1.96
    middle = (p + z**2 / (2 * n)) / (1 + z**2 / n)
    half = z * np.sqrt(p * (1 - p) / n + z**2 / (4 * n**2)) / (1 + z**2 / n)
    return table.assign(low=middle - half, high=middle + half)


def goals_vs_xg(shots: pd.DataFrame, xg, by: str) -> pd.DataFrame:
    """Goals and total xG per group, e.g. for headers or counters.

    luck: how far goals usually land from the xG by chance alone (about 95%),
    if every single xG value were exactly right.
    """
    data = shots.assign(xg=np.asarray(xg), noise=np.asarray(xg) * (1 - np.asarray(xg)))
    table = data.groupby(by).agg(
        shots=("xg", "size"), goals=("is_goal", "sum"), xg=("xg", "sum"),
        noise=("noise", "sum"),
    )  # fmt: skip
    table["luck"] = 1.96 * np.sqrt(table.pop("noise"))
    table["too_far_off"] = (table["goals"] - table["xg"]).abs() > table["luck"]
    return table.sort_values("shots", ascending=False)


def score(is_goal, xg) -> dict:
    """Log loss and Brier: lower is better. AUC: higher is better."""
    return {
        "log_loss": log_loss(is_goal, xg, labels=[False, True]),
        "brier": brier_score_loss(is_goal, xg),
        "auc": roc_auc_score(is_goal, xg),
        "goals": int(sum(is_goal)),
        "sum_xg": float(sum(xg)),
    }
