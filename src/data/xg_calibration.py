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


def bootstrap_factors(pairs: pd.DataFrame, repeats: int = 4000, seed: int = 0) -> np.ndarray:
    """The factor, recomputed with the shared matches drawn again (whole matches)."""
    per_match = pairs.groupby("source_match_id_old")[["xg_old", "xg_new"]].sum().to_numpy()
    rng = np.random.default_rng(seed)
    picks = rng.integers(0, len(per_match), (repeats, len(per_match)))
    return per_match[picks, 0].sum(1) / per_match[picks, 1].sum(1)


def factor_range(pairs: pd.DataFrame, repeats: int = 4000, seed: int = 0):
    """95% luck range of the factor."""
    return tuple(np.percentile(bootstrap_factors(pairs, repeats, seed), [2.5, 97.5]))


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
        "factor_se": float(bootstrap_factors(pairs).std()),
    }


def history_ratio(team_xg: pd.DataFrame, old: str, season: int, seasons: int = 5) -> tuple[float, float]:
    """The old source's xG per goal in the last `seasons` seasons: (average, spread).

    Per season: sum of xG / sum of goals. The spread between seasons says how
    much this ratio moves from one season to the next by itself.
    """
    rows = team_xg[(team_xg["source"] == old) & team_xg["season"].between(season - seasons, season - 1)]
    per_season = rows.groupby("season")[["xg", "goals"]].sum()
    ratios = per_season["xg"] / per_season["goals"]
    return float(ratios.mean()), float(ratios.std())


def combine(paired, paired_se, ratio_old, ratio_old_sd, xg_new, goals) -> dict:
    """Two estimates of the factor, weighted by precision (1 / variance).

    1. paired: old / new xG on the shared matches.
    2. goals: the old source's usual xG per goal divided by the new source's
       xG per goal so far. Uncertain because goals are random (relative error
       about 1 / sqrt(goals), Poisson) and because xG per goal moves between
       seasons (ratio_old_sd).
    """
    out = {"paired": paired, "paired_se": paired_se}
    if goals <= 0 or not (np.isfinite(ratio_old) and np.isfinite(ratio_old_sd)):  # no goals or no history yet
        return out | {"goals_based": np.nan, "goals_based_se": np.nan, "weight_paired": 1.0, "factor": paired}
    goals_based = ratio_old / (xg_new / goals)
    goals_se = goals_based * np.sqrt(1 / goals + (ratio_old_sd / ratio_old) ** 2)
    w1, w2 = 1 / paired_se**2, 1 / goals_se**2
    return out | {"goals_based": goals_based, "goals_based_se": goals_se,
                  "weight_paired": w1 / (w1 + w2), "factor": (w1 * paired + w2 * goals_based) / (w1 + w2)}  # fmt: skip


def factor_schedule(team_xg: pd.DataFrame, old: str, new: str, info: dict, days) -> pd.DataFrame:
    """The combined factor for each day, from matches on EARLIER days only."""
    season = int(info["season"])
    ratio_old, ratio_old_sd = history_ratio(team_xg, old, season)
    rows = team_xg[(team_xg["source"] == new) & (team_xg["season"] == season)]
    out = []
    for day in days:
        before = rows[rows["match_date"] < day]
        c = combine(info["factor"], info["factor_se"], ratio_old, ratio_old_sd, before["xg"].sum(), before["goals"].sum())
        out.append({"day": day, "matches_before": len(before) // 2, "goals_before": int(before["goals"].sum()),
                    "old_xg_per_goal": ratio_old, **c})  # fmt: skip
    return pd.DataFrame(out)


def add_scaled(team_xg: pd.DataFrame, old: str, new: str) -> tuple[pd.DataFrame, dict, pd.DataFrame]:
    """Add the new source, scaled, as its own source f"{new}_scaled".

    Only rows from the last shared day on, and only for matches the old source
    does not have. Each row is scaled with the factor known before its match day
    (both kinds of evidence, see combine()). A row is used by the ratings only
    after its day, so nothing from the future leaks in.
    Returns (table, summary of the shared matches, factor per match day).
    """
    pairs = pair(team_xg, old, new)
    info = summary(pairs) | {"season": int(pairs["season"].iloc[0])}
    last = pairs["match_date_old"].max()
    rows = team_xg[(team_xg["source"] == new) & (team_xg["match_date"] >= last)]
    has_old = pd.MultiIndex.from_frame(team_xg.loc[team_xg["source"] == old, KEYS])
    rows = rows[~pd.MultiIndex.from_frame(rows[KEYS]).isin(has_old)].copy()
    schedule = factor_schedule(team_xg, old, new, info, sorted(rows["match_date"].unique()))
    rows["xg"] *= rows["match_date"].map(schedule.set_index("day")["factor"])
    rows["source"] = f"{new}_scaled"
    info["latest_factor"] = float(schedule["factor"].iloc[-1]) if len(schedule) else info["factor"]
    return pd.concat([team_xg, rows], ignore_index=True), info, schedule


def pick(team_xg: pd.DataFrame, sources: list[str]) -> pd.DataFrame:
    """For every team and match, the row of the first source that has it.

    The `source` column stays, so every row still says where it came from.
    """
    rows = team_xg[team_xg["source"].isin(sources)].copy()
    rows["priority"] = rows["source"].map({s: i for i, s in enumerate(sources)})
    rows = rows.sort_values("priority").drop_duplicates(KEYS).drop(columns="priority")
    return rows.sort_values("match_date", kind="stable")
