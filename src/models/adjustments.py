"""Adjust the expected goals with extra features, and test if that helps.

log(expected goals) = log(factor * predicted xG) + level + sum(weight * feature)
For each side, a feature exists twice: for the team itself ("own") and for its
opponent ("opp"). The weights are learned with Poisson on the real goals.
"""

import numpy as np
import pandas as pd
from scipy.optimize import minimize


def stack(matches: pd.DataFrame, predictions: pd.DataFrame, features: list[str]):
    """Two rows per match: home side, then away side."""
    rows = []
    for side, other in [("home", "away"), ("away", "home")]:
        part = pd.DataFrame({
            "match": matches.index, "side": side,
            "offset": np.log(predictions[f"rate_{side}"].to_numpy()),
            "goals": matches[f"{side}_goals"].to_numpy(),
        })  # fmt: skip
        for f in features:
            part[f"own_{f}"] = matches[f"{side}_{f}"].to_numpy(float)
            part[f"opp_{f}"] = matches[f"{other}_{f}"].to_numpy(float)
        rows.append(part)
    return pd.concat(rows, ignore_index=True)


def fit_weights(stacked: pd.DataFrame, columns: list[str]) -> np.ndarray:
    """Weights for [level, *columns] that make the real goals likeliest."""
    x = np.column_stack([np.ones(len(stacked)), stacked[columns].to_numpy(float)])
    offset, goals = stacked["offset"].to_numpy(), stacked["goals"].to_numpy()

    def loss(w):
        rate = np.exp(offset + x @ w)
        return np.sum(rate - goals * np.log(rate)), x.T @ (rate - goals)

    return minimize(loss, np.zeros(x.shape[1]), jac=True, method="L-BFGS-B").x


def adjusted_rates(stacked: pd.DataFrame, columns: list[str], weights) -> pd.DataFrame:
    x = np.column_stack([np.ones(len(stacked)), stacked[columns].to_numpy(float)])
    rate = np.exp(stacked["offset"].to_numpy() + x @ weights)
    out = stacked[["match", "side"]].assign(rate=rate)
    return out.pivot(index="match", columns="side", values="rate")


def walk_forward(matches, rates, features, columns, test_seasons, first_fit_season):
    """Refit the weights before each test season on all earlier seasons.

    Returns adjusted rates for the test matches, and the weights of each fit.
    columns = [] gives the fair rival: only the level is refitted.
    """
    stacked = stack(matches, rates, features)
    season = matches["season"].to_numpy()
    season_of_row = np.concatenate([season, season])
    results, weights = [], {}
    for test in test_seasons:
        train = (season_of_row >= first_fit_season) & (season_of_row < test)
        w = fit_weights(stacked[train], columns)
        weights[test] = pd.Series(w, index=["level", *columns])
        results.append(adjusted_rates(stacked[season_of_row == test], columns, w))
    return pd.concat(results), pd.DataFrame(weights)
