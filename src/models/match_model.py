"""From expected goals to match probabilities: Poisson and Dixon-Coles.

A table of score probabilities (home goals x away goals, 0 to MAX_GOALS) is
built for each match. Every market is a sum over some of its cells.
"""

import numpy as np
import pandas as pd
from scipy.optimize import minimize
from scipy.stats import poisson

MAX_GOALS = 12  # 13 x 13 table, more than enough (8-0 is rare)
# Chosen on 2018/19-2020/21 in milestone 10 (notebooks/10_match_model.ipynb)
SETTINGS = {"poisson": {"scale": 1.0361, "rho": 0.0},
            "dixon_coles": {"scale": 1.0350, "rho": -0.1411}}  # fmt: skip


def score_table(home_rate: float, away_rate: float, rho: float = 0.0) -> np.ndarray:
    """table[h, a] = chance that the match ends h:a.

    rho = 0: plain Poisson (the two teams score independently).
    rho < 0: Dixon-Coles, more 0-0 and 1-1, fewer 1-0 and 0-1.
    """
    goals = np.arange(MAX_GOALS + 1)
    table = np.outer(poisson.pmf(goals, home_rate), poisson.pmf(goals, away_rate))
    table[0, 0] *= 1 - home_rate * away_rate * rho
    table[0, 1] *= 1 + home_rate * rho
    table[1, 0] *= 1 + away_rate * rho
    table[1, 1] *= 1 - rho
    if (table < 0).any():
        raise ValueError("rho too large for these rates: a chance became negative")
    return table / table.sum()  # the cut at MAX_GOALS loses a tiny bit


def markets(table: np.ndarray) -> dict:
    home_goals, away_goals = np.indices(table.shape)
    return {
        "p_home": table[home_goals > away_goals].sum(),
        "p_draw": table[home_goals == away_goals].sum(),
        "p_away": table[home_goals < away_goals].sum(),
        "p_over": table[home_goals + away_goals > 2.5].sum(),
        "p_btts": table[(home_goals > 0) & (away_goals > 0)].sum(),
    }


def predict(home_rates, away_rates, rho: float = 0.0) -> pd.DataFrame:
    rows = [markets(score_table(h, a, rho)) for h, a in zip(home_rates, away_rates)]
    return pd.DataFrame(rows, index=getattr(home_rates, "index", None))


def score_log_loss(home_rates, away_rates, home_goals, away_goals, rho) -> float:
    """Average -log(chance the model gave to the score that happened)."""
    losses = []
    for h, a, hg, ag in zip(home_rates, away_rates, home_goals, away_goals):
        table = score_table(h, a, rho)
        losses.append(-np.log(table[min(hg, MAX_GOALS), min(ag, MAX_GOALS)]))
    return float(np.mean(losses))


def fit_settings(pred_home_xg, pred_away_xg, home_goals, away_goals, dixon_coles: bool):
    """Choose the xG-to-goals factor (and rho) that make the real scores likeliest."""

    def loss(p):
        scale, rho = p[0], (p[1] if dixon_coles else 0.0)
        try:
            return score_log_loss(scale * pred_home_xg, scale * pred_away_xg,
                                  home_goals, away_goals, rho)  # fmt: skip
        except ValueError:
            return np.inf

    start = [1.0, -0.05] if dixon_coles else [1.0]
    best = minimize(loss, start, method="Nelder-Mead", options={"xatol": 1e-4, "fatol": 1e-7})
    scale = float(best.x[0])
    return {"scale": scale, "rho": float(best.x[1]) if dixon_coles else 0.0,
            "log_loss": float(best.fun)}  # fmt: skip
