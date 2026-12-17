"""Paper-betting backtest: expected value rule, flat stakes, CLV, drawdown.

No real money: this only measures what WOULD have happened.
Bets are decided with pre-closing ("opening") odds and the model's chances.
Closing odds are only used afterwards, to measure closing line value (CLV).
"""

import numpy as np
import pandas as pd

from src.models.bookmaker import closing_benchmark

# outcome -> (model column, how to compute it)
OUTCOMES = {
    "1x2": {"h": "p_home", "d": "p_draw", "a": "p_away"},
    "ou": {"over": "p_over", "under": None},  # under = 1 - over
}


def chance(probabilities: pd.DataFrame, market: str, outcome: str) -> pd.Series:
    column = OUTCOMES[market][outcome]
    return probabilities[column] if column else 1 - probabilities["p_over"]


def happened(matches: pd.DataFrame, outcome: str) -> pd.Series:
    hg, ag = matches["home_goals"], matches["away_goals"]
    return {"h": hg > ag, "d": hg == ag, "a": hg < ag,
            "over": hg + ag > 2.5, "under": hg + ag < 2.5}[outcome]  # fmt: skip


def find_bets(matches, probabilities, market, odds_prefix, threshold) -> pd.DataFrame:
    """One bet per match and market at most: the outcome with the highest EV.

    EV = chance x odds - 1. Bet only if EV >= threshold (0.05 = 5%).
    """
    closing = closing_benchmark(matches, market)
    rows = []
    for outcome in OUTCOMES[market]:
        p = chance(probabilities, market, outcome)
        odds = matches[f"{odds_prefix}_{outcome}"].where(lambda o: o > 1.0)
        rows.append(pd.DataFrame({
            "match": matches.index, "match_date": matches["match_date"],
            "home_team": matches["home_team"], "away_team": matches["away_team"],
            "market": market, "outcome": outcome, "chance": p, "odds": odds,
            "ev": p * odds - 1, "won": happened(matches, outcome),
            "closing_chance": closing[outcome], "closing_source": closing["source"],
        }))  # fmt: skip
    every = pd.concat(rows, ignore_index=True).dropna(subset=["odds", "chance"])
    best = every.loc[every.groupby("match")["ev"].idxmax()]
    bets = best[best["ev"] >= threshold].copy()
    bets["profit"] = np.where(bets["won"], bets["odds"] - 1, -1.0)
    # CLV: how good were our odds compared with the fair closing price?
    # +3% = we got 3% more than the closing line says the bet was worth
    bets["clv"] = bets["odds"] * bets["closing_chance"] - 1
    return bets.sort_values("match_date", ignore_index=True)


def max_drawdown(profits) -> float:
    """Largest drop from a high point of the running profit, in units."""
    running = np.cumsum(profits)
    peak = np.maximum.accumulate(np.concatenate([[0.0], running]))[1:]
    return float((peak - running).max()) if len(running) else 0.0


def longest_losing_run(won) -> int:
    longest = current = 0
    for w in won:
        current = 0 if w else current + 1
        longest = max(longest, current)
    return longest


def summary(bets: pd.DataFrame, repeats: int = 2000, seed: int = 0) -> dict:
    """ROI with a 95% luck range (whole weeks drawn again), CLV, drawdown."""
    if bets.empty:
        return {"bets": 0}
    week = bets["match_date"].dt.to_period("W").astype(str)
    per_week = bets.groupby(week).agg(profit=("profit", "sum"), n=("profit", "size"))
    rng = np.random.default_rng(seed)
    picks = rng.integers(0, len(per_week), (repeats, len(per_week)))
    roi = per_week["profit"].to_numpy()[picks].sum(1) / per_week["n"].to_numpy()[picks].sum(1)
    low, high = np.percentile(roi, [2.5, 97.5])
    return {
        "bets": len(bets),
        "profit": bets["profit"].sum(),
        "roi": bets["profit"].mean(),
        "roi_low": low,
        "roi_high": high,
        "hit_rate": bets["won"].mean(),
        "average_odds": bets["odds"].mean(),
        "average_ev": bets["ev"].mean(),
        "average_clv": bets["clv"].mean(),
        "share_beating_close": (bets["clv"] > 0).mean(),
        "max_drawdown": max_drawdown(bets["profit"]),
        "longest_losing_run": longest_losing_run(bets["won"]),
    }
