"""Use a new xG source next to an old one, without making the ratings jump.

The plan from CLAUDE.md: compare both sources on matches they both have,
then scale the new source so its average level matches the old one.
The factor is learned only on the shared matches and only used for LATER
matches, so nothing from the future leaks in.
"""

import numpy as np
import pandas as pd

KEYS = ["league", "season", "team", "opponent", "is_home"]


def pair(team_xg: pd.DataFrame, old: str, new: str) -> pd.DataFrame:
    """One row per team and match that both sources have."""
    a = team_xg[team_xg["source"] == old]
    b = team_xg[team_xg["source"] == new]
    return a.merge(b, on=KEYS, suffixes=("_old", "_new"), validate="one_to_one")


def scale_factor(pairs: pd.DataFrame) -> float:
    """How much the new source must be multiplied by: sum(old) / sum(new)."""
    return float(pairs["xg_old"].sum() / pairs["xg_new"].sum())


def factor_range(pairs: pd.DataFrame, repeats: int = 4000, seed: int = 0):
    """95% luck range of the factor: whole matches drawn again."""
    per_match = pairs.groupby("source_match_id_old")[["xg_old", "xg_new"]].sum().to_numpy()
    rng = np.random.default_rng(seed)
    picks = rng.integers(0, len(per_match), (repeats, len(per_match)))
    factors = per_match[picks, 0].sum(1) / per_match[picks, 1].sum(1)
    return tuple(np.percentile(factors, [2.5, 97.5]))


def summary(pairs: pd.DataFrame) -> dict:
    factor = scale_factor(pairs)
    low, high = factor_range(pairs)
    return {
        "shared_matches": pairs["source_match_id_old"].nunique(),
        "first_date": str(pairs["match_date_old"].min().date()),
        "last_date": str(pairs["match_date_old"].max().date()),
        "same_goals": bool((pairs["goals_old"] == pairs["goals_new"]).all()),
        "correlation": float(pairs["xg_old"].corr(pairs["xg_new"])),
        "mean_old": float(pairs["xg_old"].mean()),
        "mean_new": float(pairs["xg_new"].mean()),
        "spread_old": float(pairs["xg_old"].std()),
        "spread_new": float(pairs["xg_new"].std()),
        "spread_new_scaled": float((factor * pairs["xg_new"]).std()),
        "factor": factor,
        "factor_low": float(low),
        "factor_high": float(high),
    }


def add_scaled(team_xg: pd.DataFrame, old: str, new: str) -> tuple[pd.DataFrame, dict]:
    """Add the new source, scaled, as its own source f"{new}_scaled".

    Only rows from the last shared day on, and only for matches the old source
    does not have. The factor is known at the end of that day, and ratings only
    use a match from the next day on, so nothing from the future leaks in.
    """
    pairs = pair(team_xg, old, new)
    info = summary(pairs)
    last = pairs["match_date_old"].max()
    rows = team_xg[(team_xg["source"] == new) & (team_xg["match_date"] >= last)]
    has_old = pd.MultiIndex.from_frame(team_xg.loc[team_xg["source"] == old, KEYS])
    rows = rows[~pd.MultiIndex.from_frame(rows[KEYS]).isin(has_old)].copy()
    rows["xg"] *= info["factor"]
    rows["source"] = f"{new}_scaled"
    return pd.concat([team_xg, rows], ignore_index=True), info


def pick(team_xg: pd.DataFrame, sources: list[str]) -> pd.DataFrame:
    """For every team and match, the row of the first source that has it.

    The `source` column stays, so every row still says where it came from.
    """
    rows = team_xg[team_xg["source"].isin(sources)].copy()
    rows["priority"] = rows["source"].map({s: i for i, s in enumerate(sources)})
    rows = rows.sort_values("priority").drop_duplicates(KEYS).drop(columns="priority")
    return rows.sort_values("match_date", kind="stable")
