"""Elo ratings from results: the winner takes points from the loser."""

import numpy as np
import pandas as pd

from src.features.league import newcomer_level, newcomers, teams_per_season

START = 1500.0


def expected_home_score(home_rating, away_rating, home_bonus):
    """Chance-like number between 0 and 1: 1 = home win, 0.5 = draw."""
    return 1 / (1 + 10 ** ((away_rating - home_rating - home_bonus) / 400))


def goal_factor(goal_difference: int) -> float:
    """Bigger wins move more points (World Football Elo rule)."""
    margin = abs(goal_difference)
    if margin <= 1:
        return 1.0
    if margin == 2:
        return 1.5
    return (11 + margin) / 8


# k and home_bonus: chosen on 2018/19-2020/21 in milestone 9
def elo_ratings(matches: pd.DataFrame, k: float = 20, home_bonus: float = 90):
    """Pre-match Elo for every match, plus the ratings after each season.

    All matches of one day get their ratings BEFORE any of them is used for an
    update, so same-day matches never see each other.
    """
    ratings: dict[str, float] = {}
    before, end_rows = {}, []
    seasons = sorted(matches["season"].unique())
    for season in seasons:
        this = matches[matches["season"] == season]
        new = newcomers(matches, season)
        if new:
            end = pd.DataFrame(end_rows).set_index(["season", "team"])
            start = newcomer_level(end, matches, season)["elo"]
        for team in teams_per_season(matches)[season]:
            if team in new:
                ratings[team] = start
            ratings.setdefault(team, START)
        for _, day in this.groupby("match_date", sort=True):
            for i, m in day.iterrows():
                before[i] = (ratings[m["home_team"]], ratings[m["away_team"]])
            for i, m in day.iterrows():
                home, away = before[i]
                score = np.sign(m["home_goals"] - m["away_goals"]) / 2 + 0.5
                change = k * goal_factor(m["home_goals"] - m["away_goals"]) * (
                    score - expected_home_score(home, away, home_bonus)
                )
                ratings[m["home_team"]] += change
                ratings[m["away_team"]] -= change
        end_rows += [{"season": season, "team": t, "elo": ratings[t]}
                     for t in teams_per_season(matches)[season]]  # fmt: skip
    pre = pd.DataFrame.from_dict(before, orient="index", columns=["home_elo", "away_elo"])
    return pre.reindex(matches.index), pd.DataFrame(end_rows)


def elo_timeline(matches: pd.DataFrame, k: float = 20, home_bonus: float = 90) -> pd.DataFrame:
    """One row per team and match: Elo before and after it (for charts)."""
    pre, _ = elo_ratings(matches, k, home_bonus)
    rows = []
    for i, m in matches.iterrows():
        home, away = pre.loc[i, "home_elo"], pre.loc[i, "away_elo"]
        score = np.sign(m["home_goals"] - m["away_goals"]) / 2 + 0.5
        change = k * goal_factor(m["home_goals"] - m["away_goals"]) * (score - expected_home_score(home, away, home_bonus))
        rows.append({"season": m["season"], "match_date": m["match_date"], "team": m["home_team"],
                     "elo_before": home, "elo_after": home + change})  # fmt: skip
        rows.append({"season": m["season"], "match_date": m["match_date"], "team": m["away_team"],
                     "elo_before": away, "elo_after": away - change})  # fmt: skip
    return pd.DataFrame(rows).sort_values(["team", "match_date"], ignore_index=True)


def elo_on(timeline: pd.DataFrame, team: str, season: int, day) -> float:
    """Elo of a team on `day`: after its last match before that day, or its
    start rating if it has not played yet this season."""
    games = timeline[(timeline["team"] == team) & (timeline["season"] == season)]
    earlier = games[games["match_date"] < day]
    if len(earlier):
        return float(earlier["elo_after"].iloc[-1])
    return float(games["elo_before"].iloc[0])
