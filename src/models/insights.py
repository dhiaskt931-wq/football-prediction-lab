"""Team insights: luck (points vs expected points), form, ratings over time,
and what happens after a coach change.
"""

import numpy as np
import pandas as pd
from scipy.stats import poisson

from src.config import XG_SOURCES
from src.data.xg_calibration import pick
from src.models.xg_ratings import ratings_on

GOALS = np.arange(13)


def expected_points(xg_for, xg_against) -> np.ndarray:
    """Points a team would get on average if both teams' xG turned into goals
    by chance (two independent Poisson counts): 3 x P(win) + 1 x P(draw)."""
    out = []
    for a, b in zip(np.atleast_1d(xg_for), np.atleast_1d(xg_against)):
        table = np.outer(poisson.pmf(GOALS, a), poisson.pmf(GOALS, b))
        out.append(3 * np.tril(table, -1).sum() + np.trace(table))
    return np.array(out)


def team_matches(team_xg: pd.DataFrame, sources=XG_SOURCES) -> pd.DataFrame:
    """One row per team and match: goals, xG, both for and against, points."""
    rows = pick(team_xg, sources)
    other = rows[["league", "season", "team", "opponent", "is_home", "goals", "xg"]].rename(
        columns={"team": "opponent", "opponent": "team", "goals": "conceded", "xg": "xg_against"})
    other["is_home"] = ~other["is_home"]
    long = rows.merge(other, on=["league", "season", "team", "opponent", "is_home"], validate="one_to_one")
    long["points"] = np.select([long.goals > long.conceded, long.goals == long.conceded], [3, 1], 0)
    long["xpoints"] = expected_points(long["xg"], long["xg_against"])
    long["xg_diff"] = long["xg"] - long["xg_against"]
    long = long.sort_values(["season", "team", "match_date"], ignore_index=True)
    long["match_no"] = long.groupby(["season", "team"]).cumcount() + 1
    return long


def luck_table(long: pd.DataFrame, season: int) -> pd.DataFrame:
    """Real points vs expected points. Positive difference = more points than chances."""
    t = long[long["season"] == season].groupby("team").agg(
        matches=("points", "size"), points=("points", "sum"), xpoints=("xpoints", "sum"),
        goals=("goals", "sum"), xg=("xg", "sum"), conceded=("conceded", "sum"),
        xg_against=("xg_against", "sum"))  # fmt: skip
    t["difference"] = t["points"] - t["xpoints"]
    t["table_rank"] = t["points"].rank(ascending=False, method="min").astype(int)
    t["xg_table_rank"] = t["xpoints"].rank(ascending=False, method="min").astype(int)
    return t.sort_values("difference", ascending=False)


def half_season_check(long: pd.DataFrame, seasons) -> pd.DataFrame:
    """Which first-half number predicts the second half's points best?

    For every team and season: matches 1-17 vs matches 18-34.
    """
    rows = []
    for (season, team), g in long[long["season"].isin(seasons)].groupby(["season", "team"]):
        first, second = g[g["match_no"] <= 17], g[g["match_no"] > 17]
        if len(first) == 17 and len(second) == 17:
            rows.append({"season": season, "team": team,
                         "points_first": first.points.mean(), "xpoints_first": first.xpoints.mean(),
                         "xg_diff_first": first.xg_diff.mean(), "points_second": second.points.mean()})  # fmt: skip
    return pd.DataFrame(rows)


def form(long: pd.DataFrame, season: int, last: int = 5) -> pd.DataFrame:
    """xG difference per match: last `last` matches vs the whole season."""
    this = long[long["season"] == season]
    recent = this.groupby("team").tail(last).groupby("team")["xg_diff"].mean()
    whole = this.groupby("team")["xg_diff"].mean()
    out = pd.DataFrame({"season_xg_diff": whole, f"last_{last}_xg_diff": recent})
    out["change"] = out[f"last_{last}_xg_diff"] - out["season_xg_diff"]
    return out.sort_values("change", ascending=False)


