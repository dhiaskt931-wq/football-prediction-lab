"""Accuracy tracker: how good were the forecasts, matchday by matchday?

Every finished match is graded against the forecast made BEFORE it:
- "live": a forecast saved by `python -m src.pipeline.forecast` before the match day.
- "saved late": saved on or after the match day, but with data from before it
  (no leak, but not a real forecast in advance).
  A saved forecast whose data includes the match day is never used.
- "reconstructed": no saved forecast (matchdays before the tracker existed),
  so the walk-forward pre-match prediction is used (same model, only earlier data).
Bookmakers (closing odds, margin removed) are only an accuracy benchmark.
"""

import json
from pathlib import Path

import numpy as np
import pandas as pd

from src.models.bookmaker import closing_benchmark
from src.models.match_eval import compare, losses, outcome_1x2
from src.models.match_model import SETTINGS

KEYS = ["league", "season", "home_team", "away_team"]
PROBABILITIES = ["p_home", "p_draw", "p_away", "p_over", "p_btts"]


def live_forecasts(folder: Path, league: str, season: int) -> pd.DataFrame:
    files = sorted(folder.glob(f"{league}_{season}_md*.json"))
    rows = [r for f in files for r in json.loads(f.read_text(encoding="utf8"))]
    if not rows:
        return pd.DataFrame(columns=KEYS + PROBABILITIES + ["predicted_goals", "made_on", "data_until"])
    live = pd.DataFrame(rows).rename(columns={"p_over_2_5": "p_over"})
    live["predicted_goals"] = live["home_xg"] + live["away_xg"]
    return live[KEYS + PROBABILITIES + ["predicted_goals", "made_on", "data_until"]]


def reconstructed(matches, predictions, ratings, model="dixon_coles") -> pd.DataFrame:
    """Walk-forward pre-match predictions from build_predictions / build_ratings."""
    p = predictions[KEYS + [f"{model}_{c}" for c in PROBABILITIES]].rename(columns=lambda c: c.replace(f"{model}_", ""))
    r = ratings[KEYS + ["pred_home_xg", "pred_away_xg"]].dropna()
    r["predicted_goals"] = SETTINGS[model]["scale"] * (r["pred_home_xg"] + r["pred_away_xg"])
    return p.merge(r[KEYS + ["predicted_goals"]], on=KEYS).assign(kind="reconstructed", made_on=None)


def graded_matches(matches, schedule, live, rebuilt, history_seasons=3) -> pd.DataFrame:
    """One row per finished match of the season, with forecast, bookmakers and result.

    "always the average" = rates of the previous `history_seasons` seasons
    (known before the season starts).
    """
    season = int(schedule["season"].iloc[0])
    played = matches[matches["season"] == season].copy()
    played = played.merge(schedule[KEYS + ["matchday"]], on=KEYS, how="left", validate="one_to_one")
    if played["matchday"].isna().any():
        raise ValueError("A played match is not in the schedule")
    live = live.merge(played[KEYS + ["match_date"]], on=KEYS)
    live = live[pd.to_datetime(live["data_until"]) < live["match_date"]]  # never data from the match day
    live["kind"] = np.where(pd.to_datetime(live["made_on"]) < live["match_date"], "live", "saved late")
    live = live.drop(columns=["match_date", "data_until"])
    forecasts = pd.concat([live, rebuilt[~rebuilt.set_index(KEYS).index.isin(live.set_index(KEYS).index)]])
    graded = played.merge(forecasts, on=KEYS, how="inner", validate="one_to_one")
    one = closing_benchmark(graded, "1x2")
    ou = closing_benchmark(graded, "ou")
    graded["book_home"], graded["book_draw"], graded["book_away"] = one["h"], one["d"], one["a"]
    graded["book_over"], graded["book_source"] = ou["over"], one["source"]
    past = matches[matches["season"].between(season - history_seasons, season - 1)]
    out = outcome_1x2(past)
    graded["avg_home"], graded["avg_draw"], graded["avg_away"] = [(out == i).mean() for i in range(3)]
    graded["avg_over"] = (past.home_goals + past.away_goals > 2.5).mean()
    graded["avg_btts"] = ((past.home_goals > 0) & (past.away_goals > 0)).mean()
    graded["real_goals"] = graded["home_goals"] + graded["away_goals"]
    return graded.sort_values(["matchday", "match_date"], ignore_index=True)


