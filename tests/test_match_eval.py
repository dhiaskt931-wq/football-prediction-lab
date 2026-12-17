import numpy as np
import pandas as pd
import pytest

from src.models.bookmaker import closing_benchmark, implied
from src.models.match_eval import brier, compare, losses, outcome_1x2


def test_margin_is_removed():
    odds = pd.DataFrame({"x_h": [2.0], "x_d": [3.5], "x_a": [4.0]})
    p = implied(odds, "x", "1x2").iloc[0]
    assert p.sum() == pytest.approx(1)
    assert p["h"] == pytest.approx(0.5 / (0.5 + 1 / 3.5 + 0.25))


def test_broken_odds_become_missing():
    odds = pd.DataFrame({"x_over": [1.0], "x_under": [1.9]})
    assert implied(odds, "x", "ou").isna().all(axis=None)


def test_benchmark_falls_back_to_the_market_average():
    odds = pd.DataFrame({
        "pin_close_h": [2.0, None], "pin_close_d": [3.5, None], "pin_close_a": [4.0, None],
        "avg_close_h": [1.9, 1.9], "avg_close_d": [3.4, 3.4], "avg_close_a": [3.9, 3.9],
    })  # fmt: skip
    b = closing_benchmark(odds, "1x2")
    assert list(b["source"]) == ["Pinnacle", "market average"]
    assert b.loc[1, ["h", "d", "a"]].sum() == pytest.approx(1)


def test_outcomes_losses_and_brier():
    m = pd.DataFrame({"home_goals": [2, 1, 0], "away_goals": [0, 1, 3]})
    outcome = outcome_1x2(m)
    assert list(outcome) == [0, 1, 2]
    p = np.array([[0.5, 0.3, 0.2]] * 3)
    assert losses(p, outcome) == pytest.approx(-np.log([0.5, 0.3, 0.2]))
    assert brier(p, outcome)[0] == pytest.approx(0.25 + 0.09 + 0.04)


def test_compare_sees_a_clear_improvement():
    rng = np.random.default_rng(0)
    a = rng.uniform(0.9, 1.1, 500)
    result = compare(a, a - 0.05, groups=np.arange(500) // 9)
    assert result["gain"] == pytest.approx(0.05)
    assert 0 < result["low"] <= result["high"]
