"""Bookmaker odds -> probabilities, with the bookmaker's margin removed."""

import numpy as np
import pandas as pd

OUTCOMES = {"1x2": ["h", "d", "a"], "ou": ["over", "under"]}


def implied(matches: pd.DataFrame, prefix: str, market: str) -> pd.DataFrame:
    """Proportional method: 1/odds, then scale so the outcomes add up to 1.

    Example: odds 2.0 / 3.5 / 4.0 -> 0.50 + 0.286 + 0.25 = 1.036 (3.6% margin)
    -> 0.483, 0.276, 0.241. Odds of 1.0 or less are data errors: missing.
    """
    columns = [f"{prefix}_{o}" for o in OUTCOMES[market]]
    odds = matches[columns].where(matches[columns] > 1.0)
    raw = 1 / odds
    # skipna=False: one missing outcome makes the whole match missing
    return raw.div(raw.sum(axis=1, skipna=False), axis=0).set_axis(OUTCOMES[market], axis=1)


def closing_benchmark(matches: pd.DataFrame, market: str) -> pd.DataFrame:
    """Pinnacle closing where it exists, else the market average closing.

    The column "source" says which one was used for each match.
    """
    pinnacle = implied(matches, "pin_close", market)
    average = implied(matches, "avg_close", market)
    use_pinnacle = pinnacle.notna().all(axis=1)
    result = pinnacle.where(use_pinnacle, average)
    result["source"] = np.where(use_pinnacle, "Pinnacle", "market average")
    return result