def rating_history(matches, team_xg, end_of_seasons, days, teams) -> pd.DataFrame:
    """Attack and defence of `teams` on each day, compared with their average.

    In % of xG: attack +20% = creates 20% more than the average team,
    defence +20% = allows 20% less (shown so that up is always good).
    """
    rows = []
    for day in days:
        r, _, _ = ratings_on(matches, team_xg, day, end_of_seasons, source=XG_SOURCES)
        r = r.reindex(teams)
        r = r - r.mean()
        for team, v in r.iterrows():
            rows.append({"day": day, "team": team, "attack": np.exp(v.attack) - 1,
                         "defence": 1 - np.exp(-v.defence)})  # fmt: skip
    return pd.DataFrame(rows)


# ---------- coach changes ----------

def windows(long: pd.DataFrame, window: int, min_matches: int, events: pd.DataFrame):
    """Before/after averages around every coach change AND every possible
    'no change' moment (the controls).

    A moment = between two matches of a team. 'before' = the last `window`
    matches, 'after' = the next `window` matches of the same season.
    Controls: moments with no coach change from `window` matches before to
    `window` matches after.
    """
    changed, controls = [], []
    for (season, team), g in long.groupby(["season", "team"]):
        g = g.reset_index(drop=True)
        dates = g["match_date"]
        team_events = events[(events["season"] == season) & (events["team"] == team)]
        event_positions = [int((dates < d).sum()) for d in team_events["left_on"]]
        for pos in range(min_matches, len(g) - min_matches + 1):
            before = g.iloc[max(0, pos - window):pos]
            after = g.iloc[pos:pos + window]
            row = {"season": season, "team": team, "position": pos,
                   "date": dates.iloc[pos - 1], "n_before": len(before), "n_after": len(after),
                   "points_before": before.points.mean(), "points_after": after.points.mean(),
                   "xg_diff_before": before.xg_diff.mean(), "xg_diff_after": after.xg_diff.mean()}  # fmt: skip
            if pos in event_positions:
                changed.append(row)
            elif all(abs(pos - e) > window for e in event_positions):
                controls.append(row)
    return pd.DataFrame(changed), pd.DataFrame(controls)


def matched_controls(changed, controls, k: int = 10) -> pd.DataFrame:
    """For every coach change: the k moments most like it before the change
    (same points and xG difference over the last matches), from other teams.

    Returns one row per change with the controls' average before/after.
    """
    features = ["points_before", "xg_diff_before"]
    scale = controls[features].std()
    out = []
    for _, c in changed.iterrows():
        pool = controls[(controls["team"] != c["team"]) | (controls["season"] != c["season"])]
        target = c[features].astype(float)
        distance = (((pool[features] - target) / scale) ** 2).sum(axis=1)
        nearest = pool.loc[distance.nsmallest(k).index]
        out.append({f"control_{col}": nearest[col].mean()
                    for col in ["points_before", "points_after", "xg_diff_before", "xg_diff_after"]})  # fmt: skip
    return pd.concat([changed.reset_index(drop=True), pd.DataFrame(out)], axis=1)


def coach_effect(table: pd.DataFrame, repeats: int = 4000, seed: int = 0) -> pd.DataFrame:
    """Improvement after a change, the controls' improvement, and the difference
    (the part a new coach could explain), with 95% luck ranges (changes drawn again)."""
    rng = np.random.default_rng(seed)
    picks = rng.integers(0, len(table), (repeats, len(table)))
    rows = {}
    for measure in ["points", "xg_diff"]:
        change = table[f"{measure}_after"] - table[f"{measure}_before"]
        control = table[f"control_{measure}_after"] - table[f"control_{measure}_before"]
        for name, values in [("teams with a new coach", change), ("similar teams, same coach", control),
                             ("difference (coach effect)", change - control)]:  # fmt: skip
            v = values.to_numpy()
            low, high = np.percentile(v[picks].mean(axis=1), [2.5, 97.5])
            rows[(measure, name)] = {"improvement": v.mean(), "low": low, "high": high}
    return pd.DataFrame(rows).T
