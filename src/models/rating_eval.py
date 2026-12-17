"""How well do ratings predict the NEXT match's xG difference (home - away)?"""

from itertools import product

import numpy as np
import pandas as pd

from src.models.elo import elo_ratings
from src.models.xg_ratings import xg_ratings

TUNING_SEASONS = [2018, 2019, 2020]  # 2017 = warm-up, 2021+ = untouched


def xg_difference(matches: pd.DataFrame) -> pd.Series:
    return matches["home_xg"] - matches["away_xg"]


def home_advantage(matches: pd.DataFrame, season: int) -> float:
    """Average home - away xG in all seasons before `season`."""
    past = matches[matches["season"] < season]
    return float(xg_difference(past).mean()) if len(past) else 0.0


def season_average_prediction(matches: pd.DataFrame) -> pd.Series:
    """The simple rival: each team's xG for - against in this season so far."""
    predictions = {}
    for season, this in matches.groupby("season"):
        bonus = home_advantage(matches, season)
        net, games = {}, {}
        for _, day in this.groupby("match_date", sort=True):
            def average(team):
                return net.get(team, 0.0) / games[team] if games.get(team) else 0.0
            for i, m in day.iterrows():
                predictions[i] = bonus + (average(m["home_team"]) - average(m["away_team"])) / 2
            for _, m in day.iterrows():
                for team, sign in [(m["home_team"], 1), (m["away_team"], -1)]:
                    net[team] = net.get(team, 0.0) + sign * (m["home_xg"] - m["away_xg"])
                    games[team] = games.get(team, 0) + 1
    return pd.Series(predictions).reindex(matches.index)


def elo_line(matches: pd.DataFrame, elo: pd.DataFrame, seasons) -> tuple[float, float]:
    """Elo has no xG scale: learn  xG difference = a + b * Elo difference."""
    use = matches["season"].isin(seasons)
    difference = (elo["home_elo"] - elo["away_elo"])[use]
    b, a = np.polyfit(difference, xg_difference(matches)[use], 1)
    return a, b


def rmse(actual, predicted) -> float:
    return float(np.sqrt(np.mean((np.asarray(actual) - np.asarray(predicted)) ** 2)))


def tune_elo(matches, ks=(10, 15, 20, 25, 30, 40), bonuses=(0, 30, 60, 90, 120)):
    rows = []
    use = matches["season"].isin(TUNING_SEASONS)
    for k, bonus in product(ks, bonuses):
        elo, _ = elo_ratings(matches, k, bonus)
        a, b = elo_line(matches, elo, TUNING_SEASONS)
        predicted = a + b * (elo["home_elo"] - elo["away_elo"])
        rows.append({"k": k, "home_bonus": bonus,
                     "rmse": rmse(xg_difference(matches)[use], predicted[use])})  # fmt: skip
    return pd.DataFrame(rows).sort_values("rmse", ignore_index=True)


def tune_xg_ratings(matches, team_xg, half_lives=(30, 45, 60, 90, 120, 180, 270, 365),
                    strengths=(1, 3, 10)):  # fmt: skip
    rows = []
    upto = matches[matches["season"] <= max(TUNING_SEASONS)]
    use = upto["season"].isin(TUNING_SEASONS)
    for half_life, strength in product(half_lives, strengths):
        p, _ = xg_ratings(upto, team_xg, half_life, strength)
        predicted = p["pred_home_xg"] - p["pred_away_xg"]
        rows.append({"half_life": half_life, "strength": strength,
                     "rmse": rmse(xg_difference(upto)[use], predicted[use])})  # fmt: skip
    return pd.DataFrame(rows).sort_values("rmse", ignore_index=True)