def match_losses(g: pd.DataFrame) -> pd.DataFrame:
    """Log loss of every forecast for every match (lower = better)."""
    result = outcome_1x2(g)
    over = (g["real_goals"] > 2.5).to_numpy().astype(int)
    btts = ((g["home_goals"] > 0) & (g["away_goals"] > 0)).to_numpy().astype(int)
    two = lambda p: np.column_stack([1 - np.asarray(p), np.asarray(p)])  # noqa: E731
    out = pd.DataFrame({
        "model_1x2": losses(g[["p_home", "p_draw", "p_away"]], result),
        "book_1x2": losses(g[["book_home", "book_draw", "book_away"]], result),
        "avg_1x2": losses(g[["avg_home", "avg_draw", "avg_away"]], result),
        "model_ou": losses(two(g["p_over"]), over),
        "book_ou": losses(two(g["book_over"]), over),
        "avg_ou": losses(two(g["avg_over"]), over),
        "model_btts": losses(two(g["p_btts"]), btts),
        "avg_btts": losses(two(g["avg_btts"]), btts),
    }, index=g.index)  # fmt: skip
    # did the most likely outcome happen?
    out["model_hit"] = g[["p_home", "p_draw", "p_away"]].to_numpy().argmax(1) == result
    out["book_hit"] = g[["book_home", "book_draw", "book_away"]].to_numpy().argmax(1) == result
    out["model_expected_hits"] = g[["p_home", "p_draw", "p_away"]].max(axis=1)
    return out


def per_matchday(g: pd.DataFrame) -> pd.DataFrame:
    """The table for 'good weeks and bad weeks'."""
    l = match_losses(g).assign(matchday=g["matchday"], kind=g["kind"],
                                predicted_goals=g["predicted_goals"], real_goals=g["real_goals"])  # fmt: skip
    t = l.groupby("matchday").agg(
        matches=("model_1x2", "size"), kind=("kind", lambda k: "/".join(sorted(set(k)))),
        model_1x2=("model_1x2", "mean"), book_1x2=("book_1x2", "mean"),
        model_ou=("model_ou", "mean"), book_ou=("book_ou", "mean"), model_btts=("model_btts", "mean"),
        model_hits=("model_hit", "sum"), expected_hits=("model_expected_hits", "sum"), book_hits=("book_hit", "sum"),
        predicted_goals=("predicted_goals", "mean"), real_goals=("real_goals", "mean"))  # fmt: skip
    t["gap_1x2"] = t["model_1x2"] - t["book_1x2"]  # > 0: bookmakers were better
    return t


def season_summary(g: pd.DataFrame) -> pd.DataFrame:
    """Season so far: model vs bookmakers vs 'always the average', with luck ranges
    (whole matchdays drawn again)."""
    l = match_losses(g)
    groups = g["matchday"].to_numpy()
    rows = []
    for market, rivals in [("1x2", ["book", "avg"]), ("ou", ["book", "avg"]), ("btts", ["avg"])]:
        for rival in rivals:
            c = compare(l[f"{rival}_{market}"], l[f"model_{market}"], groups)
            rows.append({"market": market, "rival": {"book": "bookmakers", "avg": "always the average"}[rival],
                         "model": l[f"model_{market}"].mean(), "rival_loss": l[f"{rival}_{market}"].mean(),
                         "model_better_by": c["gain"], "low": c["low"], "high": c["high"]})  # fmt: skip
    return pd.DataFrame(rows)


def goals_bias_by_source(g: pd.DataFrame) -> dict:
    """goals_bias() for all matches and separately for each xG source part."""
    out = {"all": goals_bias(g)}
    for source, part in g.groupby("xg_part"):
        out[source] = goals_bias(part)
    return out


def goals_bias(g: pd.DataFrame, repeats: int = 2000, seed: int = 0) -> dict:
    """Predicted / real goals per match, with a luck range (matchdays drawn again)."""
    per = g.groupby("matchday").agg(pred=("predicted_goals", "sum"), real=("real_goals", "sum"))
    rng = np.random.default_rng(seed)
    picks = rng.integers(0, len(per), (repeats, len(per)))
    ratio = per["pred"].to_numpy()[picks].sum(1) / per["real"].to_numpy()[picks].sum(1)
    low, high = np.percentile(ratio, [2.5, 97.5])
    return {"matches": len(g), "predicted_per_match": g["predicted_goals"].mean(), "real_per_match": g["real_goals"].mean(),
            "ratio": per["pred"].sum() / per["real"].sum(), "ratio_low": low, "ratio_high": high}  # fmt: skip
