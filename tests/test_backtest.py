import numpy as np
import pandas as pd
import pytest

from src.backtest.value import find_bets, longest_losing_run, max_drawdown, summary


def two_matches():
    return pd.DataFrame({
        "match_date": pd.to_datetime(["2024-01-06", "2024-01-13"]),
        "home_team": ["A", "C"], "away_team": ["B", "D"],
        "home_goals": [2, 0], "away_goals": [0, 0],
        "best_h": [2.2, 2.0], "best_d": [3.4, 3.4], "best_a": [3.5, 3.3],
        "pin_close_h": [2.0, 2.1], "pin_close_d": [3.4, 3.3], "pin_close_a": [3.8, 3.5],
        "avg_close_h": [1.9, 2.0], "avg_close_d": [3.3, 3.2], "avg_close_a": [3.6, 3.4],
    })  # fmt: skip


def chances():
    return pd.DataFrame({"p_home": [0.50, 0.40], "p_draw": [0.25, 0.30], "p_away": [0.25, 0.30]})


def test_bets_only_with_enough_expected_value():
    bets = find_bets(two_matches(), chances(), "1x2", "best", threshold=0.05)
    # match 1: home EV = 0.5*2.2-1 = 10%. match 2: best is draw 0.3*3.4-1 = 2% < 5%
    assert len(bets) == 1
    bet = bets.iloc[0]
    assert (bet["outcome"], bet["ev"], bet["profit"]) == ("h", pytest.approx(0.10), pytest.approx(1.2))


def test_one_bet_per_match_and_market():
    bets = find_bets(two_matches(), chances(), "1x2", "best", threshold=-1)
    assert bets["match"].is_unique and len(bets) == 2


def test_clv_uses_the_fair_closing_chance():
    bets = find_bets(two_matches(), chances(), "1x2", "best", threshold=0.05)
    raw = 1 / np.array([2.0, 3.4, 3.8])
    fair_home = raw[0] / raw.sum()
    assert bets.iloc[0]["clv"] == pytest.approx(2.2 * fair_home - 1)


def test_drawdown_and_losing_run():
    profits = [1, 1, -1, -1, -1, 2, -1]
    assert max_drawdown(profits) == 3
    assert longest_losing_run([p > 0 for p in profits]) == 3


def test_summary_of_a_sure_winner():
    bets = pd.DataFrame({"match_date": pd.date_range("2024-01-01", periods=30, freq="W"),
                         "profit": 1.0, "won": True, "odds": 2.0, "ev": 0.1, "clv": 0.05})  # fmt: skip
    s = summary(bets)
    assert s["roi"] == 1.0 and s["roi_low"] == 1.0 and s["max_drawdown"] == 0
